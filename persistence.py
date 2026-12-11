"""SQLite storage for LifeLink application data."""

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Any, Mapping, Sequence
from uuid import UUID

from compatibility import BLOOD_TYPES, DONOR_TO_RECIPIENT
from data_structures import LinkedList
from models import BloodRequest, DonationRecord, Donor


DEFAULT_DATABASE_PATH = Path(__file__).resolve().parent / "data" / "lifelink.sqlite3"
ALLOCATION_SETTING_KEY = "confirmed_allocations"


class LifeLinkDatabase:
    def __init__(self, database_path=DEFAULT_DATABASE_PATH):
        self.database_path = Path(database_path)

    @contextmanager
    def _connect(self):
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(self.database_path)
        connection.execute("PRAGMA foreign_keys = ON")
        try:
            with connection:
                yield connection
        finally:
            connection.close()

    def initialize(self):
        with self._connect() as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS donors (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    donor_id TEXT NOT NULL,
                    name TEXT NOT NULL,
                    blood_type TEXT NOT NULL,
                    hemoglobin REAL NOT NULL,
                    days_since_last_donation INTEGER NOT NULL
                );

                CREATE TABLE IF NOT EXISTS donation_records (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    donor_pk INTEGER NOT NULL REFERENCES donors(id) ON DELETE CASCADE,
                    position INTEGER NOT NULL,
                    donation_date TEXT NOT NULL,
                    units INTEGER NOT NULL
                );

                CREATE TABLE IF NOT EXISTS requests (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    request_id TEXT NOT NULL,
                    hospital_name TEXT NOT NULL,
                    blood_type TEXT NOT NULL,
                    units_needed INTEGER NOT NULL,
                    urgency_label TEXT NOT NULL,
                    patient_name TEXT NOT NULL DEFAULT '',
                    requested_at TEXT NOT NULL DEFAULT ''
                );

                CREATE TABLE IF NOT EXISTS queue_items (
                    position INTEGER PRIMARY KEY,
                    item TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS settings (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS allocation_previews (
                    preview_id TEXT PRIMARY KEY,
                    created_at TEXT NOT NULL,
                    plan_json TEXT NOT NULL,
                    confirmed_at TEXT
                );
                """
            )
            request_columns = {
                row[1] for row in connection.execute("PRAGMA table_info(requests)")
            }
            if "patient_name" not in request_columns:
                connection.execute(
                    "ALTER TABLE requests ADD COLUMN patient_name TEXT NOT NULL DEFAULT ''"
                )
            if "requested_at" not in request_columns:
                connection.execute(
                    "ALTER TABLE requests ADD COLUMN requested_at TEXT NOT NULL DEFAULT ''"
                )
            connection.execute(
                """
                CREATE UNIQUE INDEX IF NOT EXISTS donors_normalized_id
                ON donors(lower(trim(donor_id)))
                """
            )
            connection.execute(
                """
                CREATE UNIQUE INDEX IF NOT EXISTS requests_normalized_id
                ON requests(lower(trim(request_id)))
                """
            )

    @staticmethod
    def _decode_allocation_ledger(value):
        if not value:
            return {}
        try:
            ledger = json.loads(value)
        except (TypeError, json.JSONDecodeError) as error:
            raise ValueError("Confirmed allocation data is invalid.") from error
        if not isinstance(ledger, dict):
            raise ValueError("Confirmed allocation data must be a mapping.")
        return ledger

    @staticmethod
    def _request_signature(request):
        return (
            request.request_id.strip().casefold(),
            request.hospital_name,
            request.blood_type,
            request.units_required,
            request.urgency_label,
            request.patient_name,
            request.requested_at,
        )

    @staticmethod
    def _validate_preview_id(preview_id: Any) -> str:
        if not isinstance(preview_id, str):
            raise ValueError("Allocation preview ID must be a UUID.")
        try:
            parsed_id = UUID(preview_id)
        except (ValueError, AttributeError) as error:
            raise ValueError("Allocation preview ID must be a valid UUID.") from error
        if str(parsed_id) != preview_id.casefold():
            raise ValueError("Allocation preview ID must use canonical UUID format.")
        return preview_id

    def save_allocation_preview(self, preview: Mapping[str, Any]) -> None:
        """Persist the exact plan shown to the administrator before confirmation."""
        if not isinstance(preview, Mapping):
            raise ValueError("Allocation preview must be a mapping.")
        preview_id = self._validate_preview_id(preview.get("preview_id"))
        created_at = preview.get("created_at")
        if not isinstance(created_at, str):
            raise ValueError("Allocation preview creation time is missing.")
        try:
            datetime.fromisoformat(created_at)
            plan_json = json.dumps(dict(preview), sort_keys=True, separators=(",", ":"))
        except (TypeError, ValueError) as error:
            raise ValueError("Allocation preview contains invalid plan data.") from error

        with self._connect() as connection:
            try:
                connection.execute(
                    """
                    INSERT INTO allocation_previews (
                        preview_id, created_at, plan_json
                    ) VALUES (?, ?, ?)
                    """,
                    (preview_id, created_at, plan_json),
                )
            except sqlite3.IntegrityError as error:
                raise ValueError("Allocation preview ID already exists.") from error

    def load(self):
        with self._connect() as connection:
            donor_rows = connection.execute(
                """
                SELECT id, donor_id, name, blood_type, hemoglobin,
                       days_since_last_donation
                FROM donors
                ORDER BY id
                """
            ).fetchall()
            donation_rows = connection.execute(
                """
                SELECT donor_pk, donation_date, units
                FROM donation_records
                ORDER BY donor_pk, position
                """
            ).fetchall()
            request_rows = connection.execute(
                """
                SELECT request_id, hospital_name, blood_type, units_needed,
                       urgency_label, patient_name, requested_at
                FROM requests
                ORDER BY id
                """
            ).fetchall()
            queue_rows = connection.execute(
                "SELECT item FROM queue_items ORDER BY position"
            ).fetchall()
            settings = dict(
                connection.execute(
                    """
                    SELECT key, value FROM settings
                    WHERE key IN ('eligibility_expr', ?)
                    """,
                    (ALLOCATION_SETTING_KEY,),
                )
            )

        histories = {}
        for donor_pk, donation_date, units in donation_rows:
            histories.setdefault(donor_pk, []).append((donation_date, units))

        donors = []
        for donor_pk, donor_id, name, blood_type, hemoglobin, days_since in donor_rows:
            history = LinkedList()
            for donation_date, units in histories.get(donor_pk, []):
                history.append(DonationRecord(donation_date, units))
            donors.append(
                Donor(
                    donor_id=donor_id,
                    name=name,
                    blood_type=blood_type,
                    hemoglobin=hemoglobin,
                    days_since_last_donation=days_since,
                    history=history,
                )
            )

        requests = [
            BloodRequest(
                request_id=request_id,
                hospital_name=hospital_name,
                blood_type=blood_type,
                units_required=units_needed,
                urgency_label=urgency_label,
                patient_name=patient_name,
                requested_at=requested_at or datetime.now().isoformat(),
            )
            for (
                request_id,
                hospital_name,
                blood_type,
                units_needed,
                urgency_label,
                patient_name,
                requested_at,
            ) in request_rows
        ]
        return {
            "donors": donors,
            "requests": requests,
            "queue_items": [row[0] for row in queue_rows],
            "eligibility_expr": settings.get("eligibility_expr"),
            "confirmed_allocations": self._decode_allocation_ledger(
                settings.get(ALLOCATION_SETTING_KEY)
            ),
        }

    def confirm_allocation(
        self,
        preview: Mapping[str, Any],
        pending_requests: Sequence[BloodRequest],
    ) -> dict[str, Any]:
        """Validate and atomically commit the exact registered preview plan."""
        if not isinstance(preview, Mapping):
            raise ValueError("Allocation preview must be a mapping.")
        preview_id = self._validate_preview_id(preview.get("preview_id"))

        with self._connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            stored_preview = connection.execute(
                """
                SELECT plan_json, confirmed_at
                FROM allocation_previews
                WHERE preview_id = ?
                """,
                (preview_id,),
            ).fetchone()
            if stored_preview is None:
                raise ValueError("Unknown allocation preview; generate a new preview.")
            if stored_preview[1] is not None:
                raise ValueError("This allocation preview has already been confirmed.")
            try:
                passed_plan = json.dumps(
                    dict(preview), sort_keys=True, separators=(",", ":")
                )
            except (TypeError, ValueError) as error:
                raise ValueError("Allocation preview contains invalid plan data.") from error
            if passed_plan != stored_preview[0]:
                raise ValueError("Allocation preview was changed; generate a new preview.")
            if set(preview) != {
                "preview_id",
                "created_at",
                "pending_snapshot",
                "selected",
                "unselected",
                "expected_inventory",
                "projected_inventory",
            }:
                raise ValueError("Allocation preview contains unexpected plan fields.")

            expected_inventory = preview.get("expected_inventory")
            projected_inventory = preview.get("projected_inventory")
            pending_snapshot = preview.get("pending_snapshot")
            selected = preview.get("selected")
            unselected = preview.get("unselected")
            if (
                not isinstance(expected_inventory, dict)
                or set(expected_inventory) != set(BLOOD_TYPES)
            ):
                raise ValueError("The preview inventory is incomplete.")
            if (
                not isinstance(projected_inventory, dict)
                or set(projected_inventory) != set(BLOOD_TYPES)
            ):
                raise ValueError("The projected inventory is incomplete.")
            if (
                not isinstance(pending_snapshot, dict)
                or not isinstance(selected, list)
                or not isinstance(unselected, list)
            ):
                raise ValueError("Allocation preview is missing request details.")

            snapshot_by_id = {}
            for request_id, request_data in pending_snapshot.items():
                stored_request_id = (
                    request_data.get("request_id")
                    if isinstance(request_data, dict)
                    else None
                )
                if (
                    not isinstance(request_id, str)
                    or not request_id
                    or not isinstance(request_data, dict)
                    or request_data.get("status") != "Pending"
                    or not isinstance(stored_request_id, str)
                    or stored_request_id.strip().casefold() != request_id
                    or set(request_data)
                    != {
                        "request_id",
                        "hospital_name",
                        "blood_type",
                        "requested_quantity",
                        "urgency_label",
                        "patient_name",
                        "requested_at",
                        "status",
                    }
                ):
                    raise ValueError("Preview contains a malformed pending-request snapshot.")
                if request_id in snapshot_by_id:
                    raise ValueError("Preview contains duplicate request IDs.")
                units = request_data["requested_quantity"]
                if (
                    isinstance(units, bool)
                    or not isinstance(units, int)
                    or units <= 0
                    or request_data["blood_type"] not in BLOOD_TYPES
                    or not isinstance(request_data["urgency_label"], str)
                    or not isinstance(request_data["hospital_name"], str)
                    or not isinstance(request_data["patient_name"], str)
                    or not isinstance(request_data["requested_at"], str)
                ):
                    raise ValueError("Preview contains invalid pending-request values.")
                snapshot_by_id[request_id] = request_data

            current_by_id = {}
            current_objects = {}
            for request in pending_requests:
                signature = self._request_signature(request)
                request_id = signature[0]
                if not request_id or request_id in current_by_id:
                    raise ValueError("Pending request IDs must be non-empty and unique.")
                current_by_id[request_id] = signature
                current_objects[request_id] = request
            preview_signatures = {
                request_id: (
                    request_id,
                    data.get("hospital_name"),
                    data.get("blood_type"),
                    data.get("requested_quantity"),
                    data.get("urgency_label"),
                    data.get("patient_name", ""),
                    data.get("requested_at", ""),
                )
                for request_id, data in snapshot_by_id.items()
            }
            if current_by_id != preview_signatures:
                raise ValueError("Pending requests changed after preview; generate a new preview.")

            records_by_id = {}
            for records, label in ((selected, "selected"), (unselected, "unselected")):
                for record in records:
                    if not isinstance(record, dict):
                        raise ValueError(f"Preview contains a malformed {label} request.")
                    request_id = record.get("request_id")
                    normalized_id = (
                        request_id.strip().casefold()
                        if isinstance(request_id, str)
                        else ""
                    )
                    if not normalized_id or normalized_id in records_by_id:
                        raise ValueError("Preview contains duplicate or invalid request IDs.")
                    if normalized_id not in snapshot_by_id:
                        raise ValueError("Preview contains a request absent from its snapshot.")
                    expected_fields = {
                        "request_id",
                        "hospital_name",
                        "blood_type",
                        "urgency_label",
                        "priority",
                        "requested_quantity",
                        "allocated_quantity",
                        "sources",
                    }
                    if label == "unselected":
                        expected_fields.remove("allocated_quantity")
                        expected_fields.remove("sources")
                        expected_fields.add("reason")
                    if set(record) != expected_fields:
                        raise ValueError(f"Preview contains malformed {label} request details.")
                    records_by_id[normalized_id] = (label, record)
            if set(records_by_id) != set(snapshot_by_id):
                raise ValueError("Preview request selection does not match its snapshot.")
            if not selected:
                raise ValueError("There are no requests to confirm.")

            request_rows = connection.execute(
                """
                SELECT request_id, hospital_name, blood_type, units_needed,
                       urgency_label, patient_name, requested_at
                FROM requests
                """
            ).fetchall()
            database_requests = {}
            for row in request_rows:
                request_id = row[0].strip().casefold()
                expected_request = preview_signatures.get(request_id)
                requested_at = row[6] or (
                    expected_request[6] if expected_request else ""
                )
                database_requests[request_id] = (
                    request_id,
                    row[1],
                    row[2],
                    row[3],
                    row[4],
                    row[5],
                    requested_at,
                )
            if database_requests != preview_signatures:
                raise ValueError("Pending requests changed after preview; generate a new preview.")

            settings = dict(
                connection.execute(
                    "SELECT key, value FROM settings WHERE key = ?",
                    (ALLOCATION_SETTING_KEY,),
                )
            )
            ledger = self._decode_allocation_ledger(
                settings.get(ALLOCATION_SETTING_KEY)
            )
            if any(request_id in ledger for request_id in snapshot_by_id):
                raise ValueError("A request in this preview has already been allocated.")

            physical_inventory = {blood_type: 0 for blood_type in BLOOD_TYPES}
            for blood_type, units in connection.execute(
                """
                SELECT donors.blood_type, donation_records.units
                FROM donors
                JOIN donation_records ON donation_records.donor_pk = donors.id
                """
            ):
                if blood_type not in physical_inventory:
                    raise ValueError(f"Unsupported donor blood type in storage: {blood_type!r}.")
                if isinstance(units, bool) or not isinstance(units, int) or units < 0:
                    raise ValueError("Stored donation units must be non-negative integers.")
                physical_inventory[blood_type] += units

            already_allocated = {blood_type: 0 for blood_type in BLOOD_TYPES}
            for entry in ledger.values():
                sources = entry.get("sources") if isinstance(entry, dict) else None
                recipient_type = entry.get("blood_type") if isinstance(entry, dict) else None
                units_required = entry.get("units_required") if isinstance(entry, dict) else None
                if (
                    recipient_type not in BLOOD_TYPES
                    or isinstance(units_required, bool)
                    or not isinstance(units_required, int)
                    or units_required <= 0
                    or not isinstance(sources, dict)
                ):
                    raise ValueError("Confirmed allocation data has invalid sources.")
                allocated_for_request = 0
                for blood_type, units in sources.items():
                    if blood_type not in already_allocated:
                        raise ValueError(f"Unsupported allocated blood type: {blood_type!r}.")
                    if recipient_type not in DONOR_TO_RECIPIENT[blood_type]:
                        raise ValueError(f"Stored {blood_type} allocation is incompatible with {recipient_type}.")
                    if isinstance(units, bool) or not isinstance(units, int) or units <= 0:
                        raise ValueError("Stored allocated units must be positive integers.")
                    already_allocated[blood_type] += units
                    allocated_for_request += units
                if allocated_for_request != units_required:
                    raise ValueError("Confirmed allocation units do not match the request.")

            actual_inventory = {}
            for blood_type in BLOOD_TYPES:
                if already_allocated[blood_type] > physical_inventory[blood_type]:
                    raise ValueError(f"Confirmed allocations exceed recorded {blood_type} donations.")
                actual_inventory[blood_type] = physical_inventory[blood_type] - already_allocated[blood_type]
                expected_units = expected_inventory[blood_type]
                if isinstance(expected_units, bool) or not isinstance(expected_units, int) or expected_units < 0:
                    raise ValueError("Preview inventory must contain valid quantities.")
                if actual_inventory[blood_type] != expected_units:
                    raise ValueError("Inventory changed after preview; generate a new preview.")

            new_ledger_entries = {}
            source_totals = {blood_type: 0 for blood_type in BLOOD_TYPES}
            for request_id, (label, record) in records_by_id.items():
                request_data = snapshot_by_id[request_id]
                requested_units = request_data.get("requested_quantity")
                if (
                    record.get("request_id") != request_data.get("request_id")
                    or record.get("hospital_name")
                    != request_data.get("hospital_name")
                    or record.get("blood_type") != request_data.get("blood_type")
                    or record.get("urgency_label") != request_data.get("urgency_label")
                    or record.get("requested_quantity") != requested_units
                    or isinstance(record.get("priority"), bool)
                    or not isinstance(record.get("priority"), int)
                    or record.get("priority")
                    != current_objects[request_id].urgency_score()
                ):
                    raise ValueError("Request details do not match the preview snapshot.")
                if label == "unselected":
                    if not isinstance(record.get("reason"), str) or not record["reason"]:
                        raise ValueError("Every unselected request needs an explanation.")
                    continue
                allocated_units = record.get("allocated_quantity")
                sources = record.get("sources")
                if (
                    isinstance(requested_units, bool)
                    or not isinstance(requested_units, int)
                    or requested_units <= 0
                    or isinstance(allocated_units, bool)
                    or not isinstance(allocated_units, int)
                    or allocated_units <= 0
                    or allocated_units > requested_units
                ):
                    raise ValueError("Allocated quantities must be positive and cannot exceed the request.")
                if allocated_units != requested_units:
                    raise ValueError("Selected requests must be allocated in full.")
                if not isinstance(sources, dict) or not sources:
                    raise ValueError("Selected request is missing source allocation details.")
                source_total = 0
                for blood_type, units in sources.items():
                    if blood_type not in BLOOD_TYPES:
                        raise ValueError(f"Unsupported allocated blood type: {blood_type!r}.")
                    if request_data["blood_type"] not in DONOR_TO_RECIPIENT[blood_type]:
                        raise ValueError(f"{blood_type} units are incompatible with {request_data['blood_type']} requests.")
                    if isinstance(units, bool) or not isinstance(units, int) or units <= 0:
                        raise ValueError("Allocated unit quantities must be positive integers.")
                    source_total += units
                    source_totals[blood_type] += units
                if source_total != allocated_units:
                    raise ValueError("Total allocated quantity does not match the source details.")
                new_ledger_entries[request_id] = {
                    "request_id": request_data["request_id"],
                    "blood_type": request_data["blood_type"],
                    "units_required": requested_units,
                    "sources": sources,
                    "preview_id": preview_id,
                }

            for blood_type in BLOOD_TYPES:
                if source_totals[blood_type] > actual_inventory[blood_type]:
                    raise ValueError(f"Insufficient available {blood_type} inventory.")
                projected_units = projected_inventory[blood_type]
                if (
                    isinstance(projected_units, bool)
                    or not isinstance(projected_units, int)
                    or projected_units < 0
                    or projected_units != actual_inventory[blood_type] - source_totals[blood_type]
                ):
                    raise ValueError("Projected inventory does not match the allocation details.")

            ledger.update(new_ledger_entries)
            deleted_requests = connection.executemany(
                "DELETE FROM requests WHERE lower(trim(request_id)) = ?",
                [(request_id,) for request_id in new_ledger_entries],
            )
            if deleted_requests.rowcount != len(new_ledger_entries):
                raise ValueError("One or more selected requests are no longer pending.")

            remaining_queue = [
                item
                for (item,) in connection.execute(
                    "SELECT item FROM queue_items ORDER BY position"
                )
                if item.split(" | ", 1)[0].strip().casefold()
                not in new_ledger_entries
            ]
            connection.execute("DELETE FROM queue_items")
            connection.executemany(
                "INSERT INTO queue_items (position, item) VALUES (?, ?)",
                list(enumerate(remaining_queue)),
            )
            connection.execute(
                """
                INSERT INTO settings (key, value)
                VALUES (?, ?)
                ON CONFLICT(key) DO UPDATE SET value = excluded.value
                """,
                (ALLOCATION_SETTING_KEY, json.dumps(ledger, sort_keys=True)),
            )
            connection.execute(
                """
                UPDATE allocation_previews
                SET confirmed_at = ?
                WHERE preview_id = ? AND confirmed_at IS NULL
                """,
                (datetime.now().isoformat(), preview_id),
            )
            if connection.execute("SELECT changes()").fetchone()[0] != 1:
                raise ValueError("This allocation preview has already been confirmed.")
        return ledger

    def save(self, donors, requests, queue_items, eligibility_expr):
        donor_keys = [donor.donor_id.strip().casefold() for donor in donors]
        if any(not donor_id for donor_id in donor_keys):
            raise ValueError("Donor IDs cannot be empty.")
        if len(donor_keys) != len(set(donor_keys)):
            raise ValueError("Donor IDs must be unique.")

        request_keys = [
            request.request_id.strip().casefold() for request in requests
        ]
        if any(not request_id for request_id in request_keys):
            raise ValueError("Request IDs cannot be empty.")
        if len(request_keys) != len(set(request_keys)):
            raise ValueError("Request IDs must be unique.")

        with self._connect() as connection:
            existing_donors = {
                donor_id.strip().casefold(): donor_pk
                for donor_pk, donor_id in connection.execute(
                    "SELECT id, donor_id FROM donors"
                )
            }
            retained_donor_keys = set(donor_keys)
            for donor in donors:
                donor_key = donor.donor_id.strip().casefold()
                values = (
                    donor.donor_id.strip(),
                    donor.name,
                    donor.blood_type,
                    donor.hemoglobin,
                    donor.days_since_last_donation,
                )
                donor_pk = existing_donors.get(donor_key)
                if donor_pk is None:
                    cursor = connection.execute(
                        """
                        INSERT INTO donors (
                            donor_id, name, blood_type, hemoglobin,
                            days_since_last_donation
                        ) VALUES (?, ?, ?, ?, ?)
                        """,
                        values,
                    )
                    donor_pk = cursor.lastrowid
                else:
                    connection.execute(
                        """
                        UPDATE donors
                        SET donor_id = ?, name = ?, blood_type = ?,
                            hemoglobin = ?, days_since_last_donation = ?
                        WHERE id = ?
                        """,
                        (*values, donor_pk),
                    )

                desired_history = donor.history.to_list()
                existing_history = {
                    position: (donation_date, units)
                    for position, donation_date, units in connection.execute(
                        """
                        SELECT position, donation_date, units
                        FROM donation_records
                        WHERE donor_pk = ?
                        """,
                        (donor_pk,),
                    )
                }
                for position, record in enumerate(desired_history):
                    values = (record.date, record.units)
                    if position not in existing_history:
                        connection.execute(
                            """
                            INSERT INTO donation_records (
                                donor_pk, position, donation_date, units
                            ) VALUES (?, ?, ?, ?)
                            """,
                            (donor_pk, position, *values),
                        )
                    elif existing_history[position] != values:
                        connection.execute(
                            """
                            UPDATE donation_records
                            SET donation_date = ?, units = ?
                            WHERE donor_pk = ? AND position = ?
                            """,
                            (*values, donor_pk, position),
                        )
                connection.execute(
                    """
                    DELETE FROM donation_records
                    WHERE donor_pk = ? AND position >= ?
                    """,
                    (donor_pk, len(desired_history)),
                )

            stale_donor_pks = [
                donor_pk
                for donor_key, donor_pk in existing_donors.items()
                if donor_key not in retained_donor_keys
            ]
            connection.executemany(
                "DELETE FROM donors WHERE id = ?",
                [(donor_pk,) for donor_pk in stale_donor_pks],
            )

            existing_requests = {
                request_id.strip().casefold(): (
                    request_id,
                    hospital_name,
                    blood_type,
                    units_needed,
                    urgency_label,
                    patient_name,
                    requested_at,
                )
                for (
                    request_id,
                    hospital_name,
                    blood_type,
                    units_needed,
                    urgency_label,
                    patient_name,
                    requested_at,
                ) in connection.execute(
                    """
                    SELECT request_id, hospital_name, blood_type, units_needed,
                           urgency_label, patient_name, requested_at
                    FROM requests
                    """
                )
            }
            retained_request_keys = set(request_keys)
            for request in requests:
                request_key = request.request_id.strip().casefold()
                values = (
                    request.request_id.strip(),
                    request.hospital_name,
                    request.blood_type,
                    request.units_needed,
                    request.urgency_label,
                    request.patient_name,
                    request.requested_at,
                )
                if request_key not in existing_requests:
                    connection.execute(
                        """
                        INSERT INTO requests (
                            request_id, hospital_name, blood_type, units_needed,
                            urgency_label, patient_name, requested_at
                        ) VALUES (?, ?, ?, ?, ?, ?, ?)
                        """,
                        values,
                    )
                elif existing_requests[request_key] != values:
                    connection.execute(
                        """
                        UPDATE requests
                        SET request_id = ?, hospital_name = ?, blood_type = ?,
                            units_needed = ?, urgency_label = ?, patient_name = ?,
                            requested_at = ?
                        WHERE lower(trim(request_id)) = ?
                        """,
                        (*values, request_key),
                    )
            stale_request_keys = set(existing_requests) - retained_request_keys
            connection.executemany(
                """
                DELETE FROM requests
                WHERE lower(trim(request_id)) = ?
                """,
                [(request_key,) for request_key in stale_request_keys],
            )

            existing_queue_items = dict(
                connection.execute(
                    "SELECT position, item FROM queue_items"
                )
            )
            for position, item in enumerate(queue_items):
                if existing_queue_items.get(position) != item:
                    connection.execute(
                        """
                        INSERT INTO queue_items (position, item)
                        VALUES (?, ?)
                        ON CONFLICT(position) DO UPDATE SET item = excluded.item
                        """,
                        (position, item),
                    )
            connection.executemany(
                "DELETE FROM queue_items WHERE position = ?",
                [
                    (position,)
                    for position in existing_queue_items
                    if position >= len(queue_items)
                ],
            )
            connection.execute(
                """
                INSERT INTO settings (key, value)
                VALUES ('eligibility_expr', ?)
                ON CONFLICT(key) DO UPDATE SET value = excluded.value
                """,
                (eligibility_expr,),
            )
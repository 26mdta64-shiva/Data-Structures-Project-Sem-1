"""Integrated Streamlit application for LifeLink phases 1 through 4."""

import sqlite3
from datetime import date, datetime
from uuid import uuid4

import streamlit as st

from compatibility import (
    BLOOD_TYPES,
    build_compatibility_graph,
    reverse_compatibility_lookup,
)
from data_structures import BST, LinkedList, MaxHeap, Queue, Stack
from models import BloodRequest, DonationRecord, Donor
from overview_dashboard import render_overview_dashboard
from persistence import LifeLinkDatabase
from request_dashboard import (
    render_donor_and_demand_analysis,
    render_request_management_dashboard,
    render_urgency_distribution,
)
from styles import apply_custom_css, page_header
from trace_controls import render_trace_controls
from utils import (
    DEFAULT_ELIGIBILITY_EXPR,
    allocate_requests_greedy,
    available_inventory_from_donations,
    binary_search_donors_by_key,
    donor_sort_key,
    evaluate_eligibility,
    linear_search_donors_by_name,
    merge_sort_donors_with_trace,
    quick_sort_requests_with_trace,
)
from visualizations import (
    render_bst,
    render_binary_search_step as draw_binary_search_step,
    render_compatibility_graph,
    render_graph_with_step,
    render_heap_snapshot,
    render_linear_search_step as draw_linear_search_step,
    render_linked_list_step,
    render_merge_sort_step,
    render_quick_sort_step,
    render_queue,
    render_stack,
)


DATABASE = LifeLinkDatabase()


def _normalized_id(value: str) -> str:
    return value.strip().casefold()


def _request_queue_item(request: BloodRequest) -> str:
    return (
        f"{request.request_id} | {request.hospital_name} | "
        f"{request.blood_type} | {request.urgency_label}"
    )


def _rebuild_request_queue(existing_items=None) -> Queue:
    requests_by_id = {
        _normalized_id(request.request_id): request
        for request in st.session_state.requests
    }
    ordered_ids = []
    for item in existing_items or []:
        request_id = item.split(" | ", 1)[0].strip().casefold()
        if request_id in requests_by_id and request_id not in ordered_ids:
            ordered_ids.append(request_id)
    ordered_ids.extend(
        _normalized_id(request.request_id)
        for request in st.session_state.requests
        if _normalized_id(request.request_id) not in ordered_ids
    )
    queue = Queue()
    for request_id in ordered_ids:
        queue.enqueue(_request_queue_item(requests_by_id[request_id]))
    return queue


def _rebuild_request_heap() -> MaxHeap:
    heap = MaxHeap()
    for request in st.session_state.requests:
        heap.insert(request)
    return heap


def _save_application_data() -> None:
    DATABASE.save(
        st.session_state.donors,
        st.session_state.requests,
        st.session_state.request_queue.to_list(),
        st.session_state.eligibility_expr,
    )


def _refresh_donor_bst() -> None:
    tree = BST()
    for donor in st.session_state.donors:
        tree.insert(donor.donor_id.strip().upper(), donor)
    st.session_state.donor_bst = tree


def _init_session_state() -> None:
    if "database_loaded" not in st.session_state:
        DATABASE.initialize()
        stored = DATABASE.load()
        st.session_state.donors = stored["donors"]
        st.session_state.requests = stored["requests"]
        st.session_state.confirmed_allocations = stored["confirmed_allocations"]
        st.session_state.eligibility_expr = (
            stored["eligibility_expr"] or DEFAULT_ELIGIBILITY_EXPR
        )
        st.session_state.request_queue = _rebuild_request_queue(
            stored["queue_items"]
        )
        st.session_state.database_loaded = True
    else:
        st.session_state.setdefault("donors", [])
        st.session_state.setdefault("requests", [])
        st.session_state.setdefault("confirmed_allocations", {})
        st.session_state.setdefault(
            "eligibility_expr",
            DEFAULT_ELIGIBILITY_EXPR,
        )
        st.session_state.setdefault(
            "request_queue",
            _rebuild_request_queue(),
        )

    _refresh_donor_bst()
    st.session_state.request_heap = _rebuild_request_heap()
    st.session_state.setdefault("compat_graph", build_compatibility_graph())
    st.session_state.setdefault("allocation_preview", None)
    st.session_state.setdefault("stack_demo_items", [])
    st.session_state.setdefault("queue_demo_items", [])


def _available_inventory():
    return available_inventory_from_donations(
        st.session_state.donors,
        st.session_state.confirmed_allocations,
    )


def _render_trace(trace, state_key, render_step) -> None:
    if not trace:
        st.info("There are no algorithm steps to display for this input.")
        return
    render_trace_controls(trace, state_key, render_step)


def _make_request_row(request: BloodRequest) -> dict[str, object]:
    return {
        "Request ID": request.request_id,
        "Hospital": request.hospital_name,
        "Blood group": request.blood_type,
        "Units": request.units_required,
        "Urgency": request.urgency_label,
        "Priority": request.urgency_score(),
        "Requested at": request.requested_at,
    }


def _make_allocation_request_snapshot(
    request: BloodRequest,
) -> dict[str, object]:
    return {
        "request_id": request.request_id,
        "hospital_name": request.hospital_name,
        "blood_type": request.blood_type,
        "requested_quantity": request.units_required,
        "urgency_label": request.urgency_label,
        "patient_name": request.patient_name,
        "requested_at": request.requested_at,
        "status": "Pending",
    }


def _create_allocation_preview(inventory: dict[str, int]) -> dict[str, object]:
    allocation_plan = allocate_requests_greedy(
        st.session_state.requests,
        inventory,
    )
    return {
        "preview_id": str(uuid4()),
        "created_at": datetime.now().isoformat(),
        "pending_snapshot": {
            _normalized_id(request.request_id): _make_allocation_request_snapshot(
                request
            )
            for request in st.session_state.requests
        },
        "selected": [
            {
                "request_id": request.request_id,
                "hospital_name": request.hospital_name,
                "blood_type": request.blood_type,
                "urgency_label": request.urgency_label,
                "priority": request.urgency_score(),
                "requested_quantity": request.units_required,
                "allocated_quantity": request.units_required,
                "sources": allocation_plan["allocations"][
                    _normalized_id(request.request_id)
                ].copy(),
            }
            for request in allocation_plan["selected"]
        ],
        "unselected": [
            {
                "request_id": request.request_id,
                "hospital_name": request.hospital_name,
                "blood_type": request.blood_type,
                "urgency_label": request.urgency_label,
                "priority": request.urgency_score(),
                "requested_quantity": request.units_required,
                "reason": allocation_plan["unselected_reasons"][
                    _normalized_id(request.request_id)
                ],
            }
            for request in allocation_plan["unselected"]
        ],
        "expected_inventory": inventory.copy(),
        "projected_inventory": allocation_plan["remaining_inventory"].copy(),
    }


def _render_donor_registration() -> None:
    page_header(
        "Donor registration",
        "Check eligibility with the stack-based rule, then record the donor and donation history.",
    )
    with st.form("register_donor_form"):
        first, second = st.columns(2)
        with first:
            donor_id = st.text_input("Donor ID", placeholder="D001")
            name = st.text_input("Name", placeholder="Alex Rao")
            blood_type = st.selectbox("Blood type", BLOOD_TYPES)
        with second:
            hemoglobin = st.number_input(
                "Hemoglobin (g/dL)",
                min_value=0.0,
                max_value=25.0,
                value=13.0,
                step=0.1,
            )
            days_since = st.number_input(
                "Days since last donation",
                min_value=0,
                max_value=10000,
                value=120,
                step=1,
            )
            donated_units = st.number_input(
                "Units donated today",
                min_value=0,
                max_value=10,
                value=0,
                step=1,
            )
        submitted = st.form_submit_button("Check eligibility and register")

    if submitted:
        normalized_id = _normalized_id(donor_id)
        if not normalized_id or not name.strip():
            st.error("Donor ID and name are required.")
        elif any(
            _normalized_id(donor.donor_id) == normalized_id
            for donor in st.session_state.donors
        ):
            st.error("A donor with this ID is already registered.")
        else:
            try:
                result = evaluate_eligibility(
                    hemoglobin,
                    days_since,
                    st.session_state.eligibility_expr,
                )
            except ValueError as error:
                st.error(f"Eligibility rule error: {error}")
            else:
                with st.expander("Eligibility evaluation"):
                    st.write("Expression:", result["expression"])
                    st.write("Postfix:", " ".join(result["postfix"]))
                    st.write("Values:", result["context"])
                if not result["eligible"]:
                    st.warning("The donor does not meet the current eligibility rule.")
                else:
                    history = LinkedList()
                    if donated_units:
                        history.append(
                            DonationRecord(date.today().isoformat(), int(donated_units))
                        )
                    donor = Donor(
                        donor_id=donor_id.strip(),
                        name=name.strip(),
                        blood_type=blood_type,
                        hemoglobin=float(hemoglobin),
                        days_since_last_donation=int(days_since),
                        history=history,
                    )
                    st.session_state.donors.append(donor)
                    _refresh_donor_bst()
                    try:
                        _save_application_data()
                    except (ValueError, sqlite3.Error) as error:
                        st.session_state.donors.remove(donor)
                        _refresh_donor_bst()
                        st.error(f"Donor could not be saved: {error}")
                    else:
                        st.session_state.allocation_preview = None
                        st.success(f"{donor.name} was registered successfully.")
                        st.subheader(f"{donor.name}'s donation history")
                        st.graphviz_chart(
                            render_linked_list_step(donor.history.to_list()),
                            width="stretch",
                        )
                        if not donor.history.to_list():
                            st.caption(
                                "No donation has been recorded yet. "
                                "The linked list is HEAD → NULL."
                            )

    st.subheader("Registered donors")
    if st.session_state.donors:
        st.dataframe(
            [
                {
                    "Donor ID": donor.donor_id,
                    "Name": donor.name,
                    "Blood type": donor.blood_type,
                    "Hemoglobin": donor.hemoglobin,
                    "Days since last donation": donor.days_since_last_donation,
                    "Donation events": donor.donation_count(),
                    "Units donated": sum(
                        record.units for record in donor.history.to_list()
                    ),
                }
                for donor in st.session_state.donors
            ],
            width="stretch",
            hide_index=True,
        )
    else:
        st.info("No donors registered yet.")


def _render_donation_history() -> None:
    page_header("Donation history", "Manage dated donation events stored in linked lists.")
    if not st.session_state.donors:
        st.info("Register a donor first.")
        return
    donor_ids = [donor.donor_id for donor in st.session_state.donors]
    donor_id = st.selectbox("Choose donor", donor_ids, key="history_donor_id")
    donor = next(item for item in st.session_state.donors if item.donor_id == donor_id)
    records = donor.history.to_list()
    st.write(f"**{donor.name} · {donor.blood_type}**")
    st.subheader("Singly linked list representation")
    st.graphviz_chart(
        render_linked_list_step(records),
        width="stretch",
    )
    operation = st.session_state.get("last_linked_list_operation")
    if operation and operation["donor_id"] == donor.donor_id:
        st.subheader(f"Linked-list {operation['action']} visualization")
        before_column, after_column = st.columns(2)
        with before_column:
            st.caption("Before operation")
            st.graphviz_chart(
                render_linked_list_step(
                    operation["before_records"],
                    current_index=operation.get("before_index"),
                ),
                width="stretch",
            )
        with after_column:
            st.caption("After operation")
            st.graphviz_chart(
                render_linked_list_step(
                    operation["after_records"],
                    current_index=operation.get("after_index"),
                ),
                width="stretch",
            )
        if operation["action"] == "insertion":
            record = operation["record"]
            st.info(
                f"Inserted {record.date} ({record.units} unit(s)) at the tail. "
                "The previous tail now points to the new node."
            )
        else:
            record = operation["record"]
            st.info(
                f"Deleted {record.date} ({record.units} unit(s)). "
                "The remaining nodes are linked in order."
            )
    if records:
        st.dataframe(
            [
                {"Index": index, "Date": record.date, "Units": record.units}
                for index, record in enumerate(records)
            ],
            width="stretch",
            hide_index=True,
        )
    else:
        st.info("This donor has no recorded donations.")
    left, right = st.columns(2)
    with left:
        with st.form("add_donation_form"):
            units = st.number_input(
                "New donation units",
                min_value=1,
                max_value=10,
                value=1,
            )
            add = st.form_submit_button("Record donation")
        if add:
            before_records = donor.history.to_list()
            added_record = DonationRecord(
                date.today().isoformat(),
                int(units),
            )
            donor.history.append(
                added_record
            )
            try:
                _save_application_data()
            except (ValueError, sqlite3.Error) as error:
                donor.history.delete_at(donor.history.count_iterative() - 1)
                st.error(f"Donation could not be saved: {error}")
            else:
                st.session_state.allocation_preview = None
                st.session_state.last_linked_list_operation = {
                    "action": "insertion",
                    "donor_id": donor.donor_id,
                    "before_records": before_records,
                    "after_records": donor.history.to_list(),
                    "record": added_record,
                    "after_index": len(before_records),
                }
                st.success("Donation recorded; inventory has been refreshed.")
                st.rerun()
    with right:
        if records:
            delete_index = st.selectbox(
                "Donation to remove",
                range(len(records)),
                format_func=lambda index: (
                    f"{records[index].date} · {records[index].units} unit(s)"
                ),
                key="delete_donation_index",
            )
            if st.button("Delete selected donation"):
                previous_history = donor.history.to_list()
                removed = donor.history.delete_at(delete_index)
                try:
                    inventory = _available_inventory()
                    if any(units < 0 for units in inventory.values()):
                        raise ValueError("Deletion would make inventory negative.")
                    _save_application_data()
                except (ValueError, sqlite3.Error) as error:
                    donor.history = LinkedList()
                    for record in previous_history:
                        donor.history.append(record)
                    st.error(f"Donation was not deleted: {error}")
                else:
                    st.session_state.allocation_preview = None
                    st.session_state.last_linked_list_operation = {
                        "action": "deletion",
                        "donor_id": donor.donor_id,
                        "before_records": previous_history,
                        "after_records": donor.history.to_list(),
                        "record": removed,
                        "before_index": delete_index,
                    }
                    st.success("Donation record deleted.")
                    st.rerun()

    st.caption(
        f"Iterative count: {donor.history.count_iterative()} · "
        f"Recursive count: {donor.history.count_recursive()}"
    )


def _render_eligibility() -> None:
    page_header("Eligibility rule", "Configure and test the stack-evaluated donor rule.")
    with st.form("eligibility_rule_form"):
        expression = st.text_input(
            "Rule using H (hemoglobin) and D (days)",
            value=st.session_state.eligibility_expr,
            help='Example: H >= 12.5 and D >= 90',
        )
        save_rule = st.form_submit_button("Save eligibility rule")
    if save_rule:
        try:
            evaluate_eligibility(13.0, 120, expression)
        except ValueError as error:
            st.error(f"Rule is invalid: {error}")
        else:
            st.session_state.eligibility_expr = expression
            try:
                _save_application_data()
            except (ValueError, sqlite3.Error) as error:
                st.error(f"Rule could not be saved: {error}")
            else:
                st.success("Eligibility rule saved.")

    with st.form("eligibility_test_form"):
        left, right = st.columns(2)
        with left:
            hemoglobin = st.number_input(
                "Test hemoglobin", min_value=0.0, max_value=25.0, value=13.0
            )
        with right:
            days_since = st.number_input(
                "Test days since donation",
                min_value=0,
                max_value=10000,
                value=120,
            )
        evaluate = st.form_submit_button("Evaluate rule")
    if evaluate:
        trace = []
        try:
            result = evaluate_eligibility(
                hemoglobin,
                days_since,
                st.session_state.eligibility_expr,
                trace=trace,
            )
        except ValueError as error:
            st.error(f"Eligibility evaluation failed: {error}")
        else:
            st.json(result)
            if result["eligible"]:
                st.success("Eligible under the current rule.")
            else:
                st.warning("Not eligible under the current rule.")
            st.subheader("Stack evaluation simulation")

            def render_eligibility_step(step_index):
                step = trace[step_index]
                st.caption(
                    f"{step['phase'].capitalize()} · {step['operation']} "
                    f"{step['token']}: {step['detail']}"
                )
                stack_items = (
                    step["stack"]
                    if step["phase"] == "conversion"
                    else step["values"]
                )
                st.graphviz_chart(
                    render_stack(list(stack_items)),
                    width="stretch",
                )
                st.write("Postfix output:", list(step["output"]))

            _render_trace(trace, "eligibility_evaluation_trace", render_eligibility_step)


def _render_bst() -> None:
    page_header("Donor database (BST)", "Search and list donors using a binary search tree.")
    if not st.session_state.donors:
        st.info("Register donors to populate the BST.")
        return
    st.graphviz_chart(render_bst(st.session_state.donor_bst.root))
    with st.form("bst_search_form"):
        target = st.text_input("Donor ID", placeholder="D001")
        search = st.form_submit_button("Search donor")
    if search:
        found = st.session_state.donor_bst.search(target.strip().upper())
        if found is None:
            st.warning("Donor not found.")
        else:
            st.success(f"Found {found.name} ({found.donor_id}).")
            st.json(
                {
                    "Donor ID": found.donor_id,
                    "Name": found.name,
                    "Blood type": found.blood_type,
                    "Donation records": found.donation_count(),
                }
            )
    st.subheader("Tree traversal simulation")
    traversal_name = st.selectbox(
        "Traversal order",
        ["Inorder", "Preorder", "Postorder"],
        key="bst_traversal_order",
    )
    traversal_trace = st.session_state.donor_bst.traversal_trace(
        traversal_name
    )
    traversal_result = {
        "Inorder": st.session_state.donor_bst.inorder,
        "Preorder": st.session_state.donor_bst.preorder,
        "Postorder": st.session_state.donor_bst.postorder,
    }[traversal_name]()
    st.write(
        f"{traversal_name} visit order:",
        [key for key, _ in traversal_result],
    )

    def render_bst_traversal_step(step_index):
        step = traversal_trace[step_index]
        st.caption(
            f"Step {step_index + 1}/{len(traversal_trace)} · {step['detail']}"
        )
        st.graphviz_chart(
            render_bst(
                st.session_state.donor_bst.root,
                highlighted_keys=step["visited"],
                target_key=step["current"],
            ),
            width="stretch",
        )

    _render_trace(
        traversal_trace,
        f"bst_{traversal_name.casefold()}_traversal",
        render_bst_traversal_step,
    )
    st.dataframe(
        [
            {"BST key": key, "Name": donor.name, "Blood type": donor.blood_type}
            for key, donor in traversal_result
        ],
        width="stretch",
        hide_index=True,
    )
    with st.expander("Remove donor"):
        delete_id = st.text_input("Donor ID to remove", key="delete_donor_id")
        if st.button("Delete donor"):
            donor = next(
                (
                    item
                    for item in st.session_state.donors
                    if _normalized_id(item.donor_id) == _normalized_id(delete_id)
                ),
                None,
            )
            if donor is None:
                st.warning("Donor not found.")
            else:
                allocated_by_type = {
                    blood_type: sum(
                        allocation["sources"].get(blood_type, 0)
                        for allocation in st.session_state.confirmed_allocations.values()
                    )
                    for blood_type in BLOOD_TYPES
                }
                remaining_total = sum(
                    record.units
                    for item in st.session_state.donors
                    if item.blood_type == donor.blood_type and item is not donor
                    for record in item.history.to_list()
                )
                if remaining_total < allocated_by_type[donor.blood_type]:
                    st.error(
                        "Cannot remove this donor: their recorded units are "
                        "needed to support confirmed allocations."
                    )
                else:
                    donor_index = st.session_state.donors.index(donor)
                    st.session_state.donors.remove(donor)
                    _refresh_donor_bst()
                    try:
                        _save_application_data()
                    except (ValueError, sqlite3.Error) as error:
                        st.session_state.donors.insert(donor_index, donor)
                        _refresh_donor_bst()
                        st.error(f"Donor was not deleted: {error}")
                    else:
                        st.session_state.allocation_preview = None
                        st.success(f"Donor {donor.donor_id} removed.")
                        st.rerun()


def _render_request_intake() -> None:
    if st.session_state.pop("clear_request_form", False):
        for key in ("request_id", "request_hospital", "request_patient"):
            st.session_state[key] = ""

    success_message = st.session_state.pop("request_success_message", None)
    if success_message:
        st.success(success_message)

    page_header(
        "Hospital requests",
        "Record demand and review FIFO and priority-heap ordering.",
    )
    with st.form("request_intake_form"):
        left, right = st.columns(2)
        with left:
            request_id = st.text_input(
                "Request ID",
                placeholder="R001",
                key="request_id",
            )
            hospital = st.text_input(
                "Hospital",
                placeholder="City Hospital",
                key="request_hospital",
            )
            patient = st.text_input(
                "Patient name (optional)",
                key="request_patient",
            )
        with right:
            blood_type = st.selectbox(
                "Requested blood group",
                BLOOD_TYPES,
                key="request_blood_type",
            )
            units = st.number_input(
                "Units required", min_value=1, max_value=100, value=1
            )
            urgency = st.selectbox(
                "Urgency", ["Critical", "Urgent", "Routine"]
            )
        submit = st.form_submit_button("Add pending request")
    if submit:
        normalized_id = _normalized_id(request_id)
        pending_duplicate = next(
            (
                item
                for item in st.session_state.requests
                if _normalized_id(item.request_id) == normalized_id
            ),
            None,
        )
        if not normalized_id or not hospital.strip():
            st.error("Request ID and hospital are required.")
        elif pending_duplicate is not None:
            st.error(
                f"Request ID {pending_duplicate.request_id!r} is already pending. "
                "Enter a different Request ID."
            )
        elif normalized_id in st.session_state.confirmed_allocations:
            st.error(
                f"Request ID {request_id.strip()!r} was already used by a "
                "confirmed allocation. Enter a different Request ID."
            )
        else:
            request = BloodRequest(
                request_id=request_id.strip(),
                hospital_name=hospital.strip(),
                blood_type=blood_type,
                units_required=int(units),
                urgency_label=urgency,
                patient_name=patient.strip(),
            )
            st.session_state.requests.append(request)
            st.session_state.request_queue = _rebuild_request_queue(
                st.session_state.request_queue.to_list()
            )
            st.session_state.request_heap = _rebuild_request_heap()
            try:
                _save_application_data()
            except (ValueError, sqlite3.Error) as error:
                st.session_state.requests.remove(request)
                st.session_state.request_queue = _rebuild_request_queue()
                st.session_state.request_heap = _rebuild_request_heap()
                st.error(f"Request could not be saved: {error}")
            else:
                st.session_state.allocation_preview = None
                st.session_state.request_success_message = (
                    "Hospital request added to the pending queue."
                )
                st.session_state.clear_request_form = True
                st.rerun()

    render_request_management_dashboard(
        st.session_state.requests,
        st.session_state.request_heap,
    )
    st.subheader("FIFO request queue")
    st.graphviz_chart(render_queue(st.session_state.request_queue.to_list()))
    if st.session_state.requests:
        cancel_id = st.selectbox(
            "Cancel pending request",
            [request.request_id for request in st.session_state.requests],
            key="cancel_request_id",
        )
        if st.button("Cancel selected request"):
            cancelled = next(
                request
                for request in st.session_state.requests
                if request.request_id == cancel_id
            )
            request_index = st.session_state.requests.index(cancelled)
            st.session_state.requests.remove(cancelled)
            st.session_state.request_queue = _rebuild_request_queue(
                st.session_state.request_queue.to_list()
            )
            st.session_state.request_heap = _rebuild_request_heap()
            try:
                _save_application_data()
            except (ValueError, sqlite3.Error) as error:
                st.session_state.requests.insert(request_index, cancelled)
                st.session_state.request_queue = _rebuild_request_queue()
                st.session_state.request_heap = _rebuild_request_heap()
                st.error(f"Request was not cancelled: {error}")
            else:
                st.session_state.allocation_preview = None
                st.session_state.request_success_message = (
                    f"Request {cancel_id} cancelled."
                )
                st.rerun()


def _render_phase4_allocation() -> None:
    page_header(
        "Phase 4 · Inventory allocation",
        "Generate a compatibility-aware greedy preview, then confirm that exact plan.",
    )
    st.caption(
        "Greedy policy: Critical, Urgent, then Routine; earlier request time "
        "first within each urgency. A request is selected only when its full "
        "quantity is available from compatible stock."
    )
    try:
        inventory = _available_inventory()
    except ValueError as error:
        st.error(f"Could not calculate available inventory: {error}")
        return

    st.subheader("Available units by blood group")
    st.dataframe(
        [{"Blood group": group, "Units": units} for group, units in inventory.items()],
        width="stretch",
        hide_index=True,
    )
    if st.session_state.requests:
        greedy_trace = []
        try:
            allocation_plan = allocate_requests_greedy(
                st.session_state.requests,
                inventory,
                trace=greedy_trace,
            )
        except ValueError as error:
            st.error(f"Allocation simulation could not run: {error}")
        else:
            with st.expander("Greedy allocation step-by-step simulation"):
                st.caption(
                    "This simulation is read-only. It follows the same greedy "
                    "policy as the preview and does not change inventory or requests."
                )

                def render_greedy_step(step_index):
                    step = greedy_trace[step_index]
                    request = step["request"]
                    st.markdown(
                        f"**{step['decision']}: {request.request_id}** · "
                        f"{request.urgency_label} · {request.blood_type} · "
                        f"{request.units_required} unit(s)"
                    )
                    st.write(step["reason"])
                    st.write(
                        "Compatible units considered:",
                        step["compatible_available"],
                    )
                    if step["sources"]:
                        st.write("Sources used:", step["sources"])
                    st.dataframe(
                        [
                            {
                                "Blood group": group,
                                "Units remaining": units,
                            }
                            for group, units in step[
                                "remaining_inventory"
                            ].items()
                        ],
                        width="stretch",
                        hide_index=True,
                    )
                    st.write("Selected so far:", step["selected_ids"])
                    st.write("Left pending so far:", step["unselected_ids"])

                _render_trace(
                    greedy_trace,
                    "greedy_allocation_simulation",
                    render_greedy_step,
                )
                st.caption(
                    f"Final simulation: {len(allocation_plan['selected'])} "
                    f"selected; {len(allocation_plan['unselected'])} left pending."
                )
    if st.button(
        "Generate allocation preview",
        disabled=not st.session_state.requests,
        key="generate_allocation_preview",
    ):
        try:
            preview = _create_allocation_preview(inventory)
            DATABASE.save_allocation_preview(preview)
        except (ValueError, sqlite3.Error) as error:
            st.error(f"Allocation preview could not be generated: {error}")
        else:
            st.session_state.allocation_preview = preview
            st.session_state.last_allocation_confirmation = None

    if not st.session_state.requests:
        st.info("There are no pending requests to allocate.")

    confirmation = st.session_state.get("last_allocation_confirmation")
    if confirmation:
        st.success(
            f"Preview {confirmation['preview_id']} committed successfully."
        )
        st.dataframe(
            confirmation["requests"],
            width="stretch",
            hide_index=True,
        )

    preview = st.session_state.allocation_preview
    if preview is None:
        return
    pending_snapshot = {
        _normalized_id(request.request_id): _make_allocation_request_snapshot(
            request
        )
        for request in st.session_state.requests
    }
    if (
        preview["pending_snapshot"] != pending_snapshot
        or preview["expected_inventory"] != inventory
    ):
        st.warning(
            "This preview is stale because pending requests or inventory changed. "
            "Generate a new preview before confirming."
        )
        return

    st.caption(f"Preview ID: {preview['preview_id']} · {preview['created_at']}")
    selected_rows = [
        {
            "Request": record["request_id"],
            "Hospital": record["hospital_name"],
            "Urgency / priority": (
                f"{record['urgency_label']} / {record['priority']}"
            ),
            "Requested": record["requested_quantity"],
            "Allocated": record["allocated_quantity"],
            "Sources": ", ".join(
                f"{group}: {count}"
                for group, count in record["sources"].items()
            ),
        }
        for record in preview["selected"]
    ]
    unselected_rows = [
        {
            "Request": record["request_id"],
            "Hospital": record["hospital_name"],
            "Urgency": record["urgency_label"],
            "Requested": record["requested_quantity"],
            "Reason": record["reason"],
        }
        for record in preview["unselected"]
    ]
    st.subheader("Requests selected for full allocation")
    if selected_rows:
        st.dataframe(selected_rows, width="stretch", hide_index=True)
    else:
        st.info("No pending request can be fully allocated from current stock.")
    st.subheader("Requests left pending")
    if unselected_rows:
        st.dataframe(unselected_rows, width="stretch", hide_index=True)
    else:
        st.info("All requests are selected.")

    before_after = [
        {
            "Blood group": group,
            "Before": preview["expected_inventory"][group],
            "Allocated": (
                preview["expected_inventory"][group]
                - preview["projected_inventory"][group]
            ),
            "After": preview["projected_inventory"][group],
        }
        for group in BLOOD_TYPES
    ]
    st.subheader("Inventory impact")
    st.dataframe(before_after, width="stretch", hide_index=True)

    if st.button(
        "Confirm Allocation",
        type="primary",
        disabled=not preview["selected"],
        key="confirm_allocation",
    ):
        try:
            ledger = DATABASE.confirm_allocation(preview, st.session_state.requests)
        except (ValueError, sqlite3.Error) as error:
            st.error(f"Allocation was not confirmed: {error}")
        else:
            selected_ids = {
                _normalized_id(record["request_id"])
                for record in preview["selected"]
            }
            confirmed_rows = selected_rows
            st.session_state.requests = [
                request
                for request in st.session_state.requests
                if _normalized_id(request.request_id) not in selected_ids
            ]
            st.session_state.confirmed_allocations = ledger
            st.session_state.request_queue = _rebuild_request_queue(
                st.session_state.request_queue.to_list()
            )
            st.session_state.request_heap = _rebuild_request_heap()
            st.session_state.last_allocation_confirmation = {
                "preview_id": preview["preview_id"],
                "requests": confirmed_rows,
            }
            st.session_state.allocation_preview = None
            st.rerun()

def _render_compatibility() -> None:
    page_header(
        "Compatibility explorer",
        "Explore the directed red-cell blood compatibility graph.",
    )
    graph = st.session_state.compat_graph
    st.graphviz_chart(render_compatibility_graph(graph))
    blood_type = st.selectbox("Choose blood type", BLOOD_TYPES, key="graph_blood_type")
    mode = st.radio(
        "Lookup",
        ["Donor → compatible recipients", "Recipient → possible donors"],
        horizontal=True,
    )
    if mode.startswith("Donor"):
        st.write(
            "Directly compatible recipients:",
            graph.neighbors(blood_type),
        )
        st.caption("Edges are direct donor-to-recipient compatibility relationships.")
    else:
        st.write(
            "Compatible donor groups:",
            reverse_compatibility_lookup(blood_type),
        )
    traversal = st.radio("Traversal demo", ["BFS", "DFS"], horizontal=True)
    trace = []
    if traversal == "BFS":
        order = graph.bfs(blood_type, trace)
    else:
        order = graph.dfs(blood_type, trace)
    st.write(f"{traversal} reachability order:", order)
    if trace:
        def render_graph_step(step_index):
            step = trace[step_index]
            st.caption(
                f"Step {step_index + 1}/{len(trace)} · "
                f"{step['detail']} · frontier: {step['frontier']}"
            )
            st.graphviz_chart(
                render_graph_with_step(graph, step, blood_type),
                width="stretch",
            )

        _render_trace(
            trace,
            f"compatibility_{traversal.casefold()}_trace",
            render_graph_step,
        )
    st.caption(
        "This is an educational RBC compatibility model, not clinical advice."
    )


def _render_search_sort() -> None:
    page_header(
        "Search and sort lab",
        "Run the project's linear search, merge sort, binary search, and quick sort.",
    )
    st.subheader("Linear search by donor name")
    with st.form("linear_search_form"):
        name = st.text_input("Exact donor name")
        search = st.form_submit_button("Search donors")
    if search:
        result = linear_search_donors_by_name(st.session_state.donors, name)
        st.session_state.linear_search_result = {
            "target": name,
            "result": result,
        }
        st.write(f"Comparisons: {result['comparisons']}")
        st.dataframe(
            [
                {
                    "Donor ID": donor.donor_id,
                    "Name": donor.name,
                    "Blood type": donor.blood_type,
                }
                for donor in result["matches"]
            ],
            width="stretch",
            hide_index=True,
        )
        with st.expander("Search trace"):
            st.dataframe(result["steps"], width="stretch", hide_index=True)
    linear_search = st.session_state.get("linear_search_result")
    if linear_search:
        steps = linear_search["result"]["steps"]

        def render_linear_search_step(step_index):
            step = steps[step_index]
            st.caption(
                f"Step {step_index + 1}/{len(steps)} · {step['detail']}"
            )
            st.graphviz_chart(
                draw_linear_search_step(
                    st.session_state.donors,
                    linear_search["target"],
                    step["index"],
                ),
                width="stretch",
            )

        _render_trace(steps, "linear_search_trace", render_linear_search_step)

    st.subheader("Merge sort donors")
    sort_key = st.selectbox(
        "Donor sort key",
        ["hemoglobin", "donation_count", "name", "donor_id"],
    )
    descending = st.checkbox("Descending order", value=False)
    merge_result = merge_sort_donors_with_trace(
        st.session_state.donors,
        sort_key,
        reverse=descending,
    )
    st.dataframe(
        [
            {
                "Donor ID": donor.donor_id,
                "Name": donor.name,
                "Blood type": donor.blood_type,
                "Key": donor_sort_key(donor, sort_key),
            }
            for donor in merge_result["items"]
        ],
        width="stretch",
        hide_index=True,
    )
    st.caption(
        f"Merge-sort comparisons: {merge_result['comparisons']} · "
        f"merge operations: {merge_result['merge_operations']}"
    )
    if merge_result["steps"]:
        def render_merge_step(step_index):
            step = merge_result["steps"][step_index]
            st.caption(
                f"Step {step['step']} · {step['operation']} · "
                f"{step['detail']}"
            )
            st.graphviz_chart(
                render_merge_sort_step(step),
                width="stretch",
            )

        _render_trace(
            merge_result["steps"],
            "merge_sort_trace",
            render_merge_step,
        )

    st.subheader("Binary search by donor ID")
    sorted_donors = sorted(
        (
            (donor.donor_id.strip().casefold(), donor)
            for donor in st.session_state.donors
        ),
        key=lambda item: item[0],
    )
    target_id = st.text_input("Donor ID to find", key="binary_search_id")
    if st.button("Run binary search", key="run_binary_search"):
        result = binary_search_donors_by_key(
            sorted_donors,
            _normalized_id(target_id),
        )
        st.session_state.binary_search_result = {
            "target": _normalized_id(target_id),
            "items": sorted_donors,
            "result": result,
        }
        if result["found"]:
            st.success(f"Found {result['item'].name} at sorted index {result['index']}.")
        else:
            st.warning("Donor ID was not found.")
        st.caption(f"Comparisons: {result['comparisons']}")
        st.dataframe(result["steps"], width="stretch", hide_index=True)
    binary_search = st.session_state.get("binary_search_result")
    if binary_search and binary_search["result"]["steps"]:
        steps = binary_search["result"]["steps"]

        def render_binary_search_step(step_index):
            step = steps[step_index]
            st.caption(
                f"Step {step_index + 1}/{len(steps)} · {step['detail']}"
            )
            st.graphviz_chart(
                draw_binary_search_step(
                    binary_search["items"],
                    binary_search["target"],
                    step,
                ),
                width="stretch",
            )

        _render_trace(
            steps,
            "binary_search_trace",
            render_binary_search_step,
        )

    st.subheader("Quick sort hospital requests")
    request_sort_key = st.selectbox(
        "Request sort key",
        ["urgency", "units", "requested_at", "request_id"],
    )
    request_descending = st.checkbox(
        "Highest first",
        value=True,
        key="request_descending",
    )
    quick_result = quick_sort_requests_with_trace(
        st.session_state.requests,
        sort_by=request_sort_key,
        reverse=request_descending,
    )
    st.dataframe(
        [_make_request_row(request) for request in quick_result["items"]],
        width="stretch",
        hide_index=True,
    )
    st.caption(f"Quick-sort comparisons: {quick_result['comparisons']}")
    with st.expander("Quick-sort trace"):
        st.dataframe(
            [
                {
                    "Step": step["step"],
                    "Operation": step["operation"],
                    "Detail": step["detail"],
                    "Comparisons": step["comparisons"],
                }
                for step in quick_result["steps"]
            ],
            width="stretch",
            hide_index=True,
        )
    if quick_result["steps"]:
        def render_quick_step(step_index):
            step = quick_result["steps"][step_index]
            st.caption(
                f"Step {step['step']} · {step['operation']} · "
                f"{step['detail']}"
            )
            st.graphviz_chart(
                render_quick_sort_step(step),
                width="stretch",
            )

        _render_trace(
            quick_result["steps"],
            "quick_sort_trace",
            render_quick_step,
        )


def _render_stack_queue_operations() -> None:
    st.subheader("Stack and Queue Operations")
    st.caption(
        "Use this isolated demonstration to see push/pop/peek and "
        "enqueue/dequeue/front/rear. It does not change application requests."
    )
    stack_column, queue_column = st.columns(2)

    with stack_column:
        st.markdown("#### Stack: LIFO")
        stack_items = st.session_state.stack_demo_items.copy()
        stack = Stack()
        for item in stack_items:
            stack.push(item)

        stack_value = st.text_input(
            "Value to push",
            key="stack_demo_value",
            placeholder="e.g. eligibility token",
        )
        push_column, pop_column, peek_column = st.columns(3)
        with push_column:
            push_clicked = st.button("Push", key="stack_demo_push")
        with pop_column:
            pop_clicked = st.button(
                "Pop",
                key="stack_demo_pop",
                disabled=stack.is_empty(),
            )
        with peek_column:
            peek_clicked = st.button(
                "Peek",
                key="stack_demo_peek",
                disabled=stack.is_empty(),
            )

        if push_clicked:
            if not stack_value.strip():
                st.warning("Enter a value before pushing it onto the stack.")
            else:
                before = stack._items.copy()
                stack.push(stack_value.strip())
                st.session_state.stack_demo_items = stack._items.copy()
                st.session_state.stack_demo_operation = {
                    "action": "push",
                    "item": stack_value.strip(),
                    "before": before,
                    "after": stack._items.copy(),
                }
        elif pop_clicked:
            before = stack._items.copy()
            removed = stack.pop()
            st.session_state.stack_demo_items = stack._items.copy()
            st.session_state.stack_demo_operation = {
                "action": "pop",
                "item": removed,
                "before": before,
                "after": stack._items.copy(),
            }
        elif peek_clicked:
            st.session_state.stack_demo_operation = {
                "action": "peek",
                "item": stack.peek(),
                "before": stack._items.copy(),
                "after": stack._items.copy(),
            }

        st.graphviz_chart(
            render_stack(st.session_state.stack_demo_items),
            width="stretch",
        )
        stack_operation = st.session_state.get("stack_demo_operation")
        if stack_operation:
            st.info(
                f"{stack_operation['action'].capitalize()} operation: "
                f"{stack_operation['item']}"
            )
            before, after = st.columns(2)
            with before:
                st.caption("Before")
                st.graphviz_chart(
                    render_stack(stack_operation["before"]),
                    width="stretch",
                )
            with after:
                st.caption("After")
                st.graphviz_chart(
                    render_stack(stack_operation["after"]),
                    width="stretch",
                )

    with queue_column:
        st.markdown("#### Queue: FIFO")
        queue = Queue()
        for item in st.session_state.queue_demo_items:
            queue.enqueue(item)

        queue_value = st.text_input(
            "Value to enqueue",
            key="queue_demo_value",
            placeholder="e.g. request R001",
        )
        enqueue_column, dequeue_column, peek_column = st.columns(3)
        with enqueue_column:
            enqueue_clicked = st.button("Enqueue", key="queue_demo_enqueue")
        with dequeue_column:
            dequeue_clicked = st.button(
                "Dequeue",
                key="queue_demo_dequeue",
                disabled=queue.is_empty(),
            )
        with peek_column:
            queue_peek_clicked = st.button(
                "Front / Rear",
                key="queue_demo_peek",
                disabled=queue.is_empty(),
            )

        if enqueue_clicked:
            if not queue_value.strip():
                st.warning("Enter a value before enqueuing it.")
            else:
                before = queue.to_list()
                queue.enqueue(queue_value.strip())
                st.session_state.queue_demo_items = queue.to_list()
                st.session_state.queue_demo_operation = {
                    "action": "enqueue",
                    "item": queue_value.strip(),
                    "before": before,
                    "after": queue.to_list(),
                }
        elif dequeue_clicked:
            before = queue.to_list()
            removed = queue.dequeue()
            st.session_state.queue_demo_items = queue.to_list()
            st.session_state.queue_demo_operation = {
                "action": "dequeue",
                "item": removed,
                "before": before,
                "after": queue.to_list(),
            }
        elif queue_peek_clicked:
            st.session_state.queue_demo_operation = {
                "action": "front / rear",
                "item": f"front: {queue.front}; rear: {queue.rear}",
                "before": queue.to_list(),
                "after": queue.to_list(),
            }

        st.graphviz_chart(
            render_queue(st.session_state.queue_demo_items),
            width="stretch",
        )
        queue_operation = st.session_state.get("queue_demo_operation")
        if queue_operation:
            st.info(
                f"{queue_operation['action'].capitalize()} operation: "
                f"{queue_operation['item']}"
            )
            before, after = st.columns(2)
            with before:
                st.caption("Before")
                st.graphviz_chart(
                    render_queue(queue_operation["before"]),
                    width="stretch",
                )
            with after:
                st.caption("After")
                st.graphviz_chart(
                    render_queue(queue_operation["after"]),
                    width="stretch",
                )


def _render_system_structures() -> None:
    page_header(
        "System structures",
        "Inspect LifeLink's live structures and safely demonstrate stack and queue operations.",
    )
    st.subheader("Pending request FIFO queue")
    st.caption(
        "The live queue preserves request arrival order. The priority heap is "
        "separate and orders requests by urgency."
    )
    st.graphviz_chart(
        render_queue(st.session_state.request_queue.to_list()),
        width="stretch",
    )
    st.write(st.session_state.request_queue.to_list())
    st.subheader("Request max-heap")
    st.write(
        [
            {
                "Index": index,
                "Request": request.request_id,
                "Urgency": request.urgency_label,
                "Units": request.units_required,
            }
            for index, request in enumerate(st.session_state.request_heap.to_list())
        ]
    )
    with st.expander("Priority max-heap insert and extract simulation"):
        heap_trace = []
        heap_simulation = MaxHeap()
        for request in st.session_state.requests:
            heap_simulation.insert(request, heap_trace)
        while heap_simulation.data:
            heap_simulation.extract_max(heap_trace)
        if heap_trace:
            st.caption(
                "The isolated simulation inserts the pending requests into a "
                "max-heap, then repeatedly extracts the highest priority. "
                "The live queue and requests are unchanged."
            )

            def render_heap_step(step_index):
                step = heap_trace[step_index]
                st.caption(
                    f"Step {step_index + 1}/{len(heap_trace)} · "
                    f"{step['operation']} · {step['detail']}"
                )
                highlighted_index = (
                    step["indices"][0] if step["indices"] else None
                )
                st.graphviz_chart(
                    render_heap_snapshot(
                        step["heap"],
                        highlighted_index=highlighted_index,
                    ),
                    width="stretch",
                )

            _render_trace(heap_trace, "request_heap_simulation", render_heap_step)
        else:
            st.info("Add pending requests to simulate heap operations.")
    st.subheader("Stack representation using LIFO")
    st.caption(
        "The top item is the most recently pushed item and is the next one popped."
    )
    demo_stack = Stack()
    for token in st.session_state.eligibility_expr.split():
        demo_stack.push(token)
    st.graphviz_chart(render_stack(demo_stack._items), width="stretch")
    _render_stack_queue_operations()
    st.subheader("Compatibility graph adjacency list")
    st.json(st.session_state.compat_graph.adj)
    st.subheader("Confirmed allocation ledger")
    st.json(st.session_state.confirmed_allocations)


st.set_page_config(page_title="LifeLink · Phases 1–4", layout="wide")
apply_custom_css()
_init_session_state()

st.title("LifeLink — Smart Blood Bank")
st.caption(
    "Integrated project: donor eligibility and histories, compatibility, "
    "request prioritization, search/sort, and Phase 4 greedy allocation."
)

(
    tab_overview,
    tab_insights,
    tab_donors,
    tab_history,
    tab_eligibility,
    tab_bst,
    tab_requests,
    tab_allocation,
    tab_compatibility,
    tab_search_sort,
    tab_system,
) = st.tabs(
    [
        "Overview",
        "Insights",
        "Donor registration",
        "Donation history",
        "Eligibility",
        "Donor BST",
        "Hospital requests",
        "Phase 4 allocation",
        "Compatibility graph",
        "Search & sort",
        "System structures",
    ]
)

with tab_overview:
    page_header(
        "Operations overview",
        "Current donors, donation history, pending requests, and supply-demand summary.",
    )
    render_overview_dashboard(
        st.session_state.donors,
        st.session_state.requests,
    )

with tab_insights:
    page_header(
        "Insights dashboard",
        "Analyze donor supply, hospital demand, and request urgency.",
    )
    render_donor_and_demand_analysis(
        st.session_state.donors,
        st.session_state.requests,
    )
    render_urgency_distribution(st.session_state.requests)

with tab_donors:
    _render_donor_registration()

with tab_history:
    _render_donation_history()

with tab_eligibility:
    _render_eligibility()

with tab_bst:
    _render_bst()

with tab_requests:
    _render_request_intake()

with tab_allocation:
    _render_phase4_allocation()

with tab_compatibility:
    _render_compatibility()

with tab_search_sort:
    _render_search_sort()

with tab_system:
    _render_system_structures()

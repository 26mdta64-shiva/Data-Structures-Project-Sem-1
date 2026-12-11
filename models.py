from dataclasses import dataclass, field
from datetime import datetime
from data_structures import LinkedList


@dataclass
class DonationRecord:
    date: str
    units: int


@dataclass
class BloodRequest:
    request_id: str
    hospital_name: str
    blood_type: str
    units_required: int
    urgency_label: str
    patient_name: str = ""
    requested_at: str = field(default_factory=lambda: datetime.now().isoformat())

    @property
    def units_needed(self) -> int:
        return self.units_required

    @units_needed.setter
    def units_needed(self, value: int):
        self.units_required = value

    def urgency_score(self) -> int:
        mapping = {
            "Critical": 3,
            "Urgent": 2,
            "Routine": 1,
        }
        try:
            return mapping[self.urgency_label]
        except KeyError as error:
            raise ValueError(
                f"Unsupported urgency label: {self.urgency_label!r}."
            ) from error


@dataclass
class Donor:
    donor_id: str
    name: str
    blood_type: str
    hemoglobin: float
    days_since_last_donation: int
    history: LinkedList

    def donation_count(self) -> int:
        return self.history.count_iterative()

    def bst_key(self):
        return (
            round(self.hemoglobin, 1),
            self.donation_count(),
            self.donor_id.strip().casefold(),
        )

    def display_key(self) -> str:
        return (
            f"{self.hemoglobin:.1f} g/dL | "
            f"{self.donation_count()} donations | "
            f"{self.donor_id}"
        )

    def short_label(self) -> str:
        return f"{self.name} ({self.donor_id})"
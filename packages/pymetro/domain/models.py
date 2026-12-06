"""Domain entities for ISO 17025 / ISO 10012 equipment management."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from enum import Enum
from uuid import uuid4


class EquipmentKind(str, Enum):
    INSTRUMENT = "INSTRUMENT"
    SOFTWARE = "SOFTWARE"
    STANDARD = "STANDARD"
    CRM = "CRM"
    AUXILIARY = "AUXILIARY"
    EMBEDDED = "EMBEDDED"


class EquipmentStatus(str, Enum):
    IN_SERVICE = "IN_SERVICE"
    OUT_OF_SERVICE = "OUT_OF_SERVICE"
    UNDER_CALIBRATION = "UNDER_CALIBRATION"
    UNDER_MAINTENANCE = "UNDER_MAINTENANCE"
    ABEYANCE = "ABEYANCE"
    RETIRED = "RETIRED"


class MonitoringItemStatus(str, Enum):
    OK = "OK"
    DUE = "DUE"
    OVERDUE = "OVERDUE"


class ConfirmationResult(str, Enum):
    CONFORMING = "CONFORMING"
    CONFORMING_WITH_LIMITATIONS = "CONFORMING_WITH_LIMITATIONS"
    NON_CONFORMING = "NON_CONFORMING"


class MaintenanceKind(str, Enum):
    PREVENTIVE = "PREVENTIVE"
    CORRECTIVE = "CORRECTIVE"


class AuditActionType(str, Enum):
    CREATE = "CREATE"
    UPDATE = "UPDATE"
    STATUS = "STATUS"
    CONFIRMATION = "CONFIRMATION"
    OOS = "OOS"


class ImpactReviewStatus(str, Enum):
    PENDING = "PENDING"
    REVIEWED = "REVIEWED"
    NOT_APPLICABLE = "NOT_APPLICABLE"


DEFAULT_DECISION_RULE = "|E|+U<=MPE"


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


@dataclass(slots=True)
class CalibrationPoint:
    nominal: str = ""
    error: str = ""
    expanded_uncertainty: str = ""
    coverage_factor: float = 2.0
    id: str = field(default_factory=lambda: str(uuid4()))


@dataclass(slots=True)
class CalibrationRecord:
    certificate_ref: str = ""
    performed_on: date | None = None
    due_date: date | None = None
    provider: str = ""
    accreditation_number: str = ""
    certificate_path: str = ""
    notes: str = ""
    points: list[CalibrationPoint] = field(default_factory=list)
    id: str = field(default_factory=lambda: str(uuid4()))


@dataclass(slots=True)
class MetrologicalConfirmation:
    method_ref: str = ""
    intended_use: str = ""
    mpe_limit: str = ""
    measured_error: str = ""
    uncertainty: str = ""
    decision_rule: str = DEFAULT_DECISION_RULE
    result: ConfirmationResult = ConfirmationResult.CONFORMING
    authorised_by: str = ""
    authorised_on: date | None = None
    limitations_notes: str = ""
    notes: str = ""
    id: str = field(default_factory=lambda: str(uuid4()))


@dataclass(slots=True)
class TraceabilityRecord:
    reference_standard: str = ""
    higher_body: str = ""
    chain_summary: str = ""
    notes: str = ""
    id: str = field(default_factory=lambda: str(uuid4()))


@dataclass(slots=True)
class MaintenanceEvent:
    kind: MaintenanceKind = MaintenanceKind.PREVENTIVE
    event_date: date | None = None
    description: str = ""
    performed_by: str = ""
    outcome: str = ""
    post_check_required: bool = False
    notes: str = ""
    id: str = field(default_factory=lambda: str(uuid4()))


@dataclass(slots=True)
class OosImpactItem:
    method_id: str = ""
    method_code: str = ""
    method_name: str = ""
    instrument_id: str = ""
    match_key: str = ""
    review_status: ImpactReviewStatus = ImpactReviewStatus.PENDING
    notes: str = ""
    id: str = field(default_factory=lambda: str(uuid4()))


@dataclass(slots=True)
class OutOfServiceEvent:
    reason: str = ""
    isolated_on: date | None = None
    label_applied: bool = False
    software_blocked: bool = False
    impact_assessment: str = ""
    returned_on: date | None = None
    impact_items: list[OosImpactItem] = field(default_factory=list)
    id: str = field(default_factory=lambda: str(uuid4()))

    def impact_summary(self) -> str:
        total = len(self.impact_items)
        if total == 0:
            return "—"
        reviewed = sum(
            1
            for item in self.impact_items
            if item.review_status is not ImpactReviewStatus.PENDING
        )
        pending = total - reviewed
        if pending:
            return f"{reviewed}/{total} ({pending} pending)"
        return f"{reviewed}/{total}"


@dataclass(slots=True)
class AuditEvent:
    equipment_id: str
    detail: str
    username: str = ""
    action_type: AuditActionType = AuditActionType.UPDATE
    id: str = field(default_factory=lambda: str(uuid4()))
    timestamp: datetime = field(default_factory=_utc_now)


@dataclass(slots=True)
class MonitoringItem:
    source: str
    description: str
    due_date: date | None
    status: MonitoringItemStatus


@dataclass(slots=True)
class Equipment:
    name: str
    unique_id: str = ""
    kind: EquipmentKind = EquipmentKind.INSTRUMENT
    status: EquipmentStatus = EquipmentStatus.IN_SERVICE
    manufacturer: str = ""
    model: str = ""
    serial_number: str = ""
    location: str = ""
    intended_use: str = ""
    operating_manual_ref: str = ""
    seal_present: bool = False
    seal_id: str = ""
    calibration_due: date | None = None
    next_maintenance_due: date | None = None
    calibration_interval_months: int | None = None
    interval_method: str = ""
    proposed_interval_months: int | None = None
    drift_notes: str = ""
    id: str = field(default_factory=lambda: str(uuid4()))
    created_at: datetime = field(default_factory=_utc_now)
    updated_at: datetime = field(default_factory=_utc_now)
    calibrations: list[CalibrationRecord] = field(default_factory=list)
    confirmations: list[MetrologicalConfirmation] = field(default_factory=list)
    traceability: list[TraceabilityRecord] = field(default_factory=list)
    maintenance_events: list[MaintenanceEvent] = field(default_factory=list)
    oos_events: list[OutOfServiceEvent] = field(default_factory=list)

    def sync_calibration_due_from_records(self) -> None:
        """Set calibration_due from the latest calibration record due_date."""
        dated = [c for c in self.calibrations if c.due_date is not None]
        if not dated:
            return
        latest = max(
            dated,
            key=lambda c: (c.due_date or date.min, c.performed_on or date.min),
        )
        self.calibration_due = latest.due_date

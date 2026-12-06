"""Domain entities for laboratory quality management (ISO/IEC 17025 QMS)."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from enum import Enum
from uuid import uuid4


class DocumentStatus(str, Enum):
    DRAFT = "DRAFT"
    IN_REVIEW = "IN_REVIEW"
    APPROVED = "APPROVED"
    OBSOLETE = "OBSOLETE"


class DocumentType(str, Enum):
    PROCEDURE = "PROCEDURE"
    POLICY = "POLICY"
    FORM = "FORM"
    INSTRUCTION = "INSTRUCTION"
    RECORD_TEMPLATE = "RECORD_TEMPLATE"
    OTHER = "OTHER"


class EventKind(str, Enum):
    NON_CONFORMITY = "NON_CONFORMITY"
    DEVIATION = "DEVIATION"


class EventStatus(str, Enum):
    OPEN = "OPEN"
    INVESTIGATION = "INVESTIGATION"
    CAPA_LINKED = "CAPA_LINKED"
    CLOSED = "CLOSED"


class Severity(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class CapaKind(str, Enum):
    CORRECTIVE = "CORRECTIVE"
    PREVENTIVE = "PREVENTIVE"


class CapaStatus(str, Enum):
    OPEN = "OPEN"
    IN_PROGRESS = "IN_PROGRESS"
    PENDING_EFFECTIVENESS = "PENDING_EFFECTIVENESS"
    CLOSED = "CLOSED"
    CANCELLED = "CANCELLED"


class ActionStatus(str, Enum):
    OPEN = "OPEN"
    DONE = "DONE"
    CANCELLED = "CANCELLED"


class ChangeStatus(str, Enum):
    PROPOSAL = "PROPOSAL"
    IMPACT_ASSESSMENT = "IMPACT_ASSESSMENT"
    APPROVED = "APPROVED"
    IMPLEMENTING = "IMPLEMENTING"
    VERIFICATION = "VERIFICATION"
    CLOSED = "CLOSED"
    REJECTED = "REJECTED"


class ComplaintStatus(str, Enum):
    RECEIVED = "RECEIVED"
    UNDER_REVIEW = "UNDER_REVIEW"
    LINKED_TO_NC = "LINKED_TO_NC"
    CLOSED = "CLOSED"


class AuditKind(str, Enum):
    INTERNAL = "INTERNAL"
    EXTERNAL = "EXTERNAL"


class AuditStatus(str, Enum):
    PLANNED = "PLANNED"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"
    CLOSED = "CLOSED"


class FindingClassification(str, Enum):
    NON_CONFORMITY = "NON_CONFORMITY"
    OBSERVATION = "OBSERVATION"
    OFI = "OFI"


class ReviewStatus(str, Enum):
    PLANNED = "PLANNED"
    HELD = "HELD"
    CLOSED = "CLOSED"


class IndicatorFrequency(str, Enum):
    MONTHLY = "MONTHLY"
    QUARTERLY = "QUARTERLY"
    YEARLY = "YEARLY"
    AD_HOC = "AD_HOC"


class RiskKind(str, Enum):
    RISK = "RISK"
    OPPORTUNITY = "OPPORTUNITY"


class RiskStatus(str, Enum):
    OPEN = "OPEN"
    MONITORING = "MONITORING"
    CLOSED = "CLOSED"


class AuditActionType(str, Enum):
    CREATE = "CREATE"
    UPDATE = "UPDATE"
    STATUS = "STATUS"
    APPROVAL = "APPROVAL"


class MonitoringItemStatus(str, Enum):
    OK = "OK"
    DUE = "DUE"
    OVERDUE = "OVERDUE"


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


@dataclass(slots=True)
class ControlledDocument:
    title: str
    number: str = ""
    doc_type: DocumentType = DocumentType.PROCEDURE
    rev_major: int = 1
    rev_minor: int = 0
    document_status: DocumentStatus = DocumentStatus.DRAFT
    owner: str = ""
    effective_date: date | None = None
    review_due: date | None = None
    attachment_path: str = ""
    related_refs: str = ""
    change_reason: str = ""
    notes: str = ""
    id: str = field(default_factory=lambda: str(uuid4()))
    created_at: datetime = field(default_factory=_utc_now)
    updated_at: datetime = field(default_factory=_utc_now)

    def rev_label(self) -> str:
        return f"{self.rev_major}.{self.rev_minor}"


@dataclass(slots=True)
class QualityEvent:
    title: str
    kind: EventKind = EventKind.NON_CONFORMITY
    number: str = ""
    description: str = ""
    source: str = ""
    severity: Severity = Severity.MEDIUM
    status: EventStatus = EventStatus.OPEN
    opened_on: date | None = None
    closed_on: date | None = None
    related_refs: str = ""
    capa_id: str = ""
    requires_capa: bool = True
    notes: str = ""
    id: str = field(default_factory=lambda: str(uuid4()))
    created_at: datetime = field(default_factory=_utc_now)
    updated_at: datetime = field(default_factory=_utc_now)


@dataclass(slots=True)
class CapaAction:
    description: str
    owner: str = ""
    due_date: date | None = None
    status: ActionStatus = ActionStatus.OPEN
    completed_on: date | None = None
    notes: str = ""
    id: str = field(default_factory=lambda: str(uuid4()))


@dataclass(slots=True)
class Capa:
    title: str
    kind: CapaKind = CapaKind.CORRECTIVE
    number: str = ""
    linked_event_id: str = ""
    root_cause: str = ""
    status: CapaStatus = CapaStatus.OPEN
    due_date: date | None = None
    effectiveness_check_due: date | None = None
    effectiveness_result: str = ""
    related_refs: str = ""
    notes: str = ""
    id: str = field(default_factory=lambda: str(uuid4()))
    created_at: datetime = field(default_factory=_utc_now)
    updated_at: datetime = field(default_factory=_utc_now)
    actions: list[CapaAction] = field(default_factory=list)


@dataclass(slots=True)
class ChangeRequest:
    title: str
    number: str = ""
    description: str = ""
    status: ChangeStatus = ChangeStatus.PROPOSAL
    proposed_by: str = ""
    proposed_on: date | None = None
    impact_method: bool = False
    impact_equipment: bool = False
    impact_document: bool = False
    impact_personnel: bool = False
    impact_standard: bool = False
    impact_notes: str = ""
    due_date: date | None = None
    related_refs: str = ""
    notes: str = ""
    id: str = field(default_factory=lambda: str(uuid4()))
    created_at: datetime = field(default_factory=_utc_now)
    updated_at: datetime = field(default_factory=_utc_now)


@dataclass(slots=True)
class Complaint:
    title: str
    number: str = ""
    customer: str = ""
    description: str = ""
    status: ComplaintStatus = ComplaintStatus.RECEIVED
    received_on: date | None = None
    linked_event_id: str = ""
    due_date: date | None = None
    notes: str = ""
    id: str = field(default_factory=lambda: str(uuid4()))
    created_at: datetime = field(default_factory=_utc_now)
    updated_at: datetime = field(default_factory=_utc_now)


@dataclass(slots=True)
class AuditFinding:
    classification: FindingClassification = FindingClassification.OBSERVATION
    text: str = ""
    clause_ref: str = ""
    linked_event_id: str = ""
    id: str = field(default_factory=lambda: str(uuid4()))


@dataclass(slots=True)
class AuditRecord:
    title: str
    kind: AuditKind = AuditKind.INTERNAL
    number: str = ""
    status: AuditStatus = AuditStatus.PLANNED
    scope: str = ""
    auditors: str = ""
    planned_on: date | None = None
    performed_on: date | None = None
    related_refs: str = ""
    notes: str = ""
    id: str = field(default_factory=lambda: str(uuid4()))
    created_at: datetime = field(default_factory=_utc_now)
    updated_at: datetime = field(default_factory=_utc_now)
    findings: list[AuditFinding] = field(default_factory=list)


@dataclass(slots=True)
class ManagementReview:
    title: str
    number: str = ""
    period: str = ""
    status: ReviewStatus = ReviewStatus.PLANNED
    held_on: date | None = None
    inputs_notes: str = ""
    outputs_notes: str = ""
    actions_due: date | None = None
    notes: str = ""
    id: str = field(default_factory=lambda: str(uuid4()))
    created_at: datetime = field(default_factory=_utc_now)
    updated_at: datetime = field(default_factory=_utc_now)


@dataclass(slots=True)
class IndicatorReading:
    reading_date: date | None = None
    value: str = ""
    notes: str = ""
    id: str = field(default_factory=lambda: str(uuid4()))


@dataclass(slots=True)
class QualityIndicator:
    name: str
    number: str = ""
    unit: str = ""
    target: str = ""
    frequency: IndicatorFrequency = IndicatorFrequency.MONTHLY
    next_due: date | None = None
    notes: str = ""
    id: str = field(default_factory=lambda: str(uuid4()))
    created_at: datetime = field(default_factory=_utc_now)
    updated_at: datetime = field(default_factory=_utc_now)
    readings: list[IndicatorReading] = field(default_factory=list)


@dataclass(slots=True)
class RiskOpportunity:
    title: str
    kind: RiskKind = RiskKind.RISK
    number: str = ""
    description: str = ""
    status: RiskStatus = RiskStatus.OPEN
    related_refs: str = ""
    actions: str = ""
    review_due: date | None = None
    notes: str = ""
    id: str = field(default_factory=lambda: str(uuid4()))
    created_at: datetime = field(default_factory=_utc_now)
    updated_at: datetime = field(default_factory=_utc_now)


@dataclass(slots=True)
class AuditEvent:
    entity_type: str
    entity_id: str
    detail: str
    username: str = ""
    action_type: AuditActionType = AuditActionType.UPDATE
    id: str = field(default_factory=lambda: str(uuid4()))
    timestamp: datetime = field(default_factory=_utc_now)


@dataclass(slots=True)
class DueItem:
    source: str
    entity_type: str
    entity_id: str
    description: str
    due_date: date | None
    status: MonitoringItemStatus


@dataclass(slots=True)
class QmsSnapshot:
    """In-memory view of all QMS records for monitoring/export."""

    documents: list[ControlledDocument] = field(default_factory=list)
    events: list[QualityEvent] = field(default_factory=list)
    capas: list[Capa] = field(default_factory=list)
    changes: list[ChangeRequest] = field(default_factory=list)
    complaints: list[Complaint] = field(default_factory=list)
    audits: list[AuditRecord] = field(default_factory=list)
    reviews: list[ManagementReview] = field(default_factory=list)
    indicators: list[QualityIndicator] = field(default_factory=list)
    risks: list[RiskOpportunity] = field(default_factory=list)

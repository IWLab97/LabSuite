"""Domain entities for laboratory competence and authorisations."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from enum import Enum
from uuid import uuid4

from pycommon.workflow import Approval, ApprovalRole, DocumentStatus


class TargetKind(str, Enum):
    METHOD = "METHOD"
    EQUIPMENT = "EQUIPMENT"
    ACTIVITY = "ACTIVITY"


class AuthorisationStatus(str, Enum):
    IN_EVALUATION = "IN_EVALUATION"
    AUTHORISED = "AUTHORISED"
    SUSPENDED = "SUSPENDED"
    REVOKED = "REVOKED"


class EventKind(str, Enum):
    TRAINING = "TRAINING"
    SHADOWING = "SHADOWING"
    DIRECT_OBSERVATION = "DIRECT_OBSERVATION"
    DUPLICATE_TEST = "DUPLICATE_TEST"
    COMPETENCE_REVIEW = "COMPETENCE_REVIEW"
    SUSPENSION = "SUSPENSION"
    REINSTATEMENT = "REINSTATEMENT"


class AuditActionType(str, Enum):
    CREATE = "CREATE"
    UPDATE = "UPDATE"
    STATUS = "STATUS"
    APPROVAL = "APPROVAL"
    SUSPEND = "SUSPEND"


class MonitoringItemStatus(str, Enum):
    OK = "OK"
    DUE = "DUE"
    OVERDUE = "OVERDUE"


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


@dataclass(slots=True)
class RoleAssignment:
    title: str
    responsibilities: str = ""
    start_date: date | None = None
    end_date: date | None = None
    id: str = field(default_factory=lambda: str(uuid4()))


@dataclass(slots=True)
class CompetenceEvent:
    kind: EventKind
    event_date: date | None = None
    description: str = ""
    performed_by: str = ""
    outcome: str = ""
    attachment_path: str = ""
    notes: str = ""
    id: str = field(default_factory=lambda: str(uuid4()))


@dataclass(slots=True)
class Authorisation:
    target_kind: TargetKind
    target_code: str
    target_label: str = ""
    status: AuthorisationStatus = AuthorisationStatus.IN_EVALUATION
    document_status: DocumentStatus = DocumentStatus.DRAFT
    submitted_by: str = ""
    change_reason: str = ""
    requalification_interval_months: int | None = 12
    next_review_due: date | None = None
    authorised_on: date | None = None
    authorised_by: str = ""
    notes: str = ""
    id: str = field(default_factory=lambda: str(uuid4()))
    updated_at: datetime = field(default_factory=_utc_now)
    events: list[CompetenceEvent] = field(default_factory=list)
    approvals: list[Approval] = field(default_factory=list)

    def events_of(self, kind: EventKind) -> list[CompetenceEvent]:
        return [event for event in self.events if event.kind is kind]


@dataclass(slots=True)
class AuditEvent:
    person_id: str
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
    authorisation_id: str = ""


@dataclass(slots=True)
class Person:
    full_name: str
    employee_code: str = ""
    active: bool = True
    department: str = ""
    email: str = ""
    notes: str = ""
    id: str = field(default_factory=lambda: str(uuid4()))
    created_at: datetime = field(default_factory=_utc_now)
    updated_at: datetime = field(default_factory=_utc_now)
    roles: list[RoleAssignment] = field(default_factory=list)
    authorisations: list[Authorisation] = field(default_factory=list)

    def role_titles(self) -> str:
        return ", ".join(role.title for role in self.roles if role.title)

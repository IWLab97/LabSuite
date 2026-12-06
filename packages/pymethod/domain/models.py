"""Domain entities for ISO 17025 test methods."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from enum import Enum
from uuid import uuid4

from pycommon.workflow import Approval, ApprovalRole, DocumentStatus


class MethodType(str, Enum):
    STANDARD = "STANDARD"
    LAB_DEVELOPED = "LAB_DEVELOPED"
    NON_STANDARD = "NON_STANDARD"
    MODIFIED_STANDARD = "MODIFIED_STANDARD"


class MethodStatus(str, Enum):
    DRAFT = "DRAFT"
    IN_PROGRESS = "IN_PROGRESS"
    READY_FOR_ACCREDITATION = "READY_FOR_ACCREDITATION"
    ACCREDITED = "ACCREDITED"


class ChangeKind(str, Enum):
    EDITORIAL = "EDITORIAL"
    TECHNICAL = "TECHNICAL"
    REQUIRES_REVALIDATION = "REQUIRES_REVALIDATION"
    REQUIRES_AB_NOTIFICATION = "REQUIRES_AB_NOTIFICATION"


class ProcedureStepKind(str, Enum):
    SECTION = "SECTION"
    STEP = "STEP"


class ValidationMode(str, Enum):
    VERIFICATION = "VERIFICATION"
    VALIDATION = "VALIDATION"


class UncertaintyType(str, Enum):
    A = "A"
    B = "B"


class QcActivityKind(str, Enum):
    CRM_USE = "CRM_USE"
    REPLICATE = "REPLICATE"
    INTERNAL = "INTERNAL"
    PT = "PT"
    ILC = "ILC"


class MonitoringItemStatus(str, Enum):
    OK = "OK"
    DUE = "DUE"
    OVERDUE = "OVERDUE"


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def default_validation_mode(method_type: MethodType) -> ValidationMode:
    if method_type is MethodType.STANDARD:
        return ValidationMode.VERIFICATION
    return ValidationMode.VALIDATION


def default_accreditation_checks() -> list[AccreditationCheckItem]:
    labels = (
        ("overview", "Method type and suitability documented"),
        ("validation", "Validation or verification dossier complete"),
        ("uncertainty", "Uncertainty estimation documented"),
        ("procedure", "Documented procedure available"),
        ("resources", "Personnel, equipment, environment qualified"),
        ("quality", "QC / ILC / PT plan defined"),
        ("monitoring", "No overdue critical monitoring items"),
        ("dossier", "Ready for accreditation body assessment"),
    )
    return [
        AccreditationCheckItem(code=code, label=label) for code, label in labels
    ]


@dataclass(slots=True)
class ProcedureStep:
    title: str
    kind: ProcedureStepKind = ProcedureStepKind.STEP
    body: str = ""
    sort_order: int = 0
    id: str = field(default_factory=lambda: str(uuid4()))


@dataclass(slots=True)
class Instrument:
    name: str
    purpose: str = ""
    identifier: str = ""
    calibration_due: date | None = None
    id: str = field(default_factory=lambda: str(uuid4()))


@dataclass(slots=True)
class OperatorCompetence:
    operator_name: str
    trained: bool = False
    training_date: date | None = None
    duplicate_test_done: bool = False
    duplicate_test_date: date | None = None
    authorised: bool = False
    authorised_date: date | None = None
    external_source: bool = False
    id: str = field(default_factory=lambda: str(uuid4()))

    def can_authorise(self) -> bool:
        return self.trained and self.duplicate_test_done

    def enforce_authorisation_gate(self) -> None:
        if self.external_source:
            return
        if not self.can_authorise():
            self.authorised = False
            self.authorised_date = None


@dataclass(slots=True)
class EnvironmentRequirement:
    parameter: str
    limits_or_notes: str = ""
    control_method: str = ""
    id: str = field(default_factory=lambda: str(uuid4()))


@dataclass(slots=True)
class ValidationParameter:
    name: str
    value: str = ""
    unit: str = ""
    notes: str = ""
    id: str = field(default_factory=lambda: str(uuid4()))


@dataclass(slots=True)
class UncertaintyComponent:
    description: str
    uncertainty_type: UncertaintyType = UncertaintyType.B
    std_uncertainty: str = ""
    unit: str = ""
    id: str = field(default_factory=lambda: str(uuid4()))


@dataclass(slots=True)
class ReferenceMaterial:
    name: str
    lot: str = ""
    expiry: date | None = None
    purity: str = ""
    certificate_u: str = ""
    purpose: str = ""
    id: str = field(default_factory=lambda: str(uuid4()))


@dataclass(slots=True)
class QualityControlActivity:
    kind: QcActivityKind
    description: str = ""
    frequency: str = ""
    last_done: date | None = None
    next_due: date | None = None
    id: str = field(default_factory=lambda: str(uuid4()))


@dataclass(slots=True)
class InterlaboratoryComparison:
    scheme: str
    event_date: date | None = None
    result: str = ""
    notes: str = ""
    id: str = field(default_factory=lambda: str(uuid4()))


@dataclass(slots=True)
class MonitoringRequirement:
    description: str
    due_date: date | None = None
    evidence_notes: str = ""
    id: str = field(default_factory=lambda: str(uuid4()))


@dataclass(slots=True)
class AccreditationCheckItem:
    code: str
    label: str
    done: bool = False
    notes: str = ""
    id: str = field(default_factory=lambda: str(uuid4()))


@dataclass(slots=True)
class AuditEvent:
    method_id: str
    detail: str
    username: str = ""
    id: str = field(default_factory=lambda: str(uuid4()))
    timestamp: datetime = field(default_factory=_utc_now)


@dataclass(slots=True)
class MonitoringItem:
    source: str
    description: str
    due_date: date | None
    status: MonitoringItemStatus
    evidence_notes: str = ""


def default_method_code(method_id: str) -> str:
    short = method_id.replace("-", "")[:6].upper()
    return f"M-{short}" if short else "M-000000"


@dataclass(slots=True)
class Method:
    name: str
    method_type: MethodType
    id: str = field(default_factory=lambda: str(uuid4()))
    code: str = ""
    rev_major: int = 1
    rev_minor: int = 0
    document_status: DocumentStatus = DocumentStatus.DRAFT
    change_kind: ChangeKind = ChangeKind.TECHNICAL
    change_reason: str = ""
    submitted_by: str = ""
    status: MethodStatus = MethodStatus.DRAFT
    suitability_notes: str = ""
    matrix: str = ""
    analyte: str = ""
    measurement_range: str = ""
    customer_need: str = ""
    validation_mode: ValidationMode | None = None
    validation_notes: str = ""
    decision_rule: str = ""
    uncertainty_formula_notes: str = ""
    combined_uncertainty: str = ""
    expanded_uncertainty: str = ""
    coverage_factor: float = 2.0
    accreditation_notes: str = ""
    created_at: datetime = field(default_factory=_utc_now)
    updated_at: datetime = field(default_factory=_utc_now)
    procedure_steps: list[ProcedureStep] = field(default_factory=list)
    instruments: list[Instrument] = field(default_factory=list)
    operator_competences: list[OperatorCompetence] = field(default_factory=list)
    environment_requirements: list[EnvironmentRequirement] = field(default_factory=list)
    validation_parameters: list[ValidationParameter] = field(default_factory=list)
    uncertainty_components: list[UncertaintyComponent] = field(default_factory=list)
    reference_materials: list[ReferenceMaterial] = field(default_factory=list)
    qc_activities: list[QualityControlActivity] = field(default_factory=list)
    interlaboratory_comparisons: list[InterlaboratoryComparison] = field(
        default_factory=list
    )
    monitoring_requirements: list[MonitoringRequirement] = field(default_factory=list)
    accreditation_checks: list[AccreditationCheckItem] = field(
        default_factory=default_accreditation_checks
    )
    approvals: list[Approval] = field(default_factory=list)

    def __post_init__(self) -> None:
        if not self.code:
            self.code = default_method_code(self.id)

    @property
    def revision_label(self) -> str:
        return f"{self.rev_major}.{self.rev_minor}"

    def resolved_validation_mode(self) -> ValidationMode:
        if self.validation_mode is not None:
            return self.validation_mode
        return default_validation_mode(self.method_type)

    def enforce_operator_gates(self) -> None:
        for competence in self.operator_competences:
            competence.enforce_authorisation_gate()

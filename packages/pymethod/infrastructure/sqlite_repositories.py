"""SQLite repository for Method aggregates."""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from pymethod.domain.models import (
    AccreditationCheckItem,
    Approval,
    ApprovalRole,
    AuditEvent,
    ChangeKind,
    DocumentStatus,
    EnvironmentRequirement,
    Instrument,
    InterlaboratoryComparison,
    Method,
    MethodStatus,
    MethodType,
    MonitoringRequirement,
    OperatorCompetence,
    ProcedureStep,
    ProcedureStepKind,
    QcActivityKind,
    QualityControlActivity,
    ReferenceMaterial,
    UncertaintyComponent,
    UncertaintyType,
    ValidationMode,
    ValidationParameter,
    default_accreditation_checks,
    default_method_code,
)
from pymethod.infrastructure.models_orm import (
    AccreditationCheckItemRow,
    ApprovalRow,
    AuditEventRow,
    EnvironmentRequirementRow,
    InstrumentRow,
    InterlaboratoryComparisonRow,
    MethodRow,
    MonitoringRequirementRow,
    OperatorCompetenceRow,
    ProcedureStepRow,
    QualityControlActivityRow,
    ReferenceMaterialRow,
    UncertaintyComponentRow,
    ValidationParameterRow,
)

_METHOD_LOAD = (
    selectinload(MethodRow.procedure_steps),
    selectinload(MethodRow.instruments),
    selectinload(MethodRow.operator_competences),
    selectinload(MethodRow.environment_requirements),
    selectinload(MethodRow.validation_parameters),
    selectinload(MethodRow.uncertainty_components),
    selectinload(MethodRow.reference_materials),
    selectinload(MethodRow.qc_activities),
    selectinload(MethodRow.interlaboratory_comparisons),
    selectinload(MethodRow.monitoring_requirements),
    selectinload(MethodRow.accreditation_checks),
    selectinload(MethodRow.approvals),
)


class SqliteMethodRepository:
    def __init__(self, session_factory: Callable[[], Session]) -> None:
        self._session_factory = session_factory

    def add(self, method: Method) -> Method:
        with self._session_factory() as session:
            if not method.accreditation_checks:
                method.accreditation_checks = default_accreditation_checks()
            session.add(self._to_row(method))
            session.commit()
            return self._load(session, method.id)

    def get(self, method_id: str) -> Method | None:
        with self._session_factory() as session:
            row = session.scalars(
                select(MethodRow).options(*_METHOD_LOAD).where(MethodRow.id == method_id)
            ).first()
            return self._to_domain(row) if row is not None else None

    def list(self) -> list[Method]:
        with self._session_factory() as session:
            rows = session.scalars(
                select(MethodRow)
                .options(*_METHOD_LOAD)
                .order_by(MethodRow.code, MethodRow.rev_major.desc(), MethodRow.rev_minor.desc())
            ).all()
            return [self._to_domain(row) for row in rows]

    def update(self, method: Method) -> Method:
        with self._session_factory() as session:
            existing = session.scalars(
                select(MethodRow).options(*_METHOD_LOAD).where(MethodRow.id == method.id)
            ).first()
            if existing is None:
                raise KeyError(f"Method not found: {method.id}")
            method.updated_at = datetime.now(timezone.utc)
            self._apply(existing, method)
            session.commit()
            return self._load(session, method.id)

    def delete(self, method_id: str) -> None:
        with self._session_factory() as session:
            row = session.get(MethodRow, method_id)
            if row is None:
                return
            session.delete(row)
            session.commit()

    def add_audit_event(self, event: AuditEvent) -> AuditEvent:
        with self._session_factory() as session:
            row = AuditEventRow(
                id=event.id,
                method_id=event.method_id,
                timestamp=event.timestamp,
                username=event.username,
                detail=event.detail,
            )
            session.add(row)
            session.commit()
            return AuditEvent(
                id=row.id,
                method_id=row.method_id,
                timestamp=row.timestamp,
                username=row.username,
                detail=row.detail,
            )

    def list_audit_events(self, method_id: str) -> list[AuditEvent]:
        with self._session_factory() as session:
            rows = session.scalars(
                select(AuditEventRow)
                .where(AuditEventRow.method_id == method_id)
                .order_by(AuditEventRow.timestamp.desc())
            ).all()
            return [
                AuditEvent(
                    id=row.id,
                    method_id=row.method_id,
                    timestamp=row.timestamp,
                    username=row.username,
                    detail=row.detail,
                )
                for row in rows
            ]

    def _load(self, session: Session, method_id: str) -> Method:
        row = session.scalars(
            select(MethodRow).options(*_METHOD_LOAD).where(MethodRow.id == method_id)
        ).first()
        if row is None:
            raise KeyError(f"Method not found: {method_id}")
        return self._to_domain(row)

    def _to_row(self, method: Method) -> MethodRow:
        row = MethodRow(
            id=method.id,
            name=method.name,
            method_type=method.method_type.value,
            status=method.status.value,
            code=method.code or default_method_code(method.id),
            rev_major=method.rev_major,
            rev_minor=method.rev_minor,
            document_status=method.document_status.value,
            change_kind=method.change_kind.value,
            change_reason=method.change_reason,
            submitted_by=method.submitted_by,
            suitability_notes=method.suitability_notes,
            matrix=method.matrix,
            analyte=method.analyte,
            measurement_range=method.measurement_range,
            customer_need=method.customer_need,
            validation_mode=(
                method.validation_mode.value if method.validation_mode else None
            ),
            validation_notes=method.validation_notes,
            decision_rule=method.decision_rule,
            uncertainty_formula_notes=method.uncertainty_formula_notes,
            combined_uncertainty=method.combined_uncertainty,
            expanded_uncertainty=method.expanded_uncertainty,
            coverage_factor=method.coverage_factor,
            accreditation_notes=method.accreditation_notes,
            created_at=method.created_at,
            updated_at=method.updated_at,
        )
        self._sync_children(row, method)
        return row

    def _apply(self, row: MethodRow, method: Method) -> None:
        row.name = method.name
        row.method_type = method.method_type.value
        row.status = method.status.value
        row.code = method.code or default_method_code(method.id)
        row.rev_major = method.rev_major
        row.rev_minor = method.rev_minor
        row.document_status = method.document_status.value
        row.change_kind = method.change_kind.value
        row.change_reason = method.change_reason
        row.submitted_by = method.submitted_by
        row.suitability_notes = method.suitability_notes
        row.matrix = method.matrix
        row.analyte = method.analyte
        row.measurement_range = method.measurement_range
        row.customer_need = method.customer_need
        row.validation_mode = (
            method.validation_mode.value if method.validation_mode else None
        )
        row.validation_notes = method.validation_notes
        row.decision_rule = method.decision_rule
        row.uncertainty_formula_notes = method.uncertainty_formula_notes
        row.combined_uncertainty = method.combined_uncertainty
        row.expanded_uncertainty = method.expanded_uncertainty
        row.coverage_factor = method.coverage_factor
        row.accreditation_notes = method.accreditation_notes
        row.created_at = method.created_at
        row.updated_at = method.updated_at
        self._sync_children(row, method)

    def _sync_children(self, row: MethodRow, method: Method) -> None:
        row.procedure_steps.clear()
        for step in sorted(method.procedure_steps, key=lambda s: s.sort_order):
            row.procedure_steps.append(
                ProcedureStepRow(
                    id=step.id,
                    method_id=method.id,
                    kind=step.kind.value,
                    title=step.title,
                    body=step.body,
                    sort_order=step.sort_order,
                )
            )

        row.instruments.clear()
        for instrument in method.instruments:
            row.instruments.append(
                InstrumentRow(
                    id=instrument.id,
                    method_id=method.id,
                    name=instrument.name,
                    purpose=instrument.purpose,
                    identifier=instrument.identifier,
                    calibration_due=instrument.calibration_due,
                )
            )

        row.operator_competences.clear()
        for competence in method.operator_competences:
            competence.enforce_authorisation_gate()
            row.operator_competences.append(
                OperatorCompetenceRow(
                    id=competence.id,
                    method_id=method.id,
                    operator_name=competence.operator_name,
                    trained=competence.trained,
                    training_date=competence.training_date,
                    duplicate_test_done=competence.duplicate_test_done,
                    duplicate_test_date=competence.duplicate_test_date,
                    authorised=competence.authorised,
                    authorised_date=competence.authorised_date,
                    external_source=competence.external_source,
                )
            )

        row.environment_requirements.clear()
        for requirement in method.environment_requirements:
            row.environment_requirements.append(
                EnvironmentRequirementRow(
                    id=requirement.id,
                    method_id=method.id,
                    parameter=requirement.parameter,
                    limits_or_notes=requirement.limits_or_notes,
                    control_method=requirement.control_method,
                )
            )

        row.validation_parameters.clear()
        for param in method.validation_parameters:
            row.validation_parameters.append(
                ValidationParameterRow(
                    id=param.id,
                    method_id=method.id,
                    name=param.name,
                    value=param.value,
                    unit=param.unit,
                    notes=param.notes,
                )
            )

        row.uncertainty_components.clear()
        for component in method.uncertainty_components:
            row.uncertainty_components.append(
                UncertaintyComponentRow(
                    id=component.id,
                    method_id=method.id,
                    description=component.description,
                    uncertainty_type=component.uncertainty_type.value,
                    std_uncertainty=component.std_uncertainty,
                    unit=component.unit,
                )
            )

        row.reference_materials.clear()
        for material in method.reference_materials:
            row.reference_materials.append(
                ReferenceMaterialRow(
                    id=material.id,
                    method_id=method.id,
                    name=material.name,
                    lot=material.lot,
                    expiry=material.expiry,
                    purity=material.purity,
                    certificate_u=material.certificate_u,
                    purpose=material.purpose,
                )
            )

        row.qc_activities.clear()
        for activity in method.qc_activities:
            row.qc_activities.append(
                QualityControlActivityRow(
                    id=activity.id,
                    method_id=method.id,
                    kind=activity.kind.value,
                    description=activity.description,
                    frequency=activity.frequency,
                    last_done=activity.last_done,
                    next_due=activity.next_due,
                )
            )

        row.interlaboratory_comparisons.clear()
        for ilc in method.interlaboratory_comparisons:
            row.interlaboratory_comparisons.append(
                InterlaboratoryComparisonRow(
                    id=ilc.id,
                    method_id=method.id,
                    scheme=ilc.scheme,
                    event_date=ilc.event_date,
                    result=ilc.result,
                    notes=ilc.notes,
                )
            )

        row.monitoring_requirements.clear()
        for requirement in method.monitoring_requirements:
            row.monitoring_requirements.append(
                MonitoringRequirementRow(
                    id=requirement.id,
                    method_id=method.id,
                    description=requirement.description,
                    due_date=requirement.due_date,
                    evidence_notes=requirement.evidence_notes,
                )
            )

        checks = method.accreditation_checks or default_accreditation_checks()
        row.accreditation_checks.clear()
        for check in checks:
            row.accreditation_checks.append(
                AccreditationCheckItemRow(
                    id=check.id,
                    method_id=method.id,
                    code=check.code,
                    label=check.label,
                    done=check.done,
                    notes=check.notes,
                )
            )

        row.approvals.clear()
        for approval in sorted(method.approvals, key=lambda a: a.decided_at):
            row.approvals.append(
                ApprovalRow(
                    id=approval.id,
                    method_id=method.id,
                    role=approval.role.value,
                    username=approval.username,
                    comment=approval.comment,
                    decided_at=approval.decided_at,
                )
            )

    @staticmethod
    def _to_domain(row: MethodRow) -> Method:
        steps = sorted(row.procedure_steps, key=lambda s: s.sort_order)
        checks = [
            AccreditationCheckItem(
                id=item.id,
                code=item.code,
                label=item.label,
                done=item.done,
                notes=item.notes,
            )
            for item in row.accreditation_checks
        ]
        if not checks:
            checks = default_accreditation_checks()
        approvals = [
            Approval(
                id=item.id,
                role=ApprovalRole(item.role),
                username=item.username,
                comment=item.comment,
                decided_at=item.decided_at,
            )
            for item in sorted(
                getattr(row, "approvals", []) or [],
                key=lambda a: a.decided_at,
            )
        ]
        code = getattr(row, "code", "") or ""
        return Method(
            id=row.id,
            name=row.name,
            method_type=MethodType(row.method_type),
            code=code or default_method_code(row.id),
            rev_major=int(getattr(row, "rev_major", 1) or 1),
            rev_minor=int(getattr(row, "rev_minor", 0) or 0),
            document_status=DocumentStatus(
                getattr(row, "document_status", None) or DocumentStatus.DRAFT.value
            ),
            change_kind=ChangeKind(
                getattr(row, "change_kind", None) or ChangeKind.TECHNICAL.value
            ),
            change_reason=getattr(row, "change_reason", "") or "",
            submitted_by=getattr(row, "submitted_by", "") or "",
            status=MethodStatus(row.status),
            suitability_notes=row.suitability_notes,
            matrix=getattr(row, "matrix", "") or "",
            analyte=getattr(row, "analyte", "") or "",
            measurement_range=getattr(row, "measurement_range", "") or "",
            customer_need=getattr(row, "customer_need", "") or "",
            validation_mode=(
                ValidationMode(row.validation_mode) if row.validation_mode else None
            ),
            validation_notes=getattr(row, "validation_notes", "") or "",
            decision_rule=getattr(row, "decision_rule", "") or "",
            uncertainty_formula_notes=getattr(row, "uncertainty_formula_notes", "") or "",
            combined_uncertainty=getattr(row, "combined_uncertainty", "") or "",
            expanded_uncertainty=getattr(row, "expanded_uncertainty", "") or "",
            coverage_factor=float(getattr(row, "coverage_factor", 2.0) or 2.0),
            accreditation_notes=getattr(row, "accreditation_notes", "") or "",
            created_at=row.created_at,
            updated_at=row.updated_at,
            procedure_steps=[
                ProcedureStep(
                    id=step.id,
                    kind=ProcedureStepKind(step.kind),
                    title=step.title,
                    body=step.body,
                    sort_order=step.sort_order,
                )
                for step in steps
            ],
            instruments=[
                Instrument(
                    id=item.id,
                    name=item.name,
                    purpose=item.purpose,
                    identifier=item.identifier,
                    calibration_due=item.calibration_due,
                )
                for item in row.instruments
            ],
            operator_competences=[
                OperatorCompetence(
                    id=item.id,
                    operator_name=item.operator_name,
                    trained=item.trained,
                    training_date=item.training_date,
                    duplicate_test_done=item.duplicate_test_done,
                    duplicate_test_date=item.duplicate_test_date,
                    authorised=item.authorised,
                    authorised_date=item.authorised_date,
                    external_source=bool(getattr(item, "external_source", False)),
                )
                for item in row.operator_competences
            ],
            environment_requirements=[
                EnvironmentRequirement(
                    id=item.id,
                    parameter=item.parameter,
                    limits_or_notes=item.limits_or_notes,
                    control_method=item.control_method,
                )
                for item in row.environment_requirements
            ],
            validation_parameters=[
                ValidationParameter(
                    id=item.id,
                    name=item.name,
                    value=item.value,
                    unit=item.unit,
                    notes=item.notes,
                )
                for item in row.validation_parameters
            ],
            uncertainty_components=[
                UncertaintyComponent(
                    id=item.id,
                    description=item.description,
                    uncertainty_type=UncertaintyType(item.uncertainty_type),
                    std_uncertainty=item.std_uncertainty,
                    unit=item.unit,
                )
                for item in row.uncertainty_components
            ],
            reference_materials=[
                ReferenceMaterial(
                    id=item.id,
                    name=item.name,
                    lot=item.lot,
                    expiry=item.expiry,
                    purity=item.purity,
                    certificate_u=item.certificate_u,
                    purpose=item.purpose,
                )
                for item in row.reference_materials
            ],
            qc_activities=[
                QualityControlActivity(
                    id=item.id,
                    kind=QcActivityKind(item.kind),
                    description=item.description,
                    frequency=item.frequency,
                    last_done=item.last_done,
                    next_due=item.next_due,
                )
                for item in row.qc_activities
            ],
            interlaboratory_comparisons=[
                InterlaboratoryComparison(
                    id=item.id,
                    scheme=item.scheme,
                    event_date=item.event_date,
                    result=item.result,
                    notes=item.notes,
                )
                for item in row.interlaboratory_comparisons
            ],
            monitoring_requirements=[
                MonitoringRequirement(
                    id=item.id,
                    description=item.description,
                    due_date=item.due_date,
                    evidence_notes=item.evidence_notes,
                )
                for item in row.monitoring_requirements
            ],
            accreditation_checks=checks,
            approvals=approvals,
        )

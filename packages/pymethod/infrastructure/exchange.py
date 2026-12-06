"""JSON/ZIP exchange for PyMethod aggregates."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from pycommon.exchange import ExportEnvelope, ImportReport, make_envelope, validate_envelope
from pycommon.json_codec import parse_date, parse_datetime, to_jsonable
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
)
from pymethod.domain.repositories import MethodRepository

APP = "pymethod"
FORMAT = "pymethod-export-v1"


def _now() -> datetime:
    return datetime.now(timezone.utc)


def serialize_method(method: Method) -> dict[str, Any]:
    return to_jsonable(method)


def serialize_audit(event: AuditEvent) -> dict[str, Any]:
    return to_jsonable(event)


def deserialize_method(data: dict[str, Any]) -> Method:
    validation_mode_raw = data.get("validation_mode")
    method = Method(
        id=str(data["id"]),
        name=str(data["name"]),
        method_type=MethodType(data["method_type"]),
        code=str(data.get("code") or ""),
        rev_major=int(data.get("rev_major") or 1),
        rev_minor=int(data.get("rev_minor") or 0),
        document_status=DocumentStatus(data.get("document_status") or "DRAFT"),
        change_kind=ChangeKind(data.get("change_kind") or "TECHNICAL"),
        change_reason=str(data.get("change_reason") or ""),
        submitted_by=str(data.get("submitted_by") or ""),
        status=MethodStatus(data.get("status") or "DRAFT"),
        suitability_notes=str(data.get("suitability_notes") or ""),
        matrix=str(data.get("matrix") or ""),
        analyte=str(data.get("analyte") or ""),
        measurement_range=str(data.get("measurement_range") or ""),
        customer_need=str(data.get("customer_need") or ""),
        validation_mode=(
            ValidationMode(validation_mode_raw) if validation_mode_raw else None
        ),
        validation_notes=str(data.get("validation_notes") or ""),
        decision_rule=str(data.get("decision_rule") or ""),
        uncertainty_formula_notes=str(data.get("uncertainty_formula_notes") or ""),
        combined_uncertainty=str(data.get("combined_uncertainty") or ""),
        expanded_uncertainty=str(data.get("expanded_uncertainty") or ""),
        coverage_factor=float(data.get("coverage_factor") or 2.0),
        accreditation_notes=str(data.get("accreditation_notes") or ""),
        created_at=parse_datetime(data.get("created_at")) or _now(),
        updated_at=parse_datetime(data.get("updated_at")) or _now(),
        procedure_steps=[
            ProcedureStep(
                id=str(s.get("id") or ""),
                title=str(s["title"]),
                kind=ProcedureStepKind(s.get("kind") or "STEP"),
                body=str(s.get("body") or ""),
                sort_order=int(s.get("sort_order") or 0),
            )
            for s in data.get("procedure_steps") or []
        ],
        instruments=[
            Instrument(
                id=str(i.get("id") or ""),
                name=str(i["name"]),
                purpose=str(i.get("purpose") or ""),
                identifier=str(i.get("identifier") or ""),
                calibration_due=parse_date(i.get("calibration_due")),
            )
            for i in data.get("instruments") or []
        ],
        operator_competences=[
            OperatorCompetence(
                id=str(o.get("id") or ""),
                operator_name=str(o["operator_name"]),
                trained=bool(o.get("trained")),
                training_date=parse_date(o.get("training_date")),
                duplicate_test_done=bool(o.get("duplicate_test_done")),
                duplicate_test_date=parse_date(o.get("duplicate_test_date")),
                authorised=bool(o.get("authorised")),
                authorised_date=parse_date(o.get("authorised_date")),
                external_source=bool(o.get("external_source")),
            )
            for o in data.get("operator_competences") or []
        ],
        environment_requirements=[
            EnvironmentRequirement(
                id=str(e.get("id") or ""),
                parameter=str(e["parameter"]),
                limits_or_notes=str(e.get("limits_or_notes") or ""),
                control_method=str(e.get("control_method") or ""),
            )
            for e in data.get("environment_requirements") or []
        ],
        validation_parameters=[
            ValidationParameter(
                id=str(p.get("id") or ""),
                name=str(p["name"]),
                value=str(p.get("value") or ""),
                unit=str(p.get("unit") or ""),
                notes=str(p.get("notes") or ""),
            )
            for p in data.get("validation_parameters") or []
        ],
        uncertainty_components=[
            UncertaintyComponent(
                id=str(u.get("id") or ""),
                description=str(u["description"]),
                uncertainty_type=UncertaintyType(u.get("uncertainty_type") or "B"),
                std_uncertainty=str(u.get("std_uncertainty") or ""),
                unit=str(u.get("unit") or ""),
            )
            for u in data.get("uncertainty_components") or []
        ],
        reference_materials=[
            ReferenceMaterial(
                id=str(r.get("id") or ""),
                name=str(r["name"]),
                lot=str(r.get("lot") or ""),
                expiry=parse_date(r.get("expiry")),
                purity=str(r.get("purity") or ""),
                certificate_u=str(r.get("certificate_u") or ""),
                purpose=str(r.get("purpose") or ""),
            )
            for r in data.get("reference_materials") or []
        ],
        qc_activities=[
            QualityControlActivity(
                id=str(q.get("id") or ""),
                kind=QcActivityKind(q["kind"]),
                description=str(q.get("description") or ""),
                frequency=str(q.get("frequency") or ""),
                last_done=parse_date(q.get("last_done")),
                next_due=parse_date(q.get("next_due")),
            )
            for q in data.get("qc_activities") or []
        ],
        interlaboratory_comparisons=[
            InterlaboratoryComparison(
                id=str(ilc.get("id") or ""),
                scheme=str(ilc["scheme"]),
                event_date=parse_date(ilc.get("event_date")),
                result=str(ilc.get("result") or ""),
                notes=str(ilc.get("notes") or ""),
            )
            for ilc in data.get("interlaboratory_comparisons") or []
        ],
        monitoring_requirements=[
            MonitoringRequirement(
                id=str(m.get("id") or ""),
                description=str(m["description"]),
                due_date=parse_date(m.get("due_date")),
                evidence_notes=str(m.get("evidence_notes") or ""),
            )
            for m in data.get("monitoring_requirements") or []
        ],
        accreditation_checks=[
            AccreditationCheckItem(
                id=str(c.get("id") or ""),
                code=str(c["code"]),
                label=str(c["label"]),
                done=bool(c.get("done")),
                notes=str(c.get("notes") or ""),
            )
            for c in data.get("accreditation_checks") or []
        ],
        approvals=[
            Approval(
                id=str(a.get("id") or ""),
                role=ApprovalRole(a["role"]),
                username=str(a["username"]),
                comment=str(a.get("comment") or ""),
                decided_at=parse_datetime(a.get("decided_at")) or _now(),
            )
            for a in data.get("approvals") or []
        ],
    )
    return method


def deserialize_audit(data: dict[str, Any]) -> AuditEvent:
    return AuditEvent(
        id=str(data.get("id") or ""),
        method_id=str(data["method_id"]),
        detail=str(data["detail"]),
        username=str(data.get("username") or ""),
        timestamp=parse_datetime(data.get("timestamp")) or _now(),
    )


def export_payload(
    repository: MethodRepository, ids: list[str] | None = None
) -> ExportEnvelope:
    methods = repository.list()
    if ids:
        id_set = set(ids)
        methods = [m for m in methods if m.id in id_set]
    audit_map: dict[str, list[dict[str, Any]]] = {}
    for method in methods:
        audit_map[method.id] = [
            serialize_audit(event) for event in repository.list_audit_events(method.id)
        ]
    return make_envelope(
        app=APP,
        format_name=FORMAT,
        items=[serialize_method(m) for m in methods],
        extras={"audit_events": audit_map},
    )


def preview_import(
    repository: MethodRepository, envelope: ExportEnvelope
) -> tuple[int, int]:
    validate_envelope(envelope.to_dict(), expected_app=APP, expected_format=FORMAT)
    new_count = 0
    update_count = 0
    for item in envelope.items:
        method_id = str(item.get("id") or "")
        if method_id and repository.get(method_id) is not None:
            update_count += 1
        else:
            new_count += 1
    return new_count, update_count


def import_payload(
    repository: MethodRepository,
    envelope: ExportEnvelope,
    attachments: dict[str, bytes] | None = None,
) -> ImportReport:
    _ = attachments
    validate_envelope(envelope.to_dict(), expected_app=APP, expected_format=FORMAT)
    report = ImportReport()
    for item in envelope.items:
        try:
            method = deserialize_method(item)
            existing = repository.get(method.id)
            if existing is None:
                repository.add(method)
                report.created += 1
            else:
                repository.update(method)
                report.updated += 1
        except Exception as exc:  # noqa: BLE001
            report.skipped += 1
            report.errors.append(f"method {item.get('id')}: {exc}")

    audit_map = envelope.extras.get("audit_events") or {}
    if isinstance(audit_map, dict):
        for method_id, events in audit_map.items():
            if repository.get(str(method_id)) is None:
                continue
            for event_data in events or []:
                try:
                    repository.add_audit_event(deserialize_audit(event_data))
                except Exception as exc:  # noqa: BLE001
                    report.errors.append(f"audit {method_id}: {exc}")
    return report

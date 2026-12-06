"""JSON/ZIP exchange for PyQMS snapshot."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from pycommon.exchange import ExportEnvelope, ImportReport, make_envelope, validate_envelope
from pycommon.json_codec import parse_date, parse_datetime, to_jsonable
from pyqms.domain.models import (
    ActionStatus,
    AuditActionType,
    AuditEvent,
    AuditFinding,
    AuditKind,
    AuditRecord,
    AuditStatus,
    Capa,
    CapaAction,
    CapaKind,
    CapaStatus,
    ChangeRequest,
    ChangeStatus,
    Complaint,
    ComplaintStatus,
    ControlledDocument,
    DocumentStatus,
    DocumentType,
    EventKind,
    EventStatus,
    FindingClassification,
    IndicatorFrequency,
    IndicatorReading,
    ManagementReview,
    QualityEvent,
    QualityIndicator,
    QmsSnapshot,
    ReviewStatus,
    RiskKind,
    RiskOpportunity,
    RiskStatus,
    Severity,
)
from pyqms.domain.repositories import QmsRepository

APP = "pyqms"
FORMAT = "pyqms-export-v1"


def _now() -> datetime:
    return datetime.now(timezone.utc)


def serialize_snapshot(snapshot: QmsSnapshot) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    for doc in snapshot.documents:
        items.append({"entity_type": "controlled_document", "payload": to_jsonable(doc)})
    for event in snapshot.events:
        items.append({"entity_type": "quality_event", "payload": to_jsonable(event)})
    for capa in snapshot.capas:
        items.append({"entity_type": "capa", "payload": to_jsonable(capa)})
    for change in snapshot.changes:
        items.append({"entity_type": "change_request", "payload": to_jsonable(change)})
    for complaint in snapshot.complaints:
        items.append({"entity_type": "complaint", "payload": to_jsonable(complaint)})
    for audit in snapshot.audits:
        items.append({"entity_type": "audit_record", "payload": to_jsonable(audit)})
    for review in snapshot.reviews:
        items.append({"entity_type": "management_review", "payload": to_jsonable(review)})
    for indicator in snapshot.indicators:
        items.append({"entity_type": "quality_indicator", "payload": to_jsonable(indicator)})
    for risk in snapshot.risks:
        items.append({"entity_type": "risk_opportunity", "payload": to_jsonable(risk)})
    return items


def _deserialize_document(data: dict[str, Any]) -> ControlledDocument:
    return ControlledDocument(
        id=str(data["id"]),
        title=str(data["title"]),
        number=str(data.get("number") or ""),
        doc_type=DocumentType(data.get("doc_type") or "PROCEDURE"),
        rev_major=int(data.get("rev_major") or 1),
        rev_minor=int(data.get("rev_minor") or 0),
        document_status=DocumentStatus(data.get("document_status") or "DRAFT"),
        owner=str(data.get("owner") or ""),
        effective_date=parse_date(data.get("effective_date")),
        review_due=parse_date(data.get("review_due")),
        attachment_path=str(data.get("attachment_path") or ""),
        related_refs=str(data.get("related_refs") or ""),
        change_reason=str(data.get("change_reason") or ""),
        notes=str(data.get("notes") or ""),
        created_at=parse_datetime(data.get("created_at")) or _now(),
        updated_at=parse_datetime(data.get("updated_at")) or _now(),
    )


def _deserialize_event(data: dict[str, Any]) -> QualityEvent:
    return QualityEvent(
        id=str(data["id"]),
        title=str(data["title"]),
        kind=EventKind(data.get("kind") or "NON_CONFORMITY"),
        number=str(data.get("number") or ""),
        description=str(data.get("description") or ""),
        source=str(data.get("source") or ""),
        severity=Severity(data.get("severity") or "MEDIUM"),
        status=EventStatus(data.get("status") or "OPEN"),
        opened_on=parse_date(data.get("opened_on")),
        closed_on=parse_date(data.get("closed_on")),
        related_refs=str(data.get("related_refs") or ""),
        capa_id=str(data.get("capa_id") or ""),
        requires_capa=bool(data.get("requires_capa", True)),
        notes=str(data.get("notes") or ""),
        created_at=parse_datetime(data.get("created_at")) or _now(),
        updated_at=parse_datetime(data.get("updated_at")) or _now(),
    )


def _deserialize_capa(data: dict[str, Any]) -> Capa:
    return Capa(
        id=str(data["id"]),
        title=str(data["title"]),
        kind=CapaKind(data.get("kind") or "CORRECTIVE"),
        number=str(data.get("number") or ""),
        linked_event_id=str(data.get("linked_event_id") or ""),
        root_cause=str(data.get("root_cause") or ""),
        status=CapaStatus(data.get("status") or "OPEN"),
        due_date=parse_date(data.get("due_date")),
        effectiveness_check_due=parse_date(data.get("effectiveness_check_due")),
        effectiveness_result=str(data.get("effectiveness_result") or ""),
        related_refs=str(data.get("related_refs") or ""),
        notes=str(data.get("notes") or ""),
        created_at=parse_datetime(data.get("created_at")) or _now(),
        updated_at=parse_datetime(data.get("updated_at")) or _now(),
        actions=[
            CapaAction(
                id=str(a.get("id") or ""),
                description=str(a.get("description") or ""),
                owner=str(a.get("owner") or ""),
                due_date=parse_date(a.get("due_date")),
                status=ActionStatus(a.get("status") or "OPEN"),
                completed_on=parse_date(a.get("completed_on")),
                notes=str(a.get("notes") or ""),
            )
            for a in data.get("actions") or []
        ],
    )


def collect_attachments(envelope: ExportEnvelope) -> dict[str, Path]:
    found: dict[str, Path] = {}
    for item in envelope.items:
        payload = item.get("payload") or {}
        stored = str(payload.get("attachment_path") or "").strip()
        if not stored:
            continue
        path = Path(stored)
        if path.is_file():
            found[f"{payload.get('id', 'unknown')}/{path.name}"] = path
    return found


def export_payload(repository: QmsRepository, ids: list[str] | None = None) -> ExportEnvelope:
    snapshot = repository.snapshot()
    items = serialize_snapshot(snapshot)
    if ids:
        id_set = set(ids)
        items = [i for i in items if str((i.get("payload") or {}).get("id")) in id_set]
    audit = [to_jsonable(e) for e in repository.list_audit_events()]
    return make_envelope(
        app=APP,
        format_name=FORMAT,
        items=items,
        extras={"audit_events": audit},
    )


def preview_import(repository: QmsRepository, envelope: ExportEnvelope) -> tuple[int, int]:
    validate_envelope(envelope.to_dict(), expected_app=APP, expected_format=FORMAT)
    new_count = update_count = 0
    for item in envelope.items:
        payload = item.get("payload") or {}
        eid = str(payload.get("id") or "")
        etype = str(item.get("entity_type") or "")
        exists = False
        if etype == "controlled_document":
            exists = repository.get_document(eid) is not None
        elif etype == "quality_event":
            exists = repository.get_event(eid) is not None
        elif etype == "capa":
            exists = repository.get_capa(eid) is not None
        elif etype == "change_request":
            exists = repository.get_change(eid) is not None
        elif etype == "complaint":
            exists = repository.get_complaint(eid) is not None
        elif etype == "audit_record":
            exists = repository.get_audit(eid) is not None
        elif etype == "management_review":
            exists = repository.get_review(eid) is not None
        elif etype == "quality_indicator":
            exists = repository.get_indicator(eid) is not None
        elif etype == "risk_opportunity":
            exists = repository.get_risk(eid) is not None
        if exists:
            update_count += 1
        else:
            new_count += 1
    return new_count, update_count


def import_payload(
    repository: QmsRepository,
    envelope: ExportEnvelope,
    attachments: dict[str, bytes] | None = None,
) -> ImportReport:
    _ = attachments
    validate_envelope(envelope.to_dict(), expected_app=APP, expected_format=FORMAT)
    report = ImportReport()
    for item in envelope.items:
        etype = str(item.get("entity_type") or "")
        payload = item.get("payload") or {}
        try:
            if etype == "controlled_document":
                entity = _deserialize_document(payload)
                if repository.get_document(entity.id) is None:
                    repository.save_document(entity)
                    report.created += 1
                else:
                    repository.save_document(entity)
                    report.updated += 1
            elif etype == "quality_event":
                entity = _deserialize_event(payload)
                if repository.get_event(entity.id) is None:
                    repository.save_event(entity)
                    report.created += 1
                else:
                    repository.save_event(entity)
                    report.updated += 1
            elif etype == "capa":
                entity = _deserialize_capa(payload)
                if repository.get_capa(entity.id) is None:
                    repository.save_capa(entity)
                    report.created += 1
                else:
                    repository.save_capa(entity)
                    report.updated += 1
            elif etype == "change_request":
                entity = ChangeRequest(
                    id=str(payload["id"]),
                    title=str(payload["title"]),
                    number=str(payload.get("number") or ""),
                    description=str(payload.get("description") or ""),
                    status=ChangeStatus(payload.get("status") or "PROPOSAL"),
                    proposed_by=str(payload.get("proposed_by") or ""),
                    proposed_on=parse_date(payload.get("proposed_on")),
                    impact_method=bool(payload.get("impact_method")),
                    impact_equipment=bool(payload.get("impact_equipment")),
                    impact_document=bool(payload.get("impact_document")),
                    impact_personnel=bool(payload.get("impact_personnel")),
                    impact_standard=bool(payload.get("impact_standard")),
                    impact_notes=str(payload.get("impact_notes") or ""),
                    due_date=parse_date(payload.get("due_date")),
                    related_refs=str(payload.get("related_refs") or ""),
                    notes=str(payload.get("notes") or ""),
                    created_at=parse_datetime(payload.get("created_at")) or _now(),
                    updated_at=parse_datetime(payload.get("updated_at")) or _now(),
                )
                exists = repository.get_change(entity.id) is not None
                repository.save_change(entity)
                report.created += 0 if exists else 1
                report.updated += 1 if exists else 0
            elif etype == "complaint":
                entity = Complaint(
                    id=str(payload["id"]),
                    title=str(payload["title"]),
                    number=str(payload.get("number") or ""),
                    customer=str(payload.get("customer") or ""),
                    description=str(payload.get("description") or ""),
                    status=ComplaintStatus(payload.get("status") or "RECEIVED"),
                    received_on=parse_date(payload.get("received_on")),
                    linked_event_id=str(payload.get("linked_event_id") or ""),
                    due_date=parse_date(payload.get("due_date")),
                    notes=str(payload.get("notes") or ""),
                    created_at=parse_datetime(payload.get("created_at")) or _now(),
                    updated_at=parse_datetime(payload.get("updated_at")) or _now(),
                )
                exists = repository.get_complaint(entity.id) is not None
                repository.save_complaint(entity)
                report.created += 0 if exists else 1
                report.updated += 1 if exists else 0
            elif etype == "audit_record":
                entity = AuditRecord(
                    id=str(payload["id"]),
                    title=str(payload["title"]),
                    kind=AuditKind(payload.get("kind") or "INTERNAL"),
                    number=str(payload.get("number") or ""),
                    status=AuditStatus(payload.get("status") or "PLANNED"),
                    scope=str(payload.get("scope") or ""),
                    auditors=str(payload.get("auditors") or ""),
                    planned_on=parse_date(payload.get("planned_on")),
                    performed_on=parse_date(payload.get("performed_on")),
                    related_refs=str(payload.get("related_refs") or ""),
                    notes=str(payload.get("notes") or ""),
                    created_at=parse_datetime(payload.get("created_at")) or _now(),
                    updated_at=parse_datetime(payload.get("updated_at")) or _now(),
                    findings=[
                        AuditFinding(
                            id=str(f.get("id") or ""),
                            classification=FindingClassification(
                                f.get("classification") or "OBSERVATION"
                            ),
                            text=str(f.get("text") or ""),
                            clause_ref=str(f.get("clause_ref") or ""),
                            linked_event_id=str(f.get("linked_event_id") or ""),
                        )
                        for f in payload.get("findings") or []
                    ],
                )
                exists = repository.get_audit(entity.id) is not None
                repository.save_audit(entity)
                report.created += 0 if exists else 1
                report.updated += 1 if exists else 0
            elif etype == "management_review":
                entity = ManagementReview(
                    id=str(payload["id"]),
                    title=str(payload["title"]),
                    number=str(payload.get("number") or ""),
                    period=str(payload.get("period") or ""),
                    status=ReviewStatus(payload.get("status") or "PLANNED"),
                    held_on=parse_date(payload.get("held_on")),
                    inputs_notes=str(payload.get("inputs_notes") or ""),
                    outputs_notes=str(payload.get("outputs_notes") or ""),
                    actions_due=parse_date(payload.get("actions_due")),
                    notes=str(payload.get("notes") or ""),
                    created_at=parse_datetime(payload.get("created_at")) or _now(),
                    updated_at=parse_datetime(payload.get("updated_at")) or _now(),
                )
                exists = repository.get_review(entity.id) is not None
                repository.save_review(entity)
                report.created += 0 if exists else 1
                report.updated += 1 if exists else 0
            elif etype == "quality_indicator":
                entity = QualityIndicator(
                    id=str(payload["id"]),
                    name=str(payload["name"]),
                    number=str(payload.get("number") or ""),
                    unit=str(payload.get("unit") or ""),
                    target=str(payload.get("target") or ""),
                    frequency=IndicatorFrequency(payload.get("frequency") or "MONTHLY"),
                    next_due=parse_date(payload.get("next_due")),
                    notes=str(payload.get("notes") or ""),
                    created_at=parse_datetime(payload.get("created_at")) or _now(),
                    updated_at=parse_datetime(payload.get("updated_at")) or _now(),
                    readings=[
                        IndicatorReading(
                            id=str(r.get("id") or ""),
                            reading_date=parse_date(r.get("reading_date")),
                            value=str(r.get("value") or ""),
                            notes=str(r.get("notes") or ""),
                        )
                        for r in payload.get("readings") or []
                    ],
                )
                exists = repository.get_indicator(entity.id) is not None
                repository.save_indicator(entity)
                report.created += 0 if exists else 1
                report.updated += 1 if exists else 0
            elif etype == "risk_opportunity":
                entity = RiskOpportunity(
                    id=str(payload["id"]),
                    title=str(payload["title"]),
                    kind=RiskKind(payload.get("kind") or "RISK"),
                    number=str(payload.get("number") or ""),
                    description=str(payload.get("description") or ""),
                    status=RiskStatus(payload.get("status") or "OPEN"),
                    related_refs=str(payload.get("related_refs") or ""),
                    actions=str(payload.get("actions") or ""),
                    review_due=parse_date(payload.get("review_due")),
                    notes=str(payload.get("notes") or ""),
                    created_at=parse_datetime(payload.get("created_at")) or _now(),
                    updated_at=parse_datetime(payload.get("updated_at")) or _now(),
                )
                exists = repository.get_risk(entity.id) is not None
                repository.save_risk(entity)
                report.created += 0 if exists else 1
                report.updated += 1 if exists else 0
            else:
                report.skipped += 1
                report.errors.append(f"unknown entity_type {etype}")
        except Exception as exc:  # noqa: BLE001
            report.skipped += 1
            report.errors.append(f"{etype} {payload.get('id')}: {exc}")

    for event_data in envelope.extras.get("audit_events") or []:
        try:
            repository.add_audit_event(
                AuditEvent(
                    id=str(event_data.get("id") or ""),
                    entity_type=str(event_data.get("entity_type") or ""),
                    entity_id=str(event_data.get("entity_id") or ""),
                    detail=str(event_data.get("detail") or ""),
                    username=str(event_data.get("username") or ""),
                    action_type=AuditActionType(event_data.get("action_type") or "UPDATE"),
                    timestamp=parse_datetime(event_data.get("timestamp")) or _now(),
                )
            )
        except Exception as exc:  # noqa: BLE001
            report.errors.append(f"audit: {exc}")
    return report

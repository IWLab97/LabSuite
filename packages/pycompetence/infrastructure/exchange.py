"""JSON/ZIP exchange for PyCompetence person aggregates."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from pycommon.exchange import ExportEnvelope, ImportReport, make_envelope, validate_envelope
from pycommon.json_codec import parse_date, parse_datetime, to_jsonable
from pycommon.paths import attachments_dir
from pycommon.workflow import Approval, ApprovalRole
from pycompetence.domain.models import (
    AuditActionType,
    AuditEvent,
    Authorisation,
    AuthorisationStatus,
    CompetenceEvent,
    DocumentStatus,
    EventKind,
    Person,
    RoleAssignment,
    TargetKind,
)
from pycompetence.domain.repositories import PersonRepository
from pycompetence.domain.services import AuthorisationService

APP = "pycompetence"
FORMAT = "pycompetence-export-v1"


def _now() -> datetime:
    return datetime.now(timezone.utc)


def serialize_person(person: Person) -> dict[str, Any]:
    return to_jsonable(person)


def deserialize_person(data: dict[str, Any]) -> Person:
    return Person(
        id=str(data["id"]),
        full_name=str(data["full_name"]),
        employee_code=str(data.get("employee_code") or ""),
        active=bool(data.get("active", True)),
        department=str(data.get("department") or ""),
        email=str(data.get("email") or ""),
        notes=str(data.get("notes") or ""),
        created_at=parse_datetime(data.get("created_at")) or _now(),
        updated_at=parse_datetime(data.get("updated_at")) or _now(),
        roles=[
            RoleAssignment(
                id=str(r.get("id") or ""),
                title=str(r["title"]),
                responsibilities=str(r.get("responsibilities") or ""),
                start_date=parse_date(r.get("start_date")),
                end_date=parse_date(r.get("end_date")),
            )
            for r in data.get("roles") or []
        ],
        authorisations=[
            Authorisation(
                id=str(a.get("id") or ""),
                target_kind=TargetKind(a.get("target_kind") or "METHOD"),
                target_code=str(a.get("target_code") or ""),
                target_label=str(a.get("target_label") or ""),
                status=AuthorisationStatus(a.get("status") or "IN_EVALUATION"),
                document_status=DocumentStatus(a.get("document_status") or "DRAFT"),
                submitted_by=str(a.get("submitted_by") or ""),
                change_reason=str(a.get("change_reason") or ""),
                requalification_interval_months=(
                    int(a["requalification_interval_months"])
                    if a.get("requalification_interval_months") not in (None, "")
                    else None
                ),
                next_review_due=parse_date(a.get("next_review_due")),
                authorised_on=parse_date(a.get("authorised_on")),
                authorised_by=str(a.get("authorised_by") or ""),
                notes=str(a.get("notes") or ""),
                updated_at=parse_datetime(a.get("updated_at")) or _now(),
                events=[
                    CompetenceEvent(
                        id=str(e.get("id") or ""),
                        kind=EventKind(e.get("kind") or "TRAINING"),
                        event_date=parse_date(e.get("event_date")),
                        description=str(e.get("description") or ""),
                        performed_by=str(e.get("performed_by") or ""),
                        outcome=str(e.get("outcome") or ""),
                        attachment_path=str(e.get("attachment_path") or ""),
                        notes=str(e.get("notes") or ""),
                    )
                    for e in a.get("events") or []
                ],
                approvals=[
                    Approval(
                        id=str(ap.get("id") or ""),
                        role=ApprovalRole(ap.get("role") or "APPROVER"),
                        username=str(ap.get("username") or ""),
                        comment=str(ap.get("comment") or ""),
                        decided_at=parse_datetime(ap.get("decided_at")) or _now(),
                    )
                    for ap in a.get("approvals") or []
                ],
            )
            for a in data.get("authorisations") or []
        ],
    )


def build_authorisation_projections(persons: list[Person]) -> list[dict[str, Any]]:
    """Projection consumed by PyMethod OperatorCompetence import."""
    service = AuthorisationService()
    projections: list[dict[str, Any]] = []
    for person in persons:
        for auth in person.authorisations:
            if auth.target_kind is not TargetKind.METHOD:
                continue
            trained = service.has_event(auth, EventKind.TRAINING)
            duplicate = service.has_event(auth, EventKind.DUPLICATE_TEST)
            training_dates = [
                e.event_date
                for e in auth.events_of(EventKind.TRAINING)
                if e.event_date is not None
            ]
            duplicate_dates = [
                e.event_date
                for e in auth.events_of(EventKind.DUPLICATE_TEST)
                if e.event_date is not None
            ]
            projections.append(
                {
                    "operator_name": person.full_name,
                    "method_code": auth.target_code,
                    "trained": trained,
                    "training_date": max(training_dates).isoformat()
                    if training_dates
                    else None,
                    "duplicate_test_done": duplicate,
                    "duplicate_test_date": max(duplicate_dates).isoformat()
                    if duplicate_dates
                    else None,
                    "authorised": auth.status is AuthorisationStatus.AUTHORISED,
                    "authorised_date": auth.authorised_on.isoformat()
                    if auth.authorised_on
                    else None,
                    "status": auth.status.value,
                    "document_status": auth.document_status.value,
                    "external_source": True,
                }
            )
    return projections


def collect_attachments(envelope: ExportEnvelope) -> dict[str, Path]:
    found: dict[str, Path] = {}
    for item in envelope.items:
        for auth in item.get("authorisations") or []:
            for event in auth.get("events") or []:
                stored = str(event.get("attachment_path") or "").strip()
                if not stored:
                    continue
                path = Path(stored)
                if not path.is_file():
                    continue
                rel = f"{item.get('id', 'unknown')}/{path.name}"
                found[rel] = path
    return found


def export_payload(
    repository: PersonRepository, ids: list[str] | None = None
) -> ExportEnvelope:
    persons = repository.list()
    if ids:
        id_set = set(ids)
        persons = [p for p in persons if p.id in id_set]
    audit_map: dict[str, list[dict[str, Any]]] = {}
    for person in persons:
        audit_map[person.id] = [
            to_jsonable(event) for event in repository.list_audit_events(person.id)
        ]
    return make_envelope(
        app=APP,
        format_name=FORMAT,
        items=[serialize_person(p) for p in persons],
        extras={
            "audit_events": audit_map,
            "authorisation_projection": build_authorisation_projections(persons),
        },
    )


def preview_import(
    repository: PersonRepository, envelope: ExportEnvelope
) -> tuple[int, int]:
    validate_envelope(envelope.to_dict(), expected_app=APP, expected_format=FORMAT)
    new_count = update_count = 0
    for item in envelope.items:
        pid = str(item.get("id") or "")
        if pid and repository.get(pid) is not None:
            update_count += 1
        else:
            new_count += 1
    return new_count, update_count


def import_payload(
    repository: PersonRepository,
    envelope: ExportEnvelope,
    attachments: dict[str, bytes] | None = None,
) -> ImportReport:
    validate_envelope(envelope.to_dict(), expected_app=APP, expected_format=FORMAT)
    report = ImportReport()
    att = attachments or {}
    root = attachments_dir(APP)
    root.mkdir(parents=True, exist_ok=True)

    for item in envelope.items:
        try:
            person = deserialize_person(item)
            for auth in person.authorisations:
                for event in auth.events:
                    if not event.attachment_path:
                        continue
                    name = Path(event.attachment_path).name
                    blob = None
                    for rel in (f"{person.id}/{name}", name):
                        if rel in att:
                            blob = att[rel]
                            break
                    if blob is None:
                        for key, value in att.items():
                            if key.endswith("/" + name) or key == name:
                                blob = value
                                break
                    if blob is None:
                        continue
                    dest_dir = root / person.id
                    dest_dir.mkdir(parents=True, exist_ok=True)
                    dest = dest_dir / name
                    dest.write_bytes(blob)
                    event.attachment_path = dest.as_posix()

            if repository.get(person.id) is None:
                repository.add(person)
                report.created += 1
            else:
                repository.update(person)
                report.updated += 1
        except Exception as exc:  # noqa: BLE001
            report.skipped += 1
            report.errors.append(f"person {item.get('id')}: {exc}")

    audit_map = envelope.extras.get("audit_events") or {}
    if isinstance(audit_map, dict):
        for person_id, events in audit_map.items():
            if repository.get(str(person_id)) is None:
                continue
            for event_data in events or []:
                try:
                    repository.add_audit_event(
                        AuditEvent(
                            id=str(event_data.get("id") or ""),
                            person_id=str(event_data["person_id"]),
                            detail=str(event_data["detail"]),
                            username=str(event_data.get("username") or ""),
                            action_type=AuditActionType(
                                event_data.get("action_type") or "UPDATE"
                            ),
                            timestamp=parse_datetime(event_data.get("timestamp"))
                            or _now(),
                        )
                    )
                except Exception as exc:  # noqa: BLE001
                    report.errors.append(f"audit {person_id}: {exc}")
    return report

"""JSON/ZIP exchange for PyMetro equipment aggregates."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from pycommon.exchange import ExportEnvelope, ImportReport, make_envelope, validate_envelope
from pycommon.json_codec import parse_date, parse_datetime, to_jsonable
from pycommon.paths import attachments_dir
from pymetro.domain.models import (
    AuditActionType,
    AuditEvent,
    CalibrationPoint,
    CalibrationRecord,
    ConfirmationResult,
    Equipment,
    EquipmentKind,
    EquipmentStatus,
    ImpactReviewStatus,
    MaintenanceEvent,
    MaintenanceKind,
    MetrologicalConfirmation,
    OosImpactItem,
    OutOfServiceEvent,
    TraceabilityRecord,
)
from pymetro.domain.repositories import EquipmentRepository

APP = "pymetro"
FORMAT = "pymetro-export-v1"


def _now() -> datetime:
    return datetime.now(timezone.utc)


def serialize_equipment(equipment: Equipment) -> dict[str, Any]:
    return to_jsonable(equipment)


def deserialize_equipment(data: dict[str, Any]) -> Equipment:
    return Equipment(
        id=str(data["id"]),
        name=str(data["name"]),
        unique_id=str(data.get("unique_id") or ""),
        kind=EquipmentKind(data.get("kind") or "INSTRUMENT"),
        status=EquipmentStatus(data.get("status") or "IN_SERVICE"),
        manufacturer=str(data.get("manufacturer") or ""),
        model=str(data.get("model") or ""),
        serial_number=str(data.get("serial_number") or ""),
        location=str(data.get("location") or ""),
        intended_use=str(data.get("intended_use") or ""),
        operating_manual_ref=str(data.get("operating_manual_ref") or ""),
        seal_present=bool(data.get("seal_present")),
        seal_id=str(data.get("seal_id") or ""),
        calibration_due=parse_date(data.get("calibration_due")),
        next_maintenance_due=parse_date(data.get("next_maintenance_due")),
        calibration_interval_months=(
            int(data["calibration_interval_months"])
            if data.get("calibration_interval_months") not in (None, "")
            else None
        ),
        interval_method=str(data.get("interval_method") or ""),
        proposed_interval_months=(
            int(data["proposed_interval_months"])
            if data.get("proposed_interval_months") not in (None, "")
            else None
        ),
        drift_notes=str(data.get("drift_notes") or ""),
        created_at=parse_datetime(data.get("created_at")) or _now(),
        updated_at=parse_datetime(data.get("updated_at")) or _now(),
        calibrations=[
            CalibrationRecord(
                id=str(c.get("id") or ""),
                certificate_ref=str(c.get("certificate_ref") or ""),
                performed_on=parse_date(c.get("performed_on")),
                due_date=parse_date(c.get("due_date")),
                provider=str(c.get("provider") or ""),
                accreditation_number=str(c.get("accreditation_number") or ""),
                certificate_path=str(c.get("certificate_path") or ""),
                notes=str(c.get("notes") or ""),
                points=[
                    CalibrationPoint(
                        id=str(p.get("id") or ""),
                        nominal=str(p.get("nominal") or ""),
                        error=str(p.get("error") or ""),
                        expanded_uncertainty=str(p.get("expanded_uncertainty") or ""),
                        coverage_factor=float(p.get("coverage_factor") or 2.0),
                    )
                    for p in c.get("points") or []
                ],
            )
            for c in data.get("calibrations") or []
        ],
        confirmations=[
            MetrologicalConfirmation(
                id=str(c.get("id") or ""),
                method_ref=str(c.get("method_ref") or ""),
                intended_use=str(c.get("intended_use") or ""),
                mpe_limit=str(c.get("mpe_limit") or ""),
                measured_error=str(c.get("measured_error") or ""),
                uncertainty=str(c.get("uncertainty") or ""),
                decision_rule=str(c.get("decision_rule") or ""),
                result=ConfirmationResult(c.get("result") or "CONFORMING"),
                authorised_by=str(c.get("authorised_by") or ""),
                authorised_on=parse_date(c.get("authorised_on")),
                limitations_notes=str(c.get("limitations_notes") or ""),
                notes=str(c.get("notes") or ""),
            )
            for c in data.get("confirmations") or []
        ],
        traceability=[
            TraceabilityRecord(
                id=str(t.get("id") or ""),
                reference_standard=str(t.get("reference_standard") or ""),
                higher_body=str(t.get("higher_body") or ""),
                chain_summary=str(t.get("chain_summary") or ""),
                notes=str(t.get("notes") or ""),
            )
            for t in data.get("traceability") or []
        ],
        maintenance_events=[
            MaintenanceEvent(
                id=str(m.get("id") or ""),
                kind=MaintenanceKind(m.get("kind") or "PREVENTIVE"),
                event_date=parse_date(m.get("event_date")),
                description=str(m.get("description") or ""),
                performed_by=str(m.get("performed_by") or ""),
                outcome=str(m.get("outcome") or ""),
                post_check_required=bool(m.get("post_check_required")),
                notes=str(m.get("notes") or ""),
            )
            for m in data.get("maintenance_events") or []
        ],
        oos_events=[
            OutOfServiceEvent(
                id=str(o.get("id") or ""),
                reason=str(o.get("reason") or ""),
                isolated_on=parse_date(o.get("isolated_on")),
                label_applied=bool(o.get("label_applied")),
                software_blocked=bool(o.get("software_blocked")),
                impact_assessment=str(o.get("impact_assessment") or ""),
                returned_on=parse_date(o.get("returned_on")),
                impact_items=[
                    OosImpactItem(
                        id=str(i.get("id") or ""),
                        method_id=str(i.get("method_id") or ""),
                        method_code=str(i.get("method_code") or ""),
                        method_name=str(i.get("method_name") or ""),
                        instrument_id=str(i.get("instrument_id") or ""),
                        match_key=str(i.get("match_key") or ""),
                        review_status=ImpactReviewStatus(
                            i.get("review_status") or "PENDING"
                        ),
                        notes=str(i.get("notes") or ""),
                    )
                    for i in o.get("impact_items") or []
                ],
            )
            for o in data.get("oos_events") or []
        ],
    )


def collect_attachments(envelope: ExportEnvelope) -> dict[str, Path]:
    """Map ZIP-relative paths to local certificate files referenced by items."""
    found: dict[str, Path] = {}
    for item in envelope.items:
        for cal in item.get("calibrations") or []:
            stored = str(cal.get("certificate_path") or "").strip()
            if not stored:
                continue
            path = Path(stored)
            if not path.is_file():
                continue
            rel = f"{item.get('id', 'unknown')}/{path.name}"
            found[rel] = path
    return found


def export_payload(
    repository: EquipmentRepository, ids: list[str] | None = None
) -> ExportEnvelope:
    equipment_list = repository.list()
    if ids:
        id_set = set(ids)
        equipment_list = [e for e in equipment_list if e.id in id_set]
    audit_map: dict[str, list[dict[str, Any]]] = {}
    for equipment in equipment_list:
        audit_map[equipment.id] = [
            to_jsonable(event) for event in repository.list_audit_events(equipment.id)
        ]
    return make_envelope(
        app=APP,
        format_name=FORMAT,
        items=[serialize_equipment(e) for e in equipment_list],
        extras={"audit_events": audit_map},
    )


def preview_import(
    repository: EquipmentRepository, envelope: ExportEnvelope
) -> tuple[int, int]:
    validate_envelope(envelope.to_dict(), expected_app=APP, expected_format=FORMAT)
    new_count = update_count = 0
    for item in envelope.items:
        eid = str(item.get("id") or "")
        if eid and repository.get(eid) is not None:
            update_count += 1
        else:
            new_count += 1
    return new_count, update_count


def import_payload(
    repository: EquipmentRepository,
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
            equipment = deserialize_equipment(item)
            for cal in equipment.calibrations:
                if not cal.certificate_path:
                    continue
                name = Path(cal.certificate_path).name
                rel_candidates = [
                    f"{equipment.id}/{name}",
                    name,
                    cal.certificate_path.replace("\\", "/"),
                ]
                blob = None
                for rel in rel_candidates:
                    if rel in att:
                        blob = att[rel]
                        break
                    # also try suffix match
                if blob is None:
                    for key, value in att.items():
                        if key.endswith("/" + name) or key == name:
                            blob = value
                            break
                if blob is None:
                    continue
                dest_dir = root / equipment.id
                dest_dir.mkdir(parents=True, exist_ok=True)
                dest = dest_dir / name
                dest.write_bytes(blob)
                cal.certificate_path = dest.as_posix()

            if repository.get(equipment.id) is None:
                repository.add(equipment)
                report.created += 1
            else:
                repository.update(equipment)
                report.updated += 1
        except Exception as exc:  # noqa: BLE001
            report.skipped += 1
            report.errors.append(f"equipment {item.get('id')}: {exc}")

    audit_map = envelope.extras.get("audit_events") or {}
    if isinstance(audit_map, dict):
        for equipment_id, events in audit_map.items():
            if repository.get(str(equipment_id)) is None:
                continue
            for event_data in events or []:
                try:
                    repository.add_audit_event(
                        AuditEvent(
                            id=str(event_data.get("id") or ""),
                            equipment_id=str(event_data["equipment_id"]),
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
                    report.errors.append(f"audit {equipment_id}: {exc}")
    return report

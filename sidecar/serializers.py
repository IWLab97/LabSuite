"""Map between domain dataclasses and API DTOs."""

from __future__ import annotations

from datetime import datetime, timezone

from pymetro.domain.models import (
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
    MonitoringItem,
    OosImpactItem,
    OutOfServiceEvent,
    TraceabilityRecord,
)
from pymetro.domain.services import ConfirmationService, MonitoringService
from sidecar.dto import (
    AuditEventDto,
    CalibrationPointDto,
    CalibrationRecordDto,
    ConfirmationDto,
    EquipmentDto,
    EquipmentSummaryDto,
    MaintenanceEventDto,
    OosImpactItemDto,
    OutOfServiceEventDto,
    TraceabilityDto,
)


def _enum_val(value: object) -> str:
    return str(getattr(value, "value", value))


def monitoring_to_dicts(items: list[MonitoringItem]) -> list[dict]:
    return [
        {
            "source": item.source,
            "description": item.description,
            "due_date": item.due_date.isoformat() if item.due_date else None,
            "status": _enum_val(item.status),
        }
        for item in items
    ]


def equipment_to_summary(
    equipment: Equipment,
    monitoring: MonitoringService | None = None,
) -> EquipmentSummaryDto:
    mon = monitoring or MonitoringService()
    return EquipmentSummaryDto(
        id=equipment.id,
        name=equipment.name,
        unique_id=equipment.unique_id,
        kind=_enum_val(equipment.kind),
        status=_enum_val(equipment.status),
        location=equipment.location,
        calibration_due=equipment.calibration_due,
        next_maintenance_due=equipment.next_maintenance_due,
        monitor_status=_enum_val(mon.overall_status(equipment)),
    )


def equipment_to_dto(
    equipment: Equipment,
    monitoring: MonitoringService | None = None,
) -> EquipmentDto:
    mon = monitoring or MonitoringService()
    items = mon.evaluate(equipment)
    return EquipmentDto(
        id=equipment.id,
        name=equipment.name,
        unique_id=equipment.unique_id,
        kind=_enum_val(equipment.kind),
        status=_enum_val(equipment.status),
        manufacturer=equipment.manufacturer,
        model=equipment.model,
        serial_number=equipment.serial_number,
        location=equipment.location,
        intended_use=equipment.intended_use,
        operating_manual_ref=equipment.operating_manual_ref,
        seal_present=equipment.seal_present,
        seal_id=equipment.seal_id,
        calibration_due=equipment.calibration_due,
        next_maintenance_due=equipment.next_maintenance_due,
        calibration_interval_months=equipment.calibration_interval_months,
        interval_method=equipment.interval_method,
        proposed_interval_months=equipment.proposed_interval_months,
        drift_notes=equipment.drift_notes,
        created_at=equipment.created_at,
        updated_at=equipment.updated_at,
        calibrations=[
            CalibrationRecordDto(
                id=c.id,
                certificate_ref=c.certificate_ref,
                performed_on=c.performed_on,
                due_date=c.due_date,
                provider=c.provider,
                accreditation_number=c.accreditation_number,
                certificate_path=c.certificate_path,
                notes=c.notes,
                points=[
                    CalibrationPointDto(
                        id=p.id,
                        nominal=p.nominal,
                        error=p.error,
                        expanded_uncertainty=p.expanded_uncertainty,
                        coverage_factor=p.coverage_factor,
                    )
                    for p in c.points
                ],
            )
            for c in equipment.calibrations
        ],
        confirmations=[
            ConfirmationDto(
                id=c.id,
                method_ref=c.method_ref,
                intended_use=c.intended_use,
                mpe_limit=c.mpe_limit,
                measured_error=c.measured_error,
                uncertainty=c.uncertainty,
                decision_rule=c.decision_rule,
                result=_enum_val(c.result),
                authorised_by=c.authorised_by,
                authorised_on=c.authorised_on,
                limitations_notes=c.limitations_notes,
                notes=c.notes,
            )
            for c in equipment.confirmations
        ],
        traceability=[
            TraceabilityDto(
                id=t.id,
                reference_standard=t.reference_standard,
                higher_body=t.higher_body,
                chain_summary=t.chain_summary,
                notes=t.notes,
            )
            for t in equipment.traceability
        ],
        maintenance_events=[
            MaintenanceEventDto(
                id=m.id,
                kind=_enum_val(m.kind),
                event_date=m.event_date,
                description=m.description,
                performed_by=m.performed_by,
                outcome=m.outcome,
                post_check_required=m.post_check_required,
                notes=m.notes,
            )
            for m in equipment.maintenance_events
        ],
        oos_events=[
            OutOfServiceEventDto(
                id=o.id,
                reason=o.reason,
                isolated_on=o.isolated_on,
                label_applied=o.label_applied,
                software_blocked=o.software_blocked,
                impact_assessment=o.impact_assessment,
                returned_on=o.returned_on,
                impact_items=[
                    OosImpactItemDto(
                        id=i.id,
                        method_id=i.method_id,
                        method_code=i.method_code,
                        method_name=i.method_name,
                        instrument_id=i.instrument_id,
                        match_key=i.match_key,
                        review_status=_enum_val(i.review_status),
                        notes=i.notes,
                    )
                    for i in o.impact_items
                ],
            )
            for o in equipment.oos_events
        ],
        monitor_status=_enum_val(mon.overall_status(equipment)),
        monitoring=monitoring_to_dicts(items),
    )


def dto_to_equipment(dto: EquipmentDto) -> Equipment:
    return Equipment(
        id=dto.id or "",
        name=dto.name,
        unique_id=dto.unique_id,
        kind=EquipmentKind(dto.kind),
        status=EquipmentStatus(dto.status),
        manufacturer=dto.manufacturer,
        model=dto.model,
        serial_number=dto.serial_number,
        location=dto.location,
        intended_use=dto.intended_use,
        operating_manual_ref=dto.operating_manual_ref,
        seal_present=dto.seal_present,
        seal_id=dto.seal_id,
        calibration_due=dto.calibration_due,
        next_maintenance_due=dto.next_maintenance_due,
        calibration_interval_months=dto.calibration_interval_months,
        interval_method=dto.interval_method,
        proposed_interval_months=dto.proposed_interval_months,
        drift_notes=dto.drift_notes,
        created_at=dto.created_at or datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
        calibrations=[
            CalibrationRecord(
                id=c.id,
                certificate_ref=c.certificate_ref,
                performed_on=c.performed_on,
                due_date=c.due_date,
                provider=c.provider,
                accreditation_number=c.accreditation_number,
                certificate_path=c.certificate_path,
                notes=c.notes,
                points=[
                    CalibrationPoint(
                        id=p.id,
                        nominal=p.nominal,
                        error=p.error,
                        expanded_uncertainty=p.expanded_uncertainty,
                        coverage_factor=p.coverage_factor,
                    )
                    for p in c.points
                ],
            )
            for c in dto.calibrations
        ],
        confirmations=[
            MetrologicalConfirmation(
                id=c.id,
                method_ref=c.method_ref,
                intended_use=c.intended_use,
                mpe_limit=c.mpe_limit,
                measured_error=c.measured_error,
                uncertainty=c.uncertainty,
                decision_rule=c.decision_rule,
                result=ConfirmationResult(c.result),
                authorised_by=c.authorised_by,
                authorised_on=c.authorised_on,
                limitations_notes=c.limitations_notes,
                notes=c.notes,
            )
            for c in dto.confirmations
        ],
        traceability=[
            TraceabilityRecord(
                id=t.id,
                reference_standard=t.reference_standard,
                higher_body=t.higher_body,
                chain_summary=t.chain_summary,
                notes=t.notes,
            )
            for t in dto.traceability
        ],
        maintenance_events=[
            MaintenanceEvent(
                id=m.id,
                kind=MaintenanceKind(m.kind),
                event_date=m.event_date,
                description=m.description,
                performed_by=m.performed_by,
                outcome=m.outcome,
                post_check_required=m.post_check_required,
                notes=m.notes,
            )
            for m in dto.maintenance_events
        ],
        oos_events=[
            OutOfServiceEvent(
                id=o.id,
                reason=o.reason,
                isolated_on=o.isolated_on,
                label_applied=o.label_applied,
                software_blocked=o.software_blocked,
                impact_assessment=o.impact_assessment,
                returned_on=o.returned_on,
                impact_items=[
                    OosImpactItem(
                        id=i.id,
                        method_id=i.method_id,
                        method_code=i.method_code,
                        method_name=i.method_name,
                        instrument_id=i.instrument_id,
                        match_key=i.match_key,
                        review_status=ImpactReviewStatus(i.review_status),
                        notes=i.notes,
                    )
                    for i in o.impact_items
                ],
            )
            for o in dto.oos_events
        ],
    )


def audit_to_dto(event: AuditEvent) -> AuditEventDto:
    return AuditEventDto(
        id=event.id,
        equipment_id=event.equipment_id,
        username=event.username,
        action_type=_enum_val(event.action_type),
        detail=event.detail,
        timestamp=event.timestamp,
    )


def evaluate_confirmation_result(
    mpe_limit: str,
    measured_error: str,
    uncertainty: str,
    decision_rule: str,
    result: str,
) -> str:
    conf = MetrologicalConfirmation(
        mpe_limit=mpe_limit,
        measured_error=measured_error,
        uncertainty=uncertainty,
        decision_rule=decision_rule,
        result=ConfirmationResult(result),
    )
    return _enum_val(ConfirmationService().apply_evaluation(conf).result)

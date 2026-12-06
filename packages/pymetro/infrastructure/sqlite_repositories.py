"""SQLite repository for Equipment aggregates."""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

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
from pymetro.infrastructure.models_orm import (
    AuditEventRow,
    CalibrationPointRow,
    CalibrationRow,
    ConfirmationRow,
    EquipmentRow,
    MaintenanceEventRow,
    OosImpactItemRow,
    OutOfServiceEventRow,
    TraceabilityRow,
)

_EQUIPMENT_LOAD = (
    selectinload(EquipmentRow.calibrations).selectinload(CalibrationRow.points),
    selectinload(EquipmentRow.confirmations),
    selectinload(EquipmentRow.traceability_records),
    selectinload(EquipmentRow.maintenance_events),
    selectinload(EquipmentRow.oos_events).selectinload(OutOfServiceEventRow.impact_items),
)


class SqliteEquipmentRepository:
    def __init__(self, session_factory: Callable[[], Session]) -> None:
        self._session_factory = session_factory

    def add(self, equipment: Equipment) -> Equipment:
        with self._session_factory() as session:
            session.add(self._to_row(equipment))
            session.commit()
            return self._load(session, equipment.id)

    def get(self, equipment_id: str) -> Equipment | None:
        with self._session_factory() as session:
            row = session.scalars(
                select(EquipmentRow)
                .options(*_EQUIPMENT_LOAD)
                .where(EquipmentRow.id == equipment_id)
            ).first()
            return self._to_domain(row) if row is not None else None

    def list(self) -> list[Equipment]:
        with self._session_factory() as session:
            rows = session.scalars(
                select(EquipmentRow).options(*_EQUIPMENT_LOAD).order_by(EquipmentRow.name)
            ).all()
            return [self._to_domain(row) for row in rows]

    def update(self, equipment: Equipment) -> Equipment:
        with self._session_factory() as session:
            existing = session.scalars(
                select(EquipmentRow)
                .options(*_EQUIPMENT_LOAD)
                .where(EquipmentRow.id == equipment.id)
            ).first()
            if existing is None:
                raise KeyError(f"Equipment not found: {equipment.id}")
            equipment.updated_at = datetime.now(timezone.utc)
            self._apply(existing, equipment)
            session.commit()
            return self._load(session, equipment.id)

    def delete(self, equipment_id: str) -> None:
        with self._session_factory() as session:
            row = session.get(EquipmentRow, equipment_id)
            if row is None:
                return
            session.delete(row)
            session.commit()

    def add_audit_event(self, event: AuditEvent) -> AuditEvent:
        with self._session_factory() as session:
            row = AuditEventRow(
                id=event.id,
                equipment_id=event.equipment_id,
                timestamp=event.timestamp,
                username=event.username,
                action_type=event.action_type.value,
                detail=event.detail,
            )
            session.add(row)
            session.commit()
            return AuditEvent(
                id=row.id,
                equipment_id=row.equipment_id,
                timestamp=row.timestamp,
                username=row.username,
                action_type=AuditActionType(row.action_type),
                detail=row.detail,
            )

    def list_audit_events(self, equipment_id: str) -> list[AuditEvent]:
        with self._session_factory() as session:
            rows = session.scalars(
                select(AuditEventRow)
                .where(AuditEventRow.equipment_id == equipment_id)
                .order_by(AuditEventRow.timestamp.desc())
            ).all()
            return [
                AuditEvent(
                    id=row.id,
                    equipment_id=row.equipment_id,
                    timestamp=row.timestamp,
                    username=row.username,
                    action_type=AuditActionType(row.action_type or "UPDATE"),
                    detail=row.detail,
                )
                for row in rows
            ]

    def _load(self, session: Session, equipment_id: str) -> Equipment:
        row = session.scalars(
            select(EquipmentRow)
            .options(*_EQUIPMENT_LOAD)
            .where(EquipmentRow.id == equipment_id)
        ).first()
        if row is None:
            raise KeyError(f"Equipment not found: {equipment_id}")
        return self._to_domain(row)

    def _to_row(self, equipment: Equipment) -> EquipmentRow:
        row = EquipmentRow(
            id=equipment.id,
            name=equipment.name,
            unique_id=equipment.unique_id,
            kind=equipment.kind.value,
            status=equipment.status.value,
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
        )
        self._sync_children(row, equipment)
        return row

    def _apply(self, row: EquipmentRow, equipment: Equipment) -> None:
        row.name = equipment.name
        row.unique_id = equipment.unique_id
        row.kind = equipment.kind.value
        row.status = equipment.status.value
        row.manufacturer = equipment.manufacturer
        row.model = equipment.model
        row.serial_number = equipment.serial_number
        row.location = equipment.location
        row.intended_use = equipment.intended_use
        row.operating_manual_ref = equipment.operating_manual_ref
        row.seal_present = equipment.seal_present
        row.seal_id = equipment.seal_id
        row.calibration_due = equipment.calibration_due
        row.next_maintenance_due = equipment.next_maintenance_due
        row.calibration_interval_months = equipment.calibration_interval_months
        row.interval_method = equipment.interval_method
        row.proposed_interval_months = equipment.proposed_interval_months
        row.drift_notes = equipment.drift_notes
        row.updated_at = equipment.updated_at
        self._sync_children(row, equipment)

    def _sync_children(self, row: EquipmentRow, equipment: Equipment) -> None:
        row.calibrations = [
            CalibrationRow(
                id=item.id,
                equipment_id=equipment.id,
                certificate_ref=item.certificate_ref,
                performed_on=item.performed_on,
                due_date=item.due_date,
                provider=item.provider,
                accreditation_number=item.accreditation_number,
                certificate_path=item.certificate_path,
                notes=item.notes,
                points=[
                    CalibrationPointRow(
                        id=point.id,
                        calibration_id=item.id,
                        nominal=point.nominal,
                        error=point.error,
                        expanded_uncertainty=point.expanded_uncertainty,
                        coverage_factor=point.coverage_factor,
                    )
                    for point in item.points
                ],
            )
            for item in equipment.calibrations
        ]
        row.confirmations = [
            ConfirmationRow(
                id=item.id,
                equipment_id=equipment.id,
                method_ref=item.method_ref,
                intended_use=item.intended_use,
                mpe_limit=item.mpe_limit,
                measured_error=item.measured_error,
                uncertainty=item.uncertainty,
                decision_rule=item.decision_rule,
                result=item.result.value,
                authorised_by=item.authorised_by,
                authorised_on=item.authorised_on,
                limitations_notes=item.limitations_notes,
                notes=item.notes,
            )
            for item in equipment.confirmations
        ]
        row.traceability_records = [
            TraceabilityRow(
                id=item.id,
                equipment_id=equipment.id,
                reference_standard=item.reference_standard,
                higher_body=item.higher_body,
                chain_summary=item.chain_summary,
                notes=item.notes,
            )
            for item in equipment.traceability
        ]
        row.maintenance_events = [
            MaintenanceEventRow(
                id=item.id,
                equipment_id=equipment.id,
                kind=item.kind.value,
                event_date=item.event_date,
                description=item.description,
                performed_by=item.performed_by,
                outcome=item.outcome,
                post_check_required=item.post_check_required,
                notes=item.notes,
            )
            for item in equipment.maintenance_events
        ]
        row.oos_events = []
        for item in equipment.oos_events:
            oos_row = OutOfServiceEventRow(
                id=item.id,
                equipment_id=equipment.id,
                reason=item.reason,
                isolated_on=item.isolated_on,
                label_applied=item.label_applied,
                software_blocked=item.software_blocked,
                impact_assessment=item.impact_assessment,
                returned_on=item.returned_on,
            )
            oos_row.impact_items = [
                OosImpactItemRow(
                    id=impact.id,
                    oos_event_id=item.id,
                    method_id=impact.method_id,
                    method_code=impact.method_code,
                    method_name=impact.method_name,
                    instrument_id=impact.instrument_id,
                    match_key=impact.match_key,
                    review_status=impact.review_status.value,
                    notes=impact.notes,
                )
                for impact in item.impact_items
            ]
            row.oos_events.append(oos_row)

    def _to_domain(self, row: EquipmentRow) -> Equipment:
        return Equipment(
            id=row.id,
            name=row.name,
            unique_id=row.unique_id,
            kind=EquipmentKind(row.kind),
            status=EquipmentStatus(row.status),
            manufacturer=row.manufacturer,
            model=row.model,
            serial_number=row.serial_number,
            location=row.location,
            intended_use=row.intended_use,
            operating_manual_ref=row.operating_manual_ref,
            seal_present=row.seal_present,
            seal_id=row.seal_id,
            calibration_due=row.calibration_due,
            next_maintenance_due=row.next_maintenance_due,
            calibration_interval_months=getattr(
                row, "calibration_interval_months", None
            ),
            interval_method=getattr(row, "interval_method", "") or "",
            proposed_interval_months=getattr(row, "proposed_interval_months", None),
            drift_notes=getattr(row, "drift_notes", "") or "",
            created_at=row.created_at,
            updated_at=row.updated_at,
            calibrations=[
                CalibrationRecord(
                    id=item.id,
                    certificate_ref=item.certificate_ref,
                    performed_on=item.performed_on,
                    due_date=item.due_date,
                    provider=item.provider,
                    accreditation_number=item.accreditation_number,
                    certificate_path=item.certificate_path,
                    notes=item.notes,
                    points=[
                        CalibrationPoint(
                            id=point.id,
                            nominal=point.nominal,
                            error=point.error,
                            expanded_uncertainty=point.expanded_uncertainty,
                            coverage_factor=point.coverage_factor,
                        )
                        for point in item.points
                    ],
                )
                for item in row.calibrations
            ],
            confirmations=[
                MetrologicalConfirmation(
                    id=item.id,
                    method_ref=item.method_ref,
                    intended_use=item.intended_use,
                    mpe_limit=item.mpe_limit,
                    measured_error=item.measured_error,
                    uncertainty=item.uncertainty,
                    decision_rule=item.decision_rule,
                    result=ConfirmationResult(item.result),
                    authorised_by=item.authorised_by,
                    authorised_on=item.authorised_on,
                    limitations_notes=item.limitations_notes,
                    notes=item.notes,
                )
                for item in row.confirmations
            ],
            traceability=[
                TraceabilityRecord(
                    id=item.id,
                    reference_standard=item.reference_standard,
                    higher_body=item.higher_body,
                    chain_summary=item.chain_summary,
                    notes=item.notes,
                )
                for item in row.traceability_records
            ],
            maintenance_events=[
                MaintenanceEvent(
                    id=item.id,
                    kind=MaintenanceKind(item.kind),
                    event_date=item.event_date,
                    description=item.description,
                    performed_by=item.performed_by,
                    outcome=item.outcome,
                    post_check_required=item.post_check_required,
                    notes=item.notes,
                )
                for item in row.maintenance_events
            ],
            oos_events=[
                OutOfServiceEvent(
                    id=item.id,
                    reason=item.reason,
                    isolated_on=item.isolated_on,
                    label_applied=item.label_applied,
                    software_blocked=item.software_blocked,
                    impact_assessment=item.impact_assessment,
                    returned_on=item.returned_on,
                    impact_items=[
                        OosImpactItem(
                            id=impact.id,
                            method_id=impact.method_id,
                            method_code=impact.method_code,
                            method_name=impact.method_name,
                            instrument_id=impact.instrument_id,
                            match_key=impact.match_key,
                            review_status=ImpactReviewStatus(
                                impact.review_status or "PENDING"
                            ),
                            notes=impact.notes,
                        )
                        for impact in item.impact_items
                    ],
                )
                for item in row.oos_events
            ],
        )

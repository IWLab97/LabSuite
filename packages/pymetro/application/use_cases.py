"""Application use cases — orchestration without UI or ORM details."""

from __future__ import annotations

import getpass
from datetime import datetime, timezone
from pathlib import Path

from pymetro.domain.models import (
    AuditActionType,
    AuditEvent,
    Equipment,
    EquipmentKind,
    EquipmentStatus,
)
from pymetro.domain.exporters import EquipmentPdfExporter
from pymetro.domain.repositories import EquipmentRepository
from pymetro.domain.services import MonitoringService

_SCALAR_FIELDS = (
    "name",
    "unique_id",
    "kind",
    "status",
    "manufacturer",
    "model",
    "serial_number",
    "location",
    "intended_use",
    "operating_manual_ref",
    "seal_present",
    "seal_id",
    "calibration_due",
    "next_maintenance_due",
    "calibration_interval_months",
    "interval_method",
    "proposed_interval_months",
    "drift_notes",
)


def _field_value(equipment: Equipment, name: str) -> str:
    value = getattr(equipment, name)
    if hasattr(value, "value"):
        return str(value.value)
    return str(value) if value is not None else ""


def _diff_scalars(before: Equipment, after: Equipment) -> list[str]:
    changes: list[str] = []
    for name in _SCALAR_FIELDS:
        old = _field_value(before, name)
        new = _field_value(after, name)
        if old != new:
            changes.append(f"{name}: {old!r} → {new!r}")
    return changes


class ListEquipmentUseCase:
    def __init__(self, repository: EquipmentRepository) -> None:
        self._repository = repository

    def execute(self) -> list[Equipment]:
        return self._repository.list()


class GetEquipmentUseCase:
    def __init__(self, repository: EquipmentRepository) -> None:
        self._repository = repository

    def execute(self, equipment_id: str) -> Equipment:
        equipment = self._repository.get(equipment_id)
        if equipment is None:
            raise KeyError(f"Equipment not found: {equipment_id}")
        return equipment


class CreateEquipmentUseCase:
    def __init__(self, repository: EquipmentRepository) -> None:
        self._repository = repository

    def execute(
        self,
        name: str,
        kind: EquipmentKind | str = EquipmentKind.INSTRUMENT,
        unique_id: str = "",
    ) -> Equipment:
        cleaned_name = name.strip()
        if not cleaned_name:
            raise ValueError("Equipment name must not be empty")

        resolved_kind = (
            kind if isinstance(kind, EquipmentKind) else EquipmentKind(kind)
        )
        equipment = Equipment(
            name=cleaned_name,
            unique_id=unique_id.strip(),
            kind=resolved_kind,
            status=EquipmentStatus.IN_SERVICE,
            updated_at=datetime.now(timezone.utc),
        )
        created = self._repository.add(equipment)
        self._repository.add_audit_event(
            AuditEvent(
                equipment_id=created.id,
                username=getpass.getuser(),
                action_type=AuditActionType.CREATE,
                detail=f"Created equipment “{created.name}”",
            )
        )
        return created


class SaveEquipmentUseCase:
    def __init__(
        self,
        repository: EquipmentRepository,
        monitoring: MonitoringService | None = None,
    ) -> None:
        self._repository = repository
        self._monitoring = monitoring or MonitoringService()

    def execute(self, equipment: Equipment) -> Equipment:
        cleaned_name = equipment.name.strip()
        if not cleaned_name:
            raise ValueError("Equipment name must not be empty")
        equipment.name = cleaned_name
        equipment.sync_calibration_due_from_records()

        previous = self._repository.get(equipment.id)
        previous_status = previous.status if previous is not None else None

        guard_detail = self._monitoring.apply_overdue_oos_guard(equipment)
        saved = self._repository.update(equipment)

        user = getpass.getuser()
        if previous is not None:
            changes = _diff_scalars(previous, saved)
            if changes:
                self._repository.add_audit_event(
                    AuditEvent(
                        equipment_id=saved.id,
                        username=user,
                        action_type=AuditActionType.UPDATE,
                        detail="; ".join(changes),
                    )
                )
            else:
                self._repository.add_audit_event(
                    AuditEvent(
                        equipment_id=saved.id,
                        username=user,
                        action_type=AuditActionType.UPDATE,
                        detail=(
                            f"Saved equipment “{saved.name}” "
                            f"(collections / child records updated)"
                        ),
                    )
                )
        else:
            self._repository.add_audit_event(
                AuditEvent(
                    equipment_id=saved.id,
                    username=user,
                    action_type=AuditActionType.UPDATE,
                    detail=f"Saved equipment “{saved.name}”",
                )
            )

        if guard_detail:
            self._repository.add_audit_event(
                AuditEvent(
                    equipment_id=saved.id,
                    username=user,
                    action_type=AuditActionType.OOS,
                    detail=guard_detail,
                )
            )
        elif previous_status is not None and previous_status is not saved.status:
            self._repository.add_audit_event(
                AuditEvent(
                    equipment_id=saved.id,
                    username=user,
                    action_type=AuditActionType.STATUS,
                    detail=f"Status {previous_status.value} → {saved.status.value}",
                )
            )
        return saved


class DeleteEquipmentUseCase:
    def __init__(self, repository: EquipmentRepository) -> None:
        self._repository = repository

    def execute(self, equipment_id: str) -> None:
        self._repository.delete(equipment_id)


class ListAuditEventsUseCase:
    def __init__(self, repository: EquipmentRepository) -> None:
        self._repository = repository

    def execute(self, equipment_id: str) -> list[AuditEvent]:
        return self._repository.list_audit_events(equipment_id)


class ExportEquipmentDossierUseCase:
    def __init__(
        self,
        repository: EquipmentRepository,
        pdf_exporter: EquipmentPdfExporter,
    ) -> None:
        self._repository = repository
        self._pdf_exporter = pdf_exporter

    def execute(self, equipment_id: str, path: Path | str) -> Path:
        equipment = self._repository.get(equipment_id)
        if equipment is None:
            raise KeyError(f"Equipment not found: {equipment_id}")
        events = self._repository.list_audit_events(equipment_id)
        return self._pdf_exporter.export(equipment, path, audit_events=events)

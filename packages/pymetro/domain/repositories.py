"""Repository protocols (ports) for persistence."""

from __future__ import annotations

from typing import Protocol

from pymetro.domain.models import AuditEvent, Equipment


class EquipmentRepository(Protocol):
    def add(self, equipment: Equipment) -> Equipment:
        """Persist a new equipment record and return it."""

    def get(self, equipment_id: str) -> Equipment | None:
        """Return equipment by id, or None if missing."""

    def list(self) -> list[Equipment]:
        """Return all equipment records."""

    def update(self, equipment: Equipment) -> Equipment:
        """Persist changes to an existing equipment record."""

    def delete(self, equipment_id: str) -> None:
        """Remove equipment by id."""

    def add_audit_event(self, event: AuditEvent) -> AuditEvent:
        """Persist an audit trail event."""

    def list_audit_events(self, equipment_id: str) -> list[AuditEvent]:
        """Return audit events for equipment, newest first."""

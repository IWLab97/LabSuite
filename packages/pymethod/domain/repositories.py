"""Repository protocols (ports) for persistence."""

from __future__ import annotations

from typing import Protocol

from pymethod.domain.models import AuditEvent, Method


class MethodRepository(Protocol):
    def add(self, method: Method) -> Method:
        """Persist a new method and return it."""

    def get(self, method_id: str) -> Method | None:
        """Return a method by id, or None if missing."""

    def list(self) -> list[Method]:
        """Return all methods."""

    def update(self, method: Method) -> Method:
        """Persist changes to an existing method."""

    def delete(self, method_id: str) -> None:
        """Remove a method by id."""

    def add_audit_event(self, event: AuditEvent) -> AuditEvent:
        """Persist an audit trail event."""

    def list_audit_events(self, method_id: str) -> list[AuditEvent]:
        """Return audit events for a method, newest first."""

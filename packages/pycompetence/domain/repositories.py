"""Repository protocols (ports) for persistence."""

from __future__ import annotations

from typing import Protocol

from pycompetence.domain.models import AuditEvent, Person


class PersonRepository(Protocol):
    def add(self, person: Person) -> Person:
        """Persist a new person and return it."""

    def get(self, person_id: str) -> Person | None:
        """Return person by id, or None if missing."""

    def list(self) -> list[Person]:
        """Return all persons."""

    def update(self, person: Person) -> Person:
        """Persist changes to an existing person."""

    def delete(self, person_id: str) -> None:
        """Remove person by id."""

    def add_audit_event(self, event: AuditEvent) -> AuditEvent:
        """Persist an audit trail event."""

    def list_audit_events(self, person_id: str) -> list[AuditEvent]:
        """Return audit events for person, newest first."""

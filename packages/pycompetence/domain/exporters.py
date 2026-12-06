"""Export ports for personnel dossiers."""

from __future__ import annotations

from pathlib import Path
from typing import Protocol

from pycompetence.domain.models import AuditEvent, Person


class PersonPdfExporter(Protocol):
    def export(
        self,
        person: Person,
        path: Path | str,
        *,
        audit_events: list[AuditEvent] | None = None,
    ) -> Path:
        """Write a PDF dossier for the person."""

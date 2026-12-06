"""Adapters wrapping concrete PDF export functions."""

from __future__ import annotations

from pathlib import Path

from pycompetence.domain.models import AuditEvent, Person
from pycompetence.infrastructure.pdf_export import export_person_to_pdf


class PdfPersonExporter:
    def export(
        self,
        person: Person,
        path: Path | str,
        *,
        audit_events: list[AuditEvent] | None = None,
    ) -> Path:
        return export_person_to_pdf(person, path, audit_events=audit_events)

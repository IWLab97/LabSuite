"""Adapters wrapping concrete PDF export functions."""

from __future__ import annotations

from pathlib import Path

from pymethod.domain.models import AuditEvent, Method
from pymethod.infrastructure.pdf_export import export_method_to_pdf


class PdfMethodExporter:
    def export(
        self,
        method: Method,
        path: Path | str,
        *,
        audit_events: list[AuditEvent] | None = None,
    ) -> Path:
        return export_method_to_pdf(method, path, audit_events=audit_events)

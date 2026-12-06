"""Adapters wrapping concrete PDF export functions."""

from __future__ import annotations

from pathlib import Path

from pyqms.domain.models import AuditEvent, DueItem, QmsSnapshot
from pyqms.infrastructure.pdf_export import export_qms_overview_to_pdf


class PdfQmsOverviewExporter:
    def export(
        self,
        snapshot: QmsSnapshot,
        path: Path | str,
        *,
        due_items: list[DueItem] | None = None,
        audit_events: list[AuditEvent] | None = None,
    ) -> Path:
        return export_qms_overview_to_pdf(
            snapshot,
            path,
            due_items=due_items,
            audit_events=audit_events,
        )

"""Export ports for QMS overview dossiers."""

from __future__ import annotations

from pathlib import Path
from typing import Protocol

from pyqms.domain.models import AuditEvent, DueItem, QmsSnapshot


class QmsOverviewPdfExporter(Protocol):
    def export(
        self,
        snapshot: QmsSnapshot,
        path: Path | str,
        *,
        due_items: list[DueItem] | None = None,
        audit_events: list[AuditEvent] | None = None,
    ) -> Path:
        """Write a PDF overview for the QMS snapshot."""

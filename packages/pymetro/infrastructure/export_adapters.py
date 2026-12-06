"""Adapters wrapping concrete PDF export functions."""

from __future__ import annotations

from pathlib import Path

from pymetro.domain.models import AuditEvent, Equipment
from pymetro.infrastructure.pdf_export import export_equipment_to_pdf


class PdfEquipmentExporter:
    def export(
        self,
        equipment: Equipment,
        path: Path | str,
        *,
        audit_events: list[AuditEvent] | None = None,
    ) -> Path:
        return export_equipment_to_pdf(equipment, path, audit_events=audit_events)

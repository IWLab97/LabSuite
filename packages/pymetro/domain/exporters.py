"""Export ports for equipment dossiers."""

from __future__ import annotations

from pathlib import Path
from typing import Protocol

from pymetro.domain.models import AuditEvent, Equipment


class EquipmentPdfExporter(Protocol):
    def export(
        self,
        equipment: Equipment,
        path: Path | str,
        *,
        audit_events: list[AuditEvent] | None = None,
    ) -> Path:
        """Write a PDF dossier for the equipment."""

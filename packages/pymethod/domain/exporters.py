"""Export ports for method dossiers."""

from __future__ import annotations

from pathlib import Path
from typing import Protocol

from pymethod.domain.models import AuditEvent, Method


class MethodPdfExporter(Protocol):
    def export(
        self,
        method: Method,
        path: Path | str,
        *,
        audit_events: list[AuditEvent] | None = None,
    ) -> Path:
        """Write a PDF dossier for the method."""

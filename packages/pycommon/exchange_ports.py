"""Ports for package JSON/ZIP exchange (import/export)."""

from __future__ import annotations

from pathlib import Path
from typing import Protocol

from pycommon.exchange import ExportEnvelope, ImportReport


class PackageExchangePort(Protocol):
    @property
    def app_key(self) -> str:
        """Application key used in export menus and paths."""

    @property
    def expected_format(self) -> str | frozenset[str] | set[str]:
        """Envelope format identifier (or accepted set for import)."""

    def export_payload(self, ids: list[str] | None = None) -> ExportEnvelope:
        """Build an export envelope for the selected ids (or all)."""

    def collect_attachments(self, envelope: ExportEnvelope) -> dict[str, Path]:
        """Map attachment keys to filesystem paths for ZIP packing."""

    def preview_import(self, envelope: ExportEnvelope) -> tuple[int, int]:
        """Return (new_count, update_count) for a dry-run import."""

    def import_payload(
        self,
        envelope: ExportEnvelope,
        attachments: dict[str, bytes] | None = None,
    ) -> ImportReport:
        """Apply an import envelope and return the report."""

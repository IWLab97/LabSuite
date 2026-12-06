"""Application facade for package import/export."""

from __future__ import annotations

from pathlib import Path

from pycommon.exchange import ExportEnvelope, ImportReport
from pycommon.exchange_ports import PackageExchangePort


class PackageExchangeUseCase:
    def __init__(self, port: PackageExchangePort) -> None:
        self._port = port

    @property
    def app_key(self) -> str:
        return self._port.app_key

    @property
    def expected_format(self) -> str:
        return self._port.expected_format

    def export_payload(self, ids: list[str] | None = None) -> ExportEnvelope:
        return self._port.export_payload(ids)

    def collect_attachments(self, envelope: ExportEnvelope) -> dict[str, Path]:
        return self._port.collect_attachments(envelope)

    def preview_import(self, envelope: ExportEnvelope) -> tuple[int, int]:
        return self._port.preview_import(envelope)

    def import_payload(
        self,
        envelope: ExportEnvelope,
        attachments: dict[str, bytes] | None = None,
    ) -> ImportReport:
        return self._port.import_payload(envelope, attachments)

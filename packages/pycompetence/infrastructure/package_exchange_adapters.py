"""Adapters wrapping package exchange functions."""

from __future__ import annotations

from pathlib import Path

from pycommon.exchange import ExportEnvelope, ImportReport
from pycompetence.domain.repositories import PersonRepository
from pycompetence.infrastructure import exchange


class SqlitePackageExchange:
    def __init__(self, repository: PersonRepository) -> None:
        self._repository = repository

    @property
    def app_key(self) -> str:
        return exchange.APP

    @property
    def expected_format(self) -> str:
        return exchange.FORMAT

    def export_payload(self, ids: list[str] | None = None) -> ExportEnvelope:
        return exchange.export_payload(self._repository, ids)

    def collect_attachments(self, envelope: ExportEnvelope) -> dict[str, Path]:
        return exchange.collect_attachments(envelope)

    def preview_import(self, envelope: ExportEnvelope) -> tuple[int, int]:
        return exchange.preview_import(self._repository, envelope)

    def import_payload(
        self,
        envelope: ExportEnvelope,
        attachments: dict[str, bytes] | None = None,
    ) -> ImportReport:
        return exchange.import_payload(
            self._repository, envelope, attachments or {}
        )

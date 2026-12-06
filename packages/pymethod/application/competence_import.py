"""Use case for importing PyCompetence authorisation projections."""

from __future__ import annotations

from typing import Protocol

from pycommon.exchange import ExportEnvelope, ImportReport


class CompetenceImporter(Protocol):
    def import_envelope(self, envelope: ExportEnvelope) -> ImportReport:
        """Apply competence projections from an envelope."""


class ImportCompetencesUseCase:
    def __init__(self, importer: CompetenceImporter) -> None:
        self._importer = importer

    def execute(self, envelope: ExportEnvelope) -> ImportReport:
        return self._importer.import_envelope(envelope)

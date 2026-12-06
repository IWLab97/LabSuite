"""Adapter for PyCompetence projection import into methods."""

from __future__ import annotations

from pycommon.exchange import ExportEnvelope, ImportReport
from pymethod.domain.repositories import MethodRepository
from pymethod.infrastructure.competence_import import import_competence_envelope


class SqliteCompetenceImporter:
    def __init__(self, repository: MethodRepository) -> None:
        self._repository = repository

    def import_envelope(self, envelope: ExportEnvelope) -> ImportReport:
        return import_competence_envelope(self._repository, envelope)

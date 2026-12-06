"""Adapter for PyMethod impact discovery on OOS events."""

from __future__ import annotations

from pathlib import Path

from pymetro.domain.models import Equipment, OutOfServiceEvent
from pymetro.infrastructure.method_impact import attach_discovered_impacts


class SqliteMethodImpactDiscoverer:
    def __init__(self, *, db_path: Path | str | None = None) -> None:
        self._db_path = db_path

    def attach(self, event: OutOfServiceEvent, equipment: Equipment) -> None:
        attach_discovered_impacts(event, equipment, db_path=self._db_path)

"""File-based integration events (JSONL). No in-process bus."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4

from pycommon.paths import ensure_data_layout, events_dir
from pycommon.refs import EntityRef


def _utc_stamp() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


@dataclass(slots=True)
class IntegrationEvent:
    event_type: str
    source_app: str
    entity: EntityRef
    payload: dict[str, Any] = field(default_factory=dict)
    occurred_at: str = field(default_factory=_utc_stamp)
    id: str = field(default_factory=lambda: str(uuid4()))

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "event_type": self.event_type,
            "source_app": self.source_app,
            "entity": self.entity.to_dict(),
            "payload": dict(self.payload),
            "occurred_at": self.occurred_at,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> IntegrationEvent:
        entity_data = data.get("entity") or {}
        if not isinstance(entity_data, dict):
            entity_data = {}
        return cls(
            id=str(data.get("id") or str(uuid4())),
            event_type=str(data.get("event_type") or ""),
            source_app=str(data.get("source_app") or ""),
            entity=EntityRef.from_dict(entity_data),
            payload=dict(data.get("payload") or {}),
            occurred_at=str(data.get("occurred_at") or _utc_stamp()),
        )


class EventLog:
    """Append-only JSONL log under ``data/events/{app}.jsonl``."""

    def __init__(self, root: Path | None = None) -> None:
        self._root = root

    def _dir(self) -> Path:
        if self._root is not None:
            path = Path(self._root)
            path.mkdir(parents=True, exist_ok=True)
            return path
        ensure_data_layout()
        return events_dir()

    def path_for(self, app: str) -> Path:
        safe = app.strip() or "unknown"
        return self._dir() / f"{safe}.jsonl"

    def append(self, event: IntegrationEvent) -> Path:
        path = self.path_for(event.source_app)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(event.to_dict(), ensure_ascii=False) + "\n")
        return path

    def list_since(
        self,
        app: str,
        *,
        since: str | None = None,
    ) -> list[IntegrationEvent]:
        path = self.path_for(app)
        if not path.is_file():
            return []
        events: list[IntegrationEvent] = []
        with path.open("r", encoding="utf-8") as handle:
            for line in handle:
                line = line.strip()
                if not line:
                    continue
                try:
                    data = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if not isinstance(data, dict):
                    continue
                event = IntegrationEvent.from_dict(data)
                if since is not None and event.occurred_at <= since:
                    continue
                events.append(event)
        return events

"""Cross-app entity pointers (no shared domain database)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True, slots=True)
class EntityRef:
    """Typed soft pointer to a row owned by another (or the same) app."""

    app: str
    entity_type: str
    entity_id: str
    label: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "app": self.app,
            "entity_type": self.entity_type,
            "entity_id": self.entity_id,
            "label": self.label,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> EntityRef:
        return cls(
            app=str(data.get("app") or ""),
            entity_type=str(data.get("entity_type") or ""),
            entity_id=str(data.get("entity_id") or ""),
            label=str(data.get("label") or ""),
        )

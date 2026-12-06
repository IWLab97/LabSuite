"""Suite identity value objects."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from uuid import uuid4


class SuiteRole(str, Enum):
    SUPERUSER = "SUPERUSER"
    RESPONSABILE_QUALITA = "RESPONSABILE_QUALITA"
    RESPONSABILE_TECNICO = "RESPONSABILE_TECNICO"
    TECNICO = "TECNICO"


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


@dataclass(slots=True)
class User:
    username: str
    password_hash: str
    salt: str
    display_name: str = ""
    active: bool = True
    roles: list[SuiteRole] = field(default_factory=list)
    id: str = field(default_factory=lambda: str(uuid4()))
    created_at: datetime = field(default_factory=_utc_now)
    updated_at: datetime = field(default_factory=_utc_now)

    def has_role(self, role: SuiteRole) -> bool:
        return role in self.roles

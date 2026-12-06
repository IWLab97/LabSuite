"""Current suite identity session (file + environment for child processes)."""

from __future__ import annotations

import getpass
import json
import os
from dataclasses import dataclass, field
from pathlib import Path

from pycommon.identity.models import SuiteRole
from pycommon.paths import databases_dir, ensure_data_layout

ENV_USER = "PYSUITE_USER"
ENV_ROLES = "PYSUITE_ROLES"
SESSION_FILENAME = "pysuite_session.json"


@dataclass(slots=True)
class IdentitySession:
    username: str
    display_name: str = ""
    roles: list[SuiteRole] = field(default_factory=list)

    def role_values(self) -> list[str]:
        return [role.value for role in self.roles]


def session_path() -> Path:
    ensure_data_layout()
    return databases_dir() / SESSION_FILENAME


def write_session(session: IdentitySession) -> Path:
    path = session_path()
    payload = {
        "username": session.username,
        "display_name": session.display_name,
        "roles": session.role_values(),
    }
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return path


def clear_session() -> None:
    path = session_path()
    if path.is_file():
        path.unlink()


def _from_env() -> IdentitySession | None:
    username = (os.environ.get(ENV_USER) or "").strip()
    if not username:
        return None
    raw_roles = (os.environ.get(ENV_ROLES) or "").strip()
    roles: list[SuiteRole] = []
    if raw_roles:
        for part in raw_roles.split(","):
            token = part.strip()
            if not token:
                continue
            try:
                roles.append(SuiteRole(token))
            except ValueError:
                continue
    return IdentitySession(username=username, roles=roles)


def _from_file() -> IdentitySession | None:
    path = session_path()
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    username = str(data.get("username") or "").strip()
    if not username:
        return None
    roles: list[SuiteRole] = []
    for item in data.get("roles") or []:
        try:
            roles.append(SuiteRole(str(item)))
        except ValueError:
            continue
    return IdentitySession(
        username=username,
        display_name=str(data.get("display_name") or ""),
        roles=roles,
    )


def load_session() -> IdentitySession | None:
    """Prefer environment (child process), then session file."""
    return _from_env() or _from_file()


def apply_session_to_environ(session: IdentitySession, environ: dict[str, str]) -> None:
    environ[ENV_USER] = session.username
    environ[ENV_ROLES] = ",".join(session.role_values())


def current_username() -> str:
    session = load_session()
    if session is not None and session.username:
        return session.username
    return getpass.getuser()


def current_roles() -> list[SuiteRole]:
    session = load_session()
    return list(session.roles) if session is not None else []


def session_active() -> bool:
    return load_session() is not None

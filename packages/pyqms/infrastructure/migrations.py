"""Additive SQLite schema migrations keyed by target version."""

from __future__ import annotations

from collections.abc import Callable

from sqlalchemy.engine import Engine

# Schema v1 is created via Base.metadata.create_all — no additive steps yet.

MIGRATIONS: dict[int, Callable[[Engine], None]] = {}


def has_migration_path(from_version: int, to_version: int) -> bool:
    if from_version >= to_version:
        return from_version == to_version
    return all(step in MIGRATIONS for step in range(from_version + 1, to_version + 1))


def run_migrations(
    engine: Engine,
    from_version: int,
    to_version: int,
    *,
    write_version: Callable[[Engine, int], None],
) -> None:
    if from_version >= to_version:
        return
    if not has_migration_path(from_version, to_version):
        missing = [
            step
            for step in range(from_version + 1, to_version + 1)
            if step not in MIGRATIONS
        ]
        raise MigrationError(f"Missing migrations for versions: {missing}")
    for target in range(from_version + 1, to_version + 1):
        MIGRATIONS[target](engine)
        write_version(engine, target)


class MigrationError(RuntimeError):
    """Raised when a required migration step is missing or fails."""

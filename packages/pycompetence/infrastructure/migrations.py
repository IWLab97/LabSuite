"""Additive SQLite schema migrations keyed by target version."""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime, timezone

from sqlalchemy import Connection, text
from sqlalchemy.engine import Engine


def _table_exists(connection: Connection, name: str) -> bool:
    row = connection.execute(
        text("SELECT name FROM sqlite_master WHERE type='table' AND name=:name"),
        {"name": name},
    ).fetchone()
    return row is not None


def _column_names(connection: Connection, table: str) -> set[str]:
    return {row[1] for row in connection.execute(text(f"PRAGMA table_info({table})"))}


def _add_column_if_missing(
    connection: Connection, table: str, column: str, ddl: str
) -> None:
    if column not in _column_names(connection, table):
        connection.execute(text(f"ALTER TABLE {table} ADD COLUMN {ddl}"))


def _migrate_to_2(engine: Engine) -> None:
    """Document-control fields and approval register on authorisations."""
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    with engine.begin() as connection:
        _add_column_if_missing(
            connection,
            "authorisations",
            "submitted_by",
            "submitted_by VARCHAR(128) NOT NULL DEFAULT ''",
        )
        _add_column_if_missing(
            connection,
            "authorisations",
            "change_reason",
            "change_reason TEXT NOT NULL DEFAULT ''",
        )
        _add_column_if_missing(
            connection,
            "authorisations",
            "updated_at",
            f"updated_at DATETIME NOT NULL DEFAULT '{now}'",
        )
        if not _table_exists(connection, "authorisation_approvals"):
            connection.execute(
                text(
                    """
                    CREATE TABLE authorisation_approvals (
                        id VARCHAR(36) NOT NULL PRIMARY KEY,
                        authorisation_id VARCHAR(36) NOT NULL,
                        role VARCHAR(32) NOT NULL,
                        username VARCHAR(128) NOT NULL,
                        comment TEXT NOT NULL DEFAULT '',
                        decided_at DATETIME NOT NULL,
                        FOREIGN KEY(authorisation_id) REFERENCES authorisations (id)
                            ON DELETE CASCADE
                    )
                    """
                )
            )


MIGRATIONS: dict[int, Callable[[Engine], None]] = {
    2: _migrate_to_2,
}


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

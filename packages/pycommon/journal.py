"""Migration journal table helpers (no schema_version bump required)."""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import text
from sqlalchemy.engine import Engine

JOURNAL_TABLE = "migration_journal"


def ensure_migration_journal(engine: Engine) -> None:
    with engine.begin() as connection:
        connection.execute(
            text(
                f"""
                CREATE TABLE IF NOT EXISTS {JOURNAL_TABLE} (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    from_version INTEGER,
                    to_version INTEGER NOT NULL,
                    detail TEXT NOT NULL DEFAULT '',
                    applied_at TEXT NOT NULL
                )
                """
            )
        )


def record_migration(
    engine: Engine,
    from_version: int | None,
    to_version: int,
    detail: str = "",
) -> None:
    ensure_migration_journal(engine)
    applied_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    with engine.begin() as connection:
        connection.execute(
            text(
                f"""
                INSERT INTO {JOURNAL_TABLE}
                    (from_version, to_version, detail, applied_at)
                VALUES (:from_version, :to_version, :detail, :applied_at)
                """
            ),
            {
                "from_version": from_version,
                "to_version": to_version,
                "detail": detail,
                "applied_at": applied_at,
            },
        )


def list_journal_entries(engine: Engine) -> list[tuple]:
    ensure_migration_journal(engine)
    with engine.connect() as connection:
        rows = connection.execute(
            text(
                f"SELECT from_version, to_version, detail, applied_at "
                f"FROM {JOURNAL_TABLE} ORDER BY id DESC"
            )
        ).fetchall()
    return list(rows)

"""SQLite integrity checks."""

from __future__ import annotations

from sqlalchemy import text
from sqlalchemy.engine import Engine


class IntegrityError(RuntimeError):
    """Raised when PRAGMA integrity_check fails."""


def check_integrity(engine: Engine) -> None:
    """Run PRAGMA integrity_check; raise IntegrityError unless result is 'ok'."""
    with engine.connect() as connection:
        # Empty / brand-new files may have no tables yet — still ok.
        tables = connection.execute(
            text("SELECT name FROM sqlite_master WHERE type='table' LIMIT 1")
        ).fetchone()
        if tables is None:
            return
        rows = connection.execute(text("PRAGMA integrity_check")).fetchall()
    messages = [str(row[0]) for row in rows]
    if messages == ["ok"]:
        return
    detail = "; ".join(messages) if messages else "unknown failure"
    raise IntegrityError(
        f"Database integrity check failed: {detail}. "
        "Restore from a backup before continuing."
    )

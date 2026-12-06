"""Read-only discovery of PyMethod methods impacted by an equipment OOS."""

from __future__ import annotations

import sqlite3
from pathlib import Path

from pycommon.paths import default_db_path
from pymetro.domain.models import (
    Equipment,
    ImpactReviewStatus,
    OosImpactItem,
    OutOfServiceEvent,
)


def equipment_match_keys(equipment: Equipment) -> list[str]:
    keys: list[str] = []
    for value in (equipment.unique_id, equipment.serial_number):
        cleaned = value.strip()
        if cleaned and cleaned.lower() not in {k.lower() for k in keys}:
            keys.append(cleaned)
    return keys


def _connect_ro(path: Path) -> sqlite3.Connection | None:
    if not path.is_file():
        return None
    try:
        connection = sqlite3.connect(
            f"file:{path.resolve().as_posix()}?mode=ro",
            uri=True,
        )
        connection.row_factory = sqlite3.Row
        return connection
    except sqlite3.Error:
        return None


def discover_impacted_methods(
    equipment: Equipment,
    *,
    db_path: Path | str | None = None,
) -> list[OosImpactItem]:
    """Find PyMethod instruments whose identifier matches equipment unique_id/serial."""
    keys = equipment_match_keys(equipment)
    if not keys:
        return []

    path = Path(db_path) if db_path is not None else default_db_path("pymethod")
    connection = _connect_ro(path)
    if connection is None:
        return []

    try:
        tables = {
            row[0]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            ).fetchall()
        }
        if "instruments" not in tables or "methods" not in tables:
            return []

        placeholders = ",".join("?" for _ in keys)
        lowered = [key.lower() for key in keys]
        rows = connection.execute(
            f"""
            SELECT
                i.id AS instrument_id,
                i.identifier AS identifier,
                m.id AS method_id,
                m.code AS method_code,
                m.name AS method_name
            FROM instruments i
            JOIN methods m ON m.id = i.method_id
            WHERE lower(trim(i.identifier)) IN ({placeholders})
            ORDER BY m.code, m.name
            """,
            lowered,
        ).fetchall()
    except sqlite3.Error:
        return []
    finally:
        connection.close()

    items: list[OosImpactItem] = []
    seen_methods: set[str] = set()
    for row in rows:
        method_id = str(row["method_id"] or "")
        if not method_id or method_id in seen_methods:
            continue
        seen_methods.add(method_id)
        items.append(
            OosImpactItem(
                method_id=method_id,
                method_code=str(row["method_code"] or ""),
                method_name=str(row["method_name"] or ""),
                instrument_id=str(row["instrument_id"] or ""),
                match_key=str(row["identifier"] or "").strip(),
                review_status=ImpactReviewStatus.PENDING,
            )
        )
    return items


def merge_impact_items(
    existing: list[OosImpactItem],
    discovered: list[OosImpactItem],
) -> list[OosImpactItem]:
    """Append discovered methods not already present (by method_id)."""
    known = {item.method_id for item in existing if item.method_id}
    merged = list(existing)
    for item in discovered:
        if item.method_id and item.method_id not in known:
            merged.append(item)
            known.add(item.method_id)
    return merged


def attach_discovered_impacts(
    event: OutOfServiceEvent,
    equipment: Equipment,
    *,
    db_path: Path | str | None = None,
) -> OutOfServiceEvent:
    discovered = discover_impacted_methods(equipment, db_path=db_path)
    event.impact_items = merge_impact_items(event.impact_items, discovered)
    return event

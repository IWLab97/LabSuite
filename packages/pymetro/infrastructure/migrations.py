"""Additive SQLite schema migrations keyed by target version."""

from __future__ import annotations

from collections.abc import Callable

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
    """Child tables for calibrations, confirmations, traceability, maintenance, OOS."""
    with engine.begin() as connection:
        for column, ddl in (
            ("calibration_interval_months", "calibration_interval_months INTEGER"),
            ("interval_method", "interval_method VARCHAR(128) NOT NULL DEFAULT ''"),
            ("proposed_interval_months", "proposed_interval_months INTEGER"),
            ("drift_notes", "drift_notes TEXT NOT NULL DEFAULT ''"),
        ):
            _add_column_if_missing(connection, "equipment", column, ddl)

        _add_column_if_missing(
            connection,
            "audit_events",
            "action_type",
            "action_type VARCHAR(32) NOT NULL DEFAULT 'UPDATE'",
        )

        tables = {
            "calibrations": """
                CREATE TABLE calibrations (
                    id VARCHAR(36) NOT NULL PRIMARY KEY,
                    equipment_id VARCHAR(36) NOT NULL,
                    certificate_ref VARCHAR(255) NOT NULL DEFAULT '',
                    performed_on DATE,
                    due_date DATE,
                    provider VARCHAR(255) NOT NULL DEFAULT '',
                    accreditation_number VARCHAR(128) NOT NULL DEFAULT '',
                    certificate_path VARCHAR(512) NOT NULL DEFAULT '',
                    notes TEXT NOT NULL DEFAULT '',
                    FOREIGN KEY(equipment_id) REFERENCES equipment (id) ON DELETE CASCADE
                )
            """,
            "calibration_points": """
                CREATE TABLE calibration_points (
                    id VARCHAR(36) NOT NULL PRIMARY KEY,
                    calibration_id VARCHAR(36) NOT NULL,
                    nominal VARCHAR(128) NOT NULL DEFAULT '',
                    error VARCHAR(128) NOT NULL DEFAULT '',
                    expanded_uncertainty VARCHAR(128) NOT NULL DEFAULT '',
                    coverage_factor FLOAT NOT NULL DEFAULT 2.0,
                    FOREIGN KEY(calibration_id) REFERENCES calibrations (id) ON DELETE CASCADE
                )
            """,
            "confirmations": """
                CREATE TABLE confirmations (
                    id VARCHAR(36) NOT NULL PRIMARY KEY,
                    equipment_id VARCHAR(36) NOT NULL,
                    method_ref VARCHAR(255) NOT NULL DEFAULT '',
                    intended_use TEXT NOT NULL DEFAULT '',
                    mpe_limit VARCHAR(128) NOT NULL DEFAULT '',
                    measured_error VARCHAR(128) NOT NULL DEFAULT '',
                    uncertainty VARCHAR(128) NOT NULL DEFAULT '',
                    decision_rule VARCHAR(128) NOT NULL DEFAULT '',
                    result VARCHAR(64) NOT NULL,
                    authorised_by VARCHAR(255) NOT NULL DEFAULT '',
                    authorised_on DATE,
                    limitations_notes TEXT NOT NULL DEFAULT '',
                    notes TEXT NOT NULL DEFAULT '',
                    FOREIGN KEY(equipment_id) REFERENCES equipment (id) ON DELETE CASCADE
                )
            """,
            "traceability_records": """
                CREATE TABLE traceability_records (
                    id VARCHAR(36) NOT NULL PRIMARY KEY,
                    equipment_id VARCHAR(36) NOT NULL,
                    reference_standard VARCHAR(255) NOT NULL DEFAULT '',
                    higher_body VARCHAR(255) NOT NULL DEFAULT '',
                    chain_summary TEXT NOT NULL DEFAULT '',
                    notes TEXT NOT NULL DEFAULT '',
                    FOREIGN KEY(equipment_id) REFERENCES equipment (id) ON DELETE CASCADE
                )
            """,
            "maintenance_events": """
                CREATE TABLE maintenance_events (
                    id VARCHAR(36) NOT NULL PRIMARY KEY,
                    equipment_id VARCHAR(36) NOT NULL,
                    kind VARCHAR(32) NOT NULL,
                    event_date DATE,
                    description TEXT NOT NULL DEFAULT '',
                    performed_by VARCHAR(255) NOT NULL DEFAULT '',
                    outcome TEXT NOT NULL DEFAULT '',
                    post_check_required BOOLEAN NOT NULL DEFAULT 0,
                    notes TEXT NOT NULL DEFAULT '',
                    FOREIGN KEY(equipment_id) REFERENCES equipment (id) ON DELETE CASCADE
                )
            """,
            "oos_events": """
                CREATE TABLE oos_events (
                    id VARCHAR(36) NOT NULL PRIMARY KEY,
                    equipment_id VARCHAR(36) NOT NULL,
                    reason TEXT NOT NULL DEFAULT '',
                    isolated_on DATE,
                    label_applied BOOLEAN NOT NULL DEFAULT 0,
                    software_blocked BOOLEAN NOT NULL DEFAULT 0,
                    impact_assessment TEXT NOT NULL DEFAULT '',
                    returned_on DATE,
                    FOREIGN KEY(equipment_id) REFERENCES equipment (id) ON DELETE CASCADE
                )
            """,
        }
        for name, ddl in tables.items():
            if not _table_exists(connection, name):
                connection.execute(text(ddl))


def _migrate_to_3(engine: Engine) -> None:
    """Structured OOS impact items linked to discovered PyMethod methods."""
    with engine.begin() as connection:
        if not _table_exists(connection, "oos_impact_items"):
            connection.execute(
                text(
                    """
                    CREATE TABLE oos_impact_items (
                        id VARCHAR(36) NOT NULL PRIMARY KEY,
                        oos_event_id VARCHAR(36) NOT NULL,
                        method_id VARCHAR(36) NOT NULL DEFAULT '',
                        method_code VARCHAR(64) NOT NULL DEFAULT '',
                        method_name VARCHAR(255) NOT NULL DEFAULT '',
                        instrument_id VARCHAR(36) NOT NULL DEFAULT '',
                        match_key VARCHAR(128) NOT NULL DEFAULT '',
                        review_status VARCHAR(32) NOT NULL DEFAULT 'PENDING',
                        notes TEXT NOT NULL DEFAULT '',
                        FOREIGN KEY(oos_event_id) REFERENCES oos_events (id)
                            ON DELETE CASCADE
                    )
                    """
                )
            )


MIGRATIONS: dict[int, Callable[[Engine], None]] = {
    2: _migrate_to_2,
    3: _migrate_to_3,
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

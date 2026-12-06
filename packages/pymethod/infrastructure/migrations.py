"""Additive SQLite schema migrations keyed by target version."""

from __future__ import annotations

from collections.abc import Callable

from sqlalchemy import Connection, text
from sqlalchemy.engine import Engine

# Target version -> migration callable. Each step must be additive.
# Callables must not write schema_meta; the runner updates the version after each step.


def _table_exists(connection: Connection, name: str) -> bool:
    row = connection.execute(
        text("SELECT name FROM sqlite_master WHERE type='table' AND name=:name"),
        {"name": name},
    ).fetchone()
    return row is not None


def _migrate_to_2(engine: Engine) -> None:
    """Create child tables for procedure steps and resources."""
    with engine.begin() as connection:
        if not _table_exists(connection, "procedure_steps"):
            connection.execute(
                text(
                    """
                    CREATE TABLE procedure_steps (
                        id VARCHAR(36) NOT NULL PRIMARY KEY,
                        method_id VARCHAR(36) NOT NULL,
                        kind VARCHAR(16) NOT NULL,
                        title VARCHAR(255) NOT NULL,
                        body TEXT NOT NULL DEFAULT '',
                        sort_order INTEGER NOT NULL DEFAULT 0,
                        FOREIGN KEY(method_id) REFERENCES methods (id) ON DELETE CASCADE
                    )
                    """
                )
            )
        if not _table_exists(connection, "instruments"):
            connection.execute(
                text(
                    """
                    CREATE TABLE instruments (
                        id VARCHAR(36) NOT NULL PRIMARY KEY,
                        method_id VARCHAR(36) NOT NULL,
                        name VARCHAR(255) NOT NULL,
                        purpose TEXT NOT NULL DEFAULT '',
                        identifier VARCHAR(128) NOT NULL DEFAULT '',
                        calibration_due DATE,
                        FOREIGN KEY(method_id) REFERENCES methods (id) ON DELETE CASCADE
                    )
                    """
                )
            )
        if not _table_exists(connection, "operator_competences"):
            connection.execute(
                text(
                    """
                    CREATE TABLE operator_competences (
                        id VARCHAR(36) NOT NULL PRIMARY KEY,
                        method_id VARCHAR(36) NOT NULL,
                        operator_name VARCHAR(255) NOT NULL,
                        trained BOOLEAN NOT NULL DEFAULT 0,
                        training_date DATE,
                        duplicate_test_done BOOLEAN NOT NULL DEFAULT 0,
                        duplicate_test_date DATE,
                        authorised BOOLEAN NOT NULL DEFAULT 0,
                        authorised_date DATE,
                        FOREIGN KEY(method_id) REFERENCES methods (id) ON DELETE CASCADE
                    )
                    """
                )
            )
        if not _table_exists(connection, "environment_requirements"):
            connection.execute(
                text(
                    """
                    CREATE TABLE environment_requirements (
                        id VARCHAR(36) NOT NULL PRIMARY KEY,
                        method_id VARCHAR(36) NOT NULL,
                        parameter VARCHAR(255) NOT NULL,
                        limits_or_notes TEXT NOT NULL DEFAULT '',
                        control_method TEXT NOT NULL DEFAULT '',
                        FOREIGN KEY(method_id) REFERENCES methods (id) ON DELETE CASCADE
                    )
                    """
                )
            )


def _column_names(connection: Connection, table: str) -> set[str]:
    return {row[1] for row in connection.execute(text(f"PRAGMA table_info({table})"))}


def _add_column_if_missing(
    connection: Connection, table: str, column: str, ddl: str
) -> None:
    if column not in _column_names(connection, table):
        connection.execute(text(f"ALTER TABLE {table} ADD COLUMN {ddl}"))


def _migrate_to_3(engine: Engine) -> None:
    """Overview/validation/uncertainty/quality/monitoring/accreditation + audit."""
    with engine.begin() as connection:
        for column, ddl in (
            ("matrix", "matrix TEXT NOT NULL DEFAULT ''"),
            ("analyte", "analyte TEXT NOT NULL DEFAULT ''"),
            ("measurement_range", "measurement_range TEXT NOT NULL DEFAULT ''"),
            ("customer_need", "customer_need TEXT NOT NULL DEFAULT ''"),
            ("validation_mode", "validation_mode VARCHAR(32)"),
            ("validation_notes", "validation_notes TEXT NOT NULL DEFAULT ''"),
            ("decision_rule", "decision_rule TEXT NOT NULL DEFAULT ''"),
            (
                "uncertainty_formula_notes",
                "uncertainty_formula_notes TEXT NOT NULL DEFAULT ''",
            ),
            (
                "combined_uncertainty",
                "combined_uncertainty VARCHAR(64) NOT NULL DEFAULT ''",
            ),
            (
                "expanded_uncertainty",
                "expanded_uncertainty VARCHAR(64) NOT NULL DEFAULT ''",
            ),
            ("coverage_factor", "coverage_factor FLOAT NOT NULL DEFAULT 2.0"),
            (
                "accreditation_notes",
                "accreditation_notes TEXT NOT NULL DEFAULT ''",
            ),
        ):
            _add_column_if_missing(connection, "methods", column, ddl)

        tables = {
            "validation_parameters": """
                CREATE TABLE validation_parameters (
                    id VARCHAR(36) NOT NULL PRIMARY KEY,
                    method_id VARCHAR(36) NOT NULL,
                    name VARCHAR(128) NOT NULL,
                    value TEXT NOT NULL DEFAULT '',
                    unit VARCHAR(64) NOT NULL DEFAULT '',
                    notes TEXT NOT NULL DEFAULT '',
                    FOREIGN KEY(method_id) REFERENCES methods (id) ON DELETE CASCADE
                )
            """,
            "uncertainty_components": """
                CREATE TABLE uncertainty_components (
                    id VARCHAR(36) NOT NULL PRIMARY KEY,
                    method_id VARCHAR(36) NOT NULL,
                    description VARCHAR(255) NOT NULL,
                    uncertainty_type VARCHAR(8) NOT NULL,
                    std_uncertainty VARCHAR(64) NOT NULL DEFAULT '',
                    unit VARCHAR(64) NOT NULL DEFAULT '',
                    FOREIGN KEY(method_id) REFERENCES methods (id) ON DELETE CASCADE
                )
            """,
            "reference_materials": """
                CREATE TABLE reference_materials (
                    id VARCHAR(36) NOT NULL PRIMARY KEY,
                    method_id VARCHAR(36) NOT NULL,
                    name VARCHAR(255) NOT NULL,
                    lot VARCHAR(128) NOT NULL DEFAULT '',
                    expiry DATE,
                    purity VARCHAR(128) NOT NULL DEFAULT '',
                    certificate_u VARCHAR(128) NOT NULL DEFAULT '',
                    purpose TEXT NOT NULL DEFAULT '',
                    FOREIGN KEY(method_id) REFERENCES methods (id) ON DELETE CASCADE
                )
            """,
            "qc_activities": """
                CREATE TABLE qc_activities (
                    id VARCHAR(36) NOT NULL PRIMARY KEY,
                    method_id VARCHAR(36) NOT NULL,
                    kind VARCHAR(32) NOT NULL,
                    description TEXT NOT NULL DEFAULT '',
                    frequency VARCHAR(128) NOT NULL DEFAULT '',
                    last_done DATE,
                    next_due DATE,
                    FOREIGN KEY(method_id) REFERENCES methods (id) ON DELETE CASCADE
                )
            """,
            "interlaboratory_comparisons": """
                CREATE TABLE interlaboratory_comparisons (
                    id VARCHAR(36) NOT NULL PRIMARY KEY,
                    method_id VARCHAR(36) NOT NULL,
                    scheme VARCHAR(255) NOT NULL,
                    event_date DATE,
                    result TEXT NOT NULL DEFAULT '',
                    notes TEXT NOT NULL DEFAULT '',
                    FOREIGN KEY(method_id) REFERENCES methods (id) ON DELETE CASCADE
                )
            """,
            "monitoring_requirements": """
                CREATE TABLE monitoring_requirements (
                    id VARCHAR(36) NOT NULL PRIMARY KEY,
                    method_id VARCHAR(36) NOT NULL,
                    description VARCHAR(255) NOT NULL,
                    due_date DATE,
                    evidence_notes TEXT NOT NULL DEFAULT '',
                    FOREIGN KEY(method_id) REFERENCES methods (id) ON DELETE CASCADE
                )
            """,
            "accreditation_checks": """
                CREATE TABLE accreditation_checks (
                    id VARCHAR(36) NOT NULL PRIMARY KEY,
                    method_id VARCHAR(36) NOT NULL,
                    code VARCHAR(64) NOT NULL,
                    label VARCHAR(255) NOT NULL,
                    done BOOLEAN NOT NULL DEFAULT 0,
                    notes TEXT NOT NULL DEFAULT '',
                    FOREIGN KEY(method_id) REFERENCES methods (id) ON DELETE CASCADE
                )
            """,
            "audit_events": """
                CREATE TABLE audit_events (
                    id VARCHAR(36) NOT NULL PRIMARY KEY,
                    method_id VARCHAR(36) NOT NULL,
                    timestamp DATETIME NOT NULL,
                    username VARCHAR(128) NOT NULL DEFAULT '',
                    detail TEXT NOT NULL,
                    FOREIGN KEY(method_id) REFERENCES methods (id) ON DELETE CASCADE
                )
            """,
        }
        for name, ddl in tables.items():
            if not _table_exists(connection, name):
                connection.execute(text(ddl))


def _migrate_to_4(engine: Engine) -> None:
    """Document control: code, Rev x.y, document_status, approvals."""
    with engine.begin() as connection:
        for column, ddl in (
            ("code", "code VARCHAR(64) NOT NULL DEFAULT ''"),
            ("rev_major", "rev_major INTEGER NOT NULL DEFAULT 1"),
            ("rev_minor", "rev_minor INTEGER NOT NULL DEFAULT 0"),
            ("document_status", "document_status VARCHAR(32) NOT NULL DEFAULT 'DRAFT'"),
            ("change_kind", "change_kind VARCHAR(32) NOT NULL DEFAULT 'TECHNICAL'"),
            ("change_reason", "change_reason TEXT NOT NULL DEFAULT ''"),
            ("submitted_by", "submitted_by VARCHAR(128) NOT NULL DEFAULT ''"),
        ):
            _add_column_if_missing(connection, "methods", column, ddl)

        if not _table_exists(connection, "approvals"):
            connection.execute(
                text(
                    """
                    CREATE TABLE approvals (
                        id VARCHAR(36) NOT NULL PRIMARY KEY,
                        method_id VARCHAR(36) NOT NULL,
                        role VARCHAR(32) NOT NULL,
                        username VARCHAR(128) NOT NULL,
                        comment TEXT NOT NULL DEFAULT '',
                        decided_at DATETIME NOT NULL,
                        FOREIGN KEY(method_id) REFERENCES methods (id) ON DELETE CASCADE
                    )
                    """
                )
            )

        rows = connection.execute(text("SELECT id, code FROM methods")).fetchall()
        for method_id, code in rows:
            if code:
                continue
            short = method_id.replace("-", "")[:6].upper()
            generated = f"M-{short}" if short else "M-000000"
            connection.execute(
                text("UPDATE methods SET code = :code WHERE id = :id"),
                {"code": generated, "id": method_id},
            )


def _migrate_to_5(engine: Engine) -> None:
    """OperatorCompetence.external_source for PyCompetence projection import."""
    with engine.begin() as connection:
        _add_column_if_missing(
            connection,
            "operator_competences",
            "external_source",
            "external_source BOOLEAN NOT NULL DEFAULT 0",
        )


MIGRATIONS: dict[int, Callable[[Engine], None]] = {
    2: _migrate_to_2,
    3: _migrate_to_3,
    4: _migrate_to_4,
    5: _migrate_to_5,
}


def has_migration_path(from_version: int, to_version: int) -> bool:
    """Return True when every step from_version+1 .. to_version is registered."""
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
    """Apply migrations from_version exclusive through to_version inclusive."""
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

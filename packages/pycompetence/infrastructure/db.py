"""SQLite engine, session factory, and schema versioning."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from pycommon import APP_PYCOMPETENCE
from pycommon.backup import backup_database, maybe_auto_backup
from pycommon.integrity import check_integrity
from pycommon.journal import ensure_migration_journal, record_migration
from pycommon.paths import default_db_path, resolve_db_path
from pycompetence.infrastructure.migrations import has_migration_path, run_migrations
from pycompetence.infrastructure.models_orm import Base, SchemaMetaRow

APP_KEY = APP_PYCOMPETENCE
DEFAULT_DB_PATH = default_db_path(APP_KEY)
SCHEMA_VERSION = 2
SCHEMA_VERSION_KEY = "schema_version"


class SchemaVersionError(RuntimeError):
    """Raised when the on-disk schema is newer than this application build."""


def _is_memory_path(db_path: Path | str | None) -> bool:
    if db_path == ":memory:":
        return True
    if isinstance(db_path, Path) and db_path.name == ":memory:":
        return True
    return False


def make_engine(db_path: Path | str | None = None, *, echo: bool = False) -> Engine:
    if _is_memory_path(db_path):
        return create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
            echo=echo,
        )

    path = resolve_db_path(APP_KEY, db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    url = f"sqlite:///{path.resolve().as_posix()}"
    return create_engine(url, echo=echo)


def _read_schema_version_raw(engine: Engine) -> str | None:
    with engine.connect() as connection:
        exists = connection.execute(
            text(
                "SELECT name FROM sqlite_master "
                "WHERE type='table' AND name='schema_meta'"
            )
        ).fetchone()
        if exists is None:
            return None
        row = connection.execute(
            text("SELECT value FROM schema_meta WHERE key = :key"),
            {"key": SCHEMA_VERSION_KEY},
        ).fetchone()
        return row[0] if row else None


def _parse_schema_version(raw: str | None) -> int | None:
    if raw is None:
        return None
    try:
        return int(raw)
    except ValueError:
        return None


def write_schema_version(engine: Engine, version: int | None = None) -> None:
    value = str(SCHEMA_VERSION if version is None else version)
    with Session(engine) as session:
        session.merge(SchemaMetaRow(key=SCHEMA_VERSION_KEY, value=value))
        session.commit()


def _has_any_tables(engine: Engine) -> bool:
    with engine.connect() as connection:
        row = connection.execute(
            text("SELECT name FROM sqlite_master WHERE type='table' LIMIT 1")
        ).fetchone()
        return row is not None


def _backup(file_path: Path) -> Path | None:
    return backup_database(APP_KEY, file_path)


def _create_schema(engine: Engine) -> None:
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    write_schema_version(engine, SCHEMA_VERSION)
    ensure_migration_journal(engine)


def _create_schema_fresh(engine: Engine) -> None:
    Base.metadata.create_all(engine)
    write_schema_version(engine, SCHEMA_VERSION)
    ensure_migration_journal(engine)


def _write_version_and_journal(eng: Engine, version: int) -> None:
    write_schema_version(eng, version)
    record_migration(
        eng,
        version - 1,
        version,
        detail=f"Migrated to schema {version}",
    )


def init_db(engine: Engine, db_path: Path | str | None = None) -> Engine:
    """Ensure schema matches SCHEMA_VERSION via additive migrations or safe recreate."""
    is_memory = _is_memory_path(db_path)
    file_path = None if is_memory else (
        resolve_db_path(APP_KEY, None) if db_path is None else Path(db_path)
    )

    if _has_any_tables(engine):
        check_integrity(engine)

    version = _parse_schema_version(_read_schema_version_raw(engine))

    if version == SCHEMA_VERSION:
        ensure_migration_journal(engine)
        if file_path is not None:
            maybe_auto_backup(APP_KEY, file_path)
        return engine

    if version is not None and version > SCHEMA_VERSION:
        raise SchemaVersionError(
            f"Database schema version {version} is newer than this app "
            f"(supports {SCHEMA_VERSION}). Upgrade PyCompetence or restore a backup."
        )

    if version is not None and version < SCHEMA_VERSION:
        if has_migration_path(version, SCHEMA_VERSION):
            if file_path is not None:
                _backup(file_path)
            run_migrations(
                engine,
                version,
                SCHEMA_VERSION,
                write_version=_write_version_and_journal,
            )
            if file_path is not None:
                maybe_auto_backup(APP_KEY, file_path)
            return engine
        if file_path is not None:
            _backup(file_path)
        _create_schema(engine)
        record_migration(
            engine, version, SCHEMA_VERSION, detail="Recreated schema (gap migration)"
        )
        return engine

    if file_path is not None and _has_any_tables(engine):
        _backup(file_path)
        _create_schema(engine)
        record_migration(
            engine, None, SCHEMA_VERSION, detail="Recreated schema (legacy/unknown)"
        )
        return engine

    _create_schema_fresh(engine)
    return engine


def create_session_factory(engine: Engine) -> Callable[[], Session]:
    return sessionmaker(bind=engine, expire_on_commit=False, class_=Session)

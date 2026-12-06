"""Canonical data directory layout and legacy path migration."""

from __future__ import annotations

import shutil
from pathlib import Path

DATA_ROOT: Path = Path("data")

_APP_DB_NAMES = {
    "pyfmea": "pyfmea.db",
    "pymethod": "pymethod.db",
    "pymetro": "pymetro.db",
    "pycompetence": "pycompetence.db",
    "pyqms": "pyqms.db",
    "pysample": "pysample.db",
    "pyqc": "pyqc.db",
    "pystandard": "pystandard.db",
    "pysupplier": "pysupplier.db",
    "pylabcost": "pylabcost.db",
    "pyproduct": "pyproduct.db",
    "pyconformity": "pyconformity.db",
    "pyapplicability": "pyapplicability.db",
    "pynormreader": "pynormreader.db",
    "pytrace": "pytrace.db",
    "pysuite": "pysuite.db",
}


def set_data_root(root: Path | str) -> None:
    """Override DATA_ROOT (tests)."""
    global DATA_ROOT
    DATA_ROOT = Path(root)


def databases_dir() -> Path:
    return DATA_ROOT / "databases"


def backups_dir(app: str) -> Path:
    return DATA_ROOT / "backups" / app


def attachments_dir(app: str) -> Path:
    return DATA_ROOT / "attachments" / app


def exports_dir() -> Path:
    return DATA_ROOT / "exports"


def logs_dir() -> Path:
    return DATA_ROOT / "logs"


def events_dir() -> Path:
    return DATA_ROOT / "events"


def ensure_data_layout() -> None:
    for path in (
        databases_dir(),
        DATA_ROOT / "backups",
        DATA_ROOT / "attachments",
        exports_dir(),
        logs_dir(),
        events_dir(),
    ):
        path.mkdir(parents=True, exist_ok=True)


def legacy_db_path(app: str) -> Path:
    name = _APP_DB_NAMES.get(app, f"{app}.db")
    return DATA_ROOT / name


def default_db_path(app: str) -> Path:
    name = _APP_DB_NAMES.get(app, f"{app}.db")
    return databases_dir() / name


def legacy_attachments_path(app: str) -> Path:
    if app == "pymetro":
        return DATA_ROOT / "pymetro_attachments"
    return DATA_ROOT / f"{app}_attachments"


def migrate_legacy_layout(app: str) -> Path:
    """Move legacy flat data files into the structured layout. Return db path."""
    ensure_data_layout()
    target_db = default_db_path(app)
    legacy_db = legacy_db_path(app)

    if not target_db.exists() and legacy_db.is_file():
        target_db.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(legacy_db), str(target_db))

    legacy_att = legacy_attachments_path(app)
    target_att = attachments_dir(app)
    if legacy_att.is_dir() and not target_att.exists():
        target_att.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(legacy_att), str(target_att))
    elif legacy_att.is_dir() and target_att.exists():
        # Merge leftover files if any
        for item in legacy_att.rglob("*"):
            if item.is_file():
                rel = item.relative_to(legacy_att)
                dest = target_att / rel
                dest.parent.mkdir(parents=True, exist_ok=True)
                if not dest.exists():
                    shutil.move(str(item), str(dest))

    backups_dir(app).mkdir(parents=True, exist_ok=True)
    return target_db


def resolve_db_path(app: str, db_path: Path | str | None = None) -> Path:
    """Return the database path, migrating legacy layout when using defaults."""
    if db_path is not None and str(db_path) != ":memory:":
        path = Path(db_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        return path
    return migrate_legacy_layout(app)

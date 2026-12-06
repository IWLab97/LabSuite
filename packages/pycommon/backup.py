"""Database backup, restore, auto-backup and read-only export."""

from __future__ import annotations

import shutil
import zipfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

from pycommon.paths import (
    attachments_dir,
    backups_dir,
    ensure_data_layout,
    exports_dir,
)


class BackupError(RuntimeError):
    """Raised when backup or restore cannot complete safely."""


def _stamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S-%f")


def _unique_bak_path(dest_dir: Path, db_name: str) -> Path:
    stamp = _stamp()
    candidate = dest_dir / f"{db_name}.bak-{stamp}"
    suffix = 0
    while candidate.exists():
        suffix += 1
        candidate = dest_dir / f"{db_name}.bak-{stamp}-{suffix}"
    return candidate


def backup_database(
    app: str,
    db_path: Path | str,
    *,
    include_attachments: bool = True,
) -> Path | None:
    """Copy db into data/backups/{app}/. Optionally zip attachments. Return bak path."""
    source = Path(db_path)
    if not source.is_file() or source.stat().st_size == 0:
        return None

    ensure_data_layout()
    dest_dir = backups_dir(app)
    dest_dir.mkdir(parents=True, exist_ok=True)
    bak_path = _unique_bak_path(dest_dir, source.name)
    stamp = bak_path.name.split(".bak-", 1)[-1]
    shutil.copy2(source, bak_path)

    if include_attachments:
        att_root = attachments_dir(app)
        if att_root.is_dir() and any(att_root.rglob("*")):
            zip_path = dest_dir / f"{source.stem}-attachments-{stamp}.zip"
            with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
                for file_path in att_root.rglob("*"):
                    if file_path.is_file():
                        zf.write(file_path, file_path.relative_to(att_root).as_posix())

    return bak_path


def list_backups(app: str) -> list[Path]:
    directory = backups_dir(app)
    if not directory.is_dir():
        return []
    return sorted(
        [p for p in directory.iterdir() if p.is_file() and ".bak-" in p.name],
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )


def latest_backup(app: str) -> Path | None:
    items = list_backups(app)
    return items[0] if items else None


def maybe_auto_backup(
    app: str,
    db_path: Path | str,
    *,
    max_age_hours: float = 24.0,
) -> Path | None:
    """Create a backup when none exists or the newest is older than max_age_hours."""
    source = Path(db_path)
    if not source.is_file() or source.stat().st_size == 0:
        return None

    newest = latest_backup(app)
    if newest is not None:
        age = datetime.now(timezone.utc) - datetime.fromtimestamp(
            newest.stat().st_mtime, tz=timezone.utc
        )
        if age < timedelta(hours=max_age_hours):
            return None
    return backup_database(app, source)


def restore_database(
    app: str,
    bak_path: Path | str,
    db_path: Path | str,
    *,
    safety_backup: bool = True,
) -> Path:
    """Replace db_path with bak_path. Optionally snapshot current db first."""
    bak = Path(bak_path)
    target = Path(db_path)
    if not bak.is_file():
        raise BackupError(f"Backup file not found: {bak}")

    if safety_backup and target.is_file() and target.stat().st_size > 0:
        backup_database(app, target, include_attachments=False)

    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(bak, target)
    return target


def export_readonly_copy(
    app: str,
    db_path: Path | str,
    dest: Path | str | None = None,
) -> Path:
    """Copy database into data/exports/ (or dest) for audit / read-only use."""
    source = Path(db_path)
    if not source.is_file():
        raise BackupError(f"Database not found: {source}")

    ensure_data_layout()
    if dest is None:
        exports_dir().mkdir(parents=True, exist_ok=True)
        dest_path = exports_dir() / f"{app}-readonly-{_stamp()}.db"
    else:
        dest_path = Path(dest)
        dest_path.parent.mkdir(parents=True, exist_ok=True)

    shutil.copy2(source, dest_path)
    return dest_path

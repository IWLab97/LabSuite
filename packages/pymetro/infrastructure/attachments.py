"""Copy calibration certificate PDFs into the local attachments store."""

from __future__ import annotations

import shutil
from pathlib import Path

from pycommon.paths import attachments_dir, migrate_legacy_layout

APP_KEY = "pymetro"


def _attachments_root() -> Path:
    migrate_legacy_layout(APP_KEY)
    root = attachments_dir(APP_KEY)
    root.mkdir(parents=True, exist_ok=True)
    return root


def store_certificate(source: Path | str, equipment_id: str, record_id: str) -> str:
    """Copy PDF into data/attachments/pymetro/{equipment_id}/{record_id}.pdf.

    Returns a path relative to the working directory for DB storage.
    """
    src = Path(source)
    if not src.is_file():
        raise FileNotFoundError(f"Certificate file not found: {src}")
    target_dir = _attachments_root() / equipment_id
    target_dir.mkdir(parents=True, exist_ok=True)
    dest = target_dir / f"{record_id}.pdf"
    shutil.copy2(src, dest)
    return dest.as_posix()


def resolve_certificate_path(stored: str) -> Path | None:
    if not stored.strip():
        return None
    path = Path(stored)
    if path.is_file():
        return path
    # Legacy path under data/pymetro_attachments/...
    legacy = Path("data") / "pymetro_attachments" / Path(stored).name
    return legacy if legacy.is_file() else None

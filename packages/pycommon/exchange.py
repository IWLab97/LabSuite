"""Versioned JSON envelope and ZIP package helpers."""

from __future__ import annotations

import hashlib
import json
import zipfile
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from pycommon.paths import ensure_data_layout, exports_dir


class ExchangeError(RuntimeError):
    """Raised when an exchange package is invalid or incomplete."""


@dataclass
class ExportEnvelope:
    app: str
    format: str
    format_version: int
    exported_at: str
    items: list[dict[str, Any]] = field(default_factory=list)
    extras: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "app": self.app,
            "format": self.format,
            "format_version": self.format_version,
            "exported_at": self.exported_at,
            "items": self.items,
            "extras": self.extras,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> ExportEnvelope:
        validate_envelope(data)
        return cls(
            app=str(data["app"]),
            format=str(data["format"]),
            format_version=int(data["format_version"]),
            exported_at=str(data["exported_at"]),
            items=list(data.get("items") or []),
            extras=dict(data.get("extras") or {}),
        )


@dataclass
class ImportReport:
    created: int = 0
    updated: int = 0
    skipped: int = 0
    errors: list[str] = field(default_factory=list)

    def summary(self) -> str:
        parts = [
            f"created={self.created}",
            f"updated={self.updated}",
            f"skipped={self.skipped}",
        ]
        if self.errors:
            parts.append(f"errors={len(self.errors)}")
        return ", ".join(parts)


def _stamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S-%f")


def make_envelope(
    *,
    app: str,
    format_name: str,
    items: list[dict[str, Any]],
    extras: dict[str, Any] | None = None,
    format_version: int = 1,
) -> ExportEnvelope:
    return ExportEnvelope(
        app=app,
        format=format_name,
        format_version=format_version,
        exported_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
        items=items,
        extras=extras or {},
    )


def validate_envelope(
    data: dict[str, Any],
    *,
    expected_app: str | None = None,
    expected_format: str | None = None,
) -> None:
    required = ("app", "format", "format_version", "exported_at", "items")
    missing = [key for key in required if key not in data]
    if missing:
        raise ExchangeError(f"Envelope missing keys: {', '.join(missing)}")
    if not isinstance(data["items"], list):
        raise ExchangeError("Envelope 'items' must be a list")
    version = int(data["format_version"])
    if version not in (1, 2):
        raise ExchangeError(
            f"Unsupported format_version {version} (expected 1 or 2)"
        )
    if expected_app and data["app"] != expected_app:
        raise ExchangeError(
            f"Envelope app is '{data['app']}', expected '{expected_app}'"
        )
    if expected_format and data["format"] != expected_format:
        raise ExchangeError(
            f"Envelope format is '{data['format']}', expected '{expected_format}'"
        )


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def sha256_bytes(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def write_json(envelope: ExportEnvelope, path: Path | str) -> Path:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(envelope.to_dict(), indent=2, ensure_ascii=False)
    target.write_text(text, encoding="utf-8")
    return target


def read_json(path: Path | str) -> ExportEnvelope:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ExchangeError("JSON root must be an object")
    return ExportEnvelope.from_dict(data)


def default_export_path(app: str, *, suffix: str) -> Path:
    ensure_data_layout()
    exports_dir().mkdir(parents=True, exist_ok=True)
    return exports_dir() / f"{app}-export-{_stamp()}.{suffix}"


def pack_zip(
    envelope: ExportEnvelope,
    path: Path | str,
    *,
    attachments: dict[str, Path] | None = None,
) -> Path:
    """Write ZIP with manifest.json, data.json, checksums.sha256, optional attachments/."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    data_bytes = json.dumps(envelope.to_dict(), indent=2, ensure_ascii=False).encode(
        "utf-8"
    )
    manifest = {
        "app": envelope.app,
        "format": envelope.format,
        "format_version": envelope.format_version,
        "exported_at": envelope.exported_at,
        "item_count": len(envelope.items),
    }
    manifest_bytes = json.dumps(manifest, indent=2).encode("utf-8")

    checksum_lines = [f"{sha256_bytes(data_bytes)}  data.json"]
    attachment_blobs: list[tuple[str, bytes]] = []
    for rel_name, file_path in (attachments or {}).items():
        raw = Path(file_path).read_bytes()
        arc = f"attachments/{rel_name.replace(chr(92), '/')}"
        attachment_blobs.append((arc, raw))
        checksum_lines.append(f"{sha256_bytes(raw)}  {arc}")
    checksum_bytes = ("\n".join(checksum_lines) + "\n").encode("utf-8")

    with zipfile.ZipFile(target, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("manifest.json", manifest_bytes)
        zf.writestr("data.json", data_bytes)
        zf.writestr("checksums.sha256", checksum_bytes)
        for arc, raw in attachment_blobs:
            zf.writestr(arc, raw)
    return target


def unpack_zip(path: Path | str) -> tuple[ExportEnvelope, dict[str, bytes]]:
    """Return envelope and attachment map {relative_path: bytes}. Verify checksums."""
    source = Path(path)
    if not source.is_file():
        raise ExchangeError(f"ZIP not found: {source}")

    with zipfile.ZipFile(source, "r") as zf:
        names = set(zf.namelist())
        if "data.json" not in names:
            raise ExchangeError("ZIP missing data.json")
        data_raw = zf.read("data.json")
        checksum_raw = zf.read("checksums.sha256") if "checksums.sha256" in names else b""

        expected: dict[str, str] = {}
        for line in checksum_raw.decode("utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            digest, _, name = line.partition("  ")
            if name:
                expected[name] = digest.lower()

        if expected:
            actual_data = sha256_bytes(data_raw)
            if expected.get("data.json") and expected["data.json"] != actual_data:
                raise ExchangeError("Checksum mismatch for data.json")

        attachments: dict[str, bytes] = {}
        for name in names:
            if name.startswith("attachments/") and not name.endswith("/"):
                blob = zf.read(name)
                if expected.get(name) and expected[name] != sha256_bytes(blob):
                    raise ExchangeError(f"Checksum mismatch for {name}")
                attachments[name[len("attachments/") :]] = blob

        payload = json.loads(data_raw.decode("utf-8"))
        if not isinstance(payload, dict):
            raise ExchangeError("data.json root must be an object")
        return ExportEnvelope.from_dict(payload), attachments


def load_exchange_file(path: Path | str) -> tuple[ExportEnvelope, dict[str, bytes]]:
    """Load .json or .zip exchange package."""
    source = Path(path)
    suffix = source.suffix.lower()
    if suffix == ".zip":
        return unpack_zip(source)
    if suffix == ".json":
        return read_json(source), {}
    raise ExchangeError(f"Unsupported exchange file type: {suffix}")

"""Password hashing for local suite accounts (PBKDF2-HMAC-SHA256)."""

from __future__ import annotations

import hashlib
import hmac
import secrets

_ITERATIONS = 200_000
_SALT_BYTES = 16
_HASH_BYTES = 32


def hash_password(password: str, *, salt: str | None = None) -> tuple[str, str]:
    """Return (hex_hash, hex_salt)."""
    cleaned = password.strip()
    if not cleaned:
        raise ValueError("Password must not be empty")
    salt_bytes = bytes.fromhex(salt) if salt else secrets.token_bytes(_SALT_BYTES)
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        cleaned.encode("utf-8"),
        salt_bytes,
        _ITERATIONS,
        dklen=_HASH_BYTES,
    )
    return digest.hex(), salt_bytes.hex()


def verify_password(password: str, password_hash: str, salt: str) -> bool:
    try:
        candidate, _ = hash_password(password, salt=salt)
    except ValueError:
        return False
    return hmac.compare_digest(candidate, password_hash)

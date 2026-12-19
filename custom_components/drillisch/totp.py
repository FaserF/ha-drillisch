"""Pure-stdlib RFC 6238 TOTP generator for Drillisch 2FA support."""

from __future__ import annotations

import base64
import hashlib
import hmac
import struct
import time

TOTP_PERIOD_SECONDS = 30
TOTP_DIGITS = 6


def normalize_totp_secret(secret: str) -> str:
    """Normalize a user-provided Base32 TOTP secret (strip spaces/hyphens/padding)."""
    cleaned = "".join(ch for ch in secret.strip().upper() if ch not in (" ", "-", "\t"))
    return cleaned


def is_valid_totp_secret(secret: str) -> bool:
    """Return True if the provided string is a valid Base32 TOTP secret."""
    normalized = normalize_totp_secret(secret)
    if not normalized:
        return False
    pad_len = (-len(normalized)) % 8
    try:
        decoded = base64.b32decode(normalized + ("=" * pad_len), casefold=True)
    except ValueError:
        return False
    return len(decoded) >= 10


def generate_totp_code(
    secret: str,
    *,
    timestamp: float | None = None,
    period: int = TOTP_PERIOD_SECONDS,
    digits: int = TOTP_DIGITS,
) -> str:
    """Generate a 6-digit RFC 6238 HMAC-SHA1 TOTP code."""
    normalized = normalize_totp_secret(secret)
    if not normalized:
        raise ValueError("TOTP secret must not be empty")
    pad_len = (-len(normalized)) % 8
    try:
        key = base64.b32decode(normalized + ("=" * pad_len), casefold=True)
    except ValueError as err:
        raise ValueError("Invalid Base32 TOTP secret") from err

    now = time.time() if timestamp is None else timestamp
    counter = int(now // period)
    msg = struct.pack(">Q", counter)
    digest = hmac.new(key, msg, hashlib.sha1).digest()
    offset = digest[-1] & 0x0F
    code_int = struct.unpack(">I", digest[offset : offset + 4])[0] & 0x7FFFFFFF
    return str(code_int % (10**digits)).zfill(digits)

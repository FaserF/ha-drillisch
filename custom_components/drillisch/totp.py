"""RFC 6238 TOTP helper (delegating to centralized ``scraping_base``)."""

from __future__ import annotations

from .scraping_base import (
    generate_totp_code as _base_generate_totp_code,
)
from .scraping_base import (
    is_valid_totp_secret,
    normalize_totp_secret,
)


def generate_totp_code(
    secret: str,
    *,
    timestamp: float | None = None,
    interval: int = 30,
    digits: int = 6,
) -> str:
    """Generate an RFC 6238 TOTP code (preserves backward-compatible signature)."""
    if not normalize_totp_secret(secret):
        raise ValueError("TOTP secret is empty")
    return _base_generate_totp_code(
        secret,
        for_time=timestamp,
        interval=interval,
        digits=digits,
    )


__all__ = [
    "generate_totp_code",
    "is_valid_totp_secret",
    "normalize_totp_secret",
]

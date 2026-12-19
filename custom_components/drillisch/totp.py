"""RFC 6238 TOTP helper (delegating to centralized ``scraping_base``)."""

from __future__ import annotations

from .scraping_base import (
    generate_totp_code,
    is_valid_totp_secret,
    normalize_totp_secret,
)

__all__ = [
    "generate_totp_code",
    "is_valid_totp_secret",
    "normalize_totp_secret",
]

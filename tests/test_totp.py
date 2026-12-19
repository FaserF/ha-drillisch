"""Unit tests for Drillisch RFC 6238 TOTP helper."""

from __future__ import annotations

import pytest

from custom_components.drillisch.totp import (
    generate_totp_code,
    is_valid_totp_secret,
    normalize_totp_secret,
)

# RFC 6238 test secret ("12345678901234567890" base32-encoded)
RFC_SECRET = "GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQ"


def test_normalize_totp_secret() -> None:
    assert normalize_totp_secret(" gezd-gnbv gy3t qojq ") == "GEZDGNBVGY3TQOJQ"


def test_is_valid_totp_secret() -> None:
    assert is_valid_totp_secret(RFC_SECRET) is True
    assert is_valid_totp_secret("not-valid-***") is False
    assert is_valid_totp_secret("") is False
    assert is_valid_totp_secret("AAAA") is False  # too short


def test_generate_totp_rfc6238_vector() -> None:
    # RFC 6238 Appendix B: T=59 -> 94287082 (8 digits) -> last 6 digits 287082
    assert generate_totp_code(RFC_SECRET, timestamp=59, digits=6) == "287082"
    assert generate_totp_code(RFC_SECRET, timestamp=59, digits=8) == "94287082"


def test_generate_totp_invalid_raises() -> None:
    with pytest.raises(ValueError, match="empty"):
        generate_totp_code("")
    with pytest.raises(ValueError, match="Invalid Base32"):
        generate_totp_code("!!!INVALID!!!")

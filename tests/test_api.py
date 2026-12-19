"""Unit tests for DrillischApiClient login, 2FA, and session renewal."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import AsyncMock

import pytest

from custom_components.drillisch.api import (
    DrillischApiClient,
    DrillischTwoFactorRequiredError,
)
from custom_components.drillisch.exceptions import DrillischAuthError

FIXTURES = Path(__file__).resolve().parent / "fixtures"


@pytest.mark.asyncio
async def test_login_prompts_2fa_when_no_secret() -> None:
    login_html = (FIXTURES / "login_sanitized.html").read_text(encoding="utf-8")
    two_fa_html = (FIXTURES / "two_fa_sanitized.html").read_text(encoding="utf-8")

    client = DrillischApiClient(
        brand_slug="gmx_freephone",
        base_url="https://service.freephone.gmx.net/",
        username="user",
        password="secret",
    )
    client._request = AsyncMock(  # type: ignore[method-assign]
        side_effect=[
            (200, "https://service.freephone.gmx.net/", login_html),
            (200, "https://service.freephone.gmx.net/login/2fa", two_fa_html),
        ]
    )
    with pytest.raises(DrillischTwoFactorRequiredError):
        await client.async_login()
    assert client.is_authenticated is False


@pytest.mark.asyncio
async def test_login_with_totp_secret_and_fetch_account() -> None:
    login_html = (FIXTURES / "login_sanitized.html").read_text(encoding="utf-8")
    two_fa_html = (FIXTURES / "two_fa_sanitized.html").read_text(encoding="utf-8")
    start_html = (FIXTURES / "start_sanitized.html").read_text(encoding="utf-8")

    client = DrillischApiClient(
        brand_slug="gmx_freephone",
        base_url="https://service.freephone.gmx.net/",
        username="user",
        password="secret",
        totp_secret="GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQ",
    )
    client._request = AsyncMock(  # type: ignore[method-assign]
        side_effect=[
            (200, "https://service.freephone.gmx.net/", login_html),
            (200, "https://service.freephone.gmx.net/login/2fa", two_fa_html),
            (200, "https://service.freephone.gmx.net/start", start_html),
            (200, "https://service.freephone.gmx.net/start", start_html),
        ]
    )
    account = await client.async_get_account()
    assert client.is_authenticated is True
    assert len(account.contracts) == 1
    assert next(iter(account.contracts.values())).data_used_mb == 431.0


@pytest.mark.asyncio
async def test_submit_2fa_invalid_code_raises() -> None:
    login_html = (FIXTURES / "login_sanitized.html").read_text(encoding="utf-8")
    two_fa_html = (FIXTURES / "two_fa_sanitized.html").read_text(encoding="utf-8")

    client = DrillischApiClient(
        brand_slug="gmx_freephone",
        base_url="https://service.freephone.gmx.net/",
        username="user",
        password="secret",
    )
    client._request = AsyncMock(  # type: ignore[method-assign]
        side_effect=[
            (200, "https://service.freephone.gmx.net/", login_html),
            (200, "https://service.freephone.gmx.net/login/2fa", two_fa_html),
        ]
    )
    with pytest.raises(DrillischTwoFactorRequiredError):
        await client.async_login()
    with pytest.raises(DrillischAuthError, match="6 digits"):
        await client.async_submit_2fa(totp_code="abc")

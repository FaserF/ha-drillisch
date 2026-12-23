"""Wave 4 coordinator tests for Drillisch Servicewelt (anti-ban, backoff, Tier-2 preservation)."""

from __future__ import annotations

import time
from datetime import datetime
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from custom_components.drillisch import coordinator
from custom_components.drillisch.exceptions import (
    DrillischAuthError,
    DrillischConnectionError,
    DrillischParseError,
    DrillischRateLimitError,
)
from custom_components.drillisch.models import DrillischAccount, DrillischContract


def _make_coord(
    client: MagicMock | None = None, **kw
) -> coordinator.DrillischDataUpdateCoordinator:
    entry = MagicMock(entry_id="d1")
    return coordinator.DrillischDataUpdateCoordinator(
        MagicMock(), entry, client or MagicMock(), scan_interval_hours=6, **kw
    )


def test_quiet_window_and_backoff_math() -> None:
    assert coordinator.is_night_quiet_window(datetime(2026, 12, 23, 23, 30)) is True
    assert coordinator.is_night_quiet_window(datetime(2026, 12, 23, 4, 0)) is True
    assert coordinator.is_night_quiet_window(datetime(2026, 12, 23, 12, 0)) is False
    assert coordinator.compute_backoff_seconds(0) == 0
    assert coordinator.compute_backoff_seconds(1) == 900
    assert coordinator.compute_backoff_seconds(2) == 1800
    assert coordinator.compute_backoff_seconds(20) == coordinator.MAX_BACKOFF_SECONDS


@pytest.mark.asyncio
async def test_manual_refresh_cooldown_and_extended_due() -> None:
    coord = _make_coord(enable_extended_poll=True, defer_extended_once=False)
    coord.async_request_refresh = AsyncMock()
    assert coord.is_extended_poll_due() is True
    coord._defer_extended_once = True
    assert coord.is_extended_poll_due() is False
    coord._defer_extended_once = False

    assert await coord.async_manual_refresh() is True
    assert await coord.async_manual_refresh() is False
    coord.async_request_refresh.assert_awaited_once()

    coord.set_night_pause(False)
    assert coord.night_pause_enabled is False


@pytest.mark.asyncio
async def test_update_data_tier2_preservation_and_errors() -> None:
    client = MagicMock()
    coord = _make_coord(client=client, night_pause=True)

    c1 = DrillischContract(contract_id="c1", pin1="1234", network="o2")
    client.async_get_account = AsyncMock(
        return_value=DrillischAccount("sim24", "https://sim24.de", {"c1": c1})
    )
    data = await coord._async_update_data()
    assert data["c1"].pin1 == "1234"
    assert coord._last_extended_poll_monotonic > 0

    # Cached backoff returns existing data
    coord.data = data
    coord._backoff_until_monotonic = time.monotonic() + 300
    assert await coord._async_update_data() == data

    # Night pause returns cached data
    coord._backoff_until_monotonic = 0.0
    with patch.object(coordinator, "is_night_quiet_window", return_value=True):
        assert await coord._async_update_data() == data

    # Tier-1 poll preserves Tier-2 fields
    coord._night_pause = False
    c1_fresh = DrillischContract(contract_id="c1", data_remaining_mb=900.0)
    client.async_get_account = AsyncMock(
        return_value=DrillischAccount("sim24", "https://sim24.de", {"c1": c1_fresh})
    )
    updated = await coord._async_update_data()
    assert updated["c1"].pin1 == "1234"
    assert updated["c1"].network == "o2"

    # Error paths
    coord.data = None
    for exc in (
        DrillischAuthError("bad auth"),
        DrillischConnectionError("down"),
        DrillischRateLimitError("429"),
        DrillischParseError("bad html"),
    ):
        client.async_get_account = AsyncMock(side_effect=exc)
        with pytest.raises(Exception):
            await coord._async_update_data()

    assert coord._consecutive_rate_limits == 1

    client.async_get_account = AsyncMock(
        return_value=DrillischAccount("sim24", "https://sim24.de", {})
    )
    with pytest.raises(Exception, match="no active contracts"):
        await coord._async_update_data()

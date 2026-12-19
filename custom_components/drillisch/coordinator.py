"""DataUpdateCoordinator for Drillisch Servicewelt (with anti-ban protection)."""

from __future__ import annotations

import logging
import random
import time
from datetime import datetime, timedelta

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import (
    DataUpdateCoordinator,
    UpdateFailed,
    UpdateFailedUnreachable,
)
from homeassistant.util import dt as dt_util

from .api import DrillischApiClient
from .const import (
    DEFAULT_EXTENDED_POLL_DAYS,
    DOMAIN,
    MANUAL_REFRESH_COOLDOWN_SECONDS,
    MAX_BACKOFF_SECONDS,
    NIGHT_PAUSE_END_HOUR,
    NIGHT_PAUSE_START_HOUR,
    POLL_JITTER_SECONDS,
    START_PATH,
)
from .exceptions import (
    DrillischAuthError,
    DrillischConnectionError,
    DrillischParseError,
    DrillischRateLimitError,
)
from .models import DrillischContract
from .parser import parse_start_page

_LOGGER = logging.getLogger(__name__)


def is_night_quiet_window(now: datetime | None = None) -> bool:
    """Return True if local time falls in the default night quiet window (23:00–06:00)."""
    current = now if now is not None else dt_util.now()
    hour = current.hour
    return hour >= NIGHT_PAUSE_START_HOUR or hour < NIGHT_PAUSE_END_HOUR


def compute_backoff_seconds(consecutive_failures: int) -> int:
    """Compute exponential anti-ban backoff (15m, 30m, 60m, ... capped at 6h)."""
    if consecutive_failures <= 0:
        return 0
    return min(900 * (2 ** (consecutive_failures - 1)), MAX_BACKOFF_SECONDS)


class DrillischDataUpdateCoordinator(
    DataUpdateCoordinator[dict[str, DrillischContract]]
):
    """Coordinator managing smartphone-realistic, anti-ban polling of Servicewelt."""

    def __init__(
        self,
        hass: HomeAssistant,
        config_entry: ConfigEntry,
        client: DrillischApiClient,
        scan_interval_hours: int,
        *,
        night_pause: bool = True,
        enable_extended_poll: bool = True,
        extended_poll_days: int = DEFAULT_EXTENDED_POLL_DAYS,
    ) -> None:
        self._base_interval_seconds = max(scan_interval_hours, 1) * 3600
        self._night_pause = night_pause
        self._enable_extended_poll = enable_extended_poll
        self._extended_poll_days = max(extended_poll_days, 1)
        self._last_extended_poll_monotonic = 0.0
        self._consecutive_rate_limits = 0
        self._backoff_until_monotonic = 0.0
        self._last_manual_refresh_monotonic = 0.0
        super().__init__(
            hass,
            _LOGGER,
            name=f"{DOMAIN}_{config_entry.entry_id}",
            config_entry=config_entry,
            update_interval=timedelta(seconds=self._base_interval_seconds),
        )
        self.client = client

    @property
    def night_pause_enabled(self) -> bool:
        """Return True if anti-ban night pause is enabled."""
        return self._night_pause

    def set_night_pause(self, enabled: bool) -> None:
        """Update anti-ban night pause state immediately."""
        self._night_pause = enabled

    def is_extended_poll_due(self) -> bool:
        """Return True when the monthly/rarely-used Tier-2 poll is due."""
        if not self._enable_extended_poll:
            return False
        if self._last_extended_poll_monotonic <= 0:
            return True
        elapsed = time.monotonic() - self._last_extended_poll_monotonic
        return elapsed >= self._extended_poll_days * 86400

    async def async_ingest_live_page(self, path: str, html: str) -> bool:
        """Passively parse HTML fetched by the embedded Web UI to update HA state.

        Zero extra HTTP requests are made; returns True if entities were updated.
        """
        normalized = "/" + path.lstrip("/").split("?", 1)[0]
        if normalized == START_PATH:
            try:
                parsed = parse_start_page(html)
            except DrillischParseError:
                return False
            if parsed:
                merged = dict(self.data) if self.data else {}
                merged.update(parsed)
                self.async_set_updated_data(merged)
                return True
        return False

    def _schedule_next_interval(self) -> None:
        """Apply slight random jitter (±15 min) so polling never hits on the exact second."""
        jitter = random.randint(-POLL_JITTER_SECONDS, POLL_JITTER_SECONDS)
        next_seconds = max(1800, self._base_interval_seconds + jitter)
        self.update_interval = timedelta(seconds=next_seconds)

    async def async_manual_refresh(self) -> bool:
        """Trigger a manual refresh respecting a 60s anti-ban cooldown."""
        now_mono = time.monotonic()
        elapsed = now_mono - self._last_manual_refresh_monotonic
        if (
            self._last_manual_refresh_monotonic > 0
            and elapsed < MANUAL_REFRESH_COOLDOWN_SECONDS
        ):
            _LOGGER.debug(
                "Ignoring manual refresh during anti-ban cooldown (%.0fs left)",
                MANUAL_REFRESH_COOLDOWN_SECONDS - elapsed,
            )
            return False
        self._last_manual_refresh_monotonic = now_mono
        await self.async_request_refresh()
        return True

    async def _async_update_data(self) -> dict[str, DrillischContract]:
        """Fetch latest contract data with night slowdown and exponential backoff."""
        now_mono = time.monotonic()

        # Respect active anti-ban backoff window if we already have cached data
        if now_mono < self._backoff_until_monotonic and self.data:
            remaining = int(self._backoff_until_monotonic - now_mono)
            _LOGGER.debug(
                "Skipping poll due to active anti-ban backoff (%ds left)", remaining
            )
            return self.data

        # Night slowdown (enabled by default, opt-out in options): reuse cached data overnight
        if self._night_pause and self.data and is_night_quiet_window():
            _LOGGER.debug(
                "Night pause active (23:00–06:00); returning cached Servicewelt data"
            )
            self._schedule_next_interval()
            return self.data

        try:
            account = await self.client.async_get_account()
        except DrillischAuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except DrillischConnectionError as err:
            raise UpdateFailedUnreachable(str(err)) from err
        except DrillischRateLimitError as err:
            self._consecutive_rate_limits += 1
            delay = compute_backoff_seconds(self._consecutive_rate_limits)
            self._backoff_until_monotonic = time.monotonic() + delay
            _LOGGER.warning(
                "Drillisch rate limit detected; backing off for %d minutes",
                delay // 60,
            )
            raise UpdateFailed(str(err)) from err
        except DrillischParseError as err:
            raise UpdateFailed(str(err)) from err

        if not account.contracts:
            raise UpdateFailed("Servicewelt returned no active contracts")

        self._consecutive_rate_limits = 0
        self._backoff_until_monotonic = 0.0
        self._schedule_next_interval()
        return account.contracts

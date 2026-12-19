"""DataUpdateCoordinator for Drillisch Servicewelt."""

from __future__ import annotations

import logging
from datetime import timedelta

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import (
    DataUpdateCoordinator,
    UpdateFailed,
    UpdateFailedUnreachable,
)

from .api import DrillischApiClient
from .const import DOMAIN
from .exceptions import (
    DrillischAuthError,
    DrillischConnectionError,
    DrillischParseError,
    DrillischRateLimitError,
)
from .models import DrillischContract

_LOGGER = logging.getLogger(__name__)


class DrillischDataUpdateCoordinator(
    DataUpdateCoordinator[dict[str, DrillischContract]]
):
    """Coordinator managing periodic polling of Drillisch Servicewelt contracts."""

    def __init__(
        self,
        hass: HomeAssistant,
        config_entry: ConfigEntry,
        client: DrillischApiClient,
        scan_interval_hours: int,
    ) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name=f"{DOMAIN}_{config_entry.entry_id}",
            config_entry=config_entry,
            update_interval=timedelta(hours=scan_interval_hours),
        )
        self.client = client

    async def _async_update_data(self) -> dict[str, DrillischContract]:
        """Fetch latest contract data from Servicewelt."""
        try:
            account = await self.client.async_get_account()
        except DrillischAuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except DrillischConnectionError as err:
            raise UpdateFailedUnreachable(str(err)) from err
        except (DrillischRateLimitError, DrillischParseError) as err:
            raise UpdateFailed(str(err)) from err

        if not account.contracts:
            raise UpdateFailed("Servicewelt returned no active contracts")
        return account.contracts

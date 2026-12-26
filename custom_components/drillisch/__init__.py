"""The Drillisch Servicewelt Home Assistant integration."""

from __future__ import annotations

import asyncio
import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_PASSWORD, CONF_USERNAME, Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import DrillischApiClient
from .const import (
    CONF_BASE_URL,
    CONF_BRAND,
    CONF_ENABLE_EXTENDED_POLL,
    CONF_ENABLE_PORTAL_PANEL,
    CONF_EXTENDED_POLL_DAYS,
    CONF_NIGHT_PAUSE,
    CONF_SCAN_INTERVAL_HOURS,
    CONF_TOTP_SECRET,
    DEFAULT_BRAND,
    DEFAULT_EXTENDED_POLL_DAYS,
    DEFAULT_SCAN_INTERVAL_HOURS,
    DOMAIN,
    DRILLISCH_BRANDS,
)
from .coordinator import DrillischDataUpdateCoordinator
from .frontend.panel import async_setup_panel
from .pii_migration import async_sanitize_entry_and_registry
from .portal_proxy import async_register_portal_panel, async_remove_portal_panel
from .standalone_pwa import async_register_standalone_pwa
from .ws_api import async_register_ws_api

_LOGGER = logging.getLogger(__name__)

PLATFORMS: list[Platform] = [
    Platform.SENSOR,
    Platform.BINARY_SENSOR,
    Platform.BUTTON,
    Platform.SWITCH,
    Platform.UPDATE,
]

type DrillischConfigEntry = ConfigEntry[DrillischDataUpdateCoordinator]


async def async_setup_entry(hass: HomeAssistant, entry: DrillischConfigEntry) -> bool:
    """Set up Drillisch Servicewelt from a config entry."""
    await async_sanitize_entry_and_registry(hass, entry, "Drillisch")
    brand = str(entry.data.get(CONF_BRAND, DEFAULT_BRAND))
    base_url = str(
        entry.data.get(CONF_BASE_URL)
        or (
            DRILLISCH_BRANDS[brand].base_url
            if brand in DRILLISCH_BRANDS
            else DRILLISCH_BRANDS[DEFAULT_BRAND].base_url
        )
    )
    scan_interval_hours = int(
        entry.options.get(CONF_SCAN_INTERVAL_HOURS, DEFAULT_SCAN_INTERVAL_HOURS)
    )
    session = async_get_clientsession(hass)
    client = DrillischApiClient(
        brand_slug=brand,
        base_url=base_url,
        username=str(entry.data[CONF_USERNAME]),
        password=str(entry.data[CONF_PASSWORD]),
        session=session,
        totp_secret=entry.data.get(CONF_TOTP_SECRET) or None,
    )

    night_pause = bool(entry.options.get(CONF_NIGHT_PAUSE, True))
    enable_extended_poll = bool(entry.options.get(CONF_ENABLE_EXTENDED_POLL, True))
    extended_poll_days = int(
        entry.options.get(CONF_EXTENDED_POLL_DAYS, DEFAULT_EXTENDED_POLL_DAYS)
    )
    coordinator = DrillischDataUpdateCoordinator(
        hass,
        entry,
        client,
        scan_interval_hours,
        night_pause=night_pause,
        enable_extended_poll=enable_extended_poll,
        extended_poll_days=extended_poll_days,
        defer_extended_once=True,
    )
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    async def _async_deferred_refresh() -> None:
        from homeassistant.const import EVENT_HOMEASSISTANT_STARTED

        if not hass.is_running:
            started = asyncio.Event()
            unsub = hass.bus.async_listen_once(
                EVENT_HOMEASSISTANT_STARTED, lambda _ev: started.set()
            )
            try:
                await asyncio.wait_for(started.wait(), timeout=120)
            except TimeoutError:
                unsub()
            jitter = 1.0 + (hash(entry.entry_id) % 140) / 10.0
            await asyncio.sleep(jitter)
        await coordinator.async_refresh()
        if not coordinator.last_update_success:
            _LOGGER.warning(
                "Initial deferred Drillisch refresh failed for %s: %s",
                entry.entry_id,
                coordinator.last_exception,
            )
        if enable_extended_poll and coordinator.data:
            await coordinator.async_refresh_extended()

    entry.async_create_background_task(
        hass,
        _async_deferred_refresh(),
        f"{DOMAIN}_deferred_refresh_{entry.entry_id}",
    )

    async_register_ws_api(hass)
    await async_register_standalone_pwa(hass)
    if entry.options.get(CONF_ENABLE_PORTAL_PANEL, True):
        async_register_portal_panel(hass, entry)
        entry.async_on_unload(await async_setup_panel(hass, show_in_sidebar=True))

    entry.async_on_unload(entry.add_update_listener(_async_options_updated))
    return True


async def _async_options_updated(
    hass: HomeAssistant, entry: DrillischConfigEntry
) -> None:
    """Reload the entry when options change."""
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: DrillischConfigEntry) -> bool:
    """Unload a Drillisch Servicewelt config entry."""
    async_remove_portal_panel(hass, entry)
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)

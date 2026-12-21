"""Admin-only WebSocket API exposing Drillisch portal URLs to the embedded HA-UI panel."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from .const import (
    CONF_BRAND,
    CONF_DEFAULT_PANEL_PATH,
    CONF_ENABLE_PORTAL_PANEL,
    DEFAULT_BRAND,
    DOMAIN,
    PORTAL_PROXY_URL_PREFIX,
    START_PATH,
)

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant


def build_portal_info_payload(hass: HomeAssistant) -> dict[str, list[dict[str, str]]]:
    """Build the admin-only portal URL list for all active Drillisch entries."""
    tokens: dict[str, str] = hass.data.get("drillisch_portal_tokens", {})
    entries: list[dict[str, str]] = []
    for entry in hass.config_entries.async_entries(DOMAIN):
        if not entry.options.get(CONF_ENABLE_PORTAL_PANEL, True):
            continue
        token = tokens.get(entry.entry_id)
        if not token:
            continue
        default_path = str(entry.options.get(CONF_DEFAULT_PANEL_PATH, START_PATH))
        normalized_start = "/" + default_path.lstrip("/")
        entries.append(
            {
                "entry_id": entry.entry_id,
                "title": entry.title,
                "brand": str(entry.data.get(CONF_BRAND, DEFAULT_BRAND)),
                "portal_url": f"{PORTAL_PROXY_URL_PREFIX}/{entry.entry_id}/{token}{normalized_start}",
            }
        )
    return {"entries": entries}


def async_register_ws_api(hass: HomeAssistant) -> None:
    """Register Drillisch panel WebSocket commands once."""
    key = f"{DOMAIN}_ws_registered"
    if hass.data.get(key):
        return
    from homeassistant.components import websocket_api
    from homeassistant.core import callback

    @websocket_api.require_admin
    @websocket_api.websocket_command(
        {websocket_api.vol.Required("type"): "drillisch/portal_info"}
    )
    @callback
    def ws_portal_info(
        inner_hass: HomeAssistant,
        connection: websocket_api.ActiveConnection,
        msg: dict[str, Any],
    ) -> None:
        """Return active Drillisch portal proxy URLs for admin users."""
        connection.send_result(msg["id"], build_portal_info_payload(inner_hass))

    websocket_api.async_register_command(hass, ws_portal_info)
    hass.data[key] = True

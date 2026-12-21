"""Opt-in Standalone PWA HTTP routes for Drillisch (Nginx + HA OIDC Server)."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import TYPE_CHECKING

from .const import (
    CONF_ENABLE_STANDALONE_PWA,
    CONF_PWA_AUTH_MODE,
    CONF_PWA_OIDC_ISSUER,
    DOMAIN,
    PANEL_TITLE,
)

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

_LOGGER = logging.getLogger(__name__)
STATIC_PANEL_DIR = Path(__file__).parent / "static" / "panel"


def _get_pwa_settings(hass: HomeAssistant) -> tuple[bool, str, str]:
    enabled = False
    auth_mode = "ingress_only"
    issuer = ""
    for entry in hass.config_entries.async_entries(DOMAIN):
        if entry.options.get(CONF_ENABLE_STANDALONE_PWA, False):
            enabled = True
            auth_mode = str(entry.options.get(CONF_PWA_AUTH_MODE, "ingress_only"))
            issuer = str(entry.options.get(CONF_PWA_OIDC_ISSUER, "")).strip()
            break
    return enabled, auth_mode, issuer


async def async_register_standalone_pwa(hass: HomeAssistant) -> bool:
    """Register opt-in standalone PWA routes using centralized faserf_ha_templates."""
    key = f"{DOMAIN}_standalone_pwa_registered"
    if hass.data.get(key):
        return True
    enabled, auth_mode, issuer = _get_pwa_settings(hass)
    if not enabled:
        return False
    try:
        from faserf_ha_templates.standalone_pwa import async_setup_standalone_pwa
        from faserf_ha_templates.standalone_pwa_assets import StandalonePwaConfig
    except ImportError:
        _LOGGER.warning(
            "faserf_ha_templates.standalone_pwa not installed; skipping external PWA registration"
        )
        return False

    def _get_auth_mode(_h: HomeAssistant) -> str:
        return _get_pwa_settings(_h)[1]

    def _get_allowed_groups(_h: HomeAssistant) -> tuple[str, ...]:
        return ()

    def _get_issuer(_h: HomeAssistant) -> str | None:
        return issuer or None

    config = StandalonePwaConfig(
        domain=DOMAIN,
        title=PANEL_TITLE,
        short_name="Servicewelt",
        element="drillisch-panel",
        static_pwa_dir=STATIC_PANEL_DIR,
        entry_js="drillisch-panel.js",
        ws_prefix="drillisch/",
        icon_192_url="/drillisch_static/brand/icon.png",
        icon_512_url="/drillisch_static/brand/icon.png",
        get_auth_mode=_get_auth_mode,
        get_allowed_groups=_get_allowed_groups,
        get_oidc_issuer=_get_issuer,
        theme_color="#0f172a",
        background_color="#0b1120",
    )
    await async_setup_standalone_pwa(hass, config)
    _LOGGER.info("Registered Drillisch standalone PWA (auth=%s)", auth_mode)
    return True

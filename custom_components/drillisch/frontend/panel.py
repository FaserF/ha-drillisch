"""Embedded HA-UI panel registration for Drillisch Servicewelt."""

from __future__ import annotations

from typing import TYPE_CHECKING, Final

from ..const import DOMAIN, PANEL_ICON, PANEL_TITLE, PANEL_URL_PATH
from .panel_loader import async_setup_ha_panel_frontend

if TYPE_CHECKING:
    from homeassistant.core import CALLBACK_TYPE, HomeAssistant

PANEL_ELEMENT: Final = "drillisch-panel"
PANEL_ENTRY: Final = "drillisch-panel.js"
DEFAULT_SHOW_IN_SIDEBAR: Final = True


async def async_setup_panel(
    hass: HomeAssistant, *, show_in_sidebar: bool | None = None
) -> CALLBACK_TYPE:
    """Register embedded Drillisch Servicewelt custom panel."""
    sidebar = DEFAULT_SHOW_IN_SIDEBAR if show_in_sidebar is None else show_in_sidebar
    return await async_setup_ha_panel_frontend(
        hass,
        domain=DOMAIN,
        url_path=PANEL_URL_PATH,
        title=PANEL_TITLE,
        icon=PANEL_ICON,
        element=PANEL_ELEMENT,
        entry=PANEL_ENTRY,
        show_in_sidebar=sidebar,
        require_admin=True,
    )

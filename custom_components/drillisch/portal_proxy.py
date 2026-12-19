"""Authenticated reverse-proxy view & sidebar panel for Drillisch Servicewelt."""

from __future__ import annotations

import hmac
import logging
import re
import secrets

from aiohttp import web
from homeassistant.components.frontend import (
    async_register_built_in_panel,
    async_remove_panel,
)
from homeassistant.components.http import HomeAssistantView
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from .api import DrillischApiClient
from .const import (
    PANEL_ICON,
    PANEL_TITLE,
    PANEL_URL_PATH,
    PORTAL_PROXY_URL_PREFIX,
)
from .exceptions import DrillischError

_LOGGER = logging.getLogger(__name__)

_HREF_SRC_ACTION_RE = re.compile(
    rb'(?P<attr>\b(?:href|src|action)=["\'])/(?!/)',
    re.IGNORECASE,
)


def rewrite_html_paths(html: bytes, proxy_base: str) -> bytes:
    """Rewrite root-relative HTML URLs so navigation stays inside the HA proxy."""
    prefix = proxy_base.rstrip("/").encode("ascii") + b"/"
    return _HREF_SRC_ACTION_RE.sub(lambda m: m.group("attr") + prefix, html)


class DrillischPortalProxyView(HomeAssistantView):
    """Token-protected Home Assistant proxy exposing the logged-in Servicewelt portal.

    Home Assistant's built-in iframe panel does not attach Bearer auth headers,
    so the view uses a per-entry unguessable capability token in the URL path
    (only exposed to admins via ``require_admin=True`` on the panel).
    """

    requires_auth = False
    url = f"{PORTAL_PROXY_URL_PREFIX}/{{entry_id}}/{{token}}/{{path:.*}}"
    name = "api:drillisch:portal"

    def __init__(self, hass: HomeAssistant) -> None:
        self._hass = hass

    def _get_client(self, entry_id: str) -> DrillischApiClient | None:
        entry = self._hass.config_entries.async_get_entry(entry_id)
        if entry is None or entry.runtime_data is None:
            return None
        return entry.runtime_data.client

    def _validate_token(self, entry_id: str, token: str) -> bool:
        tokens: dict[str, str] = self._hass.data.get("drillisch_portal_tokens", {})
        expected = tokens.get(entry_id)
        if not expected:
            return False
        return hmac.compare_digest(token, expected)

    async def _handle(
        self, request: web.Request, entry_id: str, token: str, path: str
    ) -> web.Response:
        if not self._validate_token(entry_id, token):
            return web.Response(status=401, text="Unauthorized")

        client = self._get_client(entry_id)
        if client is None:
            return web.Response(status=404, text="Drillisch entry not found")

        body = (
            await request.read() if request.method in ("POST", "PUT", "PATCH") else None
        )
        content_type = request.headers.get("Content-Type")
        try:
            status, resp_ctype, resp_body, location = await client.async_proxy_request(
                request.method,
                path,
                query_string=request.query_string,
                body=body,
                content_type=content_type,
            )
        except DrillischError as err:
            _LOGGER.debug("Portal proxy error: %s", err)
            return web.Response(status=502, text=str(err))

        proxy_base = f"{PORTAL_PROXY_URL_PREFIX}/{entry_id}/{token}"
        headers: dict[str, str] = {}
        if location:
            if location.startswith(client.base_url):
                rel = location[len(client.base_url) :]
                headers["Location"] = f"{proxy_base}/{rel}"
            elif location.startswith("/"):
                headers["Location"] = f"{proxy_base}{location}"
            else:
                headers["Location"] = location

        if "text/html" in resp_ctype.lower():
            resp_body = rewrite_html_paths(resp_body, proxy_base)

        return web.Response(
            status=status,
            body=resp_body,
            content_type=resp_ctype.split(";")[0].strip(),
            headers=headers,
        )

    async def get(
        self, request: web.Request, entry_id: str, token: str, path: str
    ) -> web.Response:
        """Handle proxied GET requests."""
        return await self._handle(request, entry_id, token, path)

    async def post(
        self, request: web.Request, entry_id: str, token: str, path: str
    ) -> web.Response:
        """Handle proxied POST requests."""
        return await self._handle(request, entry_id, token, path)


def async_register_portal_panel(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Register the proxy view and iframe sidebar panel for an entry."""
    if not hass.data.get("drillisch_proxy_registered"):
        hass.http.register_view(DrillischPortalProxyView(hass))
        hass.data["drillisch_proxy_registered"] = True

    tokens: dict[str, str] = hass.data.setdefault("drillisch_portal_tokens", {})
    token = tokens.setdefault(entry.entry_id, secrets.token_urlsafe(24))

    panel_url = f"{PANEL_URL_PATH}-{entry.entry_id[:8]}"
    async_register_built_in_panel(
        hass,
        component_name="iframe",
        sidebar_title=PANEL_TITLE,
        sidebar_icon=PANEL_ICON,
        frontend_url_path=panel_url,
        config={"url": f"{PORTAL_PROXY_URL_PREFIX}/{entry.entry_id}/{token}/start"},
        require_admin=True,
        update=True,
    )


def async_remove_portal_panel(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Remove the sidebar panel and revoke the proxy token for an entry."""
    tokens: dict[str, str] = hass.data.get("drillisch_portal_tokens", {})
    tokens.pop(entry.entry_id, None)
    panel_url = f"{PANEL_URL_PATH}-{entry.entry_id[:8]}"
    async_remove_panel(hass, panel_url, warn_if_unknown=False)

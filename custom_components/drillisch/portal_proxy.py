"""Authenticated reverse-proxy view & sidebar panel for Drillisch Servicewelt."""

from __future__ import annotations

import hmac
import logging
import re
import secrets
from typing import Any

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
    CONF_DEFAULT_PANEL_PATH,
    PANEL_ICON,
    PANEL_TITLE,
    PANEL_URL_PATH,
    PORTAL_PROXY_URL_PREFIX,
    START_PATH,
)
from .exceptions import DrillischAuthError, DrillischError

_LOGGER = logging.getLogger(__name__)

_HREF_SRC_ACTION_RE = re.compile(
    rb'(?P<attr>\b(?:href|src|action)=["\'])/(?!/)',
    re.IGNORECASE,
)
_CSS_URL_RE = re.compile(
    rb'(?P<prefix>url\(\s*["\']?)/(?!/)',
    re.IGNORECASE,
)

_REAUTH_NOTICE_HTML = (
    "<!DOCTYPE html><html lang='de'><head><meta charset='utf-8'>"
    "<meta name='viewport' content='width=device-width,initial-scale=1'>"
    "<title>Servicewelt – Anmeldung erforderlich</title>"
    "<style>:root{color-scheme:light dark;--bg:oklch(98% 0.004 260);--surface:oklch(100% 0 0);"
    "--text:oklch(20% 0.015 260);--muted:oklch(45% 0.015 260);--border:oklch(88% 0.008 260)}"
    "@media(prefers-color-scheme:dark){:root{--bg:oklch(14% 0.012 260);--surface:oklch(19% 0.014 260);"
    "--text:oklch(95% 0.006 260);--muted:oklch(72% 0.012 260);--border:oklch(28% 0.016 260)}}"
    "body{font-family:system-ui,-apple-system,sans-serif;background:var(--bg);color:var(--text);"
    "margin:0;min-height:100vh;display:grid;place-items:center;padding:24px}"
    "main{max-width:520px;padding:24px;background:var(--surface);border-radius:16px;"
    "border:1px solid var(--border)}h1{font-size:1.25rem;margin-top:0}"
    "p{line-height:1.55;color:var(--muted);margin-bottom:0}</style></head><body><main>"
    "<h1>Servicewelt-Sitzung abgelaufen</h1>"
    "<p>Die automatische Neuanmeldung war nicht möglich. Bitte melde dich in "
    "Home Assistant unter <strong>Einstellungen → Geräte &amp; Dienste → "
    "Drillisch Servicewelt</strong> erneut an (oder hinterlege deinen Base32-"
    "2FA-Einrichtungsschlüssel für dauerhafte automatische Anmeldung).</p>"
    "</main></body></html>"
)


def rewrite_html_paths(html: bytes, proxy_base: str) -> bytes:
    """Rewrite root-relative HTML and inline CSS URLs to stay inside the HA proxy."""
    prefix = proxy_base.rstrip("/").encode("ascii") + b"/"
    rewritten = _HREF_SRC_ACTION_RE.sub(lambda m: m.group("attr") + prefix, html)
    return _CSS_URL_RE.sub(lambda m: m.group("prefix") + prefix, rewritten)


def rewrite_css_paths(css: bytes, proxy_base: str) -> bytes:
    """Rewrite root-relative url(/...) references inside CSS stylesheets."""
    prefix = proxy_base.rstrip("/").encode("ascii") + b"/"
    return _CSS_URL_RE.sub(lambda m: m.group("prefix") + prefix, css)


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

    def _get_coordinator(self, entry_id: str) -> Any:
        entry = self._hass.config_entries.async_get_entry(entry_id)
        if entry is None or entry.runtime_data is None:
            return None
        return entry.runtime_data

    def _get_client(self, entry_id: str) -> DrillischApiClient | None:
        coordinator = self._get_coordinator(entry_id)
        if coordinator is None:
            return None
        return coordinator.client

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

        coordinator = self._get_coordinator(entry_id)
        if coordinator is None:
            return web.Response(status=404, text="Drillisch entry not found")
        client: DrillischApiClient = coordinator.client

        body = (
            await request.read() if request.method in ("POST", "PUT", "PATCH") else None
        )
        content_type = request.headers.get("Content-Type")
        try:
            (
                status,
                resp_ctype,
                resp_body,
                location,
                disposition,
            ) = await client.async_proxy_request(
                request.method,
                path,
                query_string=request.query_string,
                body=body,
                content_type=content_type,
            )
        except DrillischAuthError as err:
            _LOGGER.warning("Portal proxy authentication required: %s", err)
            return web.Response(
                status=401,
                text=_REAUTH_NOTICE_HTML,
                content_type="text/html",
                charset="utf-8",
            )
        except DrillischError as err:
            _LOGGER.debug("Portal proxy error: %s", err)
            return web.Response(status=502, text=str(err))

        proxy_base = f"{PORTAL_PROXY_URL_PREFIX}/{entry_id}/{token}"
        headers: dict[str, str] = {}
        if disposition:
            headers["Content-Disposition"] = disposition
        if location:
            if location.startswith(client.base_url):
                rel = location[len(client.base_url) :].lstrip("/")
                rewritten_loc = (
                    f"{proxy_base}/{rel}" if rel else f"{proxy_base}{START_PATH}"
                )
            elif location.startswith("/"):
                rewritten_loc = (
                    f"{proxy_base}{location}"
                    if location != "/"
                    else f"{proxy_base}{START_PATH}"
                )
            else:
                rewritten_loc = location

            # Loop breaker: never redirect a request straight back to itself
            current_path = (
                f"{proxy_base}/{(path.lstrip('/') or START_PATH.lstrip('/'))}"
            )
            if status in (301, 302, 303, 307, 308) and (
                rewritten_loc.rstrip("/") == current_path.rstrip("/")
            ):
                _LOGGER.warning(
                    "Portal proxy broke self-redirect loop on %s", current_path
                )
                return web.Response(
                    status=401,
                    text=_REAUTH_NOTICE_HTML,
                    content_type="text/html",
                    charset="utf-8",
                )
            headers["Location"] = rewritten_loc

        ctype_lower = resp_ctype.lower()
        if "text/html" in ctype_lower:
            if status == 200 and resp_body:
                try:
                    html_text = resp_body.decode("utf-8", errors="replace")
                    await coordinator.async_ingest_live_page(
                        f"/{path.lstrip('/')}", html_text
                    )
                except (DrillischError, ValueError, RuntimeError):
                    _LOGGER.debug(
                        "Live piggyback parse skipped for path=/%s", path.lstrip("/")
                    )
            resp_body = rewrite_html_paths(resp_body, proxy_base)
        elif "text/css" in ctype_lower:
            resp_body = rewrite_css_paths(resp_body, proxy_base)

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

    async def head(
        self, request: web.Request, entry_id: str, token: str, path: str
    ) -> web.Response:
        """Handle proxied HEAD requests."""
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

    default_path = str(entry.options.get(CONF_DEFAULT_PANEL_PATH, START_PATH))
    normalized_start = "/" + default_path.lstrip("/")
    panel_url = f"{PANEL_URL_PATH}-{entry.entry_id[:8]}"
    async_register_built_in_panel(
        hass,
        component_name="iframe",
        sidebar_title=PANEL_TITLE,
        sidebar_icon=PANEL_ICON,
        frontend_url_path=panel_url,
        config={
            "url": f"{PORTAL_PROXY_URL_PREFIX}/{entry.entry_id}/{token}{normalized_start}"
        },
        require_admin=True,
        update=True,
    )


def async_remove_portal_panel(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Remove the sidebar panel and revoke the proxy token for an entry."""
    tokens: dict[str, str] = hass.data.get("drillisch_portal_tokens", {})
    tokens.pop(entry.entry_id, None)
    panel_url = f"{PANEL_URL_PATH}-{entry.entry_id[:8]}"
    async_remove_panel(hass, panel_url, warn_if_unknown=False)

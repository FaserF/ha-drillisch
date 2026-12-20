"""Async HTTP client for Drillisch Online GmbH Servicewelt portals."""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass
from urllib.parse import urljoin, urlsplit

import aiohttp

from .const import (
    ACCOUNT_BALANCE_PATH,
    APP_MAIN_DATA_PATH,
    APP_USER_AGENT_HEADER,
    APP_USER_AGENT_VALUE,
    COST_CONTROL_PATH,
    DATA_USAGE_PATH,
    DEFAULT_USER_AGENT,
    EXTENDED_POLL_DELAY_SECONDS,
    INVOICES_PATH,
    PIN_PUK_PATH,
    REQUEST_TIMEOUT_SECONDS,
    START_PATH,
    TARIFF_INFO_PATH,
)
from .exceptions import (
    DrillischAuthError,
    DrillischConnectionError,
    DrillischParseError,
    DrillischRateLimitError,
)
from .models import DrillischAccount
from .parser import (
    extract_alert_message,
    is_2fa_page,
    is_login_page,
    merge_contract_details,
    parse_2fa_form,
    parse_account_balance_page,
    parse_cost_control_page,
    parse_data_usage_page,
    parse_invoices_page,
    parse_login_form,
    parse_pin_puk_page,
    parse_start_page,
    parse_tariff_info_page,
)
from .totp import generate_totp_code

_LOGGER = logging.getLogger(__name__)


def is_login_redirect(status: int, location: str | None, base_url: str) -> bool:
    """Return True if an HTTP redirect sends the user back to the login or 2FA page."""
    if status not in (301, 302, 303, 307, 308) or not location:
        return False
    resolved = urljoin(base_url, location)
    base_parts = urlsplit(base_url)
    loc_parts = urlsplit(resolved)
    if loc_parts.netloc and base_parts.netloc and loc_parts.netloc != base_parts.netloc:
        return False
    path = loc_parts.path.rstrip("/") or "/"
    return path in ("/", "/login") or path.startswith(("/login/", "/public/login"))


class DrillischTwoFactorRequiredError(DrillischAuthError):
    """Raised when Drillisch requests a 2FA/TOTP code and none was provided."""


@dataclass(slots=True)
class PendingTwoFactorChallenge:
    """State preserved between credential POST and interactive 2FA submission."""

    action_url: str
    form_fields: dict[str, str]


class DrillischApiClient:
    """Async client for any Drillisch Online GmbH Servicewelt portal."""

    def __init__(
        self,
        *,
        brand_slug: str,
        base_url: str,
        username: str,
        password: str,
        session: aiohttp.ClientSession | None = None,
        totp_secret: str | None = None,
        timeout: int = REQUEST_TIMEOUT_SECONDS,
    ) -> None:
        self._brand_slug = brand_slug
        self._base_url = base_url.rstrip("/") + "/"
        self._username = username
        self._password = password
        self._totp_secret = totp_secret.strip() if totp_secret else None
        self._timeout = aiohttp.ClientTimeout(total=timeout)
        self._external_session = session is not None
        self._session = session
        self._pending_2fa: PendingTwoFactorChallenge | None = None
        self._authenticated = False
        self._lock = asyncio.Lock()

    @property
    def base_url(self) -> str:
        """Return the normalized Servicewelt base URL."""
        return self._base_url

    @property
    def brand_slug(self) -> str:
        """Return the configured brand slug."""
        return self._brand_slug

    @property
    def is_authenticated(self) -> bool:
        """Return True if the client currently holds an authenticated session."""
        return self._authenticated

    @property
    def has_pending_2fa(self) -> bool:
        """Return True if a 2FA challenge is waiting for code submission."""
        return self._pending_2fa is not None

    @property
    def session(self) -> aiohttp.ClientSession:
        """Return the active aiohttp session (creating a private one if needed)."""
        if self._session is None or self._session.closed:
            self._session = aiohttp.ClientSession(
                cookie_jar=aiohttp.CookieJar(),
                timeout=self._timeout,
                headers={
                    "User-Agent": DEFAULT_USER_AGENT,
                    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                    "Accept-Language": "de-DE,de;q=0.9,en;q=0.8",
                },
            )
            self._external_session = False
        return self._session

    async def async_close(self) -> None:
        """Close the internal aiohttp session if we own it."""
        if (
            not self._external_session
            and self._session is not None
            and not self._session.closed
        ):
            await self._session.close()
        self._authenticated = False

    async def _request(
        self,
        method: str,
        path_or_url: str,
        *,
        data: dict[str, str] | None = None,
        headers: dict[str, str] | None = None,
        allow_redirects: bool = True,
    ) -> tuple[int, str, str]:
        """Perform an async HTTP request and normalize transport errors."""
        url = (
            path_or_url
            if path_or_url.startswith(("http://", "https://"))
            else urljoin(self._base_url, path_or_url)
        )
        req_headers = {"User-Agent": DEFAULT_USER_AGENT}
        if headers:
            req_headers.update(headers)
        try:
            async with self.session.request(
                method,
                url,
                data=data,
                headers=req_headers,
                allow_redirects=allow_redirects,
                timeout=self._timeout,
            ) as resp:
                body = await resp.text()
                if resp.status == 429:
                    raise DrillischRateLimitError(
                        "Servicewelt returned HTTP 429 rate limit"
                    )
                if resp.status >= 500:
                    raise DrillischConnectionError(
                        f"Servicewelt returned HTTP {resp.status} server error"
                    )
                return resp.status, str(resp.url), body
        except (TimeoutError, aiohttp.ClientError) as err:
            raise DrillischConnectionError(
                f"Failed to connect to {self._base_url}: {err}"
            ) from err

    async def async_login(
        self,
        *,
        totp_code: str | None = None,
        backup_code: str | None = None,
    ) -> None:
        """Authenticate against Servicewelt, optionally resolving a 2FA challenge."""
        async with self._lock:
            await self._login_unlocked(totp_code=totp_code, backup_code=backup_code)

    async def _login_unlocked(
        self,
        *,
        totp_code: str | None = None,
        backup_code: str | None = None,
    ) -> None:
        _, _, login_html = await self._request("GET", self._base_url)
        action, fields = parse_login_form(login_html)
        fields["UserLoginType[alias]"] = self._username
        fields["UserLoginType[password]"] = self._password
        fields["UserLoginType[rememberUsername]"] = "1"

        _, final_url, post_html = await self._request("POST", action, data=fields)
        _LOGGER.debug("Login POST redirected to %s", final_url)

        if is_2fa_page(post_html) or "/login/2fa" in final_url:
            fa_action, fa_fields = parse_2fa_form(post_html)
            self._pending_2fa = PendingTwoFactorChallenge(
                action_url=urljoin(self._base_url, fa_action),
                form_fields=fa_fields,
            )
            resolved_code = totp_code
            if not resolved_code and not backup_code and self._totp_secret:
                resolved_code = generate_totp_code(self._totp_secret)
            if not resolved_code and not backup_code:
                raise DrillischTwoFactorRequiredError(
                    "Two-factor authentication code required to log in to Servicewelt"
                )
            await self._submit_2fa_unlocked(
                totp_code=resolved_code, backup_code=backup_code
            )
            return

        if is_login_page(post_html):
            alert = extract_alert_message(post_html)
            raise DrillischAuthError(
                alert or "Invalid Servicewelt username or password"
            )

        self._pending_2fa = None
        self._authenticated = True

    async def async_submit_2fa(
        self,
        *,
        totp_code: str | None = None,
        backup_code: str | None = None,
    ) -> None:
        """Complete a pending interactive 2FA challenge."""
        async with self._lock:
            await self._submit_2fa_unlocked(
                totp_code=totp_code, backup_code=backup_code
            )

    async def _submit_2fa_unlocked(
        self,
        *,
        totp_code: str | None = None,
        backup_code: str | None = None,
    ) -> None:
        if self._pending_2fa is None:
            raise DrillischAuthError("No pending 2FA challenge found")

        fields = dict(self._pending_2fa.form_fields)
        if totp_code:
            code = totp_code.strip()
            if len(code) != 6 or not code.isdigit():
                raise DrillischAuthError("TOTP code must be exactly 6 digits")
            for idx, digit in enumerate(code, start=1):
                fields[f"totpCode_digit_{idx}"] = digit
            fields["totpCode"] = code
            fields["backupCode"] = ""
        elif backup_code:
            fields["totpCode"] = ""
            fields["backupCode"] = backup_code.strip()
        else:
            raise DrillischAuthError(
                "Either a 6-digit TOTP code or backup code is required"
            )

        _, final_url, resp_html = await self._request(
            "POST", self._pending_2fa.action_url, data=fields
        )
        _LOGGER.debug("2FA POST redirected to %s", final_url)

        if (
            is_2fa_page(resp_html)
            or "/login/2fa" in final_url
            or is_login_page(resp_html)
        ):
            alert = extract_alert_message(resp_html)
            raise DrillischAuthError(alert or "Invalid two-factor authentication code")

        self._pending_2fa = None
        self._authenticated = True

    async def async_fetch_start_html(self) -> str:
        """Fetch authenticated /start HTML, automatically re-logging in once if expired."""
        if not self._authenticated:
            await self.async_login()

        _, _, html = await self._request("GET", START_PATH)
        if is_login_page(html) or is_2fa_page(html):
            _LOGGER.debug("Servicewelt session expired; re-authenticating")
            self._authenticated = False
            await self.async_login()
            _, _, html = await self._request("GET", START_PATH)
            if is_login_page(html) or is_2fa_page(html):
                raise DrillischAuthError("Session could not be renewed after re-login")
        return html

    async def async_get_account(
        self, *, include_extended: bool = False
    ) -> DrillischAccount:
        """Fetch and parse account contracts from Servicewelt.

        Tier 1 (always): /start (1 request).
        Tier 2 (only when include_extended=True, default monthly):
        cost control, tariff info, last-month data usage, invoices, balance, SIM/PIN/PUK.
        """
        html = await self.async_fetch_start_html()
        contracts = parse_start_page(html)

        if include_extended and contracts:
            contract = next(iter(contracts.values()))
            subpages = [
                (COST_CONTROL_PATH, parse_cost_control_page),
                (TARIFF_INFO_PATH, parse_tariff_info_page),
                (DATA_USAGE_PATH, parse_data_usage_page),
                (INVOICES_PATH, parse_invoices_page),
                (ACCOUNT_BALANCE_PATH, parse_account_balance_page),
                (PIN_PUK_PATH, parse_pin_puk_page),
            ]
            for path, parser_fn in subpages:
                await asyncio.sleep(EXTENDED_POLL_DELAY_SECONDS)
                try:
                    status, _, body = await self._request("GET", path)
                    if (
                        status == 200
                        and not is_login_page(body)
                        and not is_2fa_page(body)
                    ):
                        merge_contract_details(contract, parser_fn(body))
                except (
                    DrillischConnectionError,
                    DrillischParseError,
                    DrillischRateLimitError,
                ) as err:
                    _LOGGER.debug("Skipping optional subpage %s: %s", path, err)

        return DrillischAccount(
            brand_slug=self._brand_slug,
            base_url=self._base_url,
            contracts=contracts,
        )

    async def async_get_app_main_data(self) -> str:
        """Fetch the native app menu JSON (/rest/get-app-main-data) using session cookies."""
        if not self._authenticated:
            await self.async_login()
        status, _, body = await self._request(
            "GET",
            APP_MAIN_DATA_PATH,
            headers={APP_USER_AGENT_HEADER: APP_USER_AGENT_VALUE},
        )
        if status == 401:
            self._authenticated = False
            await self.async_login()
            _, _, body = await self._request(
                "GET",
                APP_MAIN_DATA_PATH,
                headers={APP_USER_AGENT_HEADER: APP_USER_AGENT_VALUE},
            )
        return body

    async def _proxy_once(
        self,
        method: str,
        target: str,
        *,
        body: bytes | None = None,
        headers: dict[str, str],
    ) -> tuple[int, str, bytes, str | None, str | None]:
        """Execute a single non-redirect-following proxy request."""
        try:
            async with self.session.request(
                method,
                target,
                data=body,
                headers=headers,
                allow_redirects=False,
                timeout=self._timeout,
            ) as resp:
                resp_body = await resp.read()
                resp_ctype = resp.headers.get(
                    "Content-Type", "application/octet-stream"
                )
                location = resp.headers.get("Location")
                disposition = resp.headers.get("Content-Disposition")
                return resp.status, resp_ctype, resp_body, location, disposition
        except (TimeoutError, aiohttp.ClientError) as err:
            raise DrillischConnectionError(f"Portal proxy failed: {err}") from err

    async def async_proxy_request(
        self,
        method: str,
        path: str,
        *,
        query_string: str = "",
        body: bytes | None = None,
        content_type: str | None = None,
    ) -> tuple[int, str, bytes, str | None, str | None]:
        """Proxy an authenticated request for the embedded HA Servicewelt panel.

        Automatically re-authenticates once when the upstream session cookie has
        expired (302 to ``/`` or login HTML body), preventing iframe redirect loops.
        """
        if not self._authenticated:
            await self.async_login()

        normalized = path.lstrip("/")
        if not normalized:
            normalized = START_PATH.lstrip("/")
        target = urljoin(self._base_url, normalized)
        if query_string:
            target = f"{target}?{query_string}"

        headers = {"User-Agent": DEFAULT_USER_AGENT}
        if content_type:
            headers["Content-Type"] = content_type

        status, resp_ctype, resp_body, location, disposition = await self._proxy_once(
            method, target, body=body, headers=headers
        )

        needs_relogin = is_login_redirect(status, location, self._base_url)
        if not needs_relogin and status == 200 and "text/html" in resp_ctype.lower():
            preview = resp_body.decode("utf-8", errors="ignore")
            needs_relogin = is_login_page(preview) or is_2fa_page(preview)

        if needs_relogin:
            _LOGGER.debug(
                "Portal proxy detected expired session on /%s; re-authenticating once",
                normalized,
            )
            self._authenticated = False
            await self.async_login()
            (
                status,
                resp_ctype,
                resp_body,
                location,
                disposition,
            ) = await self._proxy_once(method, target, body=body, headers=headers)
            if is_login_redirect(status, location, self._base_url):
                self._authenticated = False
                raise DrillischAuthError(
                    "Servicewelt redirected to login after re-authentication"
                )

        return status, resp_ctype, resp_body, location, disposition

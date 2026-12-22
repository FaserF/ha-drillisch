"""Config flow for Drillisch Servicewelt (supports MFA/TOTP, reauth, reconfigure, options)."""

from __future__ import annotations

import logging
from collections.abc import Mapping
from typing import Any

import voluptuous as vol
from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.const import CONF_PASSWORD, CONF_USERNAME
from homeassistant.core import callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .config_flow_base import BaseConfigFlow, BaseOptionsFlow
from .api import DrillischApiClient, DrillischTwoFactorRequiredError
from .const import (
    CONF_BACKUP_CODE,
    CONF_BASE_URL,
    CONF_BRAND,
    CONF_DEFAULT_PANEL_PATH,
    CONF_DEFAULT_UI_MODE,
    CONF_ENABLE_EXTENDED_POLL,
    CONF_ENABLE_PORTAL_PANEL,
    CONF_ENABLE_STANDALONE_PWA,
    CONF_EXTENDED_POLL_DAYS,
    CONF_NIGHT_PAUSE,
    CONF_PWA_AUTH_MODE,
    CONF_PWA_OIDC_ISSUER,
    CONF_SCAN_INTERVAL_HOURS,
    CONF_TOTP_CODE,
    CONF_TOTP_SECRET,
    CUSTOM_BRAND,
    DEFAULT_BRAND,
    DEFAULT_EXTENDED_POLL_DAYS,
    DEFAULT_SCAN_INTERVAL_HOURS,
    DEFAULT_UI_MODE,
    DOMAIN,
    DRILLISCH_BRANDS,
    PANEL_START_PAGES,
    START_PATH,
    UI_MODE_MODERN,
    UI_MODE_OFFICIAL,
)
from .exceptions import (
    DrillischAuthError,
    DrillischConnectionError,
    DrillischParseError,
)
from .totp import is_valid_totp_secret, normalize_totp_secret

_LOGGER = logging.getLogger(__name__)


def _brand_options() -> list[SelectOptionDict]:
    opts = [
        SelectOptionDict(value=b.slug, label=b.name) for b in DRILLISCH_BRANDS.values()
    ]
    opts.append(SelectOptionDict(value=CUSTOM_BRAND, label="Custom Servicewelt URL"))
    return opts


def _resolve_base_url(brand: str, custom_url: str | None) -> str:
    if brand == CUSTOM_BRAND:
        url = (custom_url or "").strip()
        if not url.startswith(("http://", "https://")):
            raise ValueError("invalid_base_url")
        return url.rstrip("/") + "/"
    return DRILLISCH_BRANDS[brand].base_url


def _brand_display_name(brand: str, base_url: str) -> str:
    if brand in DRILLISCH_BRANDS:
        return DRILLISCH_BRANDS[brand].name
    return base_url.removeprefix("https://").removeprefix("http://").rstrip("/")


class DrillischConfigFlow(BaseConfigFlow, domain=DOMAIN):
    """Handle config flow for Drillisch Servicewelt."""

    VERSION = 1

    def __init__(self) -> None:
        self._pending_data: dict[str, Any] = {}
        self._pending_client: DrillischApiClient | None = None
        self._reauth_entry: ConfigEntry | None = None
        self._reconfigure_entry: ConfigEntry | None = None

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        """Return the options flow handler."""
        return DrillischOptionsFlow()

    def _build_user_schema(
        self, defaults: Mapping[str, Any] | None = None
    ) -> vol.Schema:
        d = defaults or {}
        return vol.Schema(
            {
                vol.Required(
                    CONF_BRAND, default=d.get(CONF_BRAND, DEFAULT_BRAND)
                ): SelectSelector(
                    SelectSelectorConfig(
                        options=_brand_options(),
                        mode=SelectSelectorMode.DROPDOWN,
                    )
                ),
                vol.Optional(
                    CONF_BASE_URL, default=d.get(CONF_BASE_URL, "")
                ): TextSelector(TextSelectorConfig(type=TextSelectorType.URL)),
                vol.Required(
                    CONF_USERNAME, default=d.get(CONF_USERNAME, "")
                ): TextSelector(TextSelectorConfig(type=TextSelectorType.TEXT)),
                vol.Required(CONF_PASSWORD): TextSelector(
                    TextSelectorConfig(type=TextSelectorType.PASSWORD)
                ),
                vol.Optional(
                    CONF_TOTP_SECRET, default=d.get(CONF_TOTP_SECRET, "")
                ): TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD)),
            }
        )

    async def _validate_and_connect(
        self,
        data: dict[str, Any],
        *,
        totp_code: str | None = None,
        backup_code: str | None = None,
    ) -> tuple[str | None, bool]:
        """Attempt login. Returns (error_key, needs_2fa)."""
        try:
            base_url = _resolve_base_url(data[CONF_BRAND], data.get(CONF_BASE_URL))
        except ValueError:
            return "invalid_base_url", False

        totp_input = (data.get(CONF_TOTP_SECRET) or "").strip()
        # UX: If a user pastes a 6-digit one-time TOTP code into the optional
        # Base32 secret field, treat it as a one-time code instead of failing.
        if totp_input.isdigit() and len(totp_input) == 6 and not totp_code:
            totp_code = totp_input
            data.pop(CONF_TOTP_SECRET, None)
            totp_secret = ""
        elif totp_input:
            if not is_valid_totp_secret(totp_input):
                return "invalid_totp_secret", False
            totp_secret = normalize_totp_secret(totp_input)
            data[CONF_TOTP_SECRET] = totp_secret
        else:
            data.pop(CONF_TOTP_SECRET, None)
            totp_secret = ""

        data[CONF_BASE_URL] = base_url

        if self._pending_client is None:
            session = async_get_clientsession(self.hass)
            self._pending_client = DrillischApiClient(
                brand_slug=data[CONF_BRAND],
                base_url=base_url,
                username=data[CONF_USERNAME],
                password=data[CONF_PASSWORD],
                session=session,
                totp_secret=totp_secret or None,
            )

        try:
            if self._pending_client.has_pending_2fa and (totp_code or backup_code):
                await self._pending_client.async_submit_2fa(
                    totp_code=totp_code, backup_code=backup_code
                )
            else:
                await self._pending_client.async_login(
                    totp_code=totp_code, backup_code=backup_code
                )
        except DrillischTwoFactorRequiredError:
            return None, True
        except DrillischAuthError:
            return "invalid_auth", False
        except DrillischConnectionError:
            return "cannot_connect", False
        except DrillischParseError:
            return "cannot_connect", False
        except Exception:
            _LOGGER.exception("Unexpected error during Drillisch login")
            return "unknown", False

        return None, False

    async def _finish_entry(self, data: dict[str, Any]) -> ConfigFlowResult:
        """Create or update the config entry after successful auth."""
        brand_label = _brand_display_name(data[CONF_BRAND], data[CONF_BASE_URL])
        title = f"{brand_label} ({data[CONF_USERNAME]})"

        if self._reauth_entry is not None:
            return self.async_update_reload_and_abort(
                self._reauth_entry,
                data_updates=data,
            )
        if self._reconfigure_entry is not None:
            return self.async_update_reload_and_abort(
                self._reconfigure_entry,
                title=title,
                data_updates=data,
            )

        await self.async_set_unique_id(
            f"{data[CONF_BRAND]}:{data[CONF_USERNAME].lower()}"
        )
        self._abort_if_unique_id_configured()
        return self.async_create_entry(title=title, data=data)

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle the initial configuration step."""
        errors: dict[str, str] = {}
        if user_input is not None:
            self._pending_client = None
            data = dict(user_input)
            err, needs_2fa = await self._validate_and_connect(data)
            if needs_2fa:
                self._pending_data = data
                return await self.async_step_2fa()
            if err is None:
                return await self._finish_entry(data)
            errors["base"] = err

        return self.async_show_form(
            step_id="user",
            data_schema=self._build_user_schema(user_input),
            errors=errors,
        )

    async def async_step_2fa(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle interactive 2FA (TOTP or backup code) challenge."""
        errors: dict[str, str] = {}
        if user_input is not None:
            totp_code = (user_input.get(CONF_TOTP_CODE) or "").strip() or None
            backup_code = (user_input.get(CONF_BACKUP_CODE) or "").strip() or None
            if not totp_code and not backup_code:
                errors["base"] = "invalid_2fa_code"
            else:
                err, _ = await self._validate_and_connect(
                    self._pending_data,
                    totp_code=totp_code,
                    backup_code=backup_code,
                )
                if err is None:
                    return await self._finish_entry(self._pending_data)
                errors["base"] = "invalid_2fa_code" if err == "invalid_auth" else err

        return self.async_show_form(
            step_id="2fa",
            data_schema=vol.Schema(
                {
                    vol.Optional(CONF_TOTP_CODE): TextSelector(
                        TextSelectorConfig(type=TextSelectorType.TEXT)
                    ),
                    vol.Optional(CONF_BACKUP_CODE): TextSelector(
                        TextSelectorConfig(type=TextSelectorType.TEXT)
                    ),
                }
            ),
            errors=errors,
        )

    async def async_step_reauth(
        self, entry_data: Mapping[str, Any]
    ) -> ConfigFlowResult:
        """Handle re-authentication when credentials or 2FA expire."""
        self._reauth_entry = self._get_reauth_entry()
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Confirm updated credentials during reauth."""
        assert self._reauth_entry is not None
        errors: dict[str, str] = {}
        if user_input is not None:
            self._pending_client = None
            data = dict(self._reauth_entry.data)
            data[CONF_PASSWORD] = user_input[CONF_PASSWORD]
            if CONF_TOTP_SECRET in user_input:
                data[CONF_TOTP_SECRET] = user_input[CONF_TOTP_SECRET]
            err, needs_2fa = await self._validate_and_connect(data)
            if needs_2fa:
                self._pending_data = data
                return await self.async_step_2fa()
            if err is None:
                return await self._finish_entry(data)
            errors["base"] = err

        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_PASSWORD): TextSelector(
                        TextSelectorConfig(type=TextSelectorType.PASSWORD)
                    ),
                    vol.Optional(
                        CONF_TOTP_SECRET,
                        default=self._reauth_entry.data.get(CONF_TOTP_SECRET, ""),
                    ): TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD)),
                }
            ),
            errors=errors,
        )

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Allow reconfiguring brand, URL, username, password, or TOTP secret."""
        self._reconfigure_entry = self._get_reconfigure_entry()
        errors: dict[str, str] = {}
        if user_input is not None:
            self._pending_client = None
            data = dict(user_input)
            err, needs_2fa = await self._validate_and_connect(data)
            if needs_2fa:
                self._pending_data = data
                return await self.async_step_2fa()
            if err is None:
                return await self._finish_entry(data)
            errors["base"] = err

        return self.async_show_form(
            step_id="reconfigure",
            data_schema=self._build_user_schema(
                user_input or self._reconfigure_entry.data
            ),
            errors=errors,
        )


class DrillischOptionsFlow(BaseOptionsFlow):
    """Handle options flow for scan interval and embedded Servicewelt panel."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Manage integration options."""
        if user_input is not None:
            return self.async_create_entry(data=user_input)

        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {
                    vol.Required(
                        CONF_SCAN_INTERVAL_HOURS,
                        default=int(
                            self.config_entry.options.get(
                                CONF_SCAN_INTERVAL_HOURS, DEFAULT_SCAN_INTERVAL_HOURS
                            )
                        ),
                    ): NumberSelector(
                        NumberSelectorConfig(
                            min=1,
                            max=168,
                            step=1,
                            mode=NumberSelectorMode.BOX,
                            unit_of_measurement="h",
                        )
                    ),
                    vol.Required(
                        CONF_ENABLE_EXTENDED_POLL,
                        default=bool(
                            self.config_entry.options.get(
                                CONF_ENABLE_EXTENDED_POLL, True
                            )
                        ),
                    ): bool,
                    vol.Required(
                        CONF_EXTENDED_POLL_DAYS,
                        default=int(
                            self.config_entry.options.get(
                                CONF_EXTENDED_POLL_DAYS, DEFAULT_EXTENDED_POLL_DAYS
                            )
                        ),
                    ): NumberSelector(
                        NumberSelectorConfig(
                            min=1,
                            max=90,
                            step=1,
                            mode=NumberSelectorMode.BOX,
                            unit_of_measurement="d",
                        )
                    ),
                    vol.Required(
                        CONF_NIGHT_PAUSE,
                        default=bool(
                            self.config_entry.options.get(CONF_NIGHT_PAUSE, True)
                        ),
                    ): bool,
                    vol.Required(
                        CONF_ENABLE_PORTAL_PANEL,
                        default=bool(
                            self.config_entry.options.get(
                                CONF_ENABLE_PORTAL_PANEL, True
                            )
                        ),
                    ): bool,
                    vol.Required(
                        CONF_DEFAULT_PANEL_PATH,
                        default=str(
                            self.config_entry.options.get(
                                CONF_DEFAULT_PANEL_PATH, START_PATH
                            )
                        ),
                    ): SelectSelector(
                        SelectSelectorConfig(
                            options=[
                                SelectOptionDict(value=path, label=label)
                                for path, label in PANEL_START_PAGES.items()
                            ],
                            mode=SelectSelectorMode.DROPDOWN,
                        )
                    ),
                    vol.Required(
                        CONF_DEFAULT_UI_MODE,
                        default=str(
                            self.config_entry.options.get(
                                CONF_DEFAULT_UI_MODE, DEFAULT_UI_MODE
                            )
                        ),
                    ): SelectSelector(
                        SelectSelectorConfig(
                            options=[
                                SelectOptionDict(
                                    value=UI_MODE_MODERN, label="Modern (Auto UI)"
                                ),
                                SelectOptionDict(
                                    value=UI_MODE_OFFICIAL, label="Official Portal"
                                ),
                            ],
                            mode=SelectSelectorMode.DROPDOWN,
                        )
                    ),
                    vol.Optional(
                        CONF_ENABLE_STANDALONE_PWA,
                        default=bool(
                            self.config_entry.options.get(
                                CONF_ENABLE_STANDALONE_PWA, False
                            )
                        ),
                    ): bool,
                    vol.Optional(
                        CONF_PWA_AUTH_MODE,
                        default=str(
                            self.config_entry.options.get(
                                CONF_PWA_AUTH_MODE, "ingress_only"
                            )
                        ),
                    ): SelectSelector(
                        SelectSelectorConfig(
                            options=[
                                SelectOptionDict(
                                    value="ingress_only",
                                    label="HA Ingress Only (Safest)",
                                ),
                                SelectOptionDict(
                                    value="oidc",
                                    label="OIDC (HA OIDC Server / oauth2-proxy)",
                                ),
                                SelectOptionDict(
                                    value="none", label="No Auth (Local Trusted Only)"
                                ),
                            ],
                            mode=SelectSelectorMode.DROPDOWN,
                        )
                    ),
                    vol.Optional(
                        CONF_PWA_OIDC_ISSUER,
                        default=str(
                            self.config_entry.options.get(CONF_PWA_OIDC_ISSUER, "")
                        ),
                    ): TextSelector(TextSelectorConfig(type=TextSelectorType.URL)),
                }
            ),
        )

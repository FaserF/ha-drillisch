"""Admin-only WebSocket API for Drillisch Modern/Official UI & Standalone PWA."""

from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING, Any

from .const import (
    CONF_BRAND,
    CONF_DEFAULT_PANEL_PATH,
    CONF_DEFAULT_UI_MODE,
    CONF_ENABLE_PORTAL_PANEL,
    DEFAULT_BRAND,
    DEFAULT_UI_MODE,
    DOMAIN,
    PANEL_START_PAGES,
    PORTAL_PROXY_URL_PREFIX,
    START_PATH,
)
from .exceptions import DrillischError
from .portal_ast import html_to_portal_ast

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant


def _iso(val: date | None) -> str | None:
    return val.isoformat() if val is not None else None


def serialize_contract_public(
    entry_id: str, title: str, brand: str, c: Any
) -> dict[str, Any]:
    """Serialize non-sensitive contract fields (PIN/PUK/customer_number omitted)."""
    return {
        "entry_id": entry_id,
        "entry_title": title,
        "brand": brand,
        "contract_id": c.contract_id,
        "phone_number": c.phone_number,
        "tariff_name": c.tariff_name,
        "status": c.status,
        "network": c.network,
        "billing_type": c.billing_type,
        "min_contract_term": c.min_contract_term,
        "notice_period": c.notice_period,
        "data_remaining_mb": c.data_remaining_mb,
        "data_used_mb": c.data_used_mb,
        "data_total_mb": c.data_total_mb,
        "data_usage_percent": c.data_usage_percent,
        "data_used_last_month_mb": c.data_used_last_month_mb,
        "is_throttled": c.is_throttled,
        "contract_start": _iso(c.contract_start),
        "contract_end": _iso(c.contract_end),
        "cancellation_date": _iso(c.cancellation_date),
        "cancellation_status": c.cancellation_status,
        "days_till_cancellation": c.days_till_cancellation,
        "billing_cycle_start": _iso(c.billing_cycle_start),
        "billing_cycle_end": _iso(c.billing_cycle_end),
        "billing_cycle_days_remaining": c.billing_cycle_days_remaining,
        "monthly_cost_eur": c.monthly_cost_eur,
        "extra_costs_eur": c.extra_costs_eur,
        "last_period_extra_costs_eur": c.last_period_extra_costs_eur,
        "account_balance_eur": c.account_balance_eur,
        "last_invoice_date": _iso(c.last_invoice_date),
        "has_invoice_pdf": bool(c.last_invoice_pdf_path),
        "sim_role": c.sim_role,
        "sim_type": c.sim_type,
        "esim_status": c.esim_status,
    }


def serialize_contract_secrets(c: Any) -> dict[str, str | None]:
    """Return sensitive fields for explicit live-only user reveal."""
    return {
        "contract_id": c.contract_id,
        "customer_number": c.customer_number,
        "sim_number": c.sim_number,
        "pin1": c.pin1,
        "puk1": c.puk1,
        "pin2": c.pin2,
        "puk2": c.puk2,
    }


def build_portal_info_payload(hass: HomeAssistant) -> dict[str, Any]:
    """Build the admin-only portal URL list and UI defaults for active entries."""
    tokens: dict[str, str] = hass.data.get("drillisch_portal_tokens", {})
    entries: list[dict[str, Any]] = []
    default_ui_mode = DEFAULT_UI_MODE
    for entry in hass.config_entries.async_entries(DOMAIN):
        default_ui_mode = str(entry.options.get(CONF_DEFAULT_UI_MODE, default_ui_mode))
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
                "default_ui_mode": str(
                    entry.options.get(CONF_DEFAULT_UI_MODE, DEFAULT_UI_MODE)
                ),
                "portal_url": f"{PORTAL_PROXY_URL_PREFIX}/{entry.entry_id}/{token}{normalized_start}",
            }
        )
    return {
        "default_ui_mode": default_ui_mode,
        "pages": [{"path": p, "label": lbl} for p, lbl in PANEL_START_PAGES.items()],
        "entries": entries,
    }


def build_contracts_payload(hass: HomeAssistant) -> dict[str, list[dict[str, Any]]]:
    """Return all non-sensitive contracts across configured Drillisch entries."""
    contracts: list[dict[str, Any]] = []
    for entry in hass.config_entries.async_entries(DOMAIN):
        coord = getattr(entry, "runtime_data", None)
        data = getattr(coord, "data", None)
        if not data:
            continue
        brand = str(entry.data.get(CONF_BRAND, DEFAULT_BRAND))
        for c in data.values():
            contracts.append(
                serialize_contract_public(entry.entry_id, entry.title, brand, c)
            )
    return {"contracts": contracts}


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
        connection.send_result(msg["id"], build_portal_info_payload(inner_hass))

    @websocket_api.require_admin
    @websocket_api.websocket_command(
        {websocket_api.vol.Required("type"): "drillisch/contracts"}
    )
    @callback
    def ws_contracts(
        inner_hass: HomeAssistant,
        connection: websocket_api.ActiveConnection,
        msg: dict[str, Any],
    ) -> None:
        connection.send_result(msg["id"], build_contracts_payload(inner_hass))

    @websocket_api.require_admin
    @websocket_api.websocket_command(
        {
            websocket_api.vol.Required("type"): "drillisch/contract_secrets",
            websocket_api.vol.Required("entry_id"): str,
            websocket_api.vol.Required("contract_id"): str,
        }
    )
    @callback
    def ws_contract_secrets(
        inner_hass: HomeAssistant,
        connection: websocket_api.ActiveConnection,
        msg: dict[str, Any],
    ) -> None:
        entry = inner_hass.config_entries.async_get_entry(msg["entry_id"])
        coord = getattr(entry, "runtime_data", None)
        data = getattr(coord, "data", None) or {}
        contract = data.get(msg["contract_id"])
        if contract is None:
            connection.send_error(msg["id"], "not_found", "Contract not found")
            return
        connection.send_result(msg["id"], serialize_contract_secrets(contract))

    @websocket_api.require_admin
    @websocket_api.websocket_command(
        {
            websocket_api.vol.Required("type"): "drillisch/portal_page",
            websocket_api.vol.Required("entry_id"): str,
            websocket_api.vol.Optional("path", default=START_PATH): str,
        }
    )
    @websocket_api.async_response
    async def ws_portal_page(
        inner_hass: HomeAssistant,
        connection: websocket_api.ActiveConnection,
        msg: dict[str, Any],
    ) -> None:
        entry = inner_hass.config_entries.async_get_entry(msg["entry_id"])
        coord = getattr(entry, "runtime_data", None)
        if coord is None:
            connection.send_error(msg["id"], "not_found", "Entry not loaded")
            return
        path = "/" + str(msg.get("path") or START_PATH).lstrip("/")
        try:
            status, ctype, body, _loc, _disp = await coord.client.async_proxy_request(
                "GET", path
            )
        except DrillischError as err:
            connection.send_error(msg["id"], "fetch_failed", str(err))
            return
        if status >= 400 or "text/html" not in ctype.lower():
            connection.send_error(
                msg["id"], "unsupported_content", f"HTTP {status} ({ctype})"
            )
            return
        ast = html_to_portal_ast(body.decode("utf-8", errors="replace"), base_path=path)
        connection.send_result(msg["id"], {"path": path, **ast})

    @websocket_api.require_admin
    @websocket_api.websocket_command(
        {websocket_api.vol.Required("type"): "drillisch/refresh"}
    )
    @websocket_api.async_response
    async def ws_refresh(
        inner_hass: HomeAssistant,
        connection: websocket_api.ActiveConnection,
        msg: dict[str, Any],
    ) -> None:
        for entry in inner_hass.config_entries.async_entries(DOMAIN):
            coord = getattr(entry, "runtime_data", None)
            if coord is not None:
                await coord.async_request_refresh()
        connection.send_result(msg["id"], {"ok": True})

    for cmd in (
        ws_portal_info,
        ws_contracts,
        ws_contract_secrets,
        ws_portal_page,
        ws_refresh,
    ):
        websocket_api.async_register_command(hass, cmd)
    hass.data[key] = True

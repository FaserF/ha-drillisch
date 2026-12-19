"""Diagnostics support for Drillisch Servicewelt (with strict PII/secret redaction)."""

from __future__ import annotations

from dataclasses import asdict
from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_PASSWORD, CONF_USERNAME
from homeassistant.core import HomeAssistant

from .const import CONF_BACKUP_CODE, CONF_TOTP_CODE, CONF_TOTP_SECRET
from .coordinator import DrillischDataUpdateCoordinator

TO_REDACT: set[str] = {
    CONF_PASSWORD,
    CONF_USERNAME,
    CONF_TOTP_SECRET,
    CONF_TOTP_CODE,
    CONF_BACKUP_CODE,
    "phone_number",
    "customer_number",
    "contract_id",
    "chash",
    "cookie",
    "cookies",
    "token",
    "_csrf_token",
    "_SID",
    "pin1",
    "puk1",
    "pin2",
    "puk2",
    "sim_number",
    "last_invoice_pdf_path",
}

ISSUE_KEYS_TO_REDACT: set[str] = {
    CONF_PASSWORD,
    CONF_USERNAME,
    CONF_TOTP_SECRET,
    "phone_number",
    "customer_number",
    "contract_id",
    "token",
    "cookie",
    "pin1",
    "puk1",
    "pin2",
    "puk2",
    "sim_number",
}


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant,
    entry: ConfigEntry,
) -> dict[str, Any]:
    """Return redacted diagnostics for a config entry."""
    coordinator: DrillischDataUpdateCoordinator = entry.runtime_data
    contracts_dump: dict[str, Any] = {}
    if coordinator.data:
        for idx, contract in enumerate(coordinator.data.values()):
            raw = asdict(contract)
            for key, val in list(raw.items()):
                if hasattr(val, "isoformat"):
                    raw[key] = val.isoformat()
            contracts_dump[f"contract_{idx}"] = async_redact_data(raw, TO_REDACT)

    return {
        "entry": async_redact_data(dict(entry.data), TO_REDACT),
        "options": dict(entry.options),
        "last_update_success": coordinator.last_update_success,
        "contracts": contracts_dump,
    }

"""Wave 4 tests for Drillisch WebSocket API serialization and payload builders."""

from __future__ import annotations

from datetime import date
from unittest.mock import MagicMock

from custom_components.drillisch import const, ws_api
from custom_components.drillisch.models import DrillischContract


def _sample_contract() -> DrillischContract:
    return DrillischContract(
        contract_id="c-1",
        phone_number="0176000000",
        customer_number="CUST-99",
        tariff_name="All-Net 20 GB",
        status="active",
        pin1="1234",
        puk1="56789012",
        data_remaining_mb=5000.0,
        data_used_mb=15000.0,
        data_total_mb=20000.0,
        contract_start=date(2025, 1, 1),
        last_invoice_pdf_path="/inv/1.pdf",
    )


def test_serialize_contract_public_omits_secrets() -> None:
    pub = ws_api.serialize_contract_public("e1", "Title", "sim24", _sample_contract())
    assert pub["contract_id"] == "c-1"
    assert pub["contract_start"] == "2025-01-01"
    assert pub["has_invoice_pdf"] is True
    for forbidden in ("pin1", "puk1", "customer_number", "sim_number"):
        assert forbidden not in pub

    sec = ws_api.serialize_contract_secrets(_sample_contract())
    assert sec["pin1"] == "1234"
    assert sec["customer_number"] == "CUST-99"


def test_build_portal_info_and_contracts_payload() -> None:
    entry = MagicMock()
    entry.entry_id = "e1"
    entry.title = "My SIM"
    entry.data = {const.CONF_BRAND: "sim24"}
    entry.options = {
        const.CONF_ENABLE_PORTAL_PANEL: True,
        const.CONF_DEFAULT_UI_MODE: "modern",
        const.CONF_DEFAULT_PANEL_PATH: const.START_PATH,
    }
    entry.runtime_data = MagicMock(data={"c-1": _sample_contract()})

    hass = MagicMock()
    hass.data = {"drillisch_portal_tokens": {"e1": "tok-abc"}}
    hass.config_entries.async_entries = MagicMock(return_value=[entry])

    portal = ws_api.build_portal_info_payload(hass)
    assert len(portal["entries"]) == 1
    assert "tok-abc" in portal["entries"][0]["portal_url"]

    contracts = ws_api.build_contracts_payload(hass)
    assert len(contracts["contracts"]) == 1
    assert contracts["contracts"][0]["tariff_name"] == "All-Net 20 GB"

"""Wave 4 tests for Drillisch __init__, coordinator ingest, and extended refresh."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

import custom_components.drillisch as init_mod
from custom_components.drillisch import const, coordinator
from custom_components.drillisch.exceptions import DrillischParseError
from custom_components.drillisch.models import DrillischAccount, DrillischContract


def _make_coord() -> coordinator.DrillischDataUpdateCoordinator:
    entry = MagicMock(entry_id="d-wave4")
    coord = coordinator.DrillischDataUpdateCoordinator(
        MagicMock(), entry, MagicMock(), scan_interval_hours=6
    )
    coord.async_set_updated_data = MagicMock()
    return coord


@pytest.mark.asyncio
async def test_ingest_live_page_start_and_subpages() -> None:
    coord = _make_coord()
    existing = DrillischContract(contract_id="c1", pin1="1234", network="o2")
    coord.data = {"c1": existing}

    fresh = DrillischContract(contract_id="c1", data_remaining_mb=5000.0)
    with patch.object(coordinator, "parse_start_page", return_value={"c1": fresh}):
        assert (
            await coord.async_ingest_live_page(const.START_PATH, "<html>ok</html>")
            is True
        )
    assert fresh.pin1 == "1234"
    assert fresh.network == "o2"
    coord.async_set_updated_data.assert_called_once()

    with patch.object(
        coordinator, "parse_start_page", side_effect=DrillischParseError("bad")
    ):
        assert await coord.async_ingest_live_page(const.START_PATH, "<bad>") is False

    with patch.object(
        coordinator, "parse_cost_control_page", return_value={"extra_costs_eur": 2.5}
    ):
        assert (
            await coord.async_ingest_live_page(
                const.COST_CONTROL_PATH, "<html>cc</html>"
            )
            is True
        )

    assert await coord.async_ingest_live_page("/unknown/path", "<html></html>") is False

    coord.data = None
    assert (
        await coord.async_ingest_live_page(const.COST_CONTROL_PATH, "<html>cc</html>")
        is False
    )


@pytest.mark.asyncio
async def test_refresh_extended_success_and_error() -> None:
    coord = _make_coord()
    c1 = DrillischContract(contract_id="c1", tariff_name="All-Net")
    coord.client.async_get_account = AsyncMock(
        return_value=DrillischAccount("sim24", "https://sim24.de", {"c1": c1})
    )
    await coord.async_refresh_extended()
    assert coord._last_extended_poll_monotonic > 0
    coord.async_set_updated_data.assert_called_once()

    coord.client.async_get_account = AsyncMock(
        side_effect=DrillischParseError("broken")
    )
    await coord.async_refresh_extended()


@pytest.mark.asyncio
async def test_init_setup_and_unload_entry() -> None:
    hass = MagicMock()
    hass.is_running = True
    hass.config_entries.async_forward_entry_setups = AsyncMock()
    hass.config_entries.async_unload_platforms = AsyncMock(return_value=True)
    hass.config_entries.async_reload = AsyncMock()

    entry = MagicMock()
    entry.entry_id = "d1"
    entry.data = {
        const.CONF_BRAND: "sim24",
        "username": "alice",
        "password": "secret",
    }
    entry.options = {const.CONF_ENABLE_PORTAL_PANEL: True}
    entry.async_create_background_task = MagicMock(
        side_effect=lambda _h, coro, _n: coro.close()
    )
    entry.async_on_unload = MagicMock()
    entry.add_update_listener = MagicMock()

    with (
        patch.object(init_mod, "async_get_clientsession", return_value=MagicMock()),
        patch.object(init_mod, "async_register_ws_api") as m_ws,
        patch.object(init_mod, "async_register_standalone_pwa", AsyncMock()) as m_pwa,
        patch.object(init_mod, "async_register_portal_panel") as m_portal,
        patch.object(
            init_mod, "async_setup_panel", AsyncMock(return_value=lambda: None)
        ),
        patch.object(init_mod, "async_remove_portal_panel") as m_rm,
    ):
        assert await init_mod.async_setup_entry(hass, entry) is True
        m_ws.assert_called_once()
        m_pwa.assert_awaited_once()
        m_portal.assert_called_once()

        await init_mod._async_options_updated(hass, entry)
        hass.config_entries.async_reload.assert_awaited_once_with("d1")

        assert await init_mod.async_unload_entry(hass, entry) is True
        m_rm.assert_called_once_with(hass, entry)


def test_sensor_scoped_attributes_and_entity_properties() -> None:
    from datetime import date

    from custom_components.drillisch import sensor

    contract = DrillischContract(
        contract_id="c1",
        tariff_name="All-Net",
        phone_number="0176",
        customer_number="k1",
        status="active",
        contract_start=date(2025, 1, 1),
        contract_end=date(2027, 1, 1),
        cancellation_status="open",
        cancellation_date=date(2026, 12, 1),
        days_till_cancellation=10,
        network="o2",
        billing_type="postpaid",
        min_contract_term="24m",
        notice_period="1m",
        data_remaining_mb=500.0,
        is_throttled=False,
        last_period_extra_costs_eur=1.5,
        last_invoice_pdf_path="/tmp/inv.pdf",
        sim_role="primary",
        esim_status="active",
    )
    assert sensor.format_data_volume(2048.0)[0] == 2
    assert sensor.format_data_volume(1500.0)[0] == 1.5
    assert sensor.format_data_volume(512.0)[0] == 0.5
    assert sensor.format_data_volume(42.5)[0] == 42.5
    assert sensor.format_data_volume_detailed(512.0).startswith("0.50 GB")
    assert sensor.format_data_volume_detailed(42.5) == "42.5 MB"
    assert sensor._date_to_utc_datetime(None) is None
    assert sensor._date_to_utc_datetime(date(2026, 1, 2)).day == 2

    assert sensor.build_scoped_attributes("contract", contract)["network"] == "o2"
    assert (
        sensor.build_scoped_attributes("extra_costs", contract)[
            "last_period_extra_costs_eur"
        ]
        == 1.5
    )
    assert (
        sensor.build_scoped_attributes("last_invoice", contract)[
            "last_invoice_pdf_path"
        ]
        == "/tmp/inv.pdf"
    )
    assert sensor.build_scoped_attributes("sim_type", contract)["sim_role"] == "primary"
    assert sensor.build_scoped_attributes("other", contract) == {"contract_id": "c1"}
    mb_attrs = sensor.build_scoped_attributes(
        "data_remaining", contract, lambda c: c.data_remaining_mb
    )
    assert mb_attrs["value_mb"] == 500.0
    assert mb_attrs["is_throttled"] is False

    desc = next(d for d in sensor.SENSOR_DESCRIPTIONS if d.key == "data_remaining")
    coord = _make_coord()
    entry = MagicMock(entry_id="d1", data={const.CONF_BRAND: "sim24"}, options={})
    ent = sensor.DrillischSensorEntity(coord, entry, "c1", desc)
    coord.data = None
    assert ent.device_info is None
    assert ent.native_value is None
    assert ent.extra_state_attributes == {}
    assert ent.native_unit_of_measurement == desc.native_unit_of_measurement

    coord.data = {"c1": contract}
    assert ent.device_info is not None
    assert ent.native_value == 0.49
    assert ent.extra_state_attributes["value_mb"] == 500.0
    assert ent.native_unit_of_measurement is not None

"""Wave 4 behavioral tests for Drillisch diagnostics, switch, binary_sensor, and button."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock

import pytest

from custom_components.drillisch import (
    binary_sensor,
    button,
    const,
    diagnostics,
    switch,
)
from custom_components.drillisch.models import DrillischContract


def _sample_contract() -> DrillischContract:
    return DrillischContract(
        contract_id="c-12345",
        phone_number="01761234567",
        tariff_name="All-Net Flat 20 GB",
        is_throttled=True,
    )


@pytest.mark.asyncio
async def test_diagnostics_redacts_pii() -> None:
    contract = _sample_contract()
    coord = MagicMock(last_update_success=True, data={"c-12345": contract})
    entry = MagicMock(
        runtime_data=coord,
        data={"username": "alice", "password": "secret", "totp_secret": "TOTP"},
        options={const.CONF_NIGHT_PAUSE: True},
    )
    res = await diagnostics.async_get_config_entry_diagnostics(MagicMock(), entry)
    assert res["last_update_success"] is True
    assert "c-12345" not in str(res["contracts"])
    assert "01761234567" not in str(res["contracts"])
    assert res["entry"]["password"] == "**REDACTED**"
    assert res["entry"]["username"] == "**REDACTED**"
    assert res["entry"]["totp_secret"] == "**REDACTED**"


@pytest.mark.asyncio
async def test_switch_toggle_persists_options() -> None:
    contract = _sample_contract()
    coord = MagicMock(data={"c-12345": contract})
    coord.set_night_pause = MagicMock()
    entry = MagicMock(runtime_data=coord, options={const.CONF_NIGHT_PAUSE: True})
    hass = MagicMock()
    hass.config_entries.async_update_entry = MagicMock()

    added: list = []
    await switch.async_setup_entry(hass, entry, added.extend)
    assert len(added) == 1
    sw = added[0]
    sw.hass = hass
    sw.async_write_ha_state = MagicMock()
    assert sw.is_on is True
    await sw.async_turn_off()
    coord.set_night_pause.assert_called_once_with(False)
    hass.config_entries.async_update_entry.assert_called_once()
    await sw.async_turn_on()
    coord.set_night_pause.assert_called_with(True)


@pytest.mark.asyncio
async def test_binary_sensors_and_refresh_button() -> None:
    contract = _sample_contract()
    coord = MagicMock(data={"c-12345": contract}, night_pause_enabled=True)
    coord.client = MagicMock(is_authenticated=True)
    coord.async_manual_refresh = AsyncMock()
    entry = MagicMock(runtime_data=coord, data={const.CONF_TOTP_SECRET: "ABC"})

    bs: list = []
    await binary_sensor.async_setup_entry(MagicMock(), entry, bs.extend)
    assert len(bs) == len(binary_sensor.BINARY_SENSOR_DESCRIPTIONS)
    by_key = {e.entity_description.key: e for e in bs}
    assert (
        by_key["is_throttled"].entity_description.value_fn(coord, entry, contract)
        is True
    )
    assert (
        by_key["session_active"].entity_description.value_fn(coord, entry, contract)
        is True
    )
    assert (
        by_key["auto_2fa_enabled"].entity_description.value_fn(coord, entry, contract)
        is True
    )

    btns: list = []
    await button.async_setup_entry(MagicMock(), entry, btns.extend)
    assert len(btns) == 1
    await btns[0].async_press()
    coord.async_manual_refresh.assert_awaited_once()

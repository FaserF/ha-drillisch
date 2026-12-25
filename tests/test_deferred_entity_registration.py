"""Regression tests for deferred & Tier-2 dynamic entity registration."""

from __future__ import annotations

from collections.abc import Callable
from unittest.mock import MagicMock

import pytest

from custom_components.drillisch import (
    binary_sensor,
    button,
    sensor,
    switch,
)
from custom_components.drillisch.models import DrillischContract


class _FakeCoordinator:
    """Minimal DataUpdateCoordinator stub supporting add_listener."""

    def __init__(self) -> None:
        self.data: dict[str, DrillischContract] | None = None
        self._listeners: list[Callable[[], None]] = []

    def async_add_listener(self, update_callback: Callable[[], None]) -> Callable[[], None]:
        self._listeners.append(update_callback)

        def _unsub() -> None:
            if update_callback in self._listeners:
                self._listeners.remove(update_callback)

        return _unsub

    def push_data(self, data: dict[str, DrillischContract]) -> None:
        self.data = data
        for cb in list(self._listeners):
            cb()


@pytest.mark.asyncio
async def test_all_platforms_register_entities_after_deferred_refresh() -> None:
    """Entities must appear once coordinator.data arrives after async_setup_entry."""
    coord = _FakeCoordinator()
    entry = MagicMock(runtime_data=coord)
    unsubs: list[Callable[[], None]] = []
    entry.async_on_unload.side_effect = unsubs.append
    hass = MagicMock()

    sensors_added: list = []
    binary_added: list = []
    buttons_added: list = []
    switches_added: list = []

    await sensor.async_setup_entry(hass, entry, sensors_added.extend)
    await binary_sensor.async_setup_entry(hass, entry, binary_added.extend)
    await button.async_setup_entry(hass, entry, buttons_added.extend)
    await switch.async_setup_entry(hass, entry, switches_added.extend)

    # Initially coordinator.data is None -> nothing added yet
    assert sensors_added == []
    assert binary_added == []
    assert buttons_added == []
    assert switches_added == []
    assert len(unsubs) == 4

    # Tier-1 deferred refresh arrives
    tier1 = DrillischContract(
        contract_id="c-12345",
        tariff_name="Allnet Flat 3 GB",
        data_used_mb=494.12,
        data_remaining_mb=2577.88,
        data_total_mb=3072.0,
        data_usage_percent=16.1,
        is_throttled=False,
    )
    coord.push_data({"c-12345": tier1})

    tier1_sensor_keys = {e.entity_description.key for e in sensors_added}
    assert {"data_remaining", "data_used", "data_total", "data_usage_percent"} <= tier1_sensor_keys
    assert len(binary_added) == len(binary_sensor.BINARY_SENSOR_DESCRIPTIONS)
    assert len(buttons_added) == 1
    assert len(switches_added) == 1

    count_after_tier1 = len(sensors_added)

    # Tier-2 extended refresh arrives with extra fields -> only new sensors added, no duplicates
    tier2 = DrillischContract(
        contract_id="c-12345",
        tariff_name="Allnet Flat 3 GB",
        data_used_mb=494.12,
        data_remaining_mb=2577.88,
        data_total_mb=3072.0,
        data_usage_percent=16.1,
        is_throttled=False,
        extra_costs_eur=0.0,
        account_balance_eur=0.0,
        data_used_last_month_mb=1200.0,
    )
    coord.push_data({"c-12345": tier2})

    tier2_sensor_keys = {e.entity_description.key for e in sensors_added}
    assert {"extra_costs", "account_balance", "data_used_last_month"} <= tier2_sensor_keys
    assert len(sensors_added) == count_after_tier1 + 3
    assert len(binary_added) == len(binary_sensor.BINARY_SENSOR_DESCRIPTIONS)
    assert len(buttons_added) == 1
    assert len(switches_added) == 1

    # Calling unload listeners removes callbacks cleanly
    for unsub in unsubs:
        unsub()
    assert coord._listeners == []

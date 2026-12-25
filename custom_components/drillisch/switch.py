"""Switch platform for Drillisch Servicewelt."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import CONF_NIGHT_PAUSE
from .coordinator import DrillischDataUpdateCoordinator
from .sensor import build_device_info


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Drillisch configuration switches (supports deferred refresh)."""
    coordinator: DrillischDataUpdateCoordinator = entry.runtime_data
    added_ids: set[str] = set()

    def _async_add_new_entities() -> None:
        new_entities = [
            DrillischNightPauseSwitch(coordinator, entry, contract_id)
            for contract_id in (coordinator.data or {})
            if contract_id not in added_ids
        ]
        if new_entities:
            added_ids.update(entity._contract_id for entity in new_entities)
            async_add_entities(new_entities)

    _async_add_new_entities()
    entry.async_on_unload(coordinator.async_add_listener(_async_add_new_entities))


class DrillischNightPauseSwitch(
    CoordinatorEntity[DrillischDataUpdateCoordinator], SwitchEntity
):
    """Switch toggling anti-ban night pause (23:00–06:00) directly from HA."""

    _attr_has_entity_name = True
    _attr_translation_key = "night_pause"
    _attr_entity_category = EntityCategory.CONFIG
    _attr_icon = "mdi:sleep"

    def __init__(
        self,
        coordinator: DrillischDataUpdateCoordinator,
        entry: ConfigEntry,
        contract_id: str,
    ) -> None:
        super().__init__(coordinator)
        self._entry = entry
        self._contract_id = contract_id
        self._attr_unique_id = f"{contract_id}_night_pause"

    @property
    def device_info(self) -> DeviceInfo | None:
        contract = (
            self.coordinator.data.get(self._contract_id)
            if self.coordinator.data
            else None
        )
        if contract is None:
            return None
        return build_device_info(self._entry, contract)

    @property
    def is_on(self) -> bool:
        return bool(self._entry.options.get(CONF_NIGHT_PAUSE, True))

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Enable night pause and persist in entry options."""
        await self._async_set_value(True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Disable night pause and persist in entry options."""
        await self._async_set_value(False)

    async def _async_set_value(self, enabled: bool) -> None:
        self.coordinator.set_night_pause(enabled)
        new_options = dict(self._entry.options)
        new_options[CONF_NIGHT_PAUSE] = enabled
        self.hass.config_entries.async_update_entry(self._entry, options=new_options)
        self.async_write_ha_state()

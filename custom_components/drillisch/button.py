"""Button platform for Drillisch Servicewelt (manual on-demand refresh)."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .coordinator import DrillischDataUpdateCoordinator
from .sensor import build_device_info


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Drillisch refresh buttons for each contract (supports deferred refresh)."""
    coordinator: DrillischDataUpdateCoordinator = entry.runtime_data
    added_ids: set[str] = set()

    def _async_add_new_entities() -> None:
        new_entities = [
            DrillischRefreshButton(coordinator, entry, contract_id)
            for contract_id in (coordinator.data or {})
            if contract_id not in added_ids
        ]
        if new_entities:
            added_ids.update(entity._contract_id for entity in new_entities)
            async_add_entities(new_entities)

    _async_add_new_entities()
    entry.async_on_unload(coordinator.async_add_listener(_async_add_new_entities))


class DrillischRefreshButton(
    CoordinatorEntity[DrillischDataUpdateCoordinator], ButtonEntity
):
    """Button triggering an immediate data refresh from Servicewelt."""

    _attr_has_entity_name = True
    _attr_translation_key = "refresh"
    _attr_icon = "mdi:refresh"

    def __init__(
        self,
        coordinator: DrillischDataUpdateCoordinator,
        entry: ConfigEntry,
        contract_id: str,
    ) -> None:
        super().__init__(coordinator)
        self._entry = entry
        self._contract_id = contract_id
        self._attr_unique_id = f"{contract_id}_refresh"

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

    async def async_press(self) -> None:
        """Handle button press with anti-ban cooldown."""
        await self.coordinator.async_manual_refresh()

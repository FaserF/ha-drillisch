"""Binary sensor platform for Drillisch Servicewelt."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import CONF_TOTP_SECRET
from .coordinator import DrillischDataUpdateCoordinator, is_night_quiet_window
from .models import DrillischContract
from .sensor import build_device_info


@dataclass(frozen=True, kw_only=True)
class DrillischBinarySensorDescription(BinarySensorEntityDescription):
    """Describes a Drillisch binary sensor entity."""

    value_fn: Callable[
        [DrillischDataUpdateCoordinator, ConfigEntry, DrillischContract], bool | None
    ]


BINARY_SENSOR_DESCRIPTIONS: tuple[DrillischBinarySensorDescription, ...] = (
    DrillischBinarySensorDescription(
        key="is_throttled",
        translation_key="is_throttled",
        device_class=BinarySensorDeviceClass.PROBLEM,
        icon="mdi:speedometer-slow",
        value_fn=lambda _coord, _entry, c: (
            c.is_throttled if c.is_throttled is not None else False
        ),
    ),
    DrillischBinarySensorDescription(
        key="session_active",
        translation_key="session_active",
        device_class=BinarySensorDeviceClass.CONNECTIVITY,
        entity_category=EntityCategory.DIAGNOSTIC,
        icon="mdi:shield-check",
        value_fn=lambda coord, _entry, _c: coord.client.is_authenticated,
    ),
    DrillischBinarySensorDescription(
        key="auto_2fa_enabled",
        translation_key="auto_2fa_enabled",
        entity_category=EntityCategory.DIAGNOSTIC,
        icon="mdi:two-factor-authentication",
        value_fn=lambda _coord, entry, _c: bool(entry.data.get(CONF_TOTP_SECRET)),
    ),
    DrillischBinarySensorDescription(
        key="night_pause_active",
        translation_key="night_pause_active",
        entity_category=EntityCategory.DIAGNOSTIC,
        icon="mdi:weather-night",
        value_fn=lambda coord, _entry, _c: (
            coord.night_pause_enabled and is_night_quiet_window()
        ),
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Drillisch binary sensors from a config entry (supports deferred refresh)."""
    coordinator: DrillischDataUpdateCoordinator = entry.runtime_data
    added_keys: set[tuple[str, str]] = set()

    def _async_add_new_entities() -> None:
        new_entities: list[DrillischBinarySensorEntity] = []
        for contract_id in coordinator.data or {}:
            for description in BINARY_SENSOR_DESCRIPTIONS:
                key = (contract_id, description.key)
                if key not in added_keys:
                    added_keys.add(key)
                    new_entities.append(
                        DrillischBinarySensorEntity(
                            coordinator, entry, contract_id, description
                        )
                    )
        if new_entities:
            async_add_entities(new_entities)

    _async_add_new_entities()
    entry.async_on_unload(coordinator.async_add_listener(_async_add_new_entities))


class DrillischBinarySensorEntity(
    CoordinatorEntity[DrillischDataUpdateCoordinator], BinarySensorEntity
):
    """Represents a Drillisch Servicewelt binary sensor."""

    _attr_has_entity_name = True
    entity_description: DrillischBinarySensorDescription

    def __init__(
        self,
        coordinator: DrillischDataUpdateCoordinator,
        entry: ConfigEntry,
        contract_id: str,
        description: DrillischBinarySensorDescription,
    ) -> None:
        super().__init__(coordinator)
        self._entry = entry
        self._contract_id = contract_id
        self.entity_description = description
        self._attr_unique_id = f"{contract_id}_{description.key}"

    @property
    def _contract(self) -> DrillischContract | None:
        if self.coordinator.data is None:
            return None
        return self.coordinator.data.get(self._contract_id)

    @property
    def device_info(self) -> DeviceInfo | None:
        contract = self._contract
        if contract is None:
            return None
        return build_device_info(self._entry, contract)

    @property
    def is_on(self) -> bool | None:
        contract = self._contract
        if contract is None:
            return None
        return self.entity_description.value_fn(self.coordinator, self._entry, contract)

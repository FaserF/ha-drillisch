"""Sensor platform for Drillisch Servicewelt."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import date
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import PERCENTAGE, UnitOfInformation, UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import CONF_BRAND, DOMAIN, DRILLISCH_BRANDS
from .coordinator import DrillischDataUpdateCoordinator
from .models import DrillischContract


@dataclass(frozen=True, kw_only=True)
class DrillischSensorEntityDescription(SensorEntityDescription):
    """Describes a Drillisch sensor entity."""

    value_fn: Callable[[DrillischContract], str | int | float | date | None]
    exists_fn: Callable[[DrillischContract], bool] = lambda _: True


SENSOR_DESCRIPTIONS: tuple[DrillischSensorEntityDescription, ...] = (
    DrillischSensorEntityDescription(
        key="data_remaining",
        translation_key="data_remaining",
        device_class=SensorDeviceClass.DATA_SIZE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfInformation.MEGABYTES,
        suggested_display_precision=1,
        icon="mdi:database-arrow-down",
        value_fn=lambda c: c.data_remaining_mb,
        exists_fn=lambda c: c.data_remaining_mb is not None,
    ),
    DrillischSensorEntityDescription(
        key="data_used",
        translation_key="data_used",
        device_class=SensorDeviceClass.DATA_SIZE,
        state_class=SensorStateClass.TOTAL,
        native_unit_of_measurement=UnitOfInformation.MEGABYTES,
        suggested_display_precision=1,
        icon="mdi:database-arrow-up",
        value_fn=lambda c: c.data_used_mb,
        exists_fn=lambda c: c.data_used_mb is not None,
    ),
    DrillischSensorEntityDescription(
        key="data_total",
        translation_key="data_total",
        device_class=SensorDeviceClass.DATA_SIZE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfInformation.MEGABYTES,
        suggested_display_precision=0,
        icon="mdi:database",
        value_fn=lambda c: c.data_total_mb,
        exists_fn=lambda c: c.data_total_mb is not None,
    ),
    DrillischSensorEntityDescription(
        key="data_usage_percent",
        translation_key="data_usage_percent",
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=PERCENTAGE,
        suggested_display_precision=1,
        icon="mdi:percent-circle",
        value_fn=lambda c: c.data_usage_percent,
        exists_fn=lambda c: c.data_usage_percent is not None,
    ),
    DrillischSensorEntityDescription(
        key="contract_start",
        translation_key="contract_start",
        device_class=SensorDeviceClass.DATE,
        icon="mdi:calendar-start",
        value_fn=lambda c: c.contract_start,
        exists_fn=lambda c: c.contract_start is not None,
    ),
    DrillischSensorEntityDescription(
        key="contract_end",
        translation_key="contract_end",
        device_class=SensorDeviceClass.DATE,
        icon="mdi:calendar-end",
        value_fn=lambda c: c.contract_end,
        exists_fn=lambda c: c.contract_end is not None,
    ),
    DrillischSensorEntityDescription(
        key="contract_status",
        translation_key="contract_status",
        icon="mdi:sim",
        value_fn=lambda c: c.status,
        exists_fn=lambda c: c.status is not None,
    ),
    DrillischSensorEntityDescription(
        key="billing_cycle_days_remaining",
        translation_key="billing_cycle_days_remaining",
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfTime.DAYS,
        icon="mdi:calendar-clock",
        value_fn=lambda c: c.billing_cycle_days_remaining,
        exists_fn=lambda c: c.billing_cycle_days_remaining is not None,
    ),
    DrillischSensorEntityDescription(
        key="monthly_cost",
        translation_key="monthly_cost",
        device_class=SensorDeviceClass.MONETARY,
        state_class=SensorStateClass.TOTAL,
        native_unit_of_measurement="EUR",
        icon="mdi:currency-eur",
        value_fn=lambda c: c.monthly_cost_eur,
        exists_fn=lambda c: c.monthly_cost_eur is not None,
    ),
    DrillischSensorEntityDescription(
        key="extra_costs",
        translation_key="extra_costs",
        device_class=SensorDeviceClass.MONETARY,
        state_class=SensorStateClass.TOTAL,
        native_unit_of_measurement="EUR",
        icon="mdi:cash-plus",
        value_fn=lambda c: c.extra_costs_eur,
        exists_fn=lambda c: c.extra_costs_eur is not None,
    ),
)


def build_device_info(entry: ConfigEntry, contract: DrillischContract) -> DeviceInfo:
    """Build stable DeviceInfo for a single Drillisch contract."""
    brand_slug = str(entry.data.get(CONF_BRAND, "gmx_freephone"))
    brand_name = (
        DRILLISCH_BRANDS[brand_slug].name
        if brand_slug in DRILLISCH_BRANDS
        else "Drillisch"
    )
    name = (
        contract.tariff_name
        or contract.phone_number
        or f"{brand_name} {contract.contract_id}"
    )
    return DeviceInfo(
        identifiers={(DOMAIN, contract.contract_id)},
        name=f"{brand_name} - {name}",
        manufacturer="Drillisch Online GmbH",
        model=contract.tariff_name or brand_name,
    )


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Drillisch sensors from a config entry."""
    coordinator: DrillischDataUpdateCoordinator = entry.runtime_data
    entities: list[DrillischSensorEntity] = []
    for contract_id, contract in coordinator.data.items():
        for description in SENSOR_DESCRIPTIONS:
            if description.exists_fn(contract):
                entities.append(
                    DrillischSensorEntity(coordinator, entry, contract_id, description)
                )
    async_add_entities(entities)


class DrillischSensorEntity(
    CoordinatorEntity[DrillischDataUpdateCoordinator], SensorEntity
):
    """Represents a single Drillisch Servicewelt contract sensor."""

    _attr_has_entity_name = True
    entity_description: DrillischSensorEntityDescription

    def __init__(
        self,
        coordinator: DrillischDataUpdateCoordinator,
        entry: ConfigEntry,
        contract_id: str,
        description: DrillischSensorEntityDescription,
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
    def native_value(self) -> str | int | float | date | None:
        contract = self._contract
        if contract is None:
            return None
        return self.entity_description.value_fn(contract)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        contract = self._contract
        if contract is None:
            return {}
        attrs: dict[str, Any] = {
            "contract_id": contract.contract_id,
        }
        if contract.tariff_name:
            attrs["tariff_name"] = contract.tariff_name
        if contract.phone_number:
            attrs["phone_number"] = contract.phone_number
        if contract.is_throttled is not None:
            attrs["is_throttled"] = contract.is_throttled
        if contract.cancellation_status:
            attrs["cancellation_status"] = contract.cancellation_status
        if contract.cancellation_date:
            attrs["cancellation_date"] = contract.cancellation_date.isoformat()
        if contract.billing_cycle_start:
            attrs["billing_cycle_start"] = contract.billing_cycle_start.isoformat()
        if contract.billing_cycle_end:
            attrs["billing_cycle_end"] = contract.billing_cycle_end.isoformat()
        return attrs

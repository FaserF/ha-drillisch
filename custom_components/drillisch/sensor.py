"""Sensor platform for Drillisch Servicewelt."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, date, datetime
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import (
    PERCENTAGE,
    EntityCategory,
    UnitOfInformation,
    UnitOfTime,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import (
    CONF_BASE_URL,
    CONF_BRAND,
    DEFAULT_BRAND,
    DOMAIN,
    DRILLISCH_BRANDS,
    START_PATH,
)
from .coordinator import DrillischDataUpdateCoordinator
from .models import DrillischContract


def format_data_volume(mb: float) -> tuple[int | float, UnitOfInformation]:
    """Scale a data volume in MiB into a clean, user-friendly unit and value.

    Rules:
    - >= 1024 MB (1 GB): GB (integer when within 0.05 of a whole GB, else 1 decimal)
    - 100 MB .. < 1024 MB: GB with 2 decimals (e.g. 431 MB -> 0.42 GB)
    - < 100 MB: MB with 1 decimal (e.g. 42.5 MB)
    """
    if mb >= 1024.0:
        gb = mb / 1024.0
        if abs(gb - round(gb)) < 0.05:
            return round(gb), UnitOfInformation.GIGABYTES
        return round(gb, 1), UnitOfInformation.GIGABYTES
    if mb >= 100.0:
        return round(mb / 1024.0, 2), UnitOfInformation.GIGABYTES
    return round(mb, 1), UnitOfInformation.MEGABYTES


def format_data_volume_detailed(mb: float) -> str:
    """Return a human-readable string combining GB and exact MB."""
    gb = mb / 1024.0
    if mb >= 100.0:
        return f"{gb:.2f} GB ({mb:.1f} MB)"
    return f"{mb:.1f} MB"


def _date_to_utc_datetime(value: date | None) -> datetime | None:
    """Convert a date into a timezone-aware UTC midnight datetime."""
    if value is None:
        return None
    return datetime(value.year, value.month, value.day, 0, 0, tzinfo=UTC)


@dataclass(frozen=True, kw_only=True)
class DrillischSensorEntityDescription(SensorEntityDescription):
    """Describes a Drillisch sensor entity."""

    value_fn: Callable[[DrillischContract], str | int | float | date | datetime | None]
    exists_fn: Callable[[DrillischContract], bool] = lambda _: True
    mb_fn: Callable[[DrillischContract], float | None] | None = None


SENSOR_DESCRIPTIONS: tuple[DrillischSensorEntityDescription, ...] = (
    DrillischSensorEntityDescription(
        key="data_remaining",
        translation_key="data_remaining",
        device_class=SensorDeviceClass.DATA_SIZE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfInformation.GIGABYTES,
        icon="mdi:database-arrow-down",
        value_fn=lambda c: (
            format_data_volume(c.data_remaining_mb)[0]
            if c.data_remaining_mb is not None
            else None
        ),
        exists_fn=lambda c: c.data_remaining_mb is not None,
        mb_fn=lambda c: c.data_remaining_mb,
    ),
    DrillischSensorEntityDescription(
        key="data_used",
        translation_key="data_used",
        device_class=SensorDeviceClass.DATA_SIZE,
        state_class=SensorStateClass.TOTAL,
        native_unit_of_measurement=UnitOfInformation.GIGABYTES,
        icon="mdi:database-arrow-up",
        value_fn=lambda c: (
            format_data_volume(c.data_used_mb)[0]
            if c.data_used_mb is not None
            else None
        ),
        exists_fn=lambda c: c.data_used_mb is not None,
        mb_fn=lambda c: c.data_used_mb,
    ),
    DrillischSensorEntityDescription(
        key="data_total",
        translation_key="data_total",
        device_class=SensorDeviceClass.DATA_SIZE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfInformation.GIGABYTES,
        icon="mdi:database",
        value_fn=lambda c: (
            format_data_volume(c.data_total_mb)[0]
            if c.data_total_mb is not None
            else None
        ),
        exists_fn=lambda c: c.data_total_mb is not None,
        mb_fn=lambda c: c.data_total_mb,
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
        key="contract",
        translation_key="contract",
        device_class=SensorDeviceClass.TIMESTAMP,
        icon="mdi:file-document-outline",
        value_fn=lambda c: _date_to_utc_datetime(c.contract_start),
        exists_fn=lambda c: (
            c.contract_start is not None
            or c.contract_end is not None
            or c.status is not None
        ),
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
    DrillischSensorEntityDescription(
        key="account_balance",
        translation_key="account_balance",
        device_class=SensorDeviceClass.MONETARY,
        state_class=SensorStateClass.TOTAL,
        native_unit_of_measurement="EUR",
        icon="mdi:wallet-outline",
        value_fn=lambda c: c.account_balance_eur,
        exists_fn=lambda c: c.account_balance_eur is not None,
    ),
    DrillischSensorEntityDescription(
        key="data_used_last_month",
        translation_key="data_used_last_month",
        device_class=SensorDeviceClass.DATA_SIZE,
        state_class=SensorStateClass.TOTAL,
        native_unit_of_measurement=UnitOfInformation.GIGABYTES,
        icon="mdi:database-clock",
        value_fn=lambda c: (
            format_data_volume(c.data_used_last_month_mb)[0]
            if c.data_used_last_month_mb is not None
            else None
        ),
        exists_fn=lambda c: c.data_used_last_month_mb is not None,
        mb_fn=lambda c: c.data_used_last_month_mb,
    ),
    DrillischSensorEntityDescription(
        key="last_invoice",
        translation_key="last_invoice",
        device_class=SensorDeviceClass.DATE,
        icon="mdi:file-pdf-box",
        value_fn=lambda c: c.last_invoice_date,
        exists_fn=lambda c: c.last_invoice_date is not None,
    ),
    DrillischSensorEntityDescription(
        key="sim_type",
        translation_key="sim_type",
        entity_category=EntityCategory.DIAGNOSTIC,
        icon="mdi:sim-outline",
        value_fn=lambda c: c.sim_type,
        exists_fn=lambda c: c.sim_type is not None,
    ),
    DrillischSensorEntityDescription(
        key="pin1",
        translation_key="pin1",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        icon="mdi:form-textbox-password",
        value_fn=lambda c: c.pin1,
        exists_fn=lambda c: c.pin1 is not None,
    ),
    DrillischSensorEntityDescription(
        key="puk1",
        translation_key="puk1",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        icon="mdi:shield-key-outline",
        value_fn=lambda c: c.puk1,
        exists_fn=lambda c: c.puk1 is not None,
    ),
    DrillischSensorEntityDescription(
        key="pin2",
        translation_key="pin2",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        icon="mdi:form-textbox-password",
        value_fn=lambda c: c.pin2,
        exists_fn=lambda c: c.pin2 is not None,
    ),
    DrillischSensorEntityDescription(
        key="puk2",
        translation_key="puk2",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        icon="mdi:shield-key-outline",
        value_fn=lambda c: c.puk2,
        exists_fn=lambda c: c.puk2 is not None,
    ),
)


def resolve_configuration_url(entry: ConfigEntry) -> str:
    """Return the dynamic Servicewelt portal URL for the HA Device 'Visit' button."""
    brand_slug = str(entry.data.get(CONF_BRAND, DEFAULT_BRAND))
    base_url = str(
        entry.data.get(CONF_BASE_URL)
        or (
            DRILLISCH_BRANDS[brand_slug].base_url
            if brand_slug in DRILLISCH_BRANDS
            else DRILLISCH_BRANDS[DEFAULT_BRAND].base_url
        )
    )
    return base_url.rstrip("/") + START_PATH


def build_device_info(entry: ConfigEntry, contract: DrillischContract) -> DeviceInfo:
    """Build stable DeviceInfo for a single Drillisch contract."""
    brand_slug = str(entry.data.get(CONF_BRAND, DEFAULT_BRAND))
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
        configuration_url=resolve_configuration_url(entry),
    )


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Drillisch sensors from a config entry (supports deferred refresh)."""
    coordinator: DrillischDataUpdateCoordinator = entry.runtime_data
    added_keys: set[tuple[str, str]] = set()

    def _async_add_new_entities() -> None:
        new_entities: list[DrillischSensorEntity] = []
        for contract_id, contract in (coordinator.data or {}).items():
            for description in SENSOR_DESCRIPTIONS:
                key = (contract_id, description.key)
                if key not in added_keys and description.exists_fn(contract):
                    added_keys.add(key)
                    new_entities.append(
                        DrillischSensorEntity(
                            coordinator, entry, contract_id, description
                        )
                    )
        if new_entities:
            async_add_entities(new_entities)

    _async_add_new_entities()
    entry.async_on_unload(coordinator.async_add_listener(_async_add_new_entities))


def build_scoped_attributes(
    key: str,
    contract: DrillischContract,
    mb_fn: Callable[[DrillischContract], float | None] | None = None,
) -> dict[str, Any]:
    """Return clean, scoped extra_state_attributes for a specific sensor key."""
    attrs: dict[str, Any] = {"contract_id": contract.contract_id}
    if mb_fn is not None:
        mb = mb_fn(contract)
        if contract.tariff_name:
            attrs["tariff_name"] = contract.tariff_name
        if mb is not None:
            attrs["value_mb"] = round(mb, 2)
            attrs["value_gb"] = round(mb / 1024.0, 3)
            attrs["value_formatted"] = format_data_volume_detailed(mb)
        if contract.is_throttled is not None:
            attrs["is_throttled"] = contract.is_throttled
        return attrs

    if key == "contract":
        for attr_name, value in (
            ("tariff_name", contract.tariff_name),
            ("phone_number", contract.phone_number),
            ("customer_number", contract.customer_number),
            ("contract_status", contract.status),
            (
                "contract_start",
                contract.contract_start.isoformat()
                if contract.contract_start
                else None,
            ),
            (
                "contract_end",
                contract.contract_end.isoformat() if contract.contract_end else None,
            ),
            ("cancellation_status", contract.cancellation_status),
            (
                "cancellation_date",
                contract.cancellation_date.isoformat()
                if contract.cancellation_date
                else None,
            ),
            ("days_till_cancellation", contract.days_till_cancellation),
            ("network", contract.network),
            ("billing_type", contract.billing_type),
            ("min_contract_term", contract.min_contract_term),
            ("notice_period", contract.notice_period),
        ):
            if value is not None:
                attrs[attr_name] = value
        return attrs

    if key == "extra_costs":
        if contract.last_period_extra_costs_eur is not None:
            attrs["last_period_extra_costs_eur"] = contract.last_period_extra_costs_eur
        return attrs

    if key == "last_invoice":
        if contract.last_invoice_pdf_path:
            attrs["last_invoice_pdf_path"] = contract.last_invoice_pdf_path
        return attrs

    if key == "sim_type":
        if contract.sim_role:
            attrs["sim_role"] = contract.sim_role
        if contract.esim_status:
            attrs["esim_status"] = contract.esim_status
        return attrs

    return attrs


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
    def native_unit_of_measurement(self) -> str | None:
        contract = self._contract
        if contract is not None and self.entity_description.mb_fn is not None:
            mb = self.entity_description.mb_fn(contract)
            if mb is not None:
                return format_data_volume(mb)[1]
        return self.entity_description.native_unit_of_measurement

    @property
    def native_value(self) -> str | int | float | date | datetime | None:
        contract = self._contract
        if contract is None:
            return None
        return self.entity_description.value_fn(contract)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        contract = self._contract
        if contract is None:
            return {}
        return build_scoped_attributes(
            self.entity_description.key,
            contract,
            self.entity_description.mb_fn,
        )

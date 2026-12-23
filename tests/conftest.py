"""Pytest configuration providing lightweight Home Assistant stubs when HA is absent."""

from __future__ import annotations

import importlib.machinery
import sys
import types

import pytest


@pytest.fixture(autouse=True)
def configure_event_loop() -> None:
    """Override pytest-homeassistant-custom-component's async fixture for sync/unit tests."""
    return


def _install_ha_stubs() -> None:
    if "homeassistant" in sys.modules:
        return
    try:
        import homeassistant  # noqa: F401
    except ModuleNotFoundError:
        pass
    else:
        return

    def _mod(name: str) -> types.ModuleType:
        m = types.ModuleType(name)
        m.__spec__ = importlib.machinery.ModuleSpec(name, None, is_package=True)
        m.__path__ = []
        sys.modules[name] = m
        return m

    ha = _mod("homeassistant")
    ha.__path__ = []  # type: ignore[attr-defined]

    exc = _mod("homeassistant.exceptions")
    exc.HomeAssistantError = Exception  # type: ignore[attr-defined]
    exc.ConfigEntryAuthFailed = Exception  # type: ignore[attr-defined]

    ce = _mod("homeassistant.config_entries")
    ce.ConfigEntry = type(
        "ConfigEntry", (), {"__class_getitem__": classmethod(lambda cls, x: cls)}
    )  # type: ignore[attr-defined]

    const = _mod("homeassistant.const")
    const.CONF_PASSWORD = "password"  # type: ignore[attr-defined]
    const.CONF_USERNAME = "username"  # type: ignore[attr-defined]
    const.PERCENTAGE = "%"  # type: ignore[attr-defined]
    const.EntityCategory = types.SimpleNamespace(  # type: ignore[attr-defined]
        CONFIG="config", DIAGNOSTIC="diagnostic"
    )
    const.UnitOfInformation = types.SimpleNamespace(  # type: ignore[attr-defined]
        MEGABYTES="MB", GIGABYTES="GB"
    )
    const.UnitOfTime = types.SimpleNamespace(DAYS="d")  # type: ignore[attr-defined]
    const.Platform = types.SimpleNamespace(  # type: ignore[attr-defined]
        SENSOR="sensor",
        BINARY_SENSOR="binary_sensor",
        BUTTON="button",
        SWITCH="switch",
        UPDATE="update",
    )

    core = _mod("homeassistant.core")
    core.HomeAssistant = object  # type: ignore[attr-defined]

    helpers = _mod("homeassistant.helpers")
    helpers.__path__ = []  # type: ignore[attr-defined]
    aio = _mod("homeassistant.helpers.aiohttp_client")
    aio.async_get_clientsession = lambda hass: None  # type: ignore[attr-defined]

    uc = _mod("homeassistant.helpers.update_coordinator")
    uc.DataUpdateCoordinator = type(  # type: ignore[attr-defined]
        "DataUpdateCoordinator",
        (),
        {
            "__class_getitem__": classmethod(lambda cls, x: cls),
            "__init__": lambda self, *a, **k: setattr(self, "data", None),
        },
    )
    uc.CoordinatorEntity = type(  # type: ignore[attr-defined]
        "CoordinatorEntity",
        (),
        {
            "__class_getitem__": classmethod(lambda cls, x: cls),
            "__init__": lambda self, coordinator: setattr(
                self, "coordinator", coordinator
            ),
        },
    )
    uc.UpdateFailed = Exception  # type: ignore[attr-defined]
    uc.UpdateFailedUnreachable = Exception  # type: ignore[attr-defined]

    dr = _mod("homeassistant.helpers.device_registry")
    dr.DeviceInfo = dict  # type: ignore[attr-defined]

    ep = _mod("homeassistant.helpers.entity_platform")
    ep.AddEntitiesCallback = object  # type: ignore[attr-defined]

    comp = _mod("homeassistant.components")
    comp.__path__ = []  # type: ignore[attr-defined]

    sensor = _mod("homeassistant.components.sensor")
    sensor.SensorDeviceClass = types.SimpleNamespace(  # type: ignore[attr-defined]
        DATA_SIZE="data_size",
        DATE="date",
        TIMESTAMP="timestamp",
        MONETARY="monetary",
    )
    sensor.SensorStateClass = types.SimpleNamespace(  # type: ignore[attr-defined]
        MEASUREMENT="measurement",
        TOTAL="total",
    )
    sensor.SensorEntity = type("SensorEntity", (), {})  # type: ignore[attr-defined]
    from dataclasses import dataclass as _dc

    @_dc(frozen=True, kw_only=True)
    class _SensorEntityDescription:
        key: str = ""
        translation_key: str | None = None
        device_class: str | None = None
        state_class: str | None = None
        native_unit_of_measurement: str | None = None
        suggested_display_precision: int | None = None
        entity_category: str | None = None
        entity_registry_enabled_default: bool = True
        icon: str | None = None

    sensor.SensorEntityDescription = _SensorEntityDescription  # type: ignore[attr-defined]

    fe = _mod("homeassistant.components.frontend")
    fe.async_register_built_in_panel = lambda *a, **kw: None  # type: ignore[attr-defined]
    fe.async_remove_panel = lambda *a, **kw: None  # type: ignore[attr-defined]

    http = _mod("homeassistant.components.http")
    http.HomeAssistantView = type("HomeAssistantView", (), {})  # type: ignore[attr-defined]

    diag = _mod("homeassistant.components.diagnostics")
    diag.async_redact_data = lambda data, to_redact: {  # type: ignore[attr-defined]
        k: ("**REDACTED**" if k in to_redact else v) for k, v in data.items()
    }

    sw = _mod("homeassistant.components.switch")
    sw.SwitchEntity = type("SwitchEntity", (), {})  # type: ignore[attr-defined]

    btn = _mod("homeassistant.components.button")
    btn.ButtonEntity = type("ButtonEntity", (), {})  # type: ignore[attr-defined]

    bs = _mod("homeassistant.components.binary_sensor")
    bs.BinarySensorDeviceClass = types.SimpleNamespace(  # type: ignore[attr-defined]
        PROBLEM="problem", CONNECTIVITY="connectivity"
    )
    bs.BinarySensorEntity = type("BinarySensorEntity", (), {})  # type: ignore[attr-defined]
    bs.BinarySensorEntityDescription = _SensorEntityDescription  # type: ignore[attr-defined]

    util = _mod("homeassistant.util")
    util.__path__ = []  # type: ignore[attr-defined]
    dt_mod = _mod("homeassistant.util.dt")
    import datetime as _dt

    dt_mod.now = _dt.datetime.now  # type: ignore[attr-defined]


_install_ha_stubs()

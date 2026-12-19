"""Unit tests for sensor data volume formatting and device URL helpers."""

from __future__ import annotations

from custom_components.drillisch.sensor import (
    format_data_volume,
    format_data_volume_detailed,
)


def test_format_data_volume_whole_gb() -> None:
    value, unit = format_data_volume(3072.0)
    assert value == 3
    assert unit == "GB"


def test_format_data_volume_fractional_gb_over_1gb() -> None:
    value, unit = format_data_volume(2641.0)
    assert value == 2.6
    assert unit == "GB"


def test_format_data_volume_sub_1gb_over_100mb() -> None:
    value, unit = format_data_volume(431.0)
    assert value == 0.42
    assert unit == "GB"


def test_format_data_volume_under_100mb() -> None:
    value, unit = format_data_volume(42.56)
    assert value == 42.6
    assert unit == "MB"


def test_format_data_volume_detailed() -> None:
    assert format_data_volume_detailed(2641.0) == "2.58 GB (2641.0 MB)"
    assert format_data_volume_detailed(45.2) == "45.2 MB"

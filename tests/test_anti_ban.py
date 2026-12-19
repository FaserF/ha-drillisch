"""Unit tests for anti-ban backoff and night quiet window logic."""

from __future__ import annotations

from datetime import datetime

from custom_components.drillisch.coordinator import (
    compute_backoff_seconds,
    is_night_quiet_window,
)


def test_is_night_quiet_window() -> None:
    assert is_night_quiet_window(datetime(2026, 12, 19, 23, 0)) is True
    assert is_night_quiet_window(datetime(2026, 12, 19, 3, 30)) is True
    assert is_night_quiet_window(datetime(2026, 12, 19, 5, 59)) is True
    assert is_night_quiet_window(datetime(2026, 12, 19, 6, 0)) is False
    assert is_night_quiet_window(datetime(2026, 12, 19, 14, 15)) is False
    assert is_night_quiet_window(datetime(2026, 12, 19, 22, 59)) is False


def test_compute_backoff_seconds() -> None:
    assert compute_backoff_seconds(0) == 0
    assert compute_backoff_seconds(1) == 900  # 15 min
    assert compute_backoff_seconds(2) == 1800  # 30 min
    assert compute_backoff_seconds(3) == 3600  # 60 min
    assert compute_backoff_seconds(10) == 21600  # capped at 6h

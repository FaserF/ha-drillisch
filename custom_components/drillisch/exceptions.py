"""Custom exceptions for the Drillisch Servicewelt integration."""

from __future__ import annotations

from homeassistant.exceptions import HomeAssistantError


class DrillischError(HomeAssistantError):
    """Base exception for Drillisch Servicewelt errors."""


class DrillischAuthError(DrillischError):
    """Raised when authentication fails or credentials are invalid."""


class DrillischConnectionError(DrillischError):
    """Raised when a network or timeout error prevents reaching Servicewelt."""


class DrillischRateLimitError(DrillischError):
    """Raised when Servicewelt rejects requests due to rate limiting or captcha."""


class DrillischParseError(DrillischError):
    """Raised when Servicewelt returns unexpected HTML or JSON structure."""

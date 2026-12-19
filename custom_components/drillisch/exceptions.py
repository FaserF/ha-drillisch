"""Exception hierarchy for the Drillisch Servicewelt client.

Centralized via ``scraping_base`` from ``FaserF/repo-template`` (faserf-ha-templates v2.5.0).
"""

from __future__ import annotations

from .scraping_base import (
    ScrapingAuthError as DrillischAuthError,
)
from .scraping_base import (
    ScrapingConnectionError as DrillischConnectionError,
)
from .scraping_base import (
    ScrapingError as DrillischError,
)
from .scraping_base import (
    ScrapingParseError as DrillischParseError,
)
from .scraping_base import (
    ScrapingRateLimitError as DrillischRateLimitError,
)

__all__ = [
    "DrillischAuthError",
    "DrillischConnectionError",
    "DrillischError",
    "DrillischParseError",
    "DrillischRateLimitError",
]

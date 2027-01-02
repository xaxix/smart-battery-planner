"""Solar surplus the planner expected, written down every hour.

The balance compares the planning with a simple timer that leaves room for the surplus of
the next 24 hours. Measured values only tell what the sun delivered in the end; what was
expected at the time is known from here. Nothing that happened later can improve it.

Pure Python, no Home Assistant imports.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any, Final

from .advice import KEEP

HOUR: Final = 3600


@dataclass(slots=True)
class SurplusLog:
    """Expected surplus (kWh) of the next 24 hours per full hour (UTC timestamp)."""

    hours: dict[int, float] = field(default_factory=dict)

    def due(self, now: float) -> bool:
        """Nothing was written down in this hour yet."""
        return int(now // HOUR) * HOUR not in self.hours

    def note(self, now: float, kwh: float) -> None:
        """Write down what is expected from now on and forget what is too old."""
        self.hours[int(now // HOUR) * HOUR] = round(kwh, 2)
        for hour in [h for h in self.hours if h < now - KEEP]:
            del self.hours[hour]

    def as_dict(self) -> dict[str, float]:
        """State to store."""
        return {str(hour): kwh for hour, kwh in self.hours.items()}

    def load(self, stored: Any) -> None:
        """Restore; anything unreadable is left out."""
        if not isinstance(stored, Mapping):
            return
        try:
            self.hours = {int(hour): float(kwh) for hour, kwh in stored.items()}
        except (TypeError, ValueError):
            self.hours = {}

    def diagnostics(self) -> dict[str, Any]:
        """Number of hours and the latest values."""
        return {"hours": len(self.hours), "latest": list(self.hours.values())[-24:]}

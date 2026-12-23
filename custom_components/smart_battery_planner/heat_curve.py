"""Daily consumption of a heat pump as a function of the outdoor temperature.

Below the heating limit the consumption rises linearly with the cold; what is
left on warm days is hot water. The line is fitted to the measured days and only
carried a little beyond the coldest and warmest of them. Pure Python.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

HEATING_LIMIT = 15.0  # °C daily mean above which houses are hardly heated
MIN_DAYS = 7
MIN_SPREAD = 3.0  # K between the days; less says nothing about the slope
BEYOND = 3.0  # K the line is trusted beyond the learned temperatures


@dataclass(slots=True, frozen=True)
class HeatCurve:
    """Consumption per day: ``base`` plus ``slope`` per degree below the heating limit."""

    base: float  # kWh
    slope: float  # kWh / K
    coldest: float  # °C
    warmest: float  # °C
    days: int

    def kwh(self, temperature: float) -> float:
        """Expected consumption of a day with this mean temperature."""
        trusted = max(self.coldest - BEYOND, min(self.warmest + BEYOND, temperature))
        return max(0.0, self.base + self.slope * _degrees(trusted))


def _degrees(temperature: float) -> float:
    return max(0.0, HEATING_LIMIT - temperature)


def fit(days: Sequence[tuple[float, float]]) -> HeatCurve | None:
    """Least squares over (temperature, kWh) per day; None while it says too little."""
    if len(days) < MIN_DAYS:
        return None
    degrees = [_degrees(temperature) for temperature, _kwh in days]
    if max(degrees) - min(degrees) < MIN_SPREAD:
        return None
    mean_x = sum(degrees) / len(days)
    mean_y = sum(kwh for _t, kwh in days) / len(days)
    variance = sum((x - mean_x) ** 2 for x in degrees)
    slope = (
        sum((x - mean_x) * (kwh - mean_y) for x, (_t, kwh) in zip(degrees, days, strict=True))
        / variance
    )
    if slope <= 0:
        return None  # not a heating device, or something else dominates
    temperatures = [temperature for temperature, _kwh in days]
    return HeatCurve(
        mean_y - slope * mean_x, slope, min(temperatures), max(temperatures), len(days)
    )

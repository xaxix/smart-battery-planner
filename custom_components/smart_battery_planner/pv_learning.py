"""Compare the PV forecast with the measured production and learn a correction.

Weather makes single days wildly different, so nothing is learned from one day:
for every hour of the day the median ratio (measured / forecast) over the last
weeks is used. That also captures systematic errors of the forecast setup
(orientation, shading, wrong peak power) which shift or scale the daily curve.

Not counted: hours with the battery full (the modules are curtailed, so the
measurement is too low), hours without a measurement, and days on which the
measurement is (almost) missing although sun was forecast (device offline).

Pure Python, serialisable to a small dict (persisted via ``Store``).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from statistics import median
from typing import Any

KEEP_DAYS = 35
WINDOW_DAYS = 28
MIN_DAYS = 7  # usable days before a correction is applied
MIN_HOUR_KWH = 0.01  # forecast below this (night, dawn) says nothing about accuracy
MIN_DAY_KWH = 0.1  # days with less forecast say nothing about its spread
GAP_SHARE = 0.05  # a day with less than 5 % of the forecast is treated as missing data
FACTOR_MIN = 0.5
FACTOR_MAX = 1.5
FAR_OFF_LOW = 0.7  # measured / forecast outside this range: worth checking the setup
FAR_OFF_HIGH = 1.3


@dataclass(slots=True)
class PvLearning:
    """Hourly forecast and measured PV energy per day (local dates and hours)."""

    forecast: dict[str, dict[str, float]] = field(default_factory=dict)
    actual: dict[str, dict[str, float]] = field(default_factory=dict)
    excluded: dict[str, list[int]] = field(default_factory=dict)
    # Forecast (kWh) per day and PV system, if there are several. For display only.
    systems: dict[str, dict[str, float]] = field(default_factory=dict)

    # --- recording ------------------------------------------------------------------

    def record_forecast(self, day: str, hourly: dict[int, float]) -> None:
        """Keep the first forecast seen for each hour of ``day`` (the day's own forecast)."""
        known = self.forecast.setdefault(day, {})
        for hour, kwh in hourly.items():
            known.setdefault(str(hour), round(max(0.0, kwh), 4))

    def record_actual(self, day: str, hourly: dict[int, float]) -> None:
        """Measured energy per hour of a finished day."""
        self.actual[day] = {str(h): round(max(0.0, v), 4) for h, v in hourly.items()}

    def scale_forecasts(self, factor: float) -> None:
        """The recorded forecasts as if they had been made with another factor."""
        for hours in self.forecast.values():
            for hour, kwh in hours.items():
                hours[hour] = round(kwh * factor, 4)

    def exclude(self, day: str, hour: int) -> None:
        """Do not learn from this hour (battery full or no measurement)."""
        hours = self.excluded.setdefault(day, [])
        if hour not in hours:
            hours.append(hour)

    def needs_actual(self, day: str) -> bool:
        """True if a forecast was recorded for ``day`` but no measurement yet."""
        return day in self.forecast and day not in self.actual

    def prune(self, keep: set[str]) -> None:
        """Forget days that are not in ``keep``."""
        for store in (self.forecast, self.actual, self.excluded, self.systems):
            for day in [d for d in store if d not in keep]:
                del store[day]

    # --- evaluation -----------------------------------------------------------------

    def _usable_days(self, days: list[str]) -> list[str]:
        usable = []
        for day in days:
            fc = self.forecast.get(day)
            act = self.actual.get(day)
            if not fc or act is None:
                continue
            total_fc = sum(fc.values())
            if total_fc > MIN_HOUR_KWH and sum(act.values()) < total_fc * GAP_SHARE:
                continue  # device offline / sensors missing all day
            usable.append(day)
        return usable

    def _pairs(self, days: list[str]) -> dict[int, list[tuple[float, float]]]:
        """(forecast, measured) per hour over the usable days."""
        pairs: dict[int, list[tuple[float, float]]] = {}
        for day in self._usable_days(days):
            skip = set(self.excluded.get(day, []))
            for hour_key, fc in self.forecast[day].items():
                hour = int(hour_key)
                act = self.actual[day].get(hour_key)
                if hour in skip or act is None or fc < MIN_HOUR_KWH:
                    continue
                pairs.setdefault(hour, []).append((fc, act))
        return pairs

    def evaluate(self, days: list[str]) -> PvAccuracy:
        """Accuracy and hourly correction from the given (most recent) days."""
        pairs = self._pairs(days)
        sum_fc = sum(fc for values in pairs.values() for fc, _ in values)
        sum_act = sum(act for values in pairs.values() for _, act in values)
        usable = len(self._usable_days(days))
        result = PvAccuracy(days=usable, ratio=sum_act / sum_fc if sum_fc > 0 else None)
        if usable:
            result.gap_kwh = abs(sum_act - sum_fc) / usable
        if usable < MIN_DAYS or result.ratio is None:
            return result
        overall = _clamp(result.ratio)
        for hour, values in pairs.items():
            ratios = [act / fc for fc, act in values]
            result.factors[hour] = _clamp(median(ratios)) if len(ratios) >= MIN_DAYS else overall
        result.overall = overall
        return result

    def day_ratios(self, days: list[str], accuracy: PvAccuracy) -> list[float]:
        """Measured / corrected forecast of every usable day: how far single days are off."""
        ratios = []
        for day in days:
            pairs = self._pairs([day])
            forecast = sum(fc * accuracy.factor(h) for h, v in pairs.items() for fc, _ in v)
            if forecast >= MIN_DAY_KWH:
                ratios.append(sum(act for v in pairs.values() for _, act in v) / forecast)
        return ratios

    # --- persistence ----------------------------------------------------------------

    def as_dict(self) -> dict[str, Any]:
        """Serialize."""
        return {
            "forecast": self.forecast,
            "actual": self.actual,
            "excluded": self.excluded,
            "systems": self.systems,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any] | None) -> PvLearning:
        """Deserialize, tolerating missing keys."""
        data = data or {}
        return cls(
            forecast={k: dict(v) for k, v in (data.get("forecast") or {}).items()},
            actual={k: dict(v) for k, v in (data.get("actual") or {}).items()},
            excluded={k: list(v) for k, v in (data.get("excluded") or {}).items()},
            systems={k: dict(v) for k, v in (data.get("systems") or {}).items()},
        )


@dataclass(slots=True)
class PvAccuracy:
    """Result of the comparison: measured / forecast and the hourly correction."""

    days: int = 0
    ratio: float | None = None  # measured / forecast over the usable hours
    overall: float | None = None  # clamped ratio, used for hours with few data
    factors: dict[int, float] = field(default_factory=dict)
    gap_kwh: float = 0.0  # difference per day

    @property
    def outside(self) -> bool:
        """The ratio is far from 100 %."""
        return self.ratio is not None and not FAR_OFF_LOW <= self.ratio <= FAR_OFF_HIGH

    def far_off(self, min_kwh: float) -> bool:
        """Far off by an amount per day that matters: the setup is probably incomplete."""
        return self.ready and self.outside and self.gap_kwh >= min_kwh

    @property
    def ready(self) -> bool:
        """Enough data to correct the forecast."""
        return bool(self.factors)

    def factor(self, hour: int) -> float:
        """Correction for a local hour (1.0 while learning)."""
        if not self.ready:
            return 1.0
        return self.factors.get(hour, self.overall or 1.0)


def _clamp(value: float) -> float:
    return round(max(FACTOR_MIN, min(FACTOR_MAX, value)), 3)

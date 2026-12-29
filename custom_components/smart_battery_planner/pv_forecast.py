"""Correct the PV forecast with the measured production (Home Assistant side).

``PvLearning`` keeps the numbers; this module feeds it: the forecast of the
current day, hours that must not be learned from, and once a day the measured
production of the past days from the long term statistics.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import datetime, timedelta
import logging
from typing import Any

from homeassistant.components.recorder.statistics import statistics_during_period
from homeassistant.core import HomeAssistant
from homeassistant.helpers.recorder import get_instance
from homeassistant.util import dt as dt_util

from .const import (
    CONF_PV_FORECAST_FACTOR,
    CONF_PV_LEARN,
    CONF_PV_PRODUCTION,
    CONF_PV_SYSTEMS,
    DEFAULT_PV_FORECAST_FACTOR,
)
from .pv_learning import KEEP_DAYS, WINDOW_DAYS, PvAccuracy, PvLearning
from .sources import PriceSeries

_LOGGER = logging.getLogger(__name__)

ACTUAL_LOOKBACK_DAYS = 3  # fill in measurements of days missed while offline
FULL_MARGIN = 0.02  # battery within 2 % of the upper limit counts as full


def split_hourly(series: PriceSeries) -> PriceSeries:
    """Cut intervals at local full hours (energy shared by duration)."""
    result: PriceSeries = []
    for start, end, kwh in series:
        span = (end - start).total_seconds()
        cut = start
        while cut < end and span > 0:
            local = dt_util.as_local(cut)
            nxt = min(
                end,
                dt_util.as_utc(
                    local.replace(minute=0, second=0, microsecond=0) + timedelta(hours=1)
                ),
            )
            result.append((cut, nxt, kwh * (nxt - cut).total_seconds() / span))
            cut = nxt
    return result


def hourly_energy(series: PriceSeries, day: str) -> dict[int, float]:
    """Energy per local hour of the given local date (YYYY-MM-DD)."""
    hours: dict[int, float] = {}
    for start, _end, kwh in split_hourly(series):
        local = dt_util.as_local(start)
        if local.date().isoformat() == day:
            hours[local.hour] = hours.get(local.hour, 0.0) + kwh
    return hours


class PvForecastCorrector:
    """Applies manual and learned correction, records what is needed to learn."""

    def __init__(self, hass: HomeAssistant, options: dict[str, Any]) -> None:
        """Initialize."""
        self.hass = hass
        self.options = options
        self.learning = PvLearning()
        self.accuracy = PvAccuracy()
        self._actuals_checked: str | None = None

    @property
    def enabled(self) -> bool:
        """Automatic correction switched on (default)."""
        return bool(self.options.get(CONF_PV_LEARN, True))

    @property
    def manual_factor(self) -> float:
        """Fixed factor from the options (several PV systems: already in the forecast)."""
        if self.options.get(CONF_PV_SYSTEMS):
            return 1.0
        return float(self.options.get(CONF_PV_FORECAST_FACTOR, DEFAULT_PV_FORECAST_FACTOR))

    @property
    def active(self) -> bool:
        """Learned correction is applied to the plan."""
        return self.enabled and self.accuracy.ready

    def correct(self, raw: PriceSeries) -> PriceSeries:
        """Forecast used for planning: raw x manual factor x learned hourly factor."""
        scaled = self._scaled(raw)
        if not self.active:
            return scaled
        return [
            (s, e, kwh * self.accuracy.factor(dt_util.as_local(s).hour))
            for s, e, kwh in split_hourly(scaled)
        ]

    def _scaled(self, raw: PriceSeries) -> PriceSeries:
        """The forecast with the manual factor."""
        manual = self.manual_factor
        return [(s, e, kwh * manual) for s, e, kwh in raw] if manual != 1 else list(raw)

    def observe(self, raw: PriceSeries, now: datetime, full: bool, measured: bool) -> None:
        """Remember today's forecast and whether this hour may be learned from.

        The forecast counts with the manual factor, like that of several PV systems:
        what is learned comes on top of it.
        """
        if not self.options.get(CONF_PV_PRODUCTION):
            return
        local = dt_util.as_local(now)
        day = local.date().isoformat()
        if raw:
            self.learning.record_forecast(day, hourly_energy(self._scaled(raw), day))
        if full or not measured:
            self.learning.exclude(day, local.hour)

    async def async_update_actuals(self, now: datetime) -> bool:
        """Once per day: measured production of finished days, then re-evaluate."""
        today = dt_util.as_local(now).date()
        if self._actuals_checked == today.isoformat():
            return False
        self._actuals_checked = today.isoformat()
        entities = self.options.get(CONF_PV_PRODUCTION) or []
        entities = [entities] if isinstance(entities, str) else list(entities)
        for back in range(ACTUAL_LOOKBACK_DAYS, 0, -1):
            day = (today - timedelta(days=back)).isoformat()
            if entities and self.learning.needs_actual(day):
                self.learning.record_actual(day, await self._async_measured(entities, day))
        keep = {(today - timedelta(days=n)).isoformat() for n in range(KEEP_DAYS)}
        self.learning.prune(keep)
        self.evaluate(today.isoformat())
        return True

    def evaluate(self, today: str) -> None:
        """Accuracy over the last weeks (finished days only)."""
        days = sorted(d for d in self.learning.actual if d < today)[-WINDOW_DAYS:]
        self.accuracy = self.learning.evaluate(days)

    def day_ratios(self, today: str) -> list[float]:
        """Measured / corrected forecast of the last finished days."""
        days = sorted(d for d in self.learning.actual if d < today)[-WINDOW_DAYS:]
        return self.learning.day_ratios(days, self.accuracy)

    async def _async_measured(self, entities: list[str], day: str) -> dict[int, float]:
        """Hourly mean production (kW == kWh per hour) of a local day."""
        start = dt_util.as_utc(
            datetime.combine(
                datetime.fromisoformat(day).date(),
                datetime.min.time(),
                dt_util.get_default_time_zone(),
            )
        )
        stats = await get_instance(self.hass).async_add_executor_job(
            statistics_during_period,
            self.hass,
            start,
            start + timedelta(days=1, hours=1),
            set(entities),
            "hour",
            {"power": "kW"},
            {"mean"},
        )
        return sum_hourly(stats, day)

    def reset(self) -> None:
        """Forget all comparisons (e.g. after other panels or forecasts)."""
        self.learning = PvLearning()
        self.accuracy = PvAccuracy()

    def as_dict(self) -> dict[str, Any]:
        """Serialize."""
        return {**self.learning.as_dict(), "factor": self.manual_factor}

    def load(self, data: dict[str, Any] | None) -> None:
        """Restore and evaluate; the forecasts follow a changed manual factor.

        Up to 2.0 they were stored without the factor.
        """
        self.learning = PvLearning.from_dict(data)
        before, factor = float((data or {}).get("factor", 1.0)), self.manual_factor
        if before != factor:
            if before <= 0:
                self.learning = PvLearning()
            self.learning.scale_forecasts(factor / before if before > 0 else 1.0)
        self.evaluate(dt_util.now().date().isoformat())


def sum_hourly(stats: Mapping[str, Sequence[Mapping[str, Any]]], day: str) -> dict[int, float]:
    """Sum hourly means of all entities per local hour of ``day``."""
    hours: dict[int, float] = {}
    for rows in stats.values():
        for row in rows:
            mean = row.get("mean")
            if mean is None:
                continue
            ts = row["start"]
            start = ts if isinstance(ts, datetime) else dt_util.utc_from_timestamp(float(ts))
            local = dt_util.as_local(start)
            if local.date().isoformat() == day:
                hours[local.hour] = hours.get(local.hour, 0.0) + max(0.0, float(mean))
    return hours

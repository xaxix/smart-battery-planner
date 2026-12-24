"""Large consumers: heat pump, wallbox and others, forecast separately from the house.

A consumer is a config subentry with a power sensor. Its consumption is taken out
of the learned household load and forecast on its own: a heat pump from the outdoor
temperature, a wallbox only while the car charges or a charging is planned (e.g. by
evcc), everything else at its usual times.

The integration never controls a consumer. For the car, evcc does that well; here
its plan is only read, and the battery is kept from discharging into the car.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from statistics import median
from typing import Any

from homeassistant.components.recorder.statistics import statistics_during_period
from homeassistant.config_entries import ConfigEntry, ConfigSubentry
from homeassistant.const import STATE_ON, STATE_UNAVAILABLE, STATE_UNKNOWN, UnitOfTemperature
from homeassistant.core import (
    CALLBACK_TYPE,
    Event,
    EventStateChangedData,
    HomeAssistant,
    State,
    callback,
)
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.event import async_track_state_change_event
from homeassistant.helpers.recorder import get_instance
from homeassistant.util import dt as dt_util
from homeassistant.util.unit_conversion import TemperatureConverter

from .const import (
    CONF_CONSUMER_KIND,
    CONF_CONSUMER_OUTDOOR,
    CONF_CONSUMER_PLAN_END,
    CONF_CONSUMER_PLAN_START,
    CONF_CONSUMER_POWER,
    CONF_CONSUMER_PROTECT,
    CONF_CONSUMER_REMAINING,
    CONF_CONSUMER_WEATHER,
    SUBENTRY_CONSUMER,
    ConsumerKind,
)
from .heat_curve import HeatCurve, fit
from .planner import ApplianceRun, spread_cheapest
from .sources import HourlyAverage, LoadProfile, PartSource, PriceSeries

CHARGING_MIN_W = 200.0  # above this the car charges; below it is the wallbox's own consumption
DEFAULT_CHARGE_KW = 11.0  # until the charging power was seen
UNKNOWN_REST = timedelta(hours=1)  # the car goes on charging this long if nothing is known
MAX_CHARGING = timedelta(hours=24)
SURPLUS_SHARE = 0.7  # PV covers this much of the charging power: charging follows the sun
HISTORY_DAYS = 365  # days the heat curve is learned from
TEMPERATURE_SAMPLES = 144  # half a day of readings (every 5 minutes) make a daily mean
WEATHER_INTERVAL = timedelta(hours=1)
FULL_DAY_HOURS = 18  # hourly forecast values that make a daily mean
MIN_COMMON_DAYS = 3
ENERGY_FACTORS = {"Wh": 0.001, "kWh": 1.0, "MWh": 1000.0}
POWER_FACTORS = {"W": 1.0, "kW": 1000.0}

# ha-evcc: entities of a loadpoint by translation key, and the settings with which
# evcc controls the home battery itself.
EVCC_DOMAIN = "evcc_intg"
EVCC_BATTERY_CONTROL: dict[str, frozenset[str]] = {
    "batterydischargecontrol": frozenset({STATE_ON}),
    "batterygridchargeactive": frozenset({STATE_ON}),
    "optimizerautomatic": frozenset({"battery", "full"}),
}


def evcc_controls_battery(hass: HomeAssistant) -> list[str]:
    """Entities showing that evcc controls the home battery as well."""
    found = []
    for entry in er.async_get(hass).entities.values():
        states = EVCC_BATTERY_CONTROL.get(entry.translation_key or "")
        if entry.platform != EVCC_DOMAIN or states is None:
            continue
        state = hass.states.get(entry.entity_id)
        if state is not None and state.state.lower() in states:
            found.append(entry.entity_id)
    return sorted(found)


def _celsius(value: Any, unit: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    if unit != UnitOfTemperature.FAHRENHEIT:
        return number
    return TemperatureConverter.convert(
        number, UnitOfTemperature.FAHRENHEIT, UnitOfTemperature.CELSIUS
    )


def _local_date(when: datetime) -> date:
    return dt_util.as_local(when).date()


class Consumer:
    """A consumer that runs at its usual times."""

    def __init__(self, hass: HomeAssistant, subentry: ConfigSubentry) -> None:
        """Initialize from the config subentry."""
        self.hass = hass
        self.id = subentry.subentry_id
        self.name = subentry.title
        self.config: Mapping[str, Any] = subentry.data
        self.energy: dict[str, float] = {}  # measured kWh per finished day
        self.forecasts: dict[str, float] = {}  # what was expected at the start of a day

    @property
    def kind(self) -> ConsumerKind:
        """What it is."""
        return ConsumerKind(self.config[CONF_CONSUMER_KIND])

    def state(self, key: str) -> State | None:
        """State of a configured entity, if it has a value."""
        entity_id = self.config.get(key)
        state = self.hass.states.get(entity_id) if entity_id else None
        if state is None or state.state in (STATE_UNAVAILABLE, STATE_UNKNOWN):
            return None
        return state

    def number(self, key: str, factors: Mapping[str, float]) -> float | None:
        """Value of a configured entity in the base unit of ``factors``."""
        if (state := self.state(key)) is None:
            return None
        try:
            value = float(state.state)
        except ValueError:
            return None
        return value * factors.get(str(state.attributes.get("unit_of_measurement")), 1.0)

    @property
    def power_w(self) -> float | None:
        """Current power."""
        return self.number(CONF_CONSUMER_POWER, POWER_FACTORS)

    def observe(self, now: datetime) -> None:
        """Called at every update."""

    def kwh_per_hour(self, when: datetime, usual: HourlyAverage) -> float:
        """Expected consumption at a time."""
        return usual.at(when) or 0.0

    def day_kwh(self, day: date, usual: HourlyAverage) -> float:
        """Expected consumption of a local day."""
        start = dt_util.start_of_local_day(day)
        return sum(self.kwh_per_hour(start + timedelta(hours=h), usual) for h in range(24))

    def deviation(self) -> tuple[float, int] | None:
        """Mean difference between forecast and measurement (share of it), and the days."""
        days = [day for day in self.forecasts if day in self.energy]
        measured = sum(self.energy[day] for day in days)
        if len(days) < MIN_COMMON_DAYS or measured <= 0:
            return None
        gap = sum(abs(self.forecasts[day] - self.energy[day]) for day in days)
        return gap / measured, len(days)

    def details(self, now: datetime) -> dict[str, Any]:
        """What the panel shows for this kind only."""
        return {}

    def as_dict(self) -> dict[str, Any]:
        """Serialize; learned values belong to the sensor they were measured with."""
        recent = sorted(self.forecasts)[-28:]
        return {
            "sensor": self.config.get(CONF_CONSUMER_POWER),
            "forecasts": {day: self.forecasts[day] for day in recent},
        }

    def restore(self, data: Any) -> None:
        """Load the stored state."""
        if isinstance(data, dict) and data.get("sensor") == self.config.get(CONF_CONSUMER_POWER):
            self.forecasts = _numbers(data.get("forecasts"))


def _numbers(data: Any) -> dict[str, float]:
    items = data.items() if isinstance(data, dict) else ()
    return {str(k): float(v) for k, v in items if isinstance(v, (int, float))}


class HeatPump(Consumer):
    """Consumption per day from the outdoor temperature, spread over the usual hours."""

    def __init__(self, hass: HomeAssistant, subentry: ConfigSubentry) -> None:
        """Initialize."""
        super().__init__(hass, subentry)
        self.curve: HeatCurve | None = None
        self.seen: dict[str, float] = {}  # daily means of the weather service, collected here
        self.measured: dict[str, float] = {}  # daily means of the outdoor sensor
        self.forecast: dict[date, float] = {}  # daily means ahead
        self._sample: tuple[str, float, int] = ("", 0.0, 0)  # day, sum, count

    def observe(self, now: datetime) -> None:
        """Collect the temperature: Home Assistant keeps none for weather services."""
        state = self.state(CONF_CONSUMER_WEATHER)
        if state is None:
            return
        attrs = state.attributes
        if (value := _celsius(attrs.get("temperature"), attrs.get("temperature_unit"))) is None:
            return
        day = _local_date(now).isoformat()
        last, total, count = self._sample
        if day != last:
            if count >= TEMPERATURE_SAMPLES:
                self.seen[last] = round(total / count, 2)
                self.seen = {d: self.seen[d] for d in sorted(self.seen)[-HISTORY_DAYS:]}
            total, count = 0.0, 0
        self._sample = (day, total + value, count + 1)

    def learn(self) -> None:
        """Fit the curve to the days with a temperature and a measurement."""
        temperatures = self.seen | self.measured
        self.curve = fit(
            [(temperatures[day], kwh) for day, kwh in self.energy.items() if day in temperatures]
        )

    def _offset(self) -> float:
        """How much the outdoor sensor usually differs from the weather service."""
        common = [self.measured[day] - self.seen[day] for day in self.seen if day in self.measured]
        return median(common) if len(common) >= MIN_COMMON_DAYS else 0.0

    def temperature(self, day: date) -> float | None:
        """Expected mean temperature of a day."""
        value = self.forecast.get(day)
        return None if value is None else value + self._offset()

    def kwh_per_hour(self, when: datetime, usual: HourlyAverage) -> float:
        """Share of the day's consumption that usually falls into this hour."""
        local = dt_util.as_local(when)
        temperature = self.temperature(local.date())
        if self.curve is None or temperature is None:
            return super().kwh_per_hour(when, usual)
        total = sum(usual.by_hour.values())
        share = usual.by_hour.get(local.hour, 0.0) / total if total > 0 else 1 / 24
        return self.curve.kwh(temperature) * share

    def take_forecast(
        self, hourly: Sequence[Mapping[str, Any]], daily: Sequence[Mapping[str, Any]], now: datetime
    ) -> None:
        """Daily means from the forecasts: hourly values where they cover the day."""
        unit = self.hass.config.units.temperature_unit
        if (state := self.state(CONF_CONSUMER_WEATHER)) is not None:
            unit = state.attributes.get("temperature_unit", unit)
        days: dict[date, float] = {}
        for row in daily:
            when = dt_util.parse_datetime(str(row.get("datetime")))
            high = _celsius(row.get("temperature"), unit)
            if when is None or high is None:
                continue
            low = _celsius(row.get("templow"), unit)
            days[_local_date(when)] = high if low is None else (high + low) / 2
        by_day: dict[date, list[float]] = {}
        for row in hourly:
            when = dt_util.parse_datetime(str(row.get("datetime")))
            value = _celsius(row.get("temperature"), unit)
            if when is not None and value is not None:
                by_day.setdefault(_local_date(when), []).append(value)
        today = _local_date(now)
        for day, values in by_day.items():
            known = self._with_past(values, now) if day == today else values
            if len(known) >= FULL_DAY_HOURS:
                days[day] = sum(known) / len(known)
        if days:
            self.forecast = days

    def _with_past(self, values: list[float], now: datetime) -> list[float]:
        """Today: the hours that are over count with their collected mean."""
        day, total, count = self._sample
        if day != _local_date(now).isoformat() or not count:
            return values
        return [*values, *([total / count] * max(0, 24 - len(values)))]

    def details(self, now: datetime) -> dict[str, Any]:
        """Expected temperatures and whether the curve is in use."""
        today = _local_date(now)
        temperatures = [self.temperature(today), self.temperature(today + timedelta(days=1))]
        return {
            "temperatures": [None if t is None else round(t, 1) for t in temperatures],
            "curve_days": self.curve.days if self.curve else None,
            "weather": bool(self.config.get(CONF_CONSUMER_WEATHER)),
        }

    def as_dict(self) -> dict[str, Any]:
        """Serialize."""
        return super().as_dict() | {"seen": self.seen, "sample": list(self._sample)}

    def restore(self, data: Any) -> None:
        """Load the stored state; the temperatures do not depend on the power sensor."""
        super().restore(data)
        if not isinstance(data, dict):
            return
        self.seen = _numbers(data.get("seen"))
        sample = data.get("sample")
        if isinstance(sample, list) and len(sample) == 3:
            self._sample = (str(sample[0]), float(sample[1]), int(sample[2]))


class Wallbox(Consumer):
    """Only consumes while the car charges or a charging is planned."""

    def __init__(self, hass: HomeAssistant, subentry: ConfigSubentry) -> None:
        """Initialize."""
        super().__init__(hass, subentry)
        self.charge_kw: float | None = None  # highest charging power seen: plans use it
        self.since: datetime | None = None
        self.upcoming: list[ApplianceRun] = []

    @property
    def protected(self) -> bool:
        """The battery must not discharge into the car."""
        return bool(self.config.get(CONF_CONSUMER_PROTECT, True))

    @property
    def charging(self) -> bool:
        """The car charges now."""
        return (self.power_w or 0.0) >= CHARGING_MIN_W

    def kwh_per_hour(self, when: datetime, usual: HourlyAverage) -> float:
        """Nothing at usual times: charging is planned as runs."""
        return 0.0

    def observe(self, now: datetime) -> None:
        """Follow the charging power."""
        if not self.charging:
            self.since = None
            return
        self.since = self.since or now
        power = (self.power_w or 0.0) / 1000
        self.charge_kw = max(power, self.charge_kw or 0.0)

    def _time(self, key: str) -> datetime | None:
        state = self.state(key)
        when = dt_util.parse_datetime(state.state) if state else None
        return dt_util.as_utc(when) if when else None

    def _rest(self) -> float | None:
        """Energy up to the charging limit, which may be far above the goal of a plan.

        0 means that it is not known.
        """
        return self.number(CONF_CONSUMER_REMAINING, ENERGY_FACTORS) or None

    def _window(self, now: datetime) -> tuple[datetime, datetime] | None:
        """The charging plan; evcc derives it from goal, battery size and power."""
        start, end = self._time(CONF_CONSUMER_PLAN_START), self._time(CONF_CONSUMER_PLAN_END)
        if start is None or end is None or end <= now or end <= start:
            return None
        return start, end

    def runs(self, now: datetime, prices: PriceSeries, pv_w: float) -> list[ApplianceRun]:
        """Current and planned charging."""
        self.upcoming = self._current(now, pv_w) or self._planned(now, prices)
        return self.upcoming

    def _current(self, now: datetime, pv_w: float) -> list[ApplianceRun]:
        power_w = self.power_w or 0.0
        if power_w < CHARGING_MIN_W:
            return []
        rest = self._rest()
        duration = UNKNOWN_REST
        # Charging that follows the sun ends with it, however much would still fit.
        if pv_w < power_w * SURPLUS_SHARE:
            limits = [timedelta(hours=rest / (power_w / 1000))] if rest is not None else []
            if (window := self._window(now)) and window[0] <= now:
                limits.append(window[1] - now)
            duration = min(MAX_CHARGING, *limits) if limits else UNKNOWN_REST
        hours = duration.total_seconds() / 3600
        energy = min(power_w / 1000 * hours, rest or float("inf"))
        return [ApplianceRun(now, now + duration, energy)] if hours > 0 else []

    def _planned(self, now: datetime, prices: PriceSeries) -> list[ApplianceRun]:
        """The window of the charging plan; pauses are guessed from the prices."""
        if (window := self._window(now)) is None:
            return []
        start, end = max(window[0], now), window[1]
        hours = (end - start).total_seconds() / 3600
        rest = self._rest()
        power = self.charge_kw or DEFAULT_CHARGE_KW
        if self.charge_kw is None and rest is not None:
            power = min(power, rest / hours)
        energy = min(power * hours, rest or float("inf"))
        return spread_cheapest(prices, start, end, energy, power)

    def timeline(self) -> list[dict[str, Any]]:
        """Current and planned charging for the history table."""
        return [
            {
                "id": self.id,
                "name": self.name,
                "program_entity": None,
                "program": None,
                "start": (self.since or run.start if self.charging else run.start).isoformat(),
                "end": run.end.isoformat(),
                "energy_kwh": round(run.energy_kwh, 3),
                "state": "charging" if self.charging else "planned",
            }
            for run in self.upcoming
        ]

    def details(self, now: datetime) -> dict[str, Any]:
        """Current or next charging."""
        run = self.upcoming[0] if self.upcoming else None
        return {
            "charging": self.charging,
            "start": run.start.isoformat() if run else None,
            "end": self.upcoming[-1].end.isoformat() if run else None,
            "protected": self.protected,
            "plan": bool(self.config.get(CONF_CONSUMER_PLAN_START)),
        }

    def as_dict(self) -> dict[str, Any]:
        """Serialize."""
        return super().as_dict() | {"max_charge_kw": self.charge_kw}

    def restore(self, data: Any) -> None:
        """Load the stored state."""
        super().restore(data)
        if isinstance(data, dict) and data.get("sensor") == self.config.get(CONF_CONSUMER_POWER):
            value = data.get("max_charge_kw")
            self.charge_kw = float(value) if isinstance(value, (int, float)) else None


KINDS: dict[ConsumerKind, type[Consumer]] = {
    ConsumerKind.HEAT_PUMP: HeatPump,
    ConsumerKind.WALLBOX: Wallbox,
    ConsumerKind.OTHER: Consumer,
}


@dataclass(slots=True)
class CarCharging:
    """Charging of all cars for the battery plan."""

    shielded: list[ApplianceRun]
    shared: list[ApplianceRun]  # the battery may supply these

    def energy_between(self, start: datetime, end: datetime) -> float:
        """All of it between two times (kWh)."""
        return sum(run.energy_between(start, end) for run in (*self.shielded, *self.shared))


class ConsumerManager:
    """All large consumers of a config entry."""

    def __init__(
        self,
        hass: HomeAssistant,
        entry: ConfigEntry[Any],
        on_change: Callable[[], None],
        on_power: Callable[[], None],
    ) -> None:
        """``on_change``: a charging began or ended; ``on_power``: its power changed."""
        self.hass = hass
        self._on_change = on_change
        self._on_power = on_power
        self._weather_fetched: datetime | None = None
        self.consumers: dict[str, Consumer] = {
            subentry.subentry_id: KINDS[ConsumerKind(subentry.data[CONF_CONSUMER_KIND])](
                hass, subentry
            )
            for subentry in entry.subentries.values()
            if subentry.subentry_type == SUBENTRY_CONSUMER
        }

    @property
    def wallboxes(self) -> list[Wallbox]:
        """The consumers a car charges at."""
        return [c for c in self.consumers.values() if isinstance(c, Wallbox)]

    @property
    def heat_pumps(self) -> list[HeatPump]:
        """The consumers that follow the outdoor temperature."""
        return [c for c in self.consumers.values() if isinstance(c, HeatPump)]

    def restore(self, stored: Any) -> None:
        """Load the stored state of the consumers that still exist."""
        for key, consumer in self.consumers.items():
            consumer.restore((stored if isinstance(stored, dict) else {}).get(key))

    def as_dict(self) -> dict[str, Any]:
        """Serialize."""
        return {key: consumer.as_dict() for key, consumer in self.consumers.items()}

    def sources(self) -> dict[str, PartSource]:
        """Where the consumption of each consumer is recorded."""
        return {
            key: PartSource(consumer.config[CONF_CONSUMER_POWER])
            for key, consumer in self.consumers.items()
        }

    @callback
    def async_start(self) -> list[CALLBACK_TYPE]:
        """Follow the wallboxes; returns the functions that stop it."""
        return [
            async_track_state_change_event(
                self.hass, [box.config[CONF_CONSUMER_POWER]], self._listener(box)
            )
            for box in self.wallboxes
        ]

    def _listener(self, box: Wallbox) -> Callable[[Event[EventStateChangedData]], None]:
        @callback
        def changed(_event: Event[EventStateChangedData]) -> None:
            if box.charging != (box.since is not None):
                box.observe(dt_util.utcnow())
                self._on_change()
            elif box.charging and box.protected:
                self._on_power()

        return changed

    # --- forecast -----------------------------------------------------------------

    def observe(self, now: datetime) -> None:
        """Called at every update."""
        for consumer in self.consumers.values():
            consumer.observe(now)

    def kwh_per_hour(
        self, when: datetime, profile: LoadProfile, *, heating_only: bool = False
    ) -> float:
        """Expected consumption of the consumers that are told apart from the house."""
        consumers = self.heat_pumps if heating_only else self.consumers.values()
        return sum(
            consumer.kwh_per_hour(when, usual)
            for consumer in consumers
            if (usual := profile.parts.get(consumer.id)) is not None
        )

    def charging(
        self, now: datetime, prices: PriceSeries, pv_w: float, beyond: set[str]
    ) -> CarCharging:
        """Current and planned charging; a wallbox that is not behind the meter is left out."""
        result = CarCharging([], [])
        for box in self.wallboxes:
            runs = box.runs(now, prices, pv_w)
            if box.id not in beyond:
                (result.shielded if box.protected else result.shared).extend(runs)
        return result

    def shielded_w(self, beyond: set[str]) -> float:
        """Power the cars draw that the battery must not supply."""
        return sum(
            box.power_w or 0.0
            for box in self.wallboxes
            if box.protected and box.charging and box.id not in beyond
        )

    def note_forecasts(self, now: datetime, profile: LoadProfile) -> None:
        """Keep what is expected of today, to compare it with the measurement later."""
        day = _local_date(now)
        for key, consumer in self.consumers.items():
            usual = profile.parts.get(key)
            if (
                usual is None
                or isinstance(consumer, Wallbox)
                or day.isoformat() in consumer.forecasts
            ):
                continue
            consumer.forecasts[day.isoformat()] = round(consumer.day_kwh(day, usual), 3)

    async def async_learn_days(self, now: datetime) -> None:
        """Consumption and temperature of the finished days, from the long-term statistics."""
        consumers = [c for c in self.consumers.values() if not isinstance(c, Wallbox)]
        if not consumers:
            return
        end = dt_util.as_utc(dt_util.start_of_local_day(dt_util.as_local(now)))
        ids = {c.config[CONF_CONSUMER_POWER] for c in consumers}
        ids |= {o for c in self.heat_pumps if (o := c.config.get(CONF_CONSUMER_OUTDOOR))}
        stats = await get_instance(self.hass).async_add_executor_job(
            statistics_during_period,
            self.hass,
            end - timedelta(days=HISTORY_DAYS),
            end,
            ids,
            "day",
            {"power": "kW", "temperature": UnitOfTemperature.CELSIUS},
            {"mean"},
        )
        means = {
            entity_id: {
                _local_date(dt_util.utc_from_timestamp(row["start"])).isoformat(): float(mean)
                for row in rows
                if (mean := row.get("mean")) is not None
            }
            for entity_id, rows in stats.items()
        }
        for consumer in consumers:
            days = means.get(consumer.config[CONF_CONSUMER_POWER], {})
            consumer.energy = {day: max(0.0, kw) * 24 for day, kw in days.items()}
        for pump in self.heat_pumps:
            pump.measured = means.get(pump.config.get(CONF_CONSUMER_OUTDOOR) or "", {})
            pump.learn()

    async def async_refresh_weather(self, now: datetime) -> bool | None:
        """Fetch the temperature forecasts hourly; False if one failed, None if not due."""
        pumps = [p for p in self.heat_pumps if p.config.get(CONF_CONSUMER_WEATHER)]
        fetched = self._weather_fetched
        if not pumps or (fetched is not None and now - fetched < WEATHER_INTERVAL):
            return None
        complete = True
        for pump in pumps:
            entity_id = pump.config[CONF_CONSUMER_WEATHER]
            hourly = await self._async_forecast(entity_id, "hourly")
            daily = await self._async_forecast(entity_id, "daily")
            if hourly or daily:
                pump.take_forecast(hourly, daily, now)
            else:
                complete = False
        if complete:
            self._weather_fetched = now
        return complete

    async def _async_forecast(self, entity_id: str, kind: str) -> list[dict[str, Any]]:
        """One kind of forecast; empty if the service does not offer it."""
        try:
            response = await self.hass.services.async_call(
                "weather",
                "get_forecasts",
                {"entity_id": entity_id, "type": kind},
                blocking=True,
                return_response=True,
            )
        except HomeAssistantError:
            return []
        found = response.get(entity_id) if isinstance(response, dict) else None
        rows = found.get("forecast") if isinstance(found, dict) else None
        return (
            [dict(row) for row in rows if isinstance(row, dict)] if isinstance(rows, list) else []
        )

    # --- display ------------------------------------------------------------------

    def timeline(self) -> list[dict[str, Any]]:
        """Charging of the cars for the history table."""
        return [row for box in self.wallboxes for row in box.timeline()]

    def expected_kwh(self, consumer: Consumer, now: datetime, profile: LoadProfile) -> float | None:
        """Consumption of the next 24 hours; None while it is part of the house."""
        if isinstance(consumer, Wallbox):
            end = now + timedelta(hours=24)
            return sum(run.energy_between(now, end) for run in consumer.upcoming)
        if (usual := profile.parts.get(consumer.id)) is None:
            return None
        return sum(consumer.kwh_per_hour(now + timedelta(hours=h), usual) for h in range(24))

    def overview(self, now: datetime, profile: LoadProfile) -> list[dict[str, Any]]:
        """What the panel shows of each consumer."""
        rows = []
        for key, consumer in self.consumers.items():
            expected = self.expected_kwh(consumer, now, profile)
            rows.append(
                {
                    "id": key,
                    "name": consumer.name,
                    "kind": consumer.kind.value,
                    "power_entity": consumer.config[CONF_CONSUMER_POWER],
                    "learned": key in profile.parts,
                    "beyond": key in profile.beyond,
                    "expected_kwh": None if expected is None else round(expected, 2),
                    **consumer.details(now),
                }
            )
        return rows

    def diagnostics(self, profile: LoadProfile) -> dict[str, Any]:
        """For the diagnostics download: no dates, no place, nothing about presence."""
        result: dict[str, Any] = {}
        for key, consumer in self.consumers.items():
            deviation = consumer.deviation()
            values: dict[str, Any] = {
                "kind": consumer.kind.value,
                "power_entity": consumer.config[CONF_CONSUMER_POWER],
                "learned": key in profile.parts,
                "beyond_meter": key in profile.beyond,
                "deviation": None if deviation is None else round(deviation[0], 3),
            }
            if isinstance(consumer, HeatPump) and (curve := consumer.curve) is not None:
                values["curve"] = {
                    "base": round(curve.base, 2),
                    "slope": round(curve.slope, 3),
                    "days": curve.days,
                }
            if isinstance(consumer, Wallbox):
                values["charge_kw"] = consumer.charge_kw
                values["protected"] = consumer.protected
            result[key] = values
        return result

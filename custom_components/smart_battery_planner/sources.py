"""Data sources: electricity prices, PV forecast and learned load profile."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from functools import partial
import logging
from typing import Any

from homeassistant.components.recorder.history import state_changes_during_period
from homeassistant.components.recorder.statistics import statistics_during_period
from homeassistant.const import MAJOR_VERSION, MINOR_VERSION
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.recorder import get_instance
from homeassistant.loader import async_get_integration
from homeassistant.util import dt as dt_util

from .const import (
    CONF_BASE_LOAD_W,
    CONF_BATTERY_AC_CHARGE_POWER,
    CONF_BATTERY_POWER,
    CONF_BATTERY_POWER_CHARGE_POSITIVE,
    CONF_GRID_EXPORT_POWER,
    CONF_GRID_POWER,
    CONF_LEARNING_DAYS,
    CONF_NORDPOOL_ENTRY,
    CONF_PRICE_ENTITY,
    CONF_PRICE_MARKUP,
    CONF_PRICE_SOURCE,
    CONF_PRICE_VAT,
    CONF_PV_FORECAST_ENTRY,
    CONF_PV_FORECAST_FACTOR,
    CONF_PV_POWER,
    CONF_PV_SYSTEMS,
    CONF_TIBBER_HOME,
    DEFAULT_BASE_LOAD_W,
    DEFAULT_LEARNING_DAYS,
    PriceSource,
)
from .presence import hours_in, long_absences, presence_config

_LOGGER = logging.getLogger(__name__)

type PriceSeries = list[tuple[datetime, datetime, float]]

_LIST_KEYS = (
    "raw_today",
    "raw_tomorrow",
    "prices",
    "data",
    "forecast",
    "prices_today",
    "prices_tomorrow",
    "today",
    "tomorrow",
)
_START_KEYS = ("start", "start_time", "startsAt", "starts_at", "from", "time", "datetime", "hour")
_END_KEYS = ("end", "end_time", "endsAt", "ends_at", "till", "to")
_PRICE_KEYS = ("value", "price", "total", "price_per_kwh", "price_eur_kwh")

# Providers whose energy platform keys each value by the END of its period.
END_KEYED_FORECAST_DOMAINS = frozenset({"forecast_solar", "open_meteo_solar_forecast"})

# Home Assistant keys Forecast.Solar by the START of the period since this version.
FORECAST_SOLAR_START_KEYED = (2026, 11)
HA_VERSION = (MAJOR_VERSION, MINOR_VERSION)

KNOWN_SOLAR_FORECAST_DOMAINS = ("forecast_solar", "solcast_solar", "open_meteo_solar_forecast")


class SourceError(HomeAssistantError):
    """Raised when a data source can not deliver data."""


class IncompleteForecast(SourceError):
    """Some PV forecasts are not there yet, e.g. while Home Assistant starts."""

    def __init__(self, missing: list[str], series: PriceSeries) -> None:
        """``series``: the sum of the others."""
        super().__init__(f"no data yet from {len(missing)} PV forecast(s)")
        self.series = series


def _to_datetime(value: Any) -> datetime | None:
    result: datetime | None
    if isinstance(value, datetime):
        result = value
    elif isinstance(value, str):
        result = dt_util.parse_datetime(value)
    else:
        return None
    if result is None:
        return None
    if result.tzinfo is None:
        result = result.replace(tzinfo=dt_util.get_default_time_zone())
    return dt_util.as_utc(result)


def _close_series(points: list[tuple[datetime, datetime | None, float]]) -> PriceSeries:
    """Fill missing end times from the next start (or the typical spacing)."""
    points.sort(key=lambda item: item[0])
    spacing = timedelta(hours=1)
    gaps = [b[0] - a[0] for a, b in zip(points, points[1:], strict=False) if b[0] > a[0]]
    if gaps:
        spacing = min(gaps)
    result: PriceSeries = []
    for index, (start, given_end, value) in enumerate(points):
        end = given_end
        if end is None:
            nxt = points[index + 1][0] if index + 1 < len(points) else None
            end = nxt if nxt is not None and nxt - start <= spacing else start + spacing
        if end > start:
            result.append((start, end, value))
    return result


def unit_factor(unit: str | None) -> float:
    """Factor to convert a price unit to currency per kWh."""
    if not unit:
        return 1.0
    lowered = unit.lower().replace(" ", "")
    factor = 1.0
    if "mwh" in lowered:
        factor /= 1000
    if lowered.startswith(("ct", "cent", "c/", "øre", "ore", "öre", "p/")):
        factor /= 100
    return factor


def parse_price_attributes(attributes: dict[str, Any], factor: float) -> PriceSeries:
    """Parse common forecast attribute formats (Nord Pool custom, EPEX Spot, ENTSO-E...)."""
    points: list[tuple[datetime, datetime | None, float]] = []
    seen: set[datetime] = set()
    for key in _LIST_KEYS:
        items = attributes.get(key)
        if not isinstance(items, list):
            continue
        for item in items:
            if not isinstance(item, dict):
                continue
            start = next((_to_datetime(item[k]) for k in _START_KEYS if k in item), None)
            end = next((_to_datetime(item[k]) for k in _END_KEYS if k in item), None)
            raw = next((item[k] for k in _PRICE_KEYS if k in item), None)
            if start is None or start in seen or raw is None:
                continue
            try:
                price = float(raw) * factor
            except (TypeError, ValueError):
                continue
            seen.add(start)
            points.append((start, end, price))
    return _close_series(points)


def apply_tariff(series: PriceSeries, markup_ct: float, vat_percent: float) -> PriceSeries:
    """Add fixed costs (net, ct/kWh) and VAT to raw prices."""
    if not markup_ct and not vat_percent:
        return series
    factor = 1 + vat_percent / 100
    return [(s, e, (p + markup_ct / 100) * factor) for s, e, p in series]


async def async_fetch_prices(hass: HomeAssistant, options: dict[str, Any]) -> PriceSeries:
    """Fetch today's and (if published) tomorrow's prices in currency/kWh."""
    source = options.get(CONF_PRICE_SOURCE, PriceSource.TIBBER)
    if source == PriceSource.TIBBER:
        series = await _async_tibber(hass, options.get(CONF_TIBBER_HOME))
    elif source == PriceSource.NORDPOOL:
        series = await _async_nordpool(hass, options.get(CONF_NORDPOOL_ENTRY))
    else:
        series = _sensor_prices(hass, options.get(CONF_PRICE_ENTITY))
    if not series:
        raise SourceError("No price data available")
    return apply_tariff(
        series,
        float(options.get(CONF_PRICE_MARKUP, 0) or 0),
        float(options.get(CONF_PRICE_VAT, 0) or 0),
    )


async def _async_tibber(hass: HomeAssistant, home: str | None) -> PriceSeries:
    if not hass.services.has_service("tibber", "get_prices"):
        raise SourceError("Tibber integration is not loaded")
    start = dt_util.start_of_local_day()
    response = await hass.services.async_call(
        "tibber",
        "get_prices",
        {"start": start.isoformat(), "end": (start + timedelta(days=2)).isoformat()},
        blocking=True,
        return_response=True,
    )
    data: Any = response or {}
    homes: dict[str, list[dict[str, Any]]] = data.get("prices", {})
    if not homes:
        return []
    entries = homes.get(home) if home else None
    if entries is None:
        entries = next(iter(homes.values()))
    points: list[tuple[datetime, datetime | None, float]] = []
    for item in entries:
        start_time = _to_datetime(item.get("start_time"))
        if start_time is None or item.get("price") is None:
            continue
        points.append((start_time, None, float(item["price"])))
    return _close_series(points)


async def _async_nordpool(hass: HomeAssistant, entry_id: str | None) -> PriceSeries:
    if not hass.services.has_service("nordpool", "get_prices_for_date"):
        raise SourceError("Nord Pool integration is not loaded")
    if not entry_id:
        configured = hass.config_entries.async_entries("nordpool")
        if not configured:
            raise SourceError("No Nord Pool config entry")
        entry_id = configured[0].entry_id
    today = dt_util.now().date()
    points: list[tuple[datetime, datetime | None, float]] = []
    for day in (today, today + timedelta(days=1)):
        try:
            response = await hass.services.async_call(
                "nordpool",
                "get_prices_for_date",
                {"config_entry": entry_id, "date": day.isoformat()},
                blocking=True,
                return_response=True,
            )
        except HomeAssistantError as err:
            if day == today:
                raise SourceError(f"Nord Pool request failed: {err}") from err
            continue  # tomorrow not published yet
        areas: Any = response or {}
        for entries in areas.values():
            if not isinstance(entries, list):
                continue
            for item in entries:
                start = _to_datetime(item.get("start"))
                end = _to_datetime(item.get("end"))
                if start is None or item.get("price") is None:
                    continue
                points.append((start, end, float(item["price"]) / 1000))  # /MWh -> /kWh
            break  # first area only
    return _close_series(points)


def _sensor_prices(hass: HomeAssistant, entity_id: str | None) -> PriceSeries:
    if not entity_id or (state := hass.states.get(entity_id)) is None:
        raise SourceError(f"Price entity {entity_id} not found")
    factor = unit_factor(state.attributes.get("unit_of_measurement"))
    return parse_price_attributes(dict(state.attributes), factor)


def current_price(series: PriceSeries, now: datetime) -> float | None:
    """Price of the slot containing ``now``."""
    for start, end, price in series:
        if start <= now < end:
            return price
    return None


# --- PV forecast --------------------------------------------------------------


async def async_solar_forecast_domains(hass: HomeAssistant) -> list[str]:
    """Return domains that provide a solar forecast through the energy platform."""
    domains = set(KNOWN_SOLAR_FORECAST_DOMAINS)
    try:
        from homeassistant.components.energy.websocket_api import (  # noqa: PLC0415
            async_get_energy_platforms,
        )

        domains.update(await async_get_energy_platforms(hass))
    except (ImportError, HomeAssistantError, AttributeError):
        pass
    return sorted(domains)


def pv_forecast_entries(options: dict[str, Any]) -> list[str]:
    """Configured PV forecast entries (older versions stored a single one)."""
    value = options.get(CONF_PV_FORECAST_ENTRY)
    if not value:
        return []
    return [value] if isinstance(value, str) else [v for v in value if v]


def forecast_solar_start_keyed() -> bool:
    """Whether this Home Assistant keys Forecast.Solar values by the start of the period."""
    return HA_VERSION >= FORECAST_SOLAR_START_KEYED


def forecast_end_keyed(domain: str) -> bool:
    """Whether the energy platform of ``domain`` keys each value by the end of its period."""
    if domain == "forecast_solar" and forecast_solar_start_keyed():
        return False
    return domain in END_KEYED_FORECAST_DOMAINS


def pv_learning_shifted(hass: HomeAssistant, options: dict[str, Any]) -> bool:
    """Whether earlier versions recorded this PV forecast one hour early."""
    if not forecast_solar_start_keyed():
        return False
    entries = map(hass.config_entries.async_get_entry, pv_forecast_entries(options))
    return any(entry is not None and entry.domain == "forecast_solar" for entry in entries)


async def async_fetch_pv_forecast(hass: HomeAssistant, options: dict[str, Any]) -> PriceSeries:
    """Raw PV forecast as (start, end, kWh) intervals, summed over all configured entries.

    The coordinator applies the manual factor and the learned correction.
    Only the factors of several PV systems have to be applied before the sum.
    Raises ``IncompleteForecast`` while an entry has no data: its share is missing in the sum.
    """
    if systems := options.get(CONF_PV_SYSTEMS):
        # Several PV systems: each forecast with the factor of its own system.
        entries = [
            (entry_id, float(system[CONF_PV_FORECAST_FACTOR]))
            for system in systems
            for entry_id in system[CONF_PV_FORECAST_ENTRY]
        ]
    else:
        entries = [(entry_id, 1.0) for entry_id in pv_forecast_entries(options)]
    series: list[PriceSeries] = []
    missing: list[str] = []
    for entry_id, factor in entries:
        part = await _async_fetch_entry(hass, entry_id)
        if part is None:
            missing.append(entry_id)
        elif part:
            series.append([(start, end, kwh * factor) for start, end, kwh in part])
    total = merge_series(series) if len(series) > 1 else series[0] if series else []
    if missing:
        raise IncompleteForecast(missing, total)
    return total


async def _async_fetch_entry(hass: HomeAssistant, entry_id: str) -> PriceSeries | None:
    """Forecast of one entry, None while it has no data (not loaded yet)."""
    entry = hass.config_entries.async_get_entry(entry_id)
    if entry is None:
        raise SourceError("PV forecast config entry not found")
    try:
        integration = await async_get_integration(hass, entry.domain)
        platform = await integration.async_get_platform("energy")
    except (ImportError, HomeAssistantError) as err:
        raise SourceError(f"{entry.domain} provides no energy forecast") from err
    getter = getattr(platform, "async_get_solar_forecast", None)
    if getter is None:
        raise SourceError(f"{entry.domain} provides no solar forecast")
    data = await getter(hass, entry_id)
    if not data:
        return None
    if not data.get("wh_hours"):
        return []
    points: list[tuple[datetime, float]] = []
    for timestamp, wh in data["wh_hours"].items():
        when = _to_datetime(timestamp)
        if when is not None:
            points.append((when, max(0.0, float(wh)) / 1000))
    return energy_series(points, end_keyed=forecast_end_keyed(entry.domain))


def merge_series(series: list[PriceSeries]) -> PriceSeries:
    """Sum several interval series onto the union of their boundaries (no overlaps)."""
    bounds = sorted({t for s in series for start, end, _ in s for t in (start, end)})
    merged: PriceSeries = []
    for start, end in zip(bounds, bounds[1:], strict=False):
        kwh = sum(energy_between(s, start, end) for s in series)
        if kwh > 0:
            merged.append((start, end, kwh))
    return merged


def energy_between(series: PriceSeries, start: datetime, end: datetime) -> float:
    """Energy of the series that falls between two times (kWh)."""
    total = 0.0
    for s_start, s_end, value in series:
        overlap = (min(end, s_end) - max(start, s_start)).total_seconds()
        span = (s_end - s_start).total_seconds()
        if overlap > 0 and span > 0:
            total += value * overlap / span
    return total


def energy_series(points: list[tuple[datetime, float]], end_keyed: bool) -> PriceSeries:
    """Turn timestamped energy values into gapless (start, end, kWh) intervals.

    Providers key values differently: Forecast.Solar (and its Open-Meteo
    sibling) by the *end* of the period, Solcast by its start. Timestamps are
    irregular (sunrise/sunset), so each interval reaches to the neighbouring
    timestamp; only large gaps (night, missing data) fall back to the typical
    spacing.
    """
    points = sorted(points, key=lambda item: item[0])
    if not points:
        return []
    gaps = sorted(b[0] - a[0] for a, b in zip(points, points[1:], strict=False) if b[0] > a[0])
    typical = gaps[len(gaps) // 2] if gaps else timedelta(hours=1)
    max_gap = max(typical * 3, timedelta(hours=1))
    result: PriceSeries = []
    for index, (when, kwh) in enumerate(points):
        if end_keyed:
            prev = points[index - 1][0] if index > 0 else None
            start = (
                prev
                if prev is not None and timedelta(0) < when - prev <= max_gap
                else when - typical
            )
            end = when
        else:
            nxt = points[index + 1][0] if index + 1 < len(points) else None
            start = when
            end = (
                nxt if nxt is not None and timedelta(0) < nxt - when <= max_gap else when + typical
            )
        if end > start:
            result.append((start, end, kwh))
    return result


# --- Load profile ---------------------------------------------------------------


type HourValues = Mapping[float, float]  # start of the hour (timestamp) -> kWh

MIN_PART_HOURS = 7 * 24  # hours with values before a consumer is told apart from the house
PART_ACTIVE_KWH = 0.2  # hours in which a consumer clearly runs ...
PART_TOLERANCE_KWH = 0.1  # ... must not exceed the consumption of the whole house by more
PART_BEYOND_SHARE = 0.3  # more such hours: the consumer is not behind the grid meter
PART_BEYOND_HOURS = 5
PART_MAX_KWH = 50.0  # per hour; more is a jump of the counter


@dataclass(slots=True, frozen=True)
class Part:
    """Hourly consumption of one consumer within the house."""

    values: HourValues
    sparse: bool = False  # a counter of an appliance: hours without a value count as zero


@dataclass(slots=True, frozen=True)
class PartSource:
    """Where the consumption of a part comes from: power (mean) or an energy counter."""

    entity_id: str
    counter: bool = False


@dataclass(slots=True, frozen=True)
class HourlyAverage:
    """Average consumption per hour of the day and, with enough data, per weekday."""

    by_hour: dict[int, float]
    by_weekday: dict[int, dict[int, float]]

    def at(self, when: datetime) -> float | None:
        """Average at the given time (kWh per hour)."""
        local = dt_util.as_local(when)
        value = self.by_weekday.get(local.weekday(), {}).get(local.hour)
        return self.by_hour.get(local.hour) if value is None else value


class LoadProfile:
    """Average household consumption per weekday and hour (kW == kWh/h).

    Without the consumers and appliances in ``parts``, which are forecast separately.
    """

    def __init__(self, base_load_kw: float) -> None:
        """Initialize with a flat fallback."""
        self.base_load_kw = base_load_kw
        self.by_weekday: dict[int, dict[int, float]] = {}
        self.by_hour: dict[int, float] = {}
        self.hours_learned = 0
        self.parts: dict[str, HourlyAverage] = {}
        self.beyond: set[str] = set()  # consumers that are apparently not behind the grid meter

    def total_by_hour(self) -> dict[int, float]:
        """Average of the whole house per hour of the day."""
        return {
            hour: value + sum(part.by_hour.get(hour, 0.0) for part in self.parts.values())
            for hour, value in self.by_hour.items()
        }

    def kwh_per_hour(self, when: datetime) -> float:
        """Expected consumption (kWh per hour) at the given time."""
        local = dt_util.as_local(when)
        value = self.by_weekday.get(local.weekday(), {}).get(local.hour)
        if value is None:
            value = self.by_hour.get(local.hour, self.base_load_kw)
        return value

    def as_dict(self) -> dict[str, Any]:
        """Compact representation for diagnostics."""
        return {
            "hours_learned": self.hours_learned,
            "base_load_kw": self.base_load_kw,
            "by_hour": _rounded(self.by_hour),
            **(
                {"parts": {k: _rounded(p.by_hour) for k, p in self.parts.items()}}
                if self.parts
                else {}
            ),
            **({"beyond": sorted(self.beyond)} if self.beyond else {}),
        }


def _rounded(by_hour: Mapping[int, float]) -> dict[int, float]:
    return {h: round(v, 3) for h, v in sorted(by_hour.items())}


def load_signs(options: Mapping[str, Any], grid: str) -> dict[str, float]:
    """How each power sensor adds up to the house load."""
    signs = {grid: 1.0}
    for key, sign in (
        (CONF_GRID_EXPORT_POWER, -1.0),
        (CONF_PV_POWER, 1.0),
        (CONF_BATTERY_AC_CHARGE_POWER, -1.0),
        (CONF_BATTERY_POWER, -1.0 if options.get(CONF_BATTERY_POWER_CHARGE_POSITIVE) else 1.0),
    ):
        entities = options.get(key) or []
        for entity in [entities] if isinstance(entities, str) else entities:
            signs[entity] = sign
    return signs


async def async_learn_load_profile(
    hass: HomeAssistant,
    options: dict[str, Any],
    part_sources: Mapping[str, PartSource] | None = None,
) -> LoadProfile:
    """Build a load profile from long term statistics (hourly means).

    house load = grid import - grid export + inverter output - battery AC charging
                 + battery power of a hybrid system (discharging positive)

    ``part_sources``: consumers and appliances to learn separately, by id.
    """
    profile = LoadProfile(float(options.get(CONF_BASE_LOAD_W, DEFAULT_BASE_LOAD_W)) / 1000)
    grid = options.get(CONF_GRID_POWER)
    if not grid:
        return profile
    signs = load_signs(options, grid)

    days = int(options.get(CONF_LEARNING_DAYS, DEFAULT_LEARNING_DAYS))
    end = dt_util.utcnow().replace(minute=0, second=0, microsecond=0)
    start = end - timedelta(days=days)
    stats = await get_instance(hass).async_add_executor_job(
        statistics_during_period,
        hass,
        start,
        end,
        set(signs),
        "hour",
        {"power": "kW"},
        {"mean"},
    )
    excluded = await async_absence_hours(hass, options, start, end)
    parts = await async_parts(hass, part_sources or {}, start, end)
    return build_profile(profile, stats, signs, grid, end, excluded, parts)


async def async_parts(
    hass: HomeAssistant, part_sources: Mapping[str, PartSource], start: datetime, end: datetime
) -> dict[str, Part]:
    """Hourly consumption of consumers (power) and appliances (energy counters)."""
    values: dict[str, dict[float, float]] = {}
    for counter, field_name, units in (
        (False, "mean", {"power": "kW"}),
        (True, "change", {"energy": "kWh"}),
    ):
        ids = {s.entity_id for s in part_sources.values() if s.counter is counter}
        if not ids:
            continue
        stats = await get_instance(hass).async_add_executor_job(
            statistics_during_period, hass, start, end, ids, "hour", units, {field_name}
        )
        for statistic_id, rows in stats.items():
            values[statistic_id] = {
                _row_start(row): float(value)
                for row in rows
                if isinstance(value := row.get(field_name), (int, float))
                and 0 <= value <= PART_MAX_KWH
            }
    return {
        key: Part(found, sparse=source.counter)
        for key, source in part_sources.items()
        if (found := values.get(source.entity_id))
    }


def _row_start(row: Mapping[str, Any]) -> float:
    """Start of a statistics row as a timestamp."""
    start = row["start"]
    return start.timestamp() if isinstance(start, datetime) else float(start)


async def async_absence_hours(
    hass: HomeAssistant, options: Mapping[str, Any], start: datetime, end: datetime
) -> set[float]:
    """Hours of long absences (presence history): left out of the learned consumption."""
    cfg = presence_config(options)
    if cfg is None:
        return set()
    try:
        history = await get_instance(hass).async_add_executor_job(
            partial(state_changes_during_period, include_start_time_state=True),
            hass,
            start,
            end,
            cfg.entity_id,
        )
    except Exception:  # noqa: BLE001 - without history every hour simply counts
        _LOGGER.debug("Presence history unavailable", exc_info=True)
        return set()
    current = hass.states.get(cfg.entity_id)
    device_class = current.attributes.get("device_class") if current else None
    states = [(s.last_changed, s.state) for s in history.get(cfg.entity_id, [])]
    return hours_in(long_absences(states, cfg.entity_id, device_class, cfg, end))


def _hourly_totals(
    stats: Mapping[str, Sequence[Mapping[str, Any]]], signs: dict[str, float]
) -> tuple[dict[float, float], dict[float, set[str]]]:
    """Signed sum of the hourly means, and which values each hour has."""
    totals: dict[float, float] = defaultdict(float)
    seen: dict[float, set[str]] = defaultdict(set)
    for statistic_id, rows in stats.items():
        sign = signs.get(statistic_id, 0.0)
        for row in rows:
            mean = row.get("mean")
            if mean is None:
                continue
            ts = _row_start(row)
            totals[ts] += sign * float(mean)
            seen[ts].add(statistic_id)
    return totals, seen


def _average(values: HourValues, now: datetime) -> HourlyAverage:
    """Mean per hour of the day (and weekday, from two weeks on); recent weeks count more."""
    weekday_sum: dict[int, dict[int, list[float]]] = defaultdict(
        lambda: defaultdict(lambda: [0.0, 0.0])
    )
    hour_sum: dict[int, list[float]] = defaultdict(lambda: [0.0, 0.0])
    for ts, value in values.items():
        local = dt_util.as_local(dt_util.utc_from_timestamp(ts))
        weeks_ago = max(0.0, (now.timestamp() - ts) / (7 * 86400))
        weight = 1.0 / (1.0 + 0.5 * weeks_ago)
        for acc in (weekday_sum[local.weekday()][local.hour], hour_sum[local.hour]):
            acc[0] += value * weight
            acc[1] += weight
    by_hour = {h: v[0] / v[1] for h, v in hour_sum.items() if v[1] > 0}
    if len(values) < 14 * 24:
        return HourlyAverage(by_hour, {})
    return HourlyAverage(
        by_hour,
        {
            wd: {h: v[0] / v[1] for h, v in hours.items() if v[1] > 0}
            for wd, hours in weekday_sum.items()
        },
    )


def _separable(
    parts: Mapping[str, Part], present: set[float], totals: HourValues
) -> tuple[set[float], dict[str, Part], set[str]]:
    """Parts that can be told apart, the hours left for that, and the parts beyond the meter."""
    chosen: dict[str, Part] = {}
    beyond: set[str] = set()
    for key, part in parts.items():
        hours = present if part.sparse else present & part.values.keys()
        if len(hours) < MIN_PART_HOURS:
            continue
        active = [ts for ts in hours if part.values.get(ts, 0.0) > PART_ACTIVE_KWH]
        over = sum(part.values[ts] > totals[ts] + PART_TOLERANCE_KWH for ts in active)
        if over >= PART_BEYOND_HOURS and over > len(active) * PART_BEYOND_SHARE:
            beyond.add(key)
            continue
        present, chosen[key] = hours, part
    return present, chosen, beyond


def build_profile(
    profile: LoadProfile,
    stats: Mapping[str, Sequence[Mapping[str, Any]]],
    signs: dict[str, float],
    grid: str,
    now: datetime,
    excluded: set[float] | frozenset[float] = frozenset(),
    parts: Mapping[str, Part] | None = None,
) -> LoadProfile:
    """Aggregate hourly statistics rows into the weekday/hour profile.

    ``excluded``: start timestamps of hours to leave out (long absences).
    ``parts``: consumers to take out of the household load; one that has too few
    values yet simply stays part of it.
    """
    totals, seen = _hourly_totals(stats, signs)
    # An hour only counts when every configured value was recorded: without the
    # inverter output the grid alone looks like "no consumption" while the
    # battery supplies the house.
    present = {
        ts for ts, ids in seen.items() if grid in ids and ids >= set(signs) and ts not in excluded
    }
    present, chosen, profile.beyond = _separable(parts or {}, present, totals)

    def rest(ts: float) -> float:
        return max(0.0, totals[ts] - sum(p.values.get(ts, 0.0) for p in chosen.values()))

    average = _average({ts: rest(ts) for ts in present}, now)
    profile.hours_learned = len(present)
    profile.by_hour, profile.by_weekday = average.by_hour, average.by_weekday
    profile.parts = {
        key: _average({ts: part.values.get(ts, 0.0) for ts in present}, now)
        for key, part in chosen.items()
    }
    return profile

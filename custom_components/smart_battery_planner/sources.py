"""Data sources: electricity prices, PV forecast and learned load profile."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Mapping, Sequence
from datetime import datetime, timedelta
from functools import partial
import logging
from typing import Any

from homeassistant.components.recorder.history import state_changes_during_period
from homeassistant.components.recorder.statistics import statistics_during_period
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
    CONF_PV_POWER,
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

KNOWN_SOLAR_FORECAST_DOMAINS = ("forecast_solar", "solcast_solar", "open_meteo_solar_forecast")


class SourceError(HomeAssistantError):
    """Raised when a data source can not deliver data."""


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


async def async_fetch_pv_forecast(hass: HomeAssistant, options: dict[str, Any]) -> PriceSeries:
    """Raw PV forecast as (start, end, kWh) intervals, summed over all configured entries.

    The manual factor and the learned correction are applied by the coordinator,
    so the comparison with the measurement always uses the unchanged forecast.
    """
    series = [await _async_fetch_entry(hass, entry_id) for entry_id in pv_forecast_entries(options)]
    series = [s for s in series if s]
    if len(series) <= 1:
        return series[0] if series else []
    return merge_series(series)


async def _async_fetch_entry(hass: HomeAssistant, entry_id: str) -> PriceSeries:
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
    if not data or not data.get("wh_hours"):
        return []
    points: list[tuple[datetime, float]] = []
    for timestamp, wh in data["wh_hours"].items():
        when = _to_datetime(timestamp)
        if when is not None:
            points.append((when, max(0.0, float(wh)) / 1000))
    return energy_series(points, end_keyed=entry.domain in END_KEYED_FORECAST_DOMAINS)


def merge_series(series: list[PriceSeries]) -> PriceSeries:
    """Sum several interval series onto the union of their boundaries (no overlaps)."""
    bounds = sorted({t for s in series for start, end, _ in s for t in (start, end)})
    merged: PriceSeries = []
    for start, end in zip(bounds, bounds[1:], strict=False):
        kwh = sum(_energy_between(s, start, end) for s in series)
        if kwh > 0:
            merged.append((start, end, kwh))
    return merged


def _energy_between(series: PriceSeries, start: datetime, end: datetime) -> float:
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


class LoadProfile:
    """Average household consumption per weekday and hour (kW == kWh/h)."""

    def __init__(self, base_load_kw: float) -> None:
        """Initialize with a flat fallback."""
        self.base_load_kw = base_load_kw
        self.by_weekday: dict[int, dict[int, float]] = {}
        self.by_hour: dict[int, float] = {}
        self.hours_learned = 0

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
            "by_hour": {h: round(v, 3) for h, v in sorted(self.by_hour.items())},
        }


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


async def async_learn_load_profile(hass: HomeAssistant, options: dict[str, Any]) -> LoadProfile:
    """Build a load profile from long term statistics (hourly means).

    house load = grid import - grid export + inverter output - battery AC charging
                 + battery power of a hybrid system (discharging positive)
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
    return build_profile(profile, stats, signs, grid, end, excluded)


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
            ts = row["start"]
            ts = ts.timestamp() if isinstance(ts, datetime) else float(ts)
            totals[ts] += sign * float(mean)
            seen[ts].add(statistic_id)
    return totals, seen


def build_profile(
    profile: LoadProfile,
    stats: Mapping[str, Sequence[Mapping[str, Any]]],
    signs: dict[str, float],
    grid: str,
    now: datetime,
    excluded: set[float] | frozenset[float] = frozenset(),
) -> LoadProfile:
    """Aggregate hourly statistics rows into the weekday/hour profile.

    ``excluded``: start timestamps of hours to leave out (long absences).
    """
    totals, seen = _hourly_totals(stats, signs)
    # An hour only counts when every configured value was recorded: without the
    # inverter output the grid alone looks like "no consumption" while the
    # battery supplies the house.
    present = {
        ts for ts, ids in seen.items() if grid in ids and ids >= set(signs) and ts not in excluded
    }

    weekday_sum: dict[int, dict[int, list[float]]] = defaultdict(
        lambda: defaultdict(lambda: [0.0, 0.0])
    )
    hour_sum: dict[int, list[float]] = defaultdict(lambda: [0.0, 0.0])
    for ts in present:
        load = max(0.0, totals[ts])
        local = dt_util.as_local(dt_util.utc_from_timestamp(ts))
        weeks_ago = max(0.0, (now.timestamp() - ts) / (7 * 86400))
        weight = 1.0 / (1.0 + 0.5 * weeks_ago)  # recent weeks count more
        acc = weekday_sum[local.weekday()][local.hour]
        acc[0] += load * weight
        acc[1] += weight
        hacc = hour_sum[local.hour]
        hacc[0] += load * weight
        hacc[1] += weight

    profile.hours_learned = len(present)
    profile.by_hour = {h: v[0] / v[1] for h, v in hour_sum.items() if v[1] > 0}
    # Use weekday specific values only when at least two weeks of data exist.
    if profile.hours_learned >= 14 * 24:
        profile.by_weekday = {
            wd: {h: v[0] / v[1] for h, v in hours.items() if v[1] > 0}
            for wd, hours in weekday_sum.items()
        }
    return profile

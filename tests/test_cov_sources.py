"""Data source tests: Tibber/Nord Pool actions, PV forecast platforms, load profile."""

from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.smart_battery_planner.const import (
    CONF_NORDPOOL_ENTRY,
    CONF_PRICE_SOURCE,
    CONF_PV_FORECAST_ENTRY,
    CONF_TIBBER_HOME,
)
from custom_components.smart_battery_planner.sources import (
    KNOWN_SOLAR_FORECAST_DOMAINS,
    IncompleteForecast,
    LoadProfile,
    SourceError,
    _to_datetime,
    async_fetch_prices,
    async_fetch_pv_forecast,
    async_solar_forecast_domains,
    build_profile,
    energy_series,
    parse_price_attributes,
    pv_forecast_entries,
    pv_learning_shifted,
    unit_factor,
)
from homeassistant.core import HomeAssistant, SupportsResponse
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.util import dt as dt_util

SOURCES = "custom_components.smart_battery_planner.sources"
DAY = datetime(2026, 11, 30, tzinfo=UTC)


# --- helpers --------------------------------------------------------------------


def test_to_datetime_rejects_garbage_and_localizes_naive():
    assert _to_datetime("not a date") is None
    assert _to_datetime(12345) is None
    assert _to_datetime(None) is None
    naive = datetime(2026, 11, 30, 12, 0)
    expected = dt_util.as_utc(naive.replace(tzinfo=dt_util.get_default_time_zone()))
    assert _to_datetime(naive) == expected
    assert _to_datetime(naive).tzinfo == UTC


def test_unit_factor_without_unit():
    assert unit_factor(None) == 1.0
    assert unit_factor("") == 1.0


def test_parse_price_attributes_skips_bad_items():
    attrs = {
        "prices": [
            "not a dict",
            {"start": "2026-11-30T00:00:00+00:00", "value": 0.2},
            {"start": "2026-11-30T00:00:00+00:00", "value": 0.9},  # duplicate start
            {"value": 0.5},  # no start
            {"start": "2026-11-30T01:00:00+00:00", "value": "n/a"},  # invalid price
            {"start": "2026-11-30T02:00:00+00:00"},  # missing price
            {"start": "2026-11-30T03:00:00+00:00", "value": 0.3},
        ]
    }
    series = parse_price_attributes(attrs, 1.0)
    assert [(s.hour, p) for s, _, p in series] == [(0, 0.2), (3, 0.3)]


def test_energy_series_empty():
    assert energy_series([], end_keyed=True) == []
    assert energy_series([], end_keyed=False) == []


def test_pv_forecast_entries_formats():
    assert pv_forecast_entries({}) == []
    assert pv_forecast_entries({CONF_PV_FORECAST_ENTRY: "abc"}) == ["abc"]
    assert pv_forecast_entries({CONF_PV_FORECAST_ENTRY: ["a", "", None, "b"]}) == ["a", "b"]


def test_load_profile_as_dict_and_fallback():
    profile = LoadProfile(0.25)
    profile.by_hour = {5: 0.41234, 2: 0.1}
    profile.hours_learned = 2
    assert profile.as_dict() == {
        "hours_learned": 2,
        "base_load_kw": 0.25,
        "by_hour": {2: 0.1, 5: 0.412},
    }
    assert list(profile.as_dict()["by_hour"]) == [2, 5]


# --- Tibber -----------------------------------------------------------------------


def _register_tibber(hass: HomeAssistant, response: dict) -> None:
    async def get_prices(call):
        return response

    hass.services.async_register(
        "tibber", "get_prices", get_prices, supports_response=SupportsResponse.ONLY
    )


async def test_tibber_without_homes_raises_no_data(hass: HomeAssistant) -> None:
    _register_tibber(hass, {"prices": {}})
    with pytest.raises(SourceError, match="No price data"):
        await async_fetch_prices(hass, {CONF_PRICE_SOURCE: "tibber"})


async def test_tibber_not_loaded(hass: HomeAssistant) -> None:
    with pytest.raises(SourceError, match="Tibber integration is not loaded"):
        await async_fetch_prices(hass, {CONF_PRICE_SOURCE: "tibber"})


async def test_tibber_selects_home_and_skips_items_without_price(hass: HomeAssistant) -> None:
    def entries(price: float) -> list[dict]:
        return [
            {"start_time": DAY.isoformat(), "price": price},
            {"start_time": (DAY + timedelta(hours=1)).isoformat(), "price": None},
            {"start_time": None, "price": 0.9},
            {"start_time": (DAY + timedelta(hours=2)).isoformat(), "price": price},
        ]

    _register_tibber(hass, {"prices": {"Home": entries(0.1), "Cabin": entries(0.2)}})
    series = await async_fetch_prices(
        hass, {CONF_PRICE_SOURCE: "tibber", CONF_TIBBER_HOME: "Cabin"}
    )
    assert [(s.hour, p) for s, _, p in series] == [(0, 0.2), (2, 0.2)]
    # unknown home -> first home
    series = await async_fetch_prices(hass, {CONF_PRICE_SOURCE: "tibber", CONF_TIBBER_HOME: "Nope"})
    assert {p for *_, p in series} == {0.1}


# --- Nord Pool --------------------------------------------------------------------


def _register_nordpool(hass: HomeAssistant, handler) -> list[dict]:
    calls: list[dict] = []

    async def get_prices_for_date(call):
        calls.append(dict(call.data))
        return handler(call.data["date"])

    hass.services.async_register(
        "nordpool",
        "get_prices_for_date",
        get_prices_for_date,
        supports_response=SupportsResponse.ONLY,
    )
    return calls


def _area(day: str, prices: list[float | None]) -> list[dict]:
    start = datetime.fromisoformat(f"{day}T00:00:00+00:00")
    return [
        {
            "start": (start + timedelta(hours=i)).isoformat(),
            "end": (start + timedelta(hours=i + 1)).isoformat(),
            "price": price,
        }
        for i, price in enumerate(prices)
    ]


async def test_nordpool_not_loaded(hass: HomeAssistant) -> None:
    with pytest.raises(SourceError, match="Nord Pool integration is not loaded"):
        await async_fetch_prices(hass, {CONF_PRICE_SOURCE: "nordpool"})


async def test_nordpool_without_config_entry(hass: HomeAssistant) -> None:
    _register_nordpool(hass, lambda day: {})
    with pytest.raises(SourceError, match="No Nord Pool config entry"):
        await async_fetch_prices(hass, {CONF_PRICE_SOURCE: "nordpool"})


async def test_nordpool_today_and_tomorrow_first_area(hass: HomeAssistant) -> None:
    entry = MockConfigEntry(domain="nordpool")
    entry.add_to_hass(hass)

    def handler(day: str) -> dict:
        return {
            "currency": "EUR",
            "SE3": _area(day, [100.0, None, 300.0]),
            "SE4": _area(day, [999.0, 999.0, 999.0]),
        }

    calls = _register_nordpool(hass, handler)
    series = await async_fetch_prices(hass, {CONF_PRICE_SOURCE: "nordpool"})
    today = dt_util.now().date()
    assert [c["date"] for c in calls] == [today.isoformat(), (today + timedelta(1)).isoformat()]
    assert all(c["config_entry"] == entry.entry_id for c in calls)
    # /MWh -> /kWh, first area only, slot without price skipped, both days
    assert [p for *_, p in series] == [0.1, 0.3, 0.1, 0.3]
    assert all(e - s == timedelta(hours=1) for s, e, _ in series)


async def test_nordpool_tomorrow_missing_is_ignored(hass: HomeAssistant) -> None:
    today = dt_util.now().date().isoformat()

    def handler(day: str) -> dict:
        if day != today:
            raise ServiceValidationError("not published")
        return {"DE-LU": _area(day, [50.0, 60.0])}

    calls = _register_nordpool(hass, handler)
    series = await async_fetch_prices(
        hass, {CONF_PRICE_SOURCE: "nordpool", CONF_NORDPOOL_ENTRY: "explicit"}
    )
    assert calls[0]["config_entry"] == "explicit"
    assert len(calls) == 2
    assert [p for *_, p in series] == [0.05, 0.06]


async def test_nordpool_today_failure_raises(hass: HomeAssistant) -> None:
    def handler(day: str) -> dict:
        raise ServiceValidationError("down")

    _register_nordpool(hass, handler)
    with pytest.raises(SourceError, match="Nord Pool request failed: down"):
        await async_fetch_prices(hass, {CONF_PRICE_SOURCE: "nordpool", CONF_NORDPOOL_ENTRY: "x"})


# --- PV forecast --------------------------------------------------------------------


async def test_solar_forecast_domains_with_platforms(hass: HomeAssistant) -> None:
    target = "homeassistant.components.energy.websocket_api.async_get_energy_platforms"
    with patch(target, AsyncMock(return_value={"my_solar": object()})):
        domains = await async_solar_forecast_domains(hass)
    assert domains == sorted({*KNOWN_SOLAR_FORECAST_DOMAINS, "my_solar"})


async def test_solar_forecast_domains_platform_error(hass: HomeAssistant) -> None:
    target = "homeassistant.components.energy.websocket_api.async_get_energy_platforms"
    with patch(target, AsyncMock(side_effect=HomeAssistantError("boom"))):
        domains = await async_solar_forecast_domains(hass)
    assert domains == sorted(KNOWN_SOLAR_FORECAST_DOMAINS)


def _integration(platform=None, error: Exception | None = None):
    integration = SimpleNamespace(
        async_get_platform=AsyncMock(return_value=platform, side_effect=error)
    )
    return patch(f"{SOURCES}.async_get_integration", AsyncMock(return_value=integration))


def _platform(wh_hours: dict | None):
    return SimpleNamespace(
        async_get_solar_forecast=AsyncMock(
            return_value=None if wh_hours is None else {"wh_hours": wh_hours}
        )
    )


def _entry(hass: HomeAssistant, domain: str) -> str:
    entry = MockConfigEntry(domain=domain)
    entry.add_to_hass(hass)
    return entry.entry_id


async def test_pv_forecast_without_entries(hass: HomeAssistant) -> None:
    assert await async_fetch_pv_forecast(hass, {}) == []


async def test_pv_forecast_entry_not_found(hass: HomeAssistant) -> None:
    with pytest.raises(SourceError, match="config entry not found"):
        await async_fetch_pv_forecast(hass, {CONF_PV_FORECAST_ENTRY: "missing"})


async def test_pv_forecast_integration_without_energy_platform(hass: HomeAssistant) -> None:
    entry_id = _entry(hass, "forecast_solar")
    with (
        _integration(error=ImportError("no energy")),
        pytest.raises(SourceError, match="provides no energy forecast"),
    ):
        await async_fetch_pv_forecast(hass, {CONF_PV_FORECAST_ENTRY: entry_id})


async def test_pv_forecast_platform_without_solar_getter(hass: HomeAssistant) -> None:
    entry_id = _entry(hass, "forecast_solar")
    with (
        _integration(platform=SimpleNamespace()),
        pytest.raises(SourceError, match="provides no solar forecast"),
    ):
        await async_fetch_pv_forecast(hass, {CONF_PV_FORECAST_ENTRY: entry_id})


async def test_pv_forecast_empty_data(hass: HomeAssistant) -> None:
    entry_id = _entry(hass, "forecast_solar")
    with _integration(platform=_platform({})):
        assert await async_fetch_pv_forecast(hass, {CONF_PV_FORECAST_ENTRY: entry_id}) == []


async def test_pv_forecast_not_loaded_yet(hass: HomeAssistant) -> None:
    """While Home Assistant starts, one of two forecasts has no data: the sum is no total."""
    ready, loading = _entry(hass, "solcast_solar"), _entry(hass, "solcast_solar")
    hours = {DAY.isoformat(): 400}

    async def getter(hass_, entry_id):
        return {"wh_hours": hours} if entry_id == ready else None

    with (
        _integration(platform=SimpleNamespace(async_get_solar_forecast=getter)),
        pytest.raises(IncompleteForecast) as err,
    ):
        await async_fetch_pv_forecast(hass, {CONF_PV_FORECAST_ENTRY: [ready, loading]})
    assert sum(kwh for _, _, kwh in err.value.series) == pytest.approx(0.4)


@pytest.mark.parametrize(
    ("version", "domain", "offset"),
    [
        ((2026, 10), "forecast_solar", -1),
        ((2026, 11), "forecast_solar", 0),
        ((2027, 1), "forecast_solar", 0),
        ((2026, 12), "open_meteo_solar_forecast", -1),
        ((2026, 12), "solcast_solar", 0),
    ],
)
async def test_pv_forecast_hour_by_version(
    hass: HomeAssistant, version: tuple[int, int], domain: str, offset: int
) -> None:
    """Home Assistant 2026.11 moved Forecast.Solar from the end to the start of the hour."""
    entry_id = _entry(hass, domain)
    hour = timedelta(hours=1)
    wh_hours = {(DAY + h * hour).isoformat(): h * 10 for h in (10, 11, 12)}
    with (
        patch(f"{SOURCES}.HA_VERSION", version),
        _integration(platform=_platform(wh_hours)),
    ):
        series = await async_fetch_pv_forecast(hass, {CONF_PV_FORECAST_ENTRY: entry_id})
    assert series == [
        (DAY + (h + offset) * hour, DAY + (h + offset + 1) * hour, h / 100) for h in (10, 11, 12)
    ]


@pytest.mark.parametrize(
    ("version", "domain", "shifted"),
    [
        ((2026, 10), "forecast_solar", False),
        ((2026, 11), "forecast_solar", True),
        ((2026, 11), "solcast_solar", False),
    ],
)
async def test_pv_learning_shifted(
    hass: HomeAssistant, version: tuple[int, int], domain: str, shifted: bool
) -> None:
    options = {CONF_PV_FORECAST_ENTRY: [_entry(hass, domain), "gone"]}
    with patch(f"{SOURCES}.HA_VERSION", version):
        assert pv_learning_shifted(hass, options) is shifted


async def test_pv_forecast_end_keyed_single_entry(hass: HomeAssistant) -> None:
    entry_id = _entry(hass, "open_meteo_solar_forecast")
    wh_hours = {
        (DAY + timedelta(hours=9)).isoformat(): 100,
        "garbage": 999,
        (DAY + timedelta(hours=10)).isoformat(): 300,
        (DAY + timedelta(hours=11)).isoformat(): -5,  # clipped to 0
    }
    with _integration(platform=_platform(wh_hours)) as get_integration:
        series = await async_fetch_pv_forecast(hass, {CONF_PV_FORECAST_ENTRY: entry_id})
    get_integration.assert_awaited_once_with(hass, "open_meteo_solar_forecast")
    hour = timedelta(hours=1)
    assert series == [
        (DAY + 8 * hour, DAY + 9 * hour, 0.1),
        (DAY + 9 * hour, DAY + 10 * hour, 0.3),
        (DAY + 10 * hour, DAY + 11 * hour, 0.0),
    ]


async def test_pv_forecast_sums_several_entries(hass: HomeAssistant) -> None:
    east = _entry(hass, "solcast_solar")
    west = _entry(hass, "solcast_solar")
    empty = _entry(hass, "solcast_solar")
    per_entry = {
        east: {(DAY + timedelta(hours=h)).isoformat(): 200 for h in (8, 9)},
        west: {(DAY + timedelta(hours=h)).isoformat(): 400 for h in (9, 10)},
        empty: {},
    }

    async def getter(hass_, entry_id):
        return {"wh_hours": per_entry[entry_id]}

    with _integration(platform=SimpleNamespace(async_get_solar_forecast=getter)):
        series = await async_fetch_pv_forecast(hass, {CONF_PV_FORECAST_ENTRY: [east, west, empty]})
    hour = timedelta(hours=1)
    assert [(s - DAY, e - DAY, round(v, 6)) for s, e, v in series] == [
        (8 * hour, 9 * hour, 0.2),
        (9 * hour, 10 * hour, 0.6),
        (10 * hour, 11 * hour, 0.4),
    ]


# --- Load profile -------------------------------------------------------------------


def test_build_profile_ignores_missing_means_and_incomplete_hours():
    grid, pv = "sensor.grid", "sensor.pv"
    signs = {grid: 1.0, pv: 1.0}
    t0, t1 = DAY, DAY + timedelta(hours=1)
    stats = {
        grid: [{"start": t0, "mean": 0.2}, {"start": t1.timestamp(), "mean": 0.3}],
        pv: [{"start": t0, "mean": 0.5}, {"start": t1, "mean": None}],
    }
    profile = build_profile(LoadProfile(0.1), stats, signs, grid, DAY)
    # hour t1 lacks the inverter value -> not counted
    assert profile.hours_learned == 1
    assert profile.by_hour == {dt_util.as_local(t0).hour: pytest.approx(0.7)}
    assert profile.by_weekday == {}


def test_build_profile_weekday_values_after_two_weeks():
    grid = "sensor.grid"
    now = DAY + timedelta(days=14)
    rows = []
    for i in range(14 * 24):
        ts = DAY + timedelta(hours=i)
        local = dt_util.as_local(ts)
        # Mondays use more power than the other days
        rows.append({"start": ts, "mean": 1.0 if local.weekday() == 0 else 0.5})
    profile = build_profile(LoadProfile(0.1), {grid: rows}, {grid: 1.0}, grid, now)
    assert profile.hours_learned == 14 * 24
    assert set(profile.by_weekday) == set(range(7))
    assert all(v == pytest.approx(1.0) for v in profile.by_weekday[0].values())
    assert all(v == pytest.approx(0.5) for v in profile.by_weekday[3].values())
    monday = next(
        DAY + timedelta(hours=i)
        for i in range(24 * 7)
        if dt_util.as_local(DAY + timedelta(hours=i)).weekday() == 0
    )
    assert profile.kwh_per_hour(monday) == pytest.approx(1.0)

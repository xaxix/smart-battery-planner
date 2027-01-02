"""Coordinator behaviour around the edges: listeners, restore, sources, rules, wake-up."""

from datetime import UTC, datetime, timedelta
import logging
from types import SimpleNamespace
from unittest.mock import patch

import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
    async_mock_service,
)

from custom_components.smart_battery_planner.const import (
    DEFAULT_WAKE_PULSE_SECONDS,
    DOMAIN,
    Mode,
)
from custom_components.smart_battery_planner.coordinator import SmartBatteryCoordinator as C
from custom_components.smart_battery_planner.planner import BatteryParams, Slot
from custom_components.smart_battery_planner.pv_learning import PvLearning
from custom_components.smart_battery_planner.sources import IncompleteForecast
from custom_components.smart_battery_planner.tracker import CounterWatch
from homeassistant.core import HomeAssistant, SupportsResponse
from homeassistant.helpers import issue_registry as ir
from homeassistant.util import dt as dt_util

from .test_init import OPTIONS, _flat_tibber, _Lines
from .test_strategy_rules import _max_planned_soc

COORDINATOR = "custom_components.smart_battery_planner.coordinator"


async def _setup(hass: HomeAssistant, options: dict | None = None) -> MockConfigEntry:
    entry = MockConfigEntry(
        domain=DOMAIN, title="Battery", options={**OPTIONS, **(options or {})}, unique_id="x"
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


def _action(hass: HomeAssistant):
    return hass.states.get("sensor.battery_action")


def _now_index() -> int:
    return int((dt_util.now() - dt_util.start_of_local_day()).total_seconds() // 900)


@pytest.fixture
def log():
    """Collect the integration's log messages (caplog is disabled)."""
    handler = _Lines()
    logger = logging.getLogger("custom_components.smart_battery_planner")
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    yield handler
    logger.removeHandler(handler)
    logger.setLevel(logging.NOTSET)


# --- listeners -----------------------------------------------------------------------


async def test_soc_event_ignores_text_and_replans_after_text(hass: HomeAssistant) -> None:
    """A non-numeric SoC is no reading, a number after it triggers an immediate re-plan."""
    _flat_tibber(hass, lambda i: 0.30)
    hass.states.async_set("sensor.battery_soc", "50", {"unit_of_measurement": "%"})
    entry = await _setup(hass)
    with patch.object(entry.runtime_data, "async_request_refresh") as refresh:
        hass.states.async_set("sensor.battery_soc", "n/a")
        await hass.async_block_till_done()
        assert not refresh.called
        hass.states.async_set("sensor.battery_soc", "40", {"unit_of_measurement": "%"})
        await hass.async_block_till_done()
    assert refresh.called


async def test_power_events_feed_the_soc_estimate(hass: HomeAssistant, freezer) -> None:
    """AC charging reported between two refreshes is integrated into the estimate."""
    freezer.move_to("2026-11-20T20:00:00+00:00")
    _flat_tibber(hass, lambda i: 0.30)
    hass.states.async_set("sensor.battery_soc", "50", {"unit_of_measurement": "%"})
    hass.states.async_set("sensor.ac_in", "0", {"unit_of_measurement": "W"})
    entry = await _setup(hass, {"battery_ac_charge_power_entity": "sensor.ac_in"})
    hass.states.async_set("sensor.ac_in", "1000", {"unit_of_measurement": "W"})
    await hass.async_block_till_done()
    freezer.tick(timedelta(minutes=30))
    hass.states.async_set("sensor.battery_soc", "unavailable")
    await entry.runtime_data.async_refresh()
    data = entry.runtime_data.data
    assert data.soc_source == "estimated"
    # 1 kW for half an hour into 2 kWh: +0.5 kWh * sqrt(0.85) -> about 73 %
    assert data.soc == pytest.approx(0.5 + 0.5 * 0.85**0.5 / 2, abs=0.01)
    assert _action(hass).attributes["status"] == "soc_estimated"


async def test_pv_forecast_complete_after_start(hass: HomeAssistant, freezer) -> None:
    """A forecast without all of its parts is asked for again soon and never learned from."""
    freezer.move_to("2026-06-15T16:02:00+00:00")  # 09:02 local
    _flat_tibber(hass, lambda i: 0.30)
    hass.states.async_set("sensor.battery_soc", "50", {"unit_of_measurement": "%"})
    hass.states.async_set("sensor.pv1", "600", {"unit_of_measurement": "W"})
    noon = dt_util.as_utc(dt_util.start_of_local_day() + timedelta(hours=12))
    part = [(noon, noon + timedelta(hours=1), 0.5)]
    full = [(noon, noon + timedelta(hours=1), 2.0)]
    starting = IncompleteForecast(["b"], part)
    with patch(f"{COORDINATOR}.async_fetch_pv_forecast", side_effect=starting) as fetch:
        entry = await _setup(
            hass, {"pv_production_entity": "sensor.pv1", "pv_forecast_entry": "dummy"}
        )
        coordinator = entry.runtime_data

        async def refresh(minutes: int) -> float | None:
            freezer.tick(timedelta(minutes=minutes))
            await coordinator.async_refresh()
            return coordinator.pv_expected_days()[0]

        assert coordinator.pv_expected_days()[0] == 0.5
        assert not coordinator.pv_correction.learning.forecast
        assert not coordinator.surplus_log.hours

        fetch.side_effect, fetch.return_value = None, full
        assert await refresh(5) == 2.0
        assert list(coordinator.pv_correction.learning.forecast.values()) == [{"12": 2.0}]

        # Noon delivers 2 kWh, of which the house needs its base load.
        expected = 2.0 - coordinator._load_kwh_per_hour(noon)
        assert list(coordinator.surplus_log.hours.values()) == [pytest.approx(expected, abs=0.01)]

        calls = fetch.call_count
        assert await refresh(5) == 2.0
        assert len(coordinator.surplus_log.hours) == 1  # once per hour
        assert fetch.call_count == calls  # complete: asked again after half an hour

        fetch.side_effect = starting  # one of them is reloaded: keep the complete one
        assert await refresh(30) == 2.0
        assert await refresh(6 * 60) == 0.5  # gone for long: what is left of it


async def test_pv_listener_with_single_entity_and_recommend_mode(
    hass: HomeAssistant, freezer
) -> None:
    """PV production given as one entity is followed, 'recommend only' never writes."""
    freezer.move_to("2026-06-15T16:02:00+00:00")  # 09:02 local
    _flat_tibber(hass, lambda i: 0.30)
    hass.states.async_set("sensor.battery_soc", "20", {"unit_of_measurement": "%"})
    hass.states.async_set("sensor.pv1", "600", {"unit_of_measurement": "W"})
    hass.states.async_set("number.output_power", "0", {"min": 0, "max": 800, "step": 1})
    set_value = async_mock_service(hass, "number", "set_value")
    day = dt_util.start_of_local_day()
    forecast = [
        (dt_util.as_utc(day + timedelta(hours=h)), dt_util.as_utc(day + timedelta(hours=h + 1)), k)
        for h, k in ((9, 0.6), (10, 1.0), (11, 1.0), (12, 1.0), (13, 1.0))
    ]
    with patch(f"{COORDINATOR}.async_fetch_pv_forecast", return_value=forecast):
        entry = await _setup(
            hass,
            {
                "grid_friendly": True,
                "pv_production_entity": "sensor.pv1",
                "pv_forecast_entry": "dummy",
            },
        )
        assert _action(hass).state == "feed_in"
        hass.states.async_set("number.output_power", "600", {"min": 0, "max": 800, "step": 1})
        freezer.tick(60)
        hass.states.async_set("sensor.pv1", "700", {"unit_of_measurement": "W"})
        await hass.async_block_till_done()
        assert set_value[-1].data["value"] == 700

        await entry.runtime_data.async_set_mode(Mode.RECOMMEND)
        calls = len(set_value)
        freezer.tick(60)
        hass.states.async_set("sensor.pv1", "100", {"unit_of_measurement": "W"})
        await hass.async_block_till_done()
    assert len(set_value) == calls


async def test_follow_grid_regulates_until_recommend_mode(hass: HomeAssistant, freezer) -> None:
    """Discharging follows the grid meter (kW converted to W), 'recommend only' stops it."""
    freezer.move_to("2026-11-20T20:00:00+00:00")
    _flat_tibber(hass, lambda i: 0.30)
    hass.states.async_set("sensor.battery_soc", "80", {"unit_of_measurement": "%"})
    hass.states.async_set("sensor.grid", "0.3", {"unit_of_measurement": "kW"})
    hass.states.async_set("number.output_power", "100", {"min": 0, "max": 800, "step": 1})
    set_value = async_mock_service(hass, "number", "set_value")
    entry = await _setup(
        hass, {"discharge_mode": "follow_grid", "grid_power_entity": "sensor.grid"}
    )
    await entry.runtime_data.async_set_mode(Mode.SELF_CONSUMPTION)
    assert _action(hass).state == "discharge"
    assert set_value[-1].data["value"] == 390  # 100 W + 300 W import - 10 W bias

    hass.states.async_set("number.output_power", "390", {"min": 0, "max": 800, "step": 1})
    freezer.tick(60)
    hass.states.async_set("sensor.grid", "0.2", {"unit_of_measurement": "kW"})
    await hass.async_block_till_done()
    assert set_value[-1].data["value"] == 580

    await entry.runtime_data.async_set_mode(Mode.RECOMMEND)
    calls = len(set_value)
    freezer.tick(60)
    hass.states.async_set("sensor.grid", "0.5", {"unit_of_measurement": "kW"})
    await hass.async_block_till_done()
    assert len(set_value) == calls


# --- restore -------------------------------------------------------------------------


async def test_restore_wake_log_mode_and_soc_estimate(hass: HomeAssistant, hass_storage) -> None:
    """Stored wake-ups and SoC come back, an unknown stored mode falls back to auto."""
    _flat_tibber(hass, lambda i: 0.30)
    hass.states.async_set("sensor.battery_soc", "unknown")
    hass.states.async_set("sensor.pv_power", "0", {"unit_of_measurement": "W"})
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Battery",
        options={**OPTIONS, "pv_power_entity": "sensor.pv_power"},
        unique_id="x",
    )
    entry.add_to_hass(hass)
    woke = dt_util.utcnow() - timedelta(days=1)
    hass_storage[f"{DOMAIN}.{entry.entry_id}"] = {
        "version": 1,
        "key": f"{DOMAIN}.{entry.entry_id}",
        "data": {
            "mode": "no_such_mode",
            "wake_log": [{"t": woke.isoformat(), "s": 20, "ok": True}, "garbage"],
            "last_soc": {"v": 0.8, "t": (dt_util.utcnow() - timedelta(minutes=5)).isoformat()},
        },
    }
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    coordinator = entry.runtime_data
    assert coordinator.mode is Mode.AUTO
    assert hass.states.get("select.battery_mode").state == "auto"
    assert coordinator.wake_log == [{"t": woke.isoformat(), "s": 20, "ok": True}]
    assert coordinator.last_wake == woke
    # The energy balance estimate starts from the stored value (not just "stale").
    assert coordinator.data.soc_source == "estimated"
    assert coordinator.data.soc == pytest.approx(0.8)


@pytest.mark.parametrize(("use_measured", "expected"), [(True, 0.9), (False, 0.85)])
async def test_measured_efficiency_from_storage(
    hass: HomeAssistant, hass_storage, use_measured, expected
) -> None:
    """Three stored efficiency samples are used for planning unless switched off."""
    _flat_tibber(hass, lambda i: 0.30)
    hass.states.async_set("sensor.battery_soc", "50", {"unit_of_measurement": "%"})
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Battery",
        options={**OPTIONS, "use_measured_efficiency": use_measured},
        unique_id="x",
    )
    entry.add_to_hass(hass)
    hass_storage[f"{DOMAIN}.{entry.entry_id}"] = {
        "version": 1,
        "key": f"{DOMAIN}.{entry.entry_id}",
        "data": {"tracker": {"efficiency": {"samples": [0.88, 0.92, 0.90]}}},
    }
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.runtime_data.efficiency == pytest.approx(expected)
    assert entry.runtime_data.data.efficiency == pytest.approx(expected)


# --- sources -------------------------------------------------------------------------


async def test_source_failures_do_not_stop_planning(hass: HomeAssistant, log) -> None:
    """Missing PV forecast, failing load learning and PV comparison: plan anyway."""
    _flat_tibber(hass, lambda i: 0.30)
    hass.states.async_set("sensor.battery_soc", "50", {"unit_of_measurement": "%"})
    with (
        patch(f"{COORDINATOR}.async_learn_load_profile", side_effect=RuntimeError("db")),
        patch(
            "custom_components.smart_battery_planner.pv_forecast."
            "PvForecastCorrector.async_update_actuals",
            side_effect=RuntimeError("stats"),
        ),
    ):
        entry = await _setup(hass, {"pv_forecast_entry": "no_such_entry"})
    coordinator = entry.runtime_data
    assert coordinator.last_update_success
    assert coordinator.data.pv_next_24h is None
    assert coordinator.data.plan.current is not None
    assert log.count("PV forecast unavailable") == 1
    assert log.count("Learning the load profile failed") == 1
    assert log.count("Comparing the PV forecast with the production failed") == 1


async def test_price_issue_after_three_hours(hass: HomeAssistant, freezer) -> None:
    """Prices missing for hours -> repair hint that disappears once prices are back."""
    freezer.move_to("2026-11-20T20:00:00+00:00")
    MockConfigEntry(domain="tibber").add_to_hass(hass)  # action not available
    hass.states.async_set("sensor.battery_soc", "50", {"unit_of_measurement": "%"})
    entry = await _setup(hass)
    coordinator = entry.runtime_data
    issues = ir.async_get(hass)
    issue_id = f"prices_{entry.entry_id}"
    assert issues.async_get_issue(DOMAIN, issue_id) is None  # not right away

    freezer.tick(timedelta(hours=3, minutes=1))
    await coordinator.async_refresh()
    assert issues.async_get_issue(DOMAIN, issue_id) is not None
    assert _action(hass).attributes["status"] == "no_prices"

    _flat_tibber(hass, lambda i: 0.30)
    freezer.tick(timedelta(minutes=16))
    await coordinator.async_refresh()
    assert issues.async_get_issue(DOMAIN, issue_id) is None
    assert _action(hass).attributes["status"] == "ok"


async def test_outdated_prices_give_no_plan(hass: HomeAssistant) -> None:
    """Only yesterday's prices: nothing to plan with, never charge from the grid."""
    MockConfigEntry(domain="tibber").add_to_hass(hass)

    async def get_prices(call):
        start = dt_util.start_of_local_day() - timedelta(days=1)
        return {
            "prices": {
                "Home": [
                    {"start_time": start + timedelta(minutes=15 * i), "price": 0.01}
                    for i in range(96)
                ]
            }
        }

    hass.services.async_register(
        "tibber", "get_prices", get_prices, supports_response=SupportsResponse.ONLY
    )
    hass.states.async_set("sensor.battery_soc", "50", {"unit_of_measurement": "%"})
    entry = await _setup(hass)
    assert entry.runtime_data.data.prices_until <= dt_util.utcnow()
    assert not entry.runtime_data.data.plan.slots
    assert _action(hass).state == "discharge"
    assert _action(hass).attributes["status"] == "no_prices"


@pytest.mark.parametrize(
    ("scale", "limit", "hint"),
    [(1.0, {}, True), (0.2, {}, False), (0.2, {"pv_forecast_hint_kwh": 0.1}, True)],
)
async def test_pv_forecast_off_issue(
    hass: HomeAssistant, hass_storage, freezer, scale: float, limit: dict[str, float], hint: bool
) -> None:
    """Measured PV far below the forecast for weeks -> repair hint, a reset removes it.

    Not for a small system in winter, where the difference is next to nothing -
    unless a lower limit is set.
    """
    freezer.move_to("2026-11-20T20:00:00+00:00")
    _flat_tibber(hass, lambda i: 0.30)
    hass.states.async_set("sensor.battery_soc", "50", {"unit_of_measurement": "%"})
    learning = PvLearning()
    today = dt_util.now().date()
    for back in range(1, 11):
        day = (today - timedelta(days=back)).isoformat()
        learning.record_forecast(day, {10: 0.2 * scale, 11: 0.4 * scale, 12: 0.5 * scale})
        learning.record_actual(day, {10: 0.1 * scale, 11: 0.2 * scale, 12: 0.25 * scale})
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Battery",
        options={**OPTIONS, "pv_production_entity": ["sensor.pv1"], **limit},
        unique_id="x",
    )
    entry.add_to_hass(hass)
    hass_storage[f"{DOMAIN}.{entry.entry_id}"] = {
        "version": 1,
        "key": f"{DOMAIN}.{entry.entry_id}",
        "data": {"pv_learning": learning.as_dict()},
    }
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    issue = ir.async_get(hass).async_get_issue(DOMAIN, f"pv_forecast_off_{entry.entry_id}")
    assert entry.runtime_data.pv_correction.accuracy.ratio == pytest.approx(0.5)
    assert (issue is not None) is hint
    if not hint:
        return
    assert issue.translation_placeholders["percent"] == "50"
    assert issue.translation_placeholders["days"] == "10"
    await entry.runtime_data.async_reset_pv_learning()
    assert ir.async_get(hass).async_get_issue(DOMAIN, f"pv_forecast_off_{entry.entry_id}") is None


async def test_energy_counters_units_and_counter_change(hass: HomeAssistant, freezer) -> None:
    """Wh and MWh counters are read as kWh, the last counter change is remembered."""
    freezer.move_to("2026-11-20T20:00:00+00:00")
    _flat_tibber(hass, lambda i: 0.30)
    hass.states.async_set("sensor.battery_soc", "50", {"unit_of_measurement": "%"})
    hass.states.async_set("sensor.charged", "1500", {"unit_of_measurement": "Wh"})
    hass.states.async_set("sensor.discharged", "0.002", {"unit_of_measurement": "MWh"})
    hass.states.async_set("sensor.grid_charged", "broken")
    entry = await _setup(
        hass,
        {
            "charge_energy_entity": "sensor.charged",
            "discharge_energy_entity": ["sensor.discharged"],
            "grid_charge_energy_entity": "sensor.grid_charged",
        },
    )
    coordinator = entry.runtime_data
    assert coordinator.tracker.last_charged == pytest.approx(1.5)
    assert coordinator.tracker.last_discharged == pytest.approx(2.0)
    assert coordinator.tracker.last_grid_charged is None  # not a number
    # The first value after a start is no change (cloud devices repeat their old total).
    assert coordinator.charge_counter.seen is None

    freezer.tick(timedelta(minutes=5))
    await coordinator.async_refresh()
    assert coordinator.charge_counter.seen is None  # counter unchanged

    hass.states.async_set("sensor.charged", "1600", {"unit_of_measurement": "Wh"})
    hass.states.async_set("sensor.battery_soc", "55", {"unit_of_measurement": "%"})
    freezer.tick(timedelta(minutes=5))
    await coordinator.async_refresh()
    assert coordinator.charge_counter.seen == (dt_util.utcnow(), 0.55)
    assert coordinator.tracker.last_charged == pytest.approx(1.6)
    assert coordinator.discharge_counter.seen is None
    hass.states.async_set("sensor.discharged", "0.0021", {"unit_of_measurement": "MWh"})
    freezer.tick(timedelta(minutes=5))
    await coordinator.async_refresh()
    assert coordinator.discharge_counter.seen == (dt_util.utcnow(), 0.55)
    stored = coordinator._serialize()
    again = CounterWatch()
    again.restore(stored["counter_out"])
    assert (again.value, again.seen) == (
        coordinator.discharge_counter.value,
        coordinator.discharge_counter.seen,
    )


@pytest.mark.parametrize("grid_counter", [True, False])
async def test_charging_counts_while_the_battery_is_offline(
    hass: HomeAssistant, freezer, grid_counter: bool
) -> None:
    """The smart plug goes on counting, with or without its own energy counter."""
    freezer.move_to("2026-11-20T20:00:00+00:00")
    _flat_tibber(hass, lambda i: 0.30)
    kwh, watt = {"unit_of_measurement": "kWh"}, {"unit_of_measurement": "W"}
    hass.states.async_set("sensor.battery_soc", "50", {"unit_of_measurement": "%"})
    hass.states.async_set("sensor.charged", "100", kwh)
    hass.states.async_set("sensor.discharged", "80", kwh)
    hass.states.async_set("sensor.plug_energy", "10", kwh)
    hass.states.async_set("sensor.plug_power", "0", watt)
    hass.states.async_set("sensor.house", "2000", watt)
    options = {
        "charge_energy_entity": "sensor.charged",
        "discharge_energy_entity": "sensor.discharged",
        "battery_ac_charge_power_entity": "sensor.plug_power",
        "grid_power_entity": "sensor.house",
    }
    if grid_counter:
        options["grid_charge_energy_entity"] = "sensor.plug_energy"
    coordinator = (await _setup(hass, options)).runtime_data
    hass.states.async_set("sensor.charged", "unavailable")
    hass.states.async_set("sensor.discharged", "unavailable")
    hass.states.async_set("sensor.plug_power", "1200", watt)
    await hass.async_block_till_done()
    freezer.tick(timedelta(minutes=15))
    hass.states.async_set("sensor.plug_energy", "10.3", kwh)
    await coordinator.async_refresh()
    assert coordinator.tracker.charged_grid_kwh == pytest.approx(0.3)


# --- strategy rules and modes --------------------------------------------------------


async def test_below_average_fill_up(hass: HomeAssistant) -> None:
    """'Below average' fills the battery in the clearly cheaper hour."""
    soc = await _max_planned_soc(hass, {"cheap_fill": "below_average", "cheap_fill_percent": 20})
    assert soc > 35


@pytest.mark.parametrize(("threshold", "charges"), [(5.5, True), (4, False)])
async def test_always_charge_price(hass: HomeAssistant, threshold, charges) -> None:
    """5 ct now, 6 ct otherwise: not worth it, unless the 'always charge' price covers 5 ct."""
    now_index = _now_index()
    _flat_tibber(hass, lambda i: 0.05 if i == now_index else 0.06)
    hass.states.async_set("sensor.battery_soc", "50", {"unit_of_measurement": "%"})
    await _setup(hass, {"always_charge_price": threshold})
    assert (_action(hass).state == "charge") is charges


@pytest.mark.parametrize(
    ("mode", "soc", "expected"),
    [
        ("self_consumption", "50", "discharge"),
        ("hold", "50", "hold"),
        ("force_charge", "50", "charge"),
        ("force_charge", "100", "hold"),
    ],
)
async def test_manual_modes(hass: HomeAssistant, mode, soc, expected) -> None:
    """Manual modes override the plan, forced charging stops at the upper limit."""
    _flat_tibber(hass, lambda i: 0.30)
    hass.states.async_set("sensor.battery_soc", soc, {"unit_of_measurement": "%"})
    await _setup(hass)
    await hass.services.async_call(
        "select",
        "select_option",
        {"entity_id": "select.battery_mode", "option": mode},
        blocking=True,
    )
    await hass.async_block_till_done()
    assert _action(hass).state == expected
    assert _action(hass).attributes["status"] == "ok"


async def test_charge_once_ends_after_the_window(hass: HomeAssistant, freezer) -> None:
    """'Charge once' returns to automatic when its cheap window is over (battery not full)."""
    freezer.move_to("2026-11-20T16:00:00+00:00")  # 08:00 local

    def price(i: int) -> float:
        if 32 <= i < 40:  # 08:00-10:00
            return 0.10
        if 56 <= i < 64:  # 14:00-16:00: cheaper than the rest, dearer than the window
            return 0.20
        return 0.40

    _flat_tibber(hass, price)
    hass.states.async_set("sensor.battery_soc", "50", {"unit_of_measurement": "%"})
    entry = await _setup(hass)
    coordinator = entry.runtime_data
    await coordinator.async_set_mode(Mode.CHARGE_ONCE)
    assert coordinator.mode is Mode.CHARGE_ONCE
    planned = [b["action"] for b in _action(hass).attributes["plan"]]
    assert "charge" in planned

    freezer.tick(timedelta(hours=3))  # 11:00, the window has passed
    hass.states.async_set("sensor.battery_soc", "55", {"unit_of_measurement": "%"})
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert coordinator.mode is Mode.AUTO
    assert hass.states.get("select.battery_mode").state == "auto"


# --- grid friendly signal ------------------------------------------------------------


def _signal(values: dict[int, float]) -> dict:
    day = dt_util.start_of_local_day()
    return {
        "forecast": [
            {
                "start": (day + timedelta(hours=h)).isoformat(),
                "end": (day + timedelta(hours=h + 1)).isoformat(),
                "value": v,
            }
            for h, v in values.items()
        ]
    }


@pytest.mark.parametrize(
    ("signal", "attributes", "meaning", "feed_in_now"),
    [
        ("pv_peak", None, None, True),
        ("sensor", None, None, True),  # sensor missing -> PV peak
        ("sensor", {}, None, True),  # no forecast in the attributes -> PV peak
        ("sensor", {9: 10, 10: 1, 11: 1, 12: 1, 13: 1}, "shortage", True),
        ("sensor", {9: 0, 10: 10, 11: 10, 12: 10, 13: 10}, "shortage", False),
        ("sensor", {9: 10, 10: 1, 11: 1, 12: 1, 13: 1}, "surplus", False),
    ],
)
async def test_grid_signal_decides_when_to_feed_in(
    hass: HomeAssistant, freezer, signal, attributes, meaning, feed_in_now
) -> None:
    """PV goes to the grid where the signal says it helps most, else at the PV peak."""
    freezer.move_to("2026-06-15T16:02:00+00:00")  # 09:02 local
    _flat_tibber(hass, lambda i: 0.30)
    hass.states.async_set("sensor.battery_soc", "20", {"unit_of_measurement": "%"})
    hass.states.async_set("sensor.pv1", "600", {"unit_of_measurement": "W"})
    hass.states.async_set("number.output_power", "0", {"min": 0, "max": 800, "step": 1})
    async_mock_service(hass, "number", "set_value")
    if attributes is not None:
        hass.states.async_set("sensor.signal", "1", _signal(attributes))
    day = dt_util.start_of_local_day()
    forecast = [
        (dt_util.as_utc(day + timedelta(hours=h)), dt_util.as_utc(day + timedelta(hours=h + 1)), k)
        for h, k in ((9, 0.6), (10, 1.0), (11, 1.0), (12, 1.0), (13, 1.0))
    ]
    options = {
        "grid_friendly": True,
        "pv_production_entity": ["sensor.pv1"],
        "pv_forecast_entry": "dummy",
        "grid_signal": signal,
        "grid_signal_entity": "sensor.signal",
    }
    if meaning:
        options["grid_signal_high_means"] = meaning
    with patch(f"{COORDINATOR}.async_fetch_pv_forecast", return_value=forecast):
        await _setup(hass, options)
    assert (_action(hass).state == "feed_in") is feed_in_now


# --- wake-up pulse -------------------------------------------------------------------


async def _pulse(hass: HomeAssistant, freezer, entry: MockConfigEntry, minutes: int) -> None:
    hass.states.async_set("switch.ac_charging", "off")
    freezer.tick(timedelta(minutes=minutes))
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()


async def _wake_setup(hass: HomeAssistant):
    _flat_tibber(hass, lambda i: 0.30)
    hass.states.async_set("sensor.battery_soc", "unknown")
    hass.states.async_set("switch.ac_charging", "off")
    turn_on = async_mock_service(hass, "switch", "turn_on")
    turn_off = async_mock_service(hass, "switch", "turn_off")
    logbook = async_mock_service(hass, "logbook", "log")
    entry = await _setup(hass, {"wake_pulse": True})
    return entry, turn_on, turn_off, logbook


async def test_wake_pulse_logged_ended_and_settled(hass: HomeAssistant, freezer) -> None:
    """Pulse -> logbook entry, switch off afterwards, marked successful when the SoC returns."""
    freezer.move_to("2026-11-20T20:00:00+00:00")
    entry, turn_on, turn_off, logbook = await _wake_setup(hass)
    coordinator = entry.runtime_data
    await _pulse(hass, freezer, entry, 11)
    assert len(turn_on) == 1
    assert len(logbook) == 1
    assert logbook[0].data["message"] == "wake-up pulse: grid charging on for 20 s"
    assert logbook[0].data["entity_id"] == "switch.ac_charging"
    assert coordinator.wake_log[-1]["ok"] is None
    assert coordinator.last_wake == dt_util.utcnow()

    hass.states.async_set("switch.ac_charging", "on")  # the pulse switched it on
    freezer.tick(DEFAULT_WAKE_PULSE_SECONDS + 1)
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert turn_off and turn_off[-1].data["entity_id"] == "switch.ac_charging"

    hass.states.async_set("sensor.battery_soc", "3", {"unit_of_measurement": "%"})
    await coordinator.async_refresh()
    assert coordinator.wake_log[-1]["ok"] is True


async def test_wake_pulses_fail_and_raise_issue(hass: HomeAssistant, freezer) -> None:
    """Three pulses without an answer -> attempts marked failed and a repair hint."""
    freezer.move_to("2026-11-20T20:00:00+00:00")
    entry, turn_on, _turn_off, _logbook = await _wake_setup(hass)
    coordinator = entry.runtime_data
    for minutes in (11, 31, 31):
        await _pulse(hass, freezer, entry, minutes)
    assert len(turn_on) == 3
    await _pulse(hass, freezer, entry, 31)
    assert len(turn_on) == 3  # no fourth attempt
    assert [w["ok"] for w in coordinator.wake_log] == [False, False, False]
    issue = ir.async_get(hass).async_get_issue(DOMAIN, f"wake_failed_{entry.entry_id}")
    assert issue is not None


def test_charge_once_keeps_its_window_when_a_shorter_one_appears_later() -> None:
    """Filling up shortens the window still needed; a cheaper short one later must not end it."""
    start = datetime(2026, 12, 21, 23, 30, tzinfo=UTC)
    prices = [0.30] * 9 + [0.40] + [0.29] * 3 + [0.40] * 20
    slots = [
        Slot(start + timedelta(minutes=15 * i), start + timedelta(minutes=15 * (i + 1)), p, 0, 0)
        for i, p in enumerate(prices)
    ]
    params = BatteryParams(4.0, 0.0, 1.0, 2.0, 1.0, 1.0)
    c = SimpleNamespace(_once_until=None, _once_done=False)
    first = C._charge_once_flags(c, slots, 0.0, params)
    assert first[:9] == [True] * 9 and not any(first[9:])  # starts now, 2.25 h
    later = C._charge_once_flags(c, slots[6:], 0.75, params)
    assert later[:3] == [True] * 3 and not any(later[3:])  # keeps the started window
    assert not c._once_done
    assert C._charge_once_flags(c, slots[9:], 0.9, params) == [False] * len(slots[9:])
    assert c._once_done  # window over, battery not full: back to automatic

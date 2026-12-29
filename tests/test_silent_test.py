"""The silent test of a reserve for cloudy days: decisions, pricing, storage, wiring."""

from __future__ import annotations

from dataclasses import replace
from datetime import datetime, timedelta
from types import SimpleNamespace

import pytest

from custom_components.smart_battery_planner import balance, silent_test
from custom_components.smart_battery_planner.const import (
    CONF_BATTERY_POWER,
    CONF_GRID_POWER,
    Action,
)
from custom_components.smart_battery_planner.coordinator import PlanInputs
from custom_components.smart_battery_planner.diagnostics import async_get_config_entry_diagnostics
from custom_components.smart_battery_planner.planner import (
    BatteryParams,
    Outlook,
    Scenario,
    Slot,
    apply_action,
    optimize,
)
from custom_components.smart_battery_planner.pv_learning import PvAccuracy, PvLearning
from custom_components.smart_battery_planner.silent_test import (
    Pending,
    SilentTest,
    decide,
    measured_slot,
    solar_factors,
)
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util

from .test_cov_coordinator import _setup
from .test_init import _flat_tibber

T0 = datetime(2026, 11, 2, tzinfo=dt_util.UTC)
PARAMS = BatteryParams(5.0, 0.1, 1.0, 2.0, 2.0, 0.85, cycle_cost=0.02, feed_in_price=0.08)
CHARGE, HOLD, DISCHARGE = Action.CHARGE, Action.HOLD, Action.DISCHARGE


def _slots(prices: list[float], pv: list[float] | None = None, load: float = 0.5) -> list[Slot]:
    hour = timedelta(hours=1)
    pv = pv or [0.0] * len(prices)
    return [
        Slot(T0 + i * hour, T0 + (i + 1) * hour, price, load, sun)
        for i, (price, sun) in enumerate(zip(prices, pv, strict=True))
    ]


@pytest.mark.parametrize("soc", [0.1, 0.35, 0.6, 1.0])
@pytest.mark.parametrize("fill_by", [set(), {3}])
def test_single_scenario_decides_like_the_planner(soc: float, fill_by: set[int]) -> None:
    prices = [0.30, 0.22, 0.20, 0.25, 0.40, 0.45, 0.28, 0.21]
    slots = _slots(prices, [0, 0, 0.4, 1.5, 0.9, 0, 0, 0])
    for start in range(4):
        part, fill = slots[start:], {i - start for i in fill_by if i > start}
        plan = optimize(part, PARAMS, soc, part[0].start, fill_by=fill, tail=slots[:2])
        outlook = Outlook([Scenario(part, slots[:2])], PARAMS, part[0].start, fill)
        assert outlook.decide(soc, None) is plan.slots[0].action


def test_reserve_charges_when_the_sun_may_fail() -> None:
    """The forecast fills the battery for the evening; without sun the night was the chance."""
    slots = _slots([0.12, 0.30, 0.30, 0.30, 0.45, 0.45, 0.45], [0, 1.5, 1.5, 1.5, 0, 0, 0])
    inputs = PlanInputs(slots, PARAMS, set(), [])
    assert decide(inputs, slots, (0.1, 1.2), [0.1] * 3, [None] * 3) == [HOLD, CHARGE, CHARGE]
    # A reliable forecast leaves nothing to insure.
    assert decide(inputs, slots, (1.0, 1.0), [0.1] * 3, [None] * 3)[:2] == [HOLD, HOLD]


def test_premium_only_decides_between_similar_plans() -> None:
    slots = _slots([0.300, 0.305], load=0.5)
    params = replace(PARAMS, cycle_cost=0.0, round_trip_efficiency=1.0)
    outlook = Outlook([Scenario(slots, [])], params, T0)
    assert outlook.decide(0.2, None) is HOLD
    dear = _slots([0.40, 0.30], load=0.5)
    outlook = Outlook([Scenario(dear, [])], params, T0)
    assert outlook.decide(0.2, None, premium=0.01) is DISCHARGE
    assert outlook.decide(0.2, None, premium=0.2) is not DISCHARGE


def test_solar_factors() -> None:
    assert solar_factors([1.0] * 6) is None
    assert solar_factors([1.2] * 10) == (1.0, pytest.approx(1.2))
    low, high = solar_factors([0.2, 0.5, 0.8, 1.0, 1.0, 1.1, 1.3, 9.0]) or (0, 0)
    assert 0.2 < low < 0.5
    assert high == silent_test.RATIO_MAX


def test_day_ratios_compare_with_the_corrected_forecast() -> None:
    learning = PvLearning()
    for day, share in (("a", 0.5), ("b", 1.0)):
        learning.record_forecast(day, {10: 1.0, 11: 1.0})
        learning.record_actual(day, {10: share, 11: share})
    learning.record_forecast("dark", {10: 0.02})
    learning.record_actual("dark", {10: 0.05})
    assert learning.day_ratios(["a", "b", "dark"], PvAccuracy()) == [0.5, 1.0]
    halved = PvAccuracy(overall=0.5, factors={10: 0.5})
    assert learning.day_ratios(["a", "b"], halved) == [1.0, 2.0]


def test_measured_slot_keeps_the_car_apart() -> None:
    slot = replace(_slots([0.3])[0], shielded_kwh=2.0)
    busy = measured_slot(slot, 2.5)
    assert (busy.load_kwh, busy.shielded_kwh, busy.pv_kwh) == (0.5, 2.0, 0.0)
    sunny = measured_slot(slot, -1.0)
    assert (sunny.load_kwh, sunny.shielded_kwh, sunny.pv_kwh) == (0.0, 0.0, 1.0)


def test_settle_prices_both_with_the_measurement() -> None:
    test = SilentTest()
    test.settle(1.0, "2026-11-02")  # nothing decided yet
    assert test.as_dict() is None
    assert test.begin(PARAMS, 0.5) == [0.5] * 3
    slot = _slots([0.30])[0]
    test.record(Pending(slot, PARAMS, [DISCHARGE, HOLD, HOLD]))
    test.settle(1.0, "2026-11-02")
    after, cost = apply_action(DISCHARGE, 0.5, measured_slot(slot, 1.0), PARAMS)
    assert test.socs == [after, 0.5, 0.5]
    assert test.total.cost == [cost, pytest.approx(0.30), pytest.approx(0.30)]
    result = test.total.result(PARAMS.eta)
    # Supplied from the battery at the same price: only losses and wear remain.
    assert result["advantage_average"] == result["advantage_reserve"] == pytest.approx(0.02)
    assert (result["slots"], result["different"], result["skipped"]) == (1, 1, 0)

    test.record(Pending(slot, PARAMS, [HOLD] * 3))
    test.settle(None, "2026-11-03")
    assert test.total.skipped == 1 and test.socs == [after, 0.5, 0.5]

    copy = SilentTest()
    copy.load(test.as_dict())
    assert copy.as_dict() == test.as_dict() and sorted(copy.days) == ["2026-11-02", "2026-11-03"]
    copy.load({"key": [], "socs": [1.0]})  # incomplete: keeps what it has
    copy.load(None)
    assert copy.as_dict() == test.as_dict()
    # Learned losses drift, the test goes on; another battery starts anew.
    assert copy.begin(replace(PARAMS, round_trip_efficiency=0.8), 0.9) == [
        pytest.approx(after, abs=1e-5),
        0.5,
        0.5,
    ]
    assert copy.begin(replace(PARAMS, capacity_kwh=9.0), 0.9) == [0.9] * 3
    assert copy.total.slots == 0


def test_only_the_last_days_are_kept() -> None:
    test = SilentTest()
    test.begin(PARAMS, 0.5)
    slot = _slots([0.30])[0]
    for day in range(silent_test.KEEP_DAYS + 5):
        test.record(Pending(slot, PARAMS, [HOLD] * 3))
        test.settle(0.2, (T0 + timedelta(days=day)).date().isoformat())
    assert len(test.days) == silent_test.KEEP_DAYS and "2026-11-02" not in test.days
    assert test.total.slots == silent_test.KEEP_DAYS + 5


async def test_net_demand_needs_every_measurement(hass: HomeAssistant, monkeypatch) -> None:
    src = balance.sources(
        {CONF_GRID_POWER: "sensor.grid", CONF_BATTERY_POWER: "sensor.bat"}, "", None, 1.0
    )
    rows = {
        "sensor.grid": [{"start": T0 + timedelta(minutes=m), "mean": 0.4} for m in (-5, 0, 5, 10)],
        "sensor.bat": [{"start": T0 + timedelta(minutes=m), "mean": 0.2} for m in (-5, 0, 5, 10)],
    }
    monkeypatch.setattr(balance, "statistics_during_period", lambda *_args: rows)
    end = T0 + timedelta(minutes=15)
    assert await balance.async_net_demand(hass, src, T0, end) == pytest.approx(0.6)
    rows["sensor.bat"].pop()
    assert await balance.async_net_demand(hass, src, T0, end) is None
    rows["sensor.bat"].clear()
    assert await balance.async_net_demand(hass, src, T0, end) is None


async def test_runs_beside_the_plan(hass: HomeAssistant, freezer, monkeypatch) -> None:
    """Decides, waits for the measurement, reports in the diagnostics - and changes nothing."""
    freezer.move_to("2026-11-02T10:00:05+00:00")
    _flat_tibber(hass, lambda i: 0.20 + 0.01 * (i % 20))
    hass.states.async_set("sensor.battery_soc", "50", {"unit_of_measurement": "%"})
    entry = await _setup(hass)
    coordinator = entry.runtime_data
    runner = coordinator.silent_test
    now = dt_util.utcnow() + timedelta(seconds=55)
    await runner.async_step(now)
    assert runner.status == "not_measured"  # no battery power among the settings

    coordinator.options |= {CONF_GRID_POWER: "sensor.grid", CONF_BATTERY_POWER: "sensor.bat"}
    await runner.async_step(now)
    assert runner.status == "waiting" and runner.test.pending is None  # forecast not compared yet

    ratios = [0.3, 0.6, 0.9, 1.0, 1.0, 1.1, 1.3]
    monkeypatch.setattr(coordinator.pv_correction, "day_ratios", lambda _today: ratios)
    await runner.async_step(now + timedelta(minutes=5))
    assert runner.test.pending is None  # the slot is partly over
    plan, action = coordinator.data.plan, coordinator.data.action
    await runner.async_step(now)
    pending = runner.test.pending
    assert runner.status == "running" and pending is not None
    assert pending.slot.start <= now < pending.slot.end
    assert coordinator.data.plan is plan and coordinator.data.action is action

    async def demand(_hass, _src, start, end):
        assert (start, end) == (pending.slot.start, pending.slot.end)
        return 0.4

    monkeypatch.setattr(balance, "async_net_demand", demand)
    await runner.async_step(now + timedelta(minutes=5))
    assert runner.test.pending is pending  # not over yet
    await runner.async_step(pending.slot.end + timedelta(minutes=1))
    assert runner.test.total.slots == 1
    assert runner.test.pending is not None and runner.test.pending is not pending

    diag = (await async_get_config_entry_diagnostics(hass, entry))["silent_test"]
    assert diag["status"] == "running" and len(diag["solar_factors"]) == 2
    assert diag["total"]["slots"] == 1 and list(diag["days"]) == ["2026-11-02"]
    assert coordinator._serialize()["silent_test"]["total"]["n"] == 1


async def test_an_error_does_not_reach_the_planner(monkeypatch) -> None:
    runner = silent_test.SilentTestRunner(SimpleNamespace())
    runner.test.pending = Pending(_slots([0.3])[0], PARAMS, [HOLD] * 3)
    await runner._async_run(dt_util.utcnow())
    assert runner.status == "error" and runner.test.pending is None

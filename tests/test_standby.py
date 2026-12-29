"""Standby consumption: measured while idle, kept out of the efficiency, planned."""

from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

import pytest

from custom_components.smart_battery_planner.balance import SimpleBattery
from custom_components.smart_battery_planner.const import Action
from custom_components.smart_battery_planner.coordinator import (
    PlannerData,
    SmartBatteryCoordinator as C,
)
from custom_components.smart_battery_planner.diagnose import standby_check
from custom_components.smart_battery_planner.planner import BatteryParams, Slot, _simulate
from custom_components.smart_battery_planner.standby import StandbyMeter, holding_loss
from custom_components.smart_battery_planner.tracker import SavingsTracker

IDLE = {"charge_w": 0.0, "output_w": 0.0, "pv_w": 0.0}
T0 = datetime(2026, 12, 17, 22, tzinfo=UTC).timestamp()


def _idle_night(
    meter: StandbyMeter, hours: int, watts: float, day: int = 0, cap: float = 4.0
) -> None:
    """Feed 5-minute readings of a battery losing ``watts``, SoC in whole percent."""
    soc = 0.6
    start = T0 + day * 86400
    for i in range(hours * 12 + 1):
        shown = round((soc - watts / 1000 * i / 12 / cap) * 100) / 100
        meter.update(start + i * 300, shown, cap, **IDLE)


def test_meter_measures_the_idle_drain() -> None:
    meter = StandbyMeter()
    _idle_night(meter, 6, 20.0)
    assert meter.watts is None and meter.progress == 0.5  # 6 of 12 hours
    _idle_night(meter, 10, 20.0, day=1)
    assert meter.watts == pytest.approx(20.0, abs=4.0)
    restored = StandbyMeter.from_dict(meter.as_dict())
    assert restored.watts == meter.watts and restored.last_time is None
    assert StandbyMeter.from_dict(None).hours == 0


def test_meter_counts_only_idle_time() -> None:
    meter = StandbyMeter()
    meter.update(T0, 0.6, 4.0, **IDLE)
    meter.update(T0 + 300, 0.59, 4.0, charge_w=0.0, output_w=300.0, pv_w=0.0)  # discharging
    meter.update(T0 + 600, 0.58, 4.0, **IDLE)
    meter.update(T0 + 900, 0.58, 4.0, **IDLE)
    assert meter.hours == pytest.approx(300 / 3600) and meter.drop_kwh == 0
    meter.update(T0 + 1200, 0.60, 4.0, **IDLE)  # rise: unmeasured charging, new window
    meter.update(T0 + 1200 + 3600, 0.59, 4.0, **IDLE)  # gap over 30 minutes
    meter.update(T0 + 1200 + 3900, 0.59, 4.0, **IDLE)
    meter.update(T0 + 1200 + 4200, 0.59, 4.0, charge_w=None, output_w=0.0, pv_w=0.0)
    meter.update(T0 + 1200 + 4200, 0.005, 4.0, **IDLE)  # empty: device may be off
    meter.update(T0 + 1200 + 4200, 0.5, 4.0, **IDLE)
    meter.update(T0 + 1200 + 4200, 0.49, 4.0, **IDLE)  # no time passed
    assert meter.hours == pytest.approx(600 / 3600)


def test_meter_halves_old_hours_and_caps_the_value() -> None:
    meter = StandbyMeter(hours=167.99, drop_kwh=30.0, capacity_kwh=4.0)
    meter.update(T0, 0.5, 4.0, **IDLE)
    meter.update(T0 + 300, 0.5, 4.0, **IDLE)
    assert meter.hours == pytest.approx((167.99 + 300 / 3600) / 2)
    assert meter.watts == 150.0  # implausible values are capped
    assert StandbyMeter(hours=20, drop_kwh=0.05, capacity_kwh=4.0).watts is None  # < 3 steps


def test_tracker_keeps_the_meter() -> None:
    tracker = SavingsTracker()
    tracker.standby = StandbyMeter(hours=20.0, drop_kwh=0.4, capacity_kwh=4.0)
    restored = SavingsTracker.from_dict(tracker.as_dict())
    assert restored.standby.watts == pytest.approx(20.0)


def test_planner_drains_the_standby() -> None:
    start = datetime(2026, 12, 17, tzinfo=UTC)
    slot = Slot(start, start + timedelta(hours=1), 0.3, 0.0, 0.0)
    params = BatteryParams(4.0, 0.0, 1.0, 1.0, 1.0, 1.0, standby_kw=0.02)
    assert _simulate(Action.HOLD, 2.0, slot, 1.0, params, 0.0, 4.0).soc_next == pytest.approx(1.98)
    assert _simulate(Action.HOLD, 0.0, slot, 1.0, params, 0.0, 4.0).soc_next == 0.0


def test_simulated_batteries_drain_too() -> None:
    battery = SimpleBattery(BatteryParams(4.0, 0.0, 1.0, 1.0, 1.0, 1.0, standby_kw=0.02), 1.0)
    assert battery.step(0.0, 1.0) == 0.0 and battery.content == pytest.approx(0.98)


def test_diagnose_shows_the_standby() -> None:
    assert standby_check(StandbyMeter(hours=3.0))["params"] == {"hours": 3.0, "needed": 12}
    check = standby_check(StandbyMeter(hours=20.0, drop_kwh=0.4, capacity_kwh=4.0))
    assert check["id"] == "standby_ok"
    assert check["params"] == {"watts": 20, "kwh_day": 0.48, "percent_day": 12.0}
    check = standby_check(StandbyMeter(hours=20.0, drop_kwh=0.4, capacity_kwh=4.0), 0.25)
    assert check["id"] == "standby_cost" and check["params"]["money_day"] == 0.12


def test_holding_loss() -> None:
    assert holding_loss(20, 24, 4.0, 0.25) == {"kwh": 0.48, "percent": 12.0, "cost": 0.12}
    # Negative prices do not turn a loss into a gain; an unknown size gives no share.
    assert holding_loss(20, 24, 0.0, -0.1) == {"kwh": 0.48, "percent": 0.0, "cost": 0.0}


def _coordinator(action: Action, ac: bool, use_measured: bool = True) -> SimpleNamespace:
    c = SimpleNamespace(
        options={"use_measured_efficiency": use_measured},
        controller=SimpleNamespace(last_action=action),
        tracker=SavingsTracker(),
        _standby_time=None,
        _ac_meter=object() if ac else None,
    )
    c.charging_w = lambda: None
    c.output_w = lambda: None
    c._pv_production = lambda: None
    return c


def test_coordinator_feeds_the_meter_and_corrects_the_ac_output() -> None:
    c = _coordinator(Action.HOLD, ac=True)
    c.tracker.standby = StandbyMeter(hours=20.0, drop_kwh=0.4, capacity_kwh=4.0)
    params = BatteryParams(4.0, 0.0, 1.0, 1.0, 1.0, 0.81)
    data = PlannerData(soc=0.5, soc_source="sensor")
    now = datetime(2026, 12, 17, 22, tzinfo=UTC)
    C._measure_standby(c, data, params, now)
    assert c.tracker.ac_totals == [0.0, 0.0, 0.0]  # first call: no interval yet
    C._measure_standby(c, data, params, now + timedelta(minutes=5))
    # 20 W for 5 minutes, at the output side (one-way efficiency 0.9)
    assert c.tracker.ac_totals[1] == pytest.approx(0.02 / 12 * 0.9, abs=1e-5)
    assert c.tracker.standby.hours == pytest.approx(20.0 + 5 / 60)  # idle while holding
    assert C.standby_kw.fget(c) == pytest.approx(0.02, rel=0.01)
    assert C.standby_kw.fget(_coordinator(Action.HOLD, ac=True, use_measured=False)) == 0.0


def test_coordinator_without_hold_or_plugs() -> None:
    c = _coordinator(Action.DISCHARGE, ac=False)
    data = PlannerData(soc=0.5, soc_source="estimated")
    now = datetime(2026, 12, 17, 22, tzinfo=UTC)
    params = BatteryParams(4.0, 0.0, 1.0, 1.0, 1.0, 0.81)
    C._measure_standby(c, data, params, now)
    C._measure_standby(c, data, params, now + timedelta(minutes=5))
    assert c.tracker.standby.hours == 0 and c.tracker.ac_totals == [0.0, 0.0, 0.0]
    assert C.standby_kw.fget(c) == 0.0

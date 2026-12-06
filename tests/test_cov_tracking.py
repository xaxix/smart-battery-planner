"""Edge cases of savings tracking, SoC estimate and the planned-block reasons."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta

from custom_components.smart_battery_planner.const import Action
from custom_components.smart_battery_planner.planner import BatteryParams, PlannedSlot
from custom_components.smart_battery_planner.soc_estimator import SocEstimator
from custom_components.smart_battery_planner.timeline import Rules, block_reason, plan_blocks
from custom_components.smart_battery_planner.tracker import EfficiencyEstimator, SavingsTracker

DAY = date(2026, 12, 6)
T0 = datetime(2026, 12, 6, tzinfo=UTC)
PARAMS = BatteryParams(4.0, 0.1, 1.0, 1.0, 0.8, 0.81)


def _update(tracker: SavingsTracker, charged: float, discharged: float, **kwargs) -> None:
    values = {
        "grid_charged_total": None,
        "grid_charging_active": False,
        "price": 0.30,
        "soc": None,
        "counters_fresh": True,
    }
    values.update(kwargs)
    tracker.update(
        today=DAY,
        charged_total=charged,
        discharged_total=discharged,
        feed_in_price=0.0,
        efficiency=0.81,
        capacity_kwh=2.0,
        min_soc=0.0,
        **values,
    )


# --- efficiency measurement -------------------------------------------------


def test_efficiency_counter_reset_restarts_anchors() -> None:
    est = EfficiencyEstimator()
    est.update(50, 10.0, 8.0, 2.0)
    est.update(60, 11.0, 8.0, 2.0)
    assert est.update(50, 1.0, 0.5, 2.0) is None  # counters went backwards
    assert est.anchors == {"50": [1.0, 0.5]}


def test_efficiency_needs_enough_throughput() -> None:
    est = EfficiencyEstimator()
    est.update(50, 0.0, 0.0, 2.0)
    assert est.update(50, 0.5, 0.4, 2.0) is None  # less than half the capacity
    assert est.anchors["50"] == [0.0, 0.0]  # anchor kept for a later sample
    assert est.update(50, 1.2, 1.0, 2.0) is not None
    assert est.value == round(1.0 / 1.2, 4)


def test_efficiency_rejects_implausible_samples() -> None:
    est = EfficiencyEstimator()
    est.update(50, 0.0, 0.0, 2.0)
    assert est.update(50, 1.0, 1.5, 2.0) is None  # more out than in
    assert est.samples == []
    assert est.anchors == {"50": [1.0, 1.5]}
    assert est.value is None


# --- savings tracker --------------------------------------------------------


def test_start_without_soc_seeds_no_pool() -> None:
    tracker = SavingsTracker()
    _update(tracker, 5.0, 3.0)
    assert tracker.initialized
    assert tracker.stored_energy_cost is None


def test_discharge_of_unknown_origin_counts_as_pv() -> None:
    tracker = SavingsTracker()
    _update(tracker, 5.0, 3.0)
    _update(tracker, 5.0, 3.5, price=0.40)
    assert abs(tracker.savings_pv - 0.20) < 1e-9
    assert tracker.savings_grid == 0
    assert abs(tracker.savings_today - 0.20) < 1e-9
    assert abs(tracker.discharged_kwh - 0.5) < 1e-9


def test_grid_counter_appearing_later_starts_from_zero() -> None:
    """A grid counter that was missing at the start is not booked in one go."""
    tracker = SavingsTracker()
    _update(tracker, 5.0, 3.0)
    _update(tracker, 5.0, 3.0, grid_charged_total=42.0)
    assert tracker.charged_grid_kwh == 0
    assert tracker.last_grid_charged == 42.0


def test_grid_counter_splits_and_books_ahead_of_battery_counter() -> None:
    tracker = SavingsTracker()
    _update(tracker, 5.0, 3.0, grid_charged_total=10.0)
    # Battery counter lags: the grid counter's 1 kWh is booked right away.
    _update(tracker, 5.0, 3.0, grid_charged_total=11.0, price=0.20)
    assert abs(tracker.charged_grid_kwh - 1.0) < 1e-9
    assert abs(tracker.grid_charge_cost - 0.20) < 1e-9
    # The battery counter catches up (1 kWh grid) and adds 0.5 kWh PV on top.
    _update(tracker, 6.5, 3.0, grid_charged_total=11.0, price=0.20)
    assert abs(tracker.charged_grid_kwh - 1.0) < 1e-9
    assert abs(tracker.charged_pv_kwh - 0.5) < 1e-9
    assert tracker.ahead_kwh == 0


def test_unknown_price_leaves_pools_alone() -> None:
    tracker = SavingsTracker()
    _update(tracker, 5.0, 3.0, soc=0.5)
    pool = tracker.grid_pool_kwh
    _update(tracker, 5.0, 3.0, soc=0.9, price=None)
    assert tracker.grid_pool_kwh == pool  # SoC rose, but nothing to value it with


# --- SoC estimate -----------------------------------------------------------


def test_soc_estimate_without_capacity_keeps_the_reading() -> None:
    est = SocEstimator(0.0, 0.9, timedelta(hours=12))
    est.reset(0.4, T0)
    est.sample(T0, ac_charge_w=0, output_w=500, pv_w=0)
    est.sample(T0 + timedelta(minutes=30), ac_charge_w=0, output_w=500, pv_w=0)
    assert est.estimate(T0 + timedelta(minutes=45)) == 0.4


def test_soc_estimate_expires_and_reports_anchor() -> None:
    est = SocEstimator(4.0, 0.9, timedelta(hours=2))
    assert est.anchor_time is None
    est.sample(T0, ac_charge_w=0, output_w=0, pv_w=0)
    assert est.estimate(T0) is None  # power samples alone give no estimate
    est.reset(0.4, T0)
    assert est.anchor_time == T0
    assert est.estimate(T0 + timedelta(hours=1)) == 0.4
    assert est.estimate(T0 + timedelta(hours=3)) is None


# --- planned blocks ---------------------------------------------------------


def _slot(h: int, action: Action, price: float, soc: float, out: float = 0.0) -> PlannedSlot:
    return PlannedSlot(
        start=T0 + timedelta(hours=h),
        end=T0 + timedelta(hours=h + 1),
        action=action,
        price=price,
        soc_start=soc,
        soc_end=soc,
        grid_import_kwh=0,
        grid_export_kwh=0,
        battery_in_kwh=0.5 if action is Action.CHARGE else 0.0,
        battery_out_kwh=out,
        cost=0,
        load_kwh=0.2,
        pv_kwh=0.0,
    )


def test_charge_reason_negative_price() -> None:
    slots = [_slot(0, Action.CHARGE, -0.05, 0.5), _slot(1, Action.DISCHARGE, 0.4, 0.6, 0.3)]
    assert block_reason(slots, 0, 1, PARAMS, Rules(), None) == {"id": "charge_negative"}
    rules = Rules(negative_price_charge=False)
    assert block_reason(slots, 0, 1, PARAMS, rules, None)["id"] == "charge_for"


def test_charge_reason_fill_without_later_use() -> None:
    slots = [_slot(0, Action.CHARGE, 0.20, 0.5), _slot(1, Action.HOLD, 0.30, 0.6)]
    assert block_reason(slots, 0, 1, PARAMS, Rules(), None) == {"id": "charge_fill"}


def test_feed_in_block() -> None:
    slots = [_slot(0, Action.FEED_IN, 0.10, 0.9), _slot(1, Action.FEED_IN, 0.12, 0.9)]
    rows = plan_blocks(slots, PARAMS, SavingsTracker(), Rules())
    assert len(rows) == 1
    assert rows[0]["code"] == "f"
    assert rows[0]["reason"] == {"id": "feed_in"}


def test_discharge_reason_empty_battery() -> None:
    slots = [_slot(0, Action.DISCHARGE, 0.40, 0.1)]
    assert block_reason(slots, 0, 1, PARAMS, Rules(), 0.2) == {"id": "discharge_empty"}
    slots = [_slot(0, Action.DISCHARGE, 0.40, 0.1, out=0.2)]
    reason = block_reason(slots, 0, 1, PARAMS, Rules(), 0.2)
    assert reason == {"id": "discharge", "params": {"cost": 0.2}}

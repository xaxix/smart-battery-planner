"""Optimizer tests (pure logic)."""

from datetime import UTC, datetime, timedelta

from custom_components.smart_battery_planner.const import Action
from custom_components.smart_battery_planner.planner import (
    BatteryParams,
    Slot,
    build_slots,
    energy_in_window,
    optimize,
)

NOW = datetime(2026, 11, 29, 0, 0, tzinfo=UTC)
PARAMS = BatteryParams(2.0, 0.1, 1.0, 0.8, 0.8, 0.85, 0.01)


def _slots(prices, load=0.3, pv=None):
    pv = pv or [0.0] * len(prices)
    return [
        Slot(NOW + timedelta(hours=h), NOW + timedelta(hours=h + 1), p, load, pv[h])
        for h, p in enumerate(prices)
    ]


def test_charges_cheap_and_discharges_expensive():
    prices = [0.30] * 24
    prices[2:5] = [0.18] * 3
    prices[17:21] = [0.40] * 4
    plan = optimize(_slots(prices), PARAMS, 0.2, NOW)
    actions = [s.action for s in plan.slots]
    assert all(a is Action.CHARGE for a in actions[2:4])
    assert all(a is not Action.CHARGE for a in actions[5:])
    assert all(a is Action.DISCHARGE for a in actions[17:21])
    # Held for the evening peak instead of being used at 0.30
    assert all(a is Action.HOLD for a in actions[6:16])
    assert plan.expected_savings > 0


def test_no_charging_when_spread_too_small_for_losses():
    prices = [0.30] * 24
    prices[2:5] = [0.27] * 3  # 0.27 / 0.85 = 0.318 > 0.30 -> not worth it
    plan = optimize(_slots(prices), PARAMS, 0.1, NOW)
    assert not any(s.action is Action.CHARGE for s in plan.slots)


def test_pv_surplus_replaces_grid_charging():
    # Normal price 0.22 is below 0.20 / 0.85, so only the evening peak is worth it.
    prices = [0.22] * 24
    prices[2:5] = [0.20] * 3
    prices[18:22] = [0.40] * 4

    def grid_charged(plan):
        return sum(s.battery_in_kwh for s in plan.slots if s.action is Action.CHARGE)

    without_pv = optimize(_slots(prices), PARAMS, 0.1, NOW)
    assert grid_charged(without_pv) > 1.0
    pv = [0.0] * 24
    pv[10:15] = [1.0] * 5  # plenty of sun fills the battery for free
    with_pv = optimize(_slots(prices, pv=pv), PARAMS, 0.1, NOW)
    assert grid_charged(with_pv) < 0.05
    assert with_pv.slots[14].soc_end > 0.9


def test_never_below_min_soc():
    prices = [0.40] * 12
    plan = optimize(_slots(prices, load=0.5), PARAMS, 0.5, NOW)
    assert min(s.soc_end for s in plan.slots) >= PARAMS.min_soc - 1e-6


def test_partial_first_slot_and_marginal_value():
    prices = [0.2, 0.4]
    plan = optimize(_slots(prices), PARAMS, 0.5, NOW + timedelta(minutes=30))
    # Charging at 0.20 for use at 0.40 pays off; only half a slot remains.
    assert plan.slots[0].action is Action.CHARGE
    assert abs(plan.slots[0].battery_in_kwh - 0.4) < 1e-9
    assert plan.marginal_value > 0


def test_energy_in_window_and_build_slots():
    series = [(NOW, NOW + timedelta(hours=1), 1.0)]
    assert abs(energy_in_window(series, NOW, NOW + timedelta(minutes=15)) - 0.25) < 1e-9
    prices = [
        (NOW + timedelta(minutes=15 * i), NOW + timedelta(minutes=15 * (i + 1)), 0.3)
        for i in range(8)
    ]
    slots = build_slots(prices, NOW + timedelta(minutes=20), lambda _t: 0.4, series)
    assert len(slots) == 7
    assert abs(slots[0].load_kwh - 0.1) < 1e-9
    assert abs(slots[0].pv_kwh - 0.25) < 1e-9


def test_power_limits_spread_charging_over_cheapest_slots():
    """0.8 kW can not fill 1.8 kWh in the single cheapest hour -> also use next cheapest."""
    prices = [0.30] * 24
    prices[1] = 0.25
    prices[3] = 0.15  # cheapest, but only 0.8 kWh fit in one hour
    prices[4] = 0.18
    prices[5] = 0.20
    prices[18:23] = [0.45] * 5  # 5 h x 0.3 kWh = 1.5 kWh needed in the evening
    params = BatteryParams(2.0, 0.1, 1.0, 0.8, 0.8, 0.85, 0.01)
    plan = optimize(_slots(prices), params, 0.1, NOW)
    charge = {i for i, s in enumerate(plan.slots) if s.action is Action.CHARGE}
    assert {3, 4} <= charge  # cheapest two hours used ...
    assert 1 not in charge  # ... but not the more expensive one
    assert all(s.battery_in_kwh <= 0.8 + 1e-9 for s in plan.slots)
    assert all(s.battery_out_kwh <= 0.8 + 1e-9 for s in plan.slots)


def test_discharge_power_limit_respected_in_peak():
    """A 1.5 kWh peak load can only be covered at 0.4 kW -> rest comes from the grid."""
    prices = [0.20] * 3 + [0.50]
    slots = [
        Slot(NOW + timedelta(hours=h), NOW + timedelta(hours=h + 1), p, 1.5 if h == 3 else 0.1, 0)
        for h, p in enumerate(prices)
    ]
    params = BatteryParams(2.0, 0.1, 1.0, 0.8, 0.4, 0.85, 0.0)
    plan = optimize(slots, params, 1.0, NOW)
    peak = plan.slots[3]
    assert peak.action is Action.DISCHARGE
    assert abs(peak.battery_out_kwh - 0.4) < 1e-9
    assert abs(peak.grid_import_kwh - 1.1) < 1e-9

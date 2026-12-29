"""Optimizer tests (pure logic)."""

from dataclasses import replace
from datetime import UTC, datetime, timedelta

from custom_components.smart_battery_planner.const import Action
from custom_components.smart_battery_planner.planner import (
    BatteryParams,
    Slot,
    build_slots,
    energy_in_window,
    grid_friendly_feed_in,
    optimize,
    phase_ends,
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
    # Empty battery: charging at 0.20 for the load at 0.40 pays off; half a slot remains.
    plan = optimize(_slots(prices), PARAMS, 0.1, NOW + timedelta(minutes=30))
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


def test_force_charge_slots():
    """Slots below the 'always charge' threshold charge even without later benefit."""
    prices = [0.30] * 6
    prices[1] = 0.05
    force = [p <= 0.05 for p in prices]
    plan = optimize(_slots(prices), PARAMS, 0.1, NOW, force_charge=force)
    assert plan.slots[1].action is Action.CHARGE
    plain = optimize(_slots(prices), PARAMS, 0.1, NOW)
    # without forcing it would still charge (0.05/0.85 < 0.30); check a no-benefit case
    flat = [0.30] * 6
    forced_flat = optimize(_slots(flat), PARAMS, 0.1, NOW, force_charge=[True] + [False] * 5)
    assert forced_flat.slots[0].action is Action.CHARGE
    assert optimize(_slots(flat), PARAMS, 0.1, NOW).slots[0].action is not Action.CHARGE
    assert plain.slots[1].action is Action.CHARGE


def _pv_day(prices, pv, load=0.1):
    return [
        Slot(NOW + timedelta(hours=h), NOW + timedelta(hours=h + 1), prices[h], load, pv[h])
        for h in range(len(prices))
    ]


def test_grid_friendly_pv_peak_and_price():
    """Morning/afternoon PV goes to the grid, battery absorbs the chosen hours."""
    pv = [0, 0, 0, 0, 0, 0, 0.3, 0.5, 0.8, 1.0, 1.2, 1.2, 1.0, 0.8, 0.5, 0.3, 0, 0]
    prices = [0.30] * 18
    prices[9] = 0.10  # cheapest (oversupply) hour
    prices[12] = 0.12
    slots = _pv_day(prices, pv)
    params = BatteryParams(2.0, 0.1, 1.0, 0.8, 0.8, 0.85, 0.01)
    plan = optimize(slots, params, 0.1, NOW)
    need = (1.0 - 0.1) * 2.0 / params.eta
    day_end = NOW + timedelta(hours=18)
    starts = [s.start for s in slots]

    peak = grid_friendly_feed_in(slots, plan, need, 0.3, 0.8, day_end)
    assert starts[6] in peak and starts[7] in peak  # morning fed in
    assert starts[10] not in peak and starts[11] not in peak  # peak charges

    by_price = grid_friendly_feed_in(
        slots, plan, need, 0.3, 0.8, day_end, usefulness=lambda s: s.price
    )
    assert starts[9] not in by_price and starts[12] not in by_price  # cheapest absorbed
    assert starts[6] in by_price


def test_grid_friendly_needs_enough_pv():
    """Not enough forecast PV for need + reserve -> never feed in early."""
    pv = [0, 0.3, 0.4, 0.3, 0]
    slots = _pv_day([0.3] * 5, pv)
    params = BatteryParams(2.0, 0.1, 1.0, 0.8, 0.8, 0.85, 0.01)
    plan = optimize(slots, params, 0.1, NOW)
    assert grid_friendly_feed_in(slots, plan, 1.9, 0.3, 0.8, NOW + timedelta(hours=5)) == set()


def _quarters(prices_per_hour, load=0.0):
    return [
        Slot(
            NOW + timedelta(minutes=15 * q),
            NOW + timedelta(minutes=15 * (q + 1)),
            prices_per_hour[q // 4],
            load / 4,
            0.0,
        )
        for q in range(len(prices_per_hour) * 4)
    ]


def test_fill_by_uses_cheapest_slots_of_negative_phase():
    """-1 ct then -6 ct: battery full at the end of the phase, mostly from the -6 ct hours."""
    slots = _quarters([0.30, -0.01, -0.06, -0.06, 0.30, 0.30])
    eligible = [s.price < 0 for s in slots]
    plan = optimize(slots, PARAMS, 0.1, NOW, fill_by=phase_ends(eligible))
    early = sum(s.battery_in_kwh for s in plan.slots[4:8])  # -1 ct hour
    cheap = sum(s.battery_in_kwh for s in plan.slots[8:16])  # -6 ct hours
    assert cheap > 1.5  # both cheapest hours (almost) at full power; 1 % SoC grid
    assert early < 0.5  # only the remainder at -1 ct
    assert plan.slots[15].soc_end >= PARAMS.max_soc - 0.01
    assert plan.marginal_value < 1.0  # break-even not distorted by the rule


def test_fill_by_threshold_fills_even_without_benefit():
    """'Always charge below 10 ct' fills the battery although 0.12 later is not worth it."""
    # 0.10 / 0.85 + 0.01 = 0.128 > 0.12 -> economically not worth it
    prices = [0.12, 0.11, 0.10, 0.105, 0.12, 0.12]
    slots = _slots(prices)
    assert not any(s.action is Action.CHARGE for s in optimize(slots, PARAMS, 0.1, NOW).slots)
    plan = optimize(slots, PARAMS, 0.1, NOW, fill_by=phase_ends([p <= 0.11 for p in prices]))
    assert plan.slots[3].soc_end >= PARAMS.max_soc - 0.01
    assert plan.slots[2].action is Action.CHARGE  # cheapest slot used
    assert not any(s.action is Action.CHARGE for s in plan.slots[4:])


def test_phase_ends():
    assert phase_ends([False, True, True, False, True]) == {3, 5}
    assert phase_ends([False, False]) == set()


def test_no_speculative_charging_at_end_of_horizon():
    """Expensive day, slightly cheaper last half hour, tomorrow unknown: do not buy at the end."""
    prices = [0.45] * 22 + [0.393, 0.393]
    params = BatteryParams(4.0, 0.1, 1.0, 2.4, 0.8, 0.95, 0.01)
    plan = optimize(_slots(prices, load=0.2), params, 0.7, NOW)
    assert not any(s.action is Action.CHARGE for s in plan.slots[-2:])


def test_full_battery_is_not_topped_up_again_and_again() -> None:
    """Standby losses of a full battery do not start grid charging in between."""
    params = replace(PARAMS, standby_kw=0.01)
    plan = optimize(
        _slots([0.10, 0.10, 0.11, 0.12, 0.13, *[0.40] * 5], load=0.5), params, 0.97, NOW
    )
    running = optimize(
        _slots([0.10, *[0.4] * 5], load=0.5), params, 0.99, NOW, running=Action.CHARGE
    )
    idle = optimize(_slots([0.10, *[0.4] * 5], load=0.5), params, 0.99, NOW)
    charges = [
        i
        for i, s in enumerate(plan.slots)
        if s.action is Action.CHARGE and (not i or plan.slots[i - 1].action is not Action.CHARGE)
    ]
    assert len(charges) == 1
    assert running.slots[0].action is Action.CHARGE  # what runs goes on to the end
    assert idle.slots[0].action is not Action.CHARGE


def test_last_percent_does_not_start_discharging() -> None:
    """An almost empty battery stays on hold instead of switching back and forth."""
    slots = _slots([0.40, 0.42, 0.41], load=0.5)
    assert {s.action for s in optimize(slots, PARAMS, PARAMS.min_soc + 0.01, NOW).slots} == {
        Action.HOLD
    }
    running = optimize(slots, PARAMS, PARAMS.min_soc + 0.01, NOW, running=Action.DISCHARGE)
    assert running.slots[0].action is Action.DISCHARGE or running.slots[1].action is Action.HOLD


def test_import_limit_moves_charging_to_other_cheap_hours():
    """Less fits into an hour with much consumption: the plan makes up for it."""
    prices = [0.30] * 24
    prices[2:6] = [0.18, 0.181, 0.182, 0.183]
    prices[17:21] = [0.40] * 4
    slots = _slots(prices)
    slots[2] = replace(slots[2], load_kwh=6.8)  # the car
    free = optimize(slots, PARAMS, 0.1, NOW)
    assert optimize(slots, replace(PARAMS, max_import_kw=100), 0.1, NOW) == free
    limited = optimize(slots, replace(PARAMS, max_import_kw=7.0), 0.1, NOW)
    assert free.slots[2].battery_in_kwh > 0.7
    assert limited.slots[2].battery_in_kwh <= 0.2 + 1e-9
    assert all(s.grid_import_kwh <= 7.0 + 1e-9 for s in limited.slots)

    def charged(plan):
        return sum(s.battery_in_kwh for s in plan.slots[2:6])

    assert abs(charged(limited) - charged(free)) < 0.1
    # More than the limit without the battery: nothing is charged then.
    slots[2] = replace(slots[2], load_kwh=8.0)
    limited = optimize(slots, replace(PARAMS, max_import_kw=7.0), 0.1, NOW)
    assert limited.slots[2].battery_in_kwh == 0

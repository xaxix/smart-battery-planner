"""Savings and efficiency tracking tests."""

from datetime import UTC, date, datetime, timedelta

import pytest

from custom_components.smart_battery_planner.ac_meter import ChargeOrigin
from custom_components.smart_battery_planner.tracker import SavingsTracker, usable_cost

DAY = date(2026, 11, 29)


def _update(t, charged, discharged, price, soc, grid=False, fresh=True, import_share=None):
    t.update(
        today=DAY,
        charged_total=charged,
        discharged_total=discharged,
        grid_charged_total=None,
        grid_charging_active=grid,
        price=price,
        feed_in_price=0.0,
        efficiency=0.81,
        soc=soc,
        capacity_kwh=2.0,
        min_soc=0.0,
        counters_fresh=fresh,
        import_share=import_share,
    )


def test_grid_arbitrage_savings():
    t = SavingsTracker()
    _update(t, 0.0, 0.0, 0.20, 0.0)  # init, empty
    _update(t, 1.0, 0.0, 0.20, 0.45, grid=True)  # 1 kWh at 0.20
    _update(t, 1.0, 0.81, 0.40, 0.05)  # 0.81 kWh out at 0.40
    # value 0.81*0.40 = 0.324, cost 1.0*0.20 = 0.20
    assert abs(t.savings_grid - 0.124) < 1e-6
    assert abs(t.savings_pv) < 1e-9
    assert abs(t.savings_today - 0.124) < 1e-6


def test_pv_savings_and_roundtrip():
    t = SavingsTracker()
    _update(t, 10.0, 5.0, 0.30, 0.0)
    _update(t, 11.0, 5.0, 0.30, 0.45)  # PV charge
    _update(t, 11.0, 5.81, 0.30, 0.0)
    assert abs(t.savings_pv - 0.81 * 0.30) < 1e-6
    restored = SavingsTracker.from_dict(t.as_dict())
    assert restored.savings_total == t.savings_total


def test_counter_reset_is_ignored():
    t = SavingsTracker()
    _update(t, 100.0, 50.0, 0.3, 0.5)
    _update(t, 0.5, 0.2, 0.3, 0.5)  # counters reset
    assert t.savings_total == 0
    _update(t, 0.6, 0.2, 0.3, 0.55)
    assert abs(t.charged_pv_kwh - 0.1) < 1e-9


def test_efficiency_measurement():
    t = SavingsTracker()
    _update(t, 0.0, 0.0, 0.3, 0.20)  # init
    _update(t, 0.0, 0.0, 0.3, 0.20)  # anchor at 20 %
    _update(t, 1.8, 0.0, 0.3, 0.95)
    _update(t, 1.8, 1.53, 0.3, 0.20)  # back at 20 %: 1.53 / 1.8 = 85 %
    assert t.efficiency.samples == [0.85]
    assert abs(t.efficiency.value - 0.85) < 1e-9


def _slot(price, soc_end, battery_in=0.0, battery_out=0.0, load=0.1, pv=0.0):
    from types import SimpleNamespace  # noqa: PLC0415

    return SimpleNamespace(
        price=price,
        soc_end=soc_end,
        battery_in_kwh=battery_in,
        battery_out_kwh=battery_out,
        load_kwh=load,
        pv_kwh=pv,
        feed_in=None,
    )


def test_project_stored_cost_follows_charging_pv_and_discharge() -> None:
    """Grid charging raises the average, free PV lowers it, discharging keeps it."""
    from custom_components.smart_battery_planner.tracker import (  # noqa: PLC0415
        SavingsTracker,
        project_stored_cost,
    )

    tracker = SavingsTracker(grid_pool_kwh=1.0, grid_pool_cost=0.30)
    slots = [
        _slot(0.40, 0.6, battery_in=1.0),  # grid charging at 40 ct
        _slot(0.35, 0.8, battery_in=2.0, load=0.2, pv=2.2),  # PV surplus, feed-in 0 ct
        _slot(0.50, 0.5, battery_out=0.85),  # discharge
        _slot(0.50, 0.1, battery_out=2.0),  # empty
    ]
    values = project_stored_cost(tracker, slots, feed_in_price=0.0, efficiency=0.85, min_soc=0.1)
    assert values[0] == 0.30
    assert round(values[1], 4) == 0.35  # (0.30 + 0.40) / 2 kWh
    assert round(values[2], 4) == 0.175  # 0.70 / 4 kWh
    assert round(values[3], 4) == 0.175  # proportional discharge keeps the average
    assert values[4] is None  # battery empty


def test_project_stored_cost_continues_while_battery_not_empty() -> None:
    """A tracked pool smaller than the content does not end the line early."""
    from custom_components.smart_battery_planner.tracker import (  # noqa: PLC0415
        SavingsTracker,
        project_stored_cost,
    )

    tracker = SavingsTracker(grid_pool_kwh=0.5, grid_pool_cost=0.15)
    slots = [_slot(0.50, 0.5, battery_out=1.0), _slot(0.50, 0.3, battery_out=0.5)]
    values = project_stored_cost(tracker, slots, feed_in_price=0.0, efficiency=0.85, min_soc=0.1)
    assert [round(v, 4) for v in values] == [0.30, 0.30, 0.30]


def test_efficiency_waits_for_fresh_counters():
    """A counter that was not updated for hours does not belong to the current SoC."""
    t = SavingsTracker()
    _update(t, 0.0, 0.0, 0.3, 0.2, fresh=False)
    _update(t, 0.0, 0.0, 0.3, 0.2, fresh=False)
    assert t.efficiency.anchors == {}
    old = SavingsTracker.from_dict({"efficiency": {"anchors": {"20": [1.0, 1.0]}}})
    assert old.efficiency.anchors == {} and old.anchors_version == 1


def test_discharge_from_soc_while_counter_lags():
    """A stale discharge counter: the falling SoC books the energy now, once."""
    t = SavingsTracker()
    _update(t, 0.0, 0.0, 0.3, 0.80, fresh=False)  # init
    _update(t, 0.0, 0.0, 0.3, 0.80, fresh=False)
    t.grid_pool_kwh, t.grid_pool_cost = 1.0, 0.2
    _update(t, 0.0, 0.0, 0.5, 0.60, fresh=False)  # 20 % of 2 kWh out at 50 ct
    assert abs(t.discharged_kwh - 0.4) < 1e-9 and t.savings_total > 0
    saved = t.savings_total
    _update(t, 0.0, 0.45, 0.1, 0.60, fresh=True)  # counter catches up with 0.45 kWh
    assert abs(t.discharged_kwh - 0.45) < 1e-9 and t.out_ahead_kwh == 0
    assert t.savings_total < saved + 0.1 * 0.05 + 1e-9
    t.reset_savings()
    assert t.savings_total == 0 and t.discharged_kwh > 0


def test_unreported_energy_is_valued_at_current_price():
    """SoC shows energy no counter reported: add it at today's price, settle later."""
    t = SavingsTracker()
    _update(t, 0.0, 0.0, 0.40, 0.05, fresh=False)  # init (empty pools seeded)
    t.grid_pool_kwh = t.grid_pool_cost = 0.0
    _update(t, 0.0, 0.0, 0.40, 0.70, fresh=False)  # charged before, nothing reported
    assert t.grid_pool_kwh > 1.2 and abs(t.stored_energy_cost - 0.40) < 1e-9
    booked = t.ahead_kwh
    assert booked > 1.2
    _update(t, 1.0, 0.0, 0.40, 0.70, fresh=True)  # counter catches up: no double booking
    assert abs(t.ahead_kwh - (booked - 1.0)) < 1e-9 and t.charged_pv_kwh == 0


def test_soc_jitter_is_not_counted_twice():
    """99 -> 100 -> 99 % while discharging books the percent only once."""
    t = SavingsTracker()
    for soc in (1.0, 0.99, 1.0, 0.99, 1.0, 0.99, 0.98):
        _update(t, 0.0, 0.0, 0.5, soc, fresh=False)
    # first update only initializes; from 99 % on: one step down to 98 % = 1 % of 2 kWh
    assert abs(t.discharged_kwh - 0.02) < 1e-9


def test_usable_cost_adds_losses_and_wear() -> None:
    assert usable_cost(None, 0.85, 0.01) is None
    assert usable_cost(0.346, 0.85, 0.01) == pytest.approx(0.346 / 0.85 + 0.01)
    assert usable_cost(0.0, 0.85, 0.01) == pytest.approx(0.01)  # free PV: wear only
    assert usable_cost(0.3, 0.1, 0.0) == pytest.approx(1.0)  # implausible efficiency capped


def test_charging_while_the_house_imports_costs_the_import_price():
    """PV the house would have used itself is no cheap surplus."""
    t = SavingsTracker()
    _update(t, 0.0, 0.0, 0.20, 0.0)
    _update(t, 1.0, 0.0, 0.20, 0.45, import_share=0.75)
    assert (t.charged_grid_kwh, t.charged_pv_kwh) == pytest.approx((0.75, 0.25))
    assert t.grid_pool_cost == pytest.approx(0.15)
    # Measured, so the planned action does not matter.
    _update(t, 2.0, 0.0, 0.20, 0.9, grid=True, import_share=0.0)
    assert t.charged_pv_kwh == pytest.approx(1.25)


def test_charge_origin():
    """Import counts up to the charging power; gaps and missing values are left out."""
    start = datetime(2026, 12, 23, 10, tzinfo=UTC)
    origin = ChargeOrigin()
    for minute, charge, grid in (
        (0, 2000, 500),  # 0.5 of 2 kW from the grid
        (30, 1000, 3000),  # house imports more than the battery takes
        (60, 1000, -200),  # surplus is left
        (90, 1000, None),  # grid unknown
        (120, 1000, 1000),
        (240, 0, 0),  # gap
    ):
        origin.sample(start + timedelta(minutes=minute), charge, grid)
    assert (origin.charged_kwh, origin.import_kwh) == pytest.approx((2.0, 0.75))
    assert origin.take(2.0) == pytest.approx(0.375)
    assert origin.take(1.0) is None  # nothing measured since


def _outage(t, price, soc, grid_total=None, charged=None, discharged=None, measured=None):
    """Update of a battery with counters; without values they are unavailable."""
    t.update(
        today=DAY,
        charged_total=charged,
        discharged_total=discharged,
        grid_charged_total=grid_total,
        grid_charging_active=False,
        price=price,
        feed_in_price=0.0,
        efficiency=0.81,
        soc=soc,
        capacity_kwh=2.0,
        min_soc=0.0,
        bridge=True,
        measured_charge=measured,
    )


def test_missing_counters_are_bridged_and_settled_once():
    """Cloud offline for days: grid counter and SoC go on, the return books nothing twice."""
    t = SavingsTracker()
    _outage(t, 0.20, 0.0, 50.0, charged=100.0, discharged=80.0)
    grid = 50.0
    for _day in range(5):
        for step in range(1, 11):
            grid += 0.2
            _outage(t, 0.20, step / 10, grid)
        for step in range(9, -1, -1):
            _outage(t, 0.40, step / 10, grid)
    assert t.charged_grid_kwh == pytest.approx(10.0)
    assert t.discharged_kwh == pytest.approx(10.0)
    assert t.savings_grid > 1.0 and t.savings_today == pytest.approx(t.savings_total)
    # Restart during the outage; then the cloud repeats the old total first.
    t = SavingsTracker.from_dict(t.as_dict())
    saved = t.savings_total
    _outage(t, 0.40, 0.0, grid, charged=100.0, discharged=80.0)
    _outage(t, 0.40, 0.0, grid, charged=109.5, discharged=89.5)
    assert t.charged_grid_kwh == pytest.approx(10.0) and t.charged_pv_kwh == 0
    assert t.discharged_kwh == pytest.approx(10.0)
    assert t.savings_total == pytest.approx(saved)
    # From now on the counters count again, nothing is left over from the outage.
    assert (t.ahead_kwh, t.out_ahead_kwh) == (0.0, 0.0)
    assert not t.bridged_charge and not t.bridged_discharge
    _outage(t, 0.20, 0.5, grid + 1, charged=110.5, discharged=89.5)
    assert t.charged_grid_kwh == pytest.approx(11.0)


def test_pv_charged_during_an_outage_is_added_later():
    t = SavingsTracker()
    _outage(t, 0.20, 0.5, 50.0, charged=100.0, discharged=80.0)
    _outage(t, 0.20, 0.7, 50.4)
    _outage(t, 0.20, 0.8, 50.4, charged=100.6, discharged=80.0)
    assert t.charged_grid_kwh == pytest.approx(0.4)
    assert t.charged_pv_kwh == pytest.approx(0.2)


def test_measured_power_replaces_missing_counters():
    """No grid charge counter: the smart plug's power says what was charged."""
    origin = ChargeOrigin()
    start = datetime(2026, 12, 24, 2, tzinfo=UTC)
    origin.sample(start, 1000.0, 600.0)
    origin.sample(start + timedelta(minutes=30), 0.0, 0.0)
    measured = origin.drain()
    assert measured == pytest.approx((0.3, 0.2)) and origin.drain() == (0.0, 0.0)
    t = SavingsTracker()
    _outage(t, 0.20, 0.0, charged=100.0, discharged=80.0)
    _outage(t, 0.20, 0.25, measured=measured)
    assert t.charged_grid_kwh == pytest.approx(0.3)
    assert t.charged_pv_kwh == pytest.approx(0.2)
    _outage(t, 0.20, 0.25, charged=100.55, discharged=80.0)
    assert t.charged_grid_kwh == pytest.approx(0.3)
    assert t.charged_pv_kwh == pytest.approx(0.25)


def test_without_counters_nothing_is_bridged():
    t = SavingsTracker()
    _outage(t, 0.20, 0.5, 50.0)  # never seen a counter: nothing to go on from
    _outage(t, 0.20, 0.2, 51.0)
    assert not t.initialized and t.discharged_kwh == t.charged_grid_kwh == 0

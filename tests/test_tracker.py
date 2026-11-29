"""Savings and efficiency tracking tests."""

from datetime import date

from custom_components.smart_battery_planner.tracker import SavingsTracker

DAY = date(2026, 11, 29)


def _update(t, charged, discharged, price, soc, grid=False):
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

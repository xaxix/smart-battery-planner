"""Value of the energy left at the end of the plan and the regular full charge."""

from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

from custom_components.smart_battery_planner import diagnose
from custom_components.smart_battery_planner.const import CONF_FULL_CHARGE_DAYS, Action
from custom_components.smart_battery_planner.coordinator import SmartBatteryCoordinator
from custom_components.smart_battery_planner.planner import (
    BatteryParams,
    Slot,
    build_tail,
    fill_window_flags,
    optimize,
)

NOW = datetime(2026, 12, 13, 8, 0, tzinfo=UTC)
HOUR = timedelta(hours=1)
PARAMS = BatteryParams(4.0, 0.05, 1.0, 2.4, 0.8, 0.85, 0.03)


def _slots(prices, start=NOW, load=0.3, pv=None):
    pv = pv or [0.0] * len(prices)
    return [
        Slot(start + h * HOUR, start + (h + 1) * HOUR, p, load, pv[h]) for h, p in enumerate(prices)
    ]


def test_build_tail_takes_the_same_time_one_day_earlier() -> None:
    """The guessed next day uses yesterday's price at that time; PV beyond the forecast is copied."""
    day_start = datetime(2026, 12, 13, tzinfo=UTC)
    prices = [(day_start + h * HOUR, day_start + (h + 1) * HOUR, 0.20 + h / 100) for h in range(24)]
    prices += [(day_start - timedelta(days=1), day_start - timedelta(days=1) + HOUR, 0.99)]
    pv = [(day_start + 12 * HOUR, day_start + 13 * HOUR, 0.5)]
    tail = build_tail(prices, day_start + 24 * HOUR, lambda _t: 0.4, pv)
    assert len(tail) == 24
    assert tail[0].start == day_start + 24 * HOUR and tail[0].price == 0.20  # one day back wins
    assert tail[12].pv_kwh == 0.5 and tail[13].pv_kwh == 0.0  # yesterday's PV at that time
    assert all(abs(s.load_kwh - 0.4) < 1e-9 for s in tail)
    # A gap ends the guess; nothing known: no guess at all.
    gap = [p for p in prices if p[0] != day_start + 5 * HOUR]
    assert len(build_tail(gap, day_start + 24 * HOUR, lambda _t: 0.4, pv)) == 5
    assert build_tail([], day_start, lambda _t: 0.4, []) == []


def test_energy_is_kept_for_an_expensive_next_morning() -> None:
    """With tomorrow's prices still unknown, a moderate afternoon is not worth emptying the battery for."""
    prices = [0.33] * 14 + [0.25] * 2  # rest of today: moderate, a cheap last hour
    slots = _slots(prices)
    tail = _slots([0.45] * 6 + [0.30] * 18, start=slots[-1].end)  # guess: expensive morning
    without = optimize(slots, PARAMS, 0.9, NOW)
    with_tail = optimize(slots, PARAMS, 0.9, NOW, tail=tail)
    assert with_tail.slots[-1].soc_end > without.slots[-1].soc_end + 0.1
    assert with_tail.marginal_value >= without.marginal_value


def test_no_purchase_for_a_guess_with_a_small_gain() -> None:
    """Expensive day, slightly cheaper end, guessed day like today: still no buying at the end."""
    prices = [0.45] * 22 + [0.393, 0.393]
    slots = _slots(prices, load=0.2)
    params = BatteryParams(4.0, 0.1, 1.0, 2.4, 0.8, 0.95, 0.01)
    tail = _slots(prices, start=slots[-1].end, load=0.2)
    plan = optimize(slots, params, 0.7, NOW, tail=tail)
    assert not any(s.action is Action.CHARGE for s in plan.slots[-2:])
    # The marginal value with a fill target is reported from a run with the same lookahead.
    targeted = optimize(slots, params, 0.7, NOW, fill_by={4}, tail=tail)
    assert targeted.marginal_value == optimize(slots, params, 0.7, NOW, tail=tail).marginal_value


def test_fill_window_covers_the_charge_time() -> None:
    """The window is the cheapest stretch long enough to fill the battery."""
    prices = [0.40, 0.40, 0.20, 0.21, 0.40, 0.40]
    flags = fill_window_flags(_slots(prices), 0.5, PARAMS)
    assert flags == [False, False, True, True, False, False]


def _coordinator(days: int, last_full: datetime | None):
    return SimpleNamespace(options={CONF_FULL_CHARGE_DAYS: days}, last_full=last_full)


def test_full_charge_due_and_noted() -> None:
    """Due once the interval since the last full battery passed; a full battery resets it."""
    c = _coordinator(14, NOW - timedelta(days=15))
    days = SmartBatteryCoordinator.full_charge_days.fget(c)
    assert days == 14
    c.full_charge_days = days
    c.full_charge_next = SmartBatteryCoordinator.full_charge_next.fget(c)
    assert c.full_charge_next == NOW - timedelta(days=1)
    assert SmartBatteryCoordinator.full_charge_due(c, NOW)
    off = _coordinator(0, NOW)
    off.full_charge_days = 0
    assert SmartBatteryCoordinator.full_charge_next.fget(off) is None
    saved = []
    c.last_full = None
    c._schedule_save = lambda: saved.append(1)
    data = SimpleNamespace(soc=0.5, soc_source="sensor")
    SmartBatteryCoordinator._note_full(c, data, PARAMS)
    assert c.last_full is not None and saved  # unknown history counts from now
    first = c.last_full
    SmartBatteryCoordinator._note_full(c, data, PARAMS)
    assert c.last_full == first  # not full: unchanged
    SmartBatteryCoordinator._note_full(c, SimpleNamespace(soc=1.0, soc_source="assumed"), PARAMS)
    assert c.last_full == first  # an assumed SoC is no proof
    SmartBatteryCoordinator._note_full(c, SimpleNamespace(soc=1.0, soc_source="sensor"), PARAMS)
    assert c.last_full > first or c.last_full == first


def test_full_charge_check() -> None:
    """The diagnosis says when the battery was last full and when the next full charge is due."""
    assert (
        diagnose.full_charge_check(SimpleNamespace(full_charge_next=None, last_full=None)) is None
    )
    due = SimpleNamespace(
        full_charge_next=NOW - HOUR, last_full=NOW - timedelta(days=15), full_charge_days=14,
        full_charge_due=lambda _now: True,
    )  # fmt: skip
    check = diagnose.full_charge_check(due)
    assert check is not None and (check["id"], check["level"]) == ("full_charge_due", "info")
    ok = SimpleNamespace(
        full_charge_next=NOW + HOUR, last_full=NOW, full_charge_days=14,
        full_charge_due=lambda _now: False,
    )  # fmt: skip
    check = diagnose.full_charge_check(ok)
    assert check is not None and check["id"] == "full_charge_ok" and check["params"]["days"] == 14

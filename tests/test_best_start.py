"""Start time of an appliance, optimized together with the battery."""

from datetime import UTC, datetime, timedelta

import pytest

from custom_components.smart_battery_planner.planner import (
    ApplianceRun,
    BatteryParams,
    Slot,
    add_runs,
    best_start,
    optimize,
)

T0 = datetime(2026, 12, 22, 17, 0, tzinfo=UTC)
HOUR = timedelta(hours=1)
EMPTY = BatteryParams(4.0, 0.0, 1.0, 0.0, 0.0, 0.85)  # can neither charge nor discharge
BATTERY = BatteryParams(4.0, 0.0, 1.0, 2.0, 1.0, 0.85, cycle_cost=0.01)


def _slots(prices: list[float], pv: dict[int, float] | None = None) -> list[Slot]:
    return [
        Slot(T0 + i * HOUR, T0 + (i + 1) * HOUR, p, 0.2, (pv or {}).get(i, 0.0))
        for i, p in enumerate(prices)
    ]


def test_runs_are_added_to_the_load() -> None:
    """Energy is spread over the run; the current slot counts with what is left of it."""
    slots = _slots([0.3] * 4)
    run = ApplianceRun(T0 + HOUR / 2, T0 + HOUR * 2.5, 1.0)
    assert [s.load_kwh for s in add_runs(slots, [run], T0)] == pytest.approx([0.45, 0.7, 0.45, 0.2])
    assert add_runs(slots, [], T0) is slots
    # Half of the slot is over: the optimizer halves its load, the run must still count fully.
    now = T0 + HOUR / 2
    assert add_runs(slots, [run], now)[0].load_kwh == pytest.approx(0.2 + 0.25 / 0.5)


def test_cheapest_window_before_the_deadline() -> None:
    prices = [0.40, 0.40, 0.30, 0.30, 0.40, 0.20, 0.20, 0.40]
    slots = _slots(prices)
    free = best_start(slots, EMPTY, 0.0, T0, 2 * HOUR, 1.0, T0 + 20 * HOUR)
    assert free.start == T0 + 5 * HOUR and free.cost == pytest.approx(0.20)
    assert free.cost_now == pytest.approx(0.40)
    limited = best_start(slots, EMPTY, 0.0, T0, 2 * HOUR, 1.0, T0 + 4 * HOUR)
    assert limited.start == T0 + 2 * HOUR and limited.cost == pytest.approx(0.30)
    late = best_start(slots, EMPTY, 0.0, T0, 2 * HOUR, 1.0, T0 - HOUR)
    assert late.start == T0  # deadline already over: right now


def test_equal_cost_starts_early() -> None:
    choice = best_start(_slots([0.3] * 8), EMPTY, 0.0, T0, 2 * HOUR, 1.0, T0 + 9 * HOUR)
    assert choice.start == T0


def test_solar_surplus_beats_a_cheap_night() -> None:
    slots = _slots([0.20, 0.20, 0.30, 0.30, 0.30], pv={3: 1.4})
    choice = best_start(slots, EMPTY, 1.0, T0, HOUR, 1.0, T0 + 9 * HOUR)
    assert choice.start == T0 + 3 * HOUR and choice.cost == pytest.approx(0.0)


def test_battery_is_part_of_the_decision() -> None:
    """The result matches planning house and battery separately for every start."""
    prices = [0.42, 0.44, 0.40, 0.33, 0.24, 0.23, 0.25, 0.31, 0.38, 0.41, 0.36, 0.30]
    slots = _slots(prices, pv={10: 1.5, 11: 0.8})
    now = T0 + timedelta(minutes=20)
    base = optimize(slots, BATTERY, 0.35, now).cost
    costs = {}
    for start in [now, *(s.start for s in slots[1:-1])]:
        run = ApplianceRun(start, start + 2 * HOUR, 1.4)
        if run.end <= slots[-1].end:
            costs[start] = optimize(add_runs(slots, [run], now), BATTERY, 0.35, now).cost - base
    choice = best_start(slots, BATTERY, 0.35, now, 2 * HOUR, 1.4, T0 + 20 * HOUR)
    assert costs[choice.start] <= min(costs.values()) + 0.01
    assert choice.cost == pytest.approx(costs[choice.start], abs=0.01)
    assert choice.cost_now == pytest.approx(costs[now], abs=0.01)


def test_no_start_without_enough_prices() -> None:
    slots = _slots([0.3] * 3)
    assert best_start(slots, EMPTY, 0.0, T0, 4 * HOUR, 1.0, T0 + HOUR) is None
    assert best_start([], EMPTY, 0.0, T0, HOUR, 1.0, T0) is None
    assert best_start(slots, EMPTY, 0.0, T0, timedelta(0), 1.0, T0) is None


def test_follow_up_is_planned_together() -> None:
    """Alone the washer takes the cheap hours; together they are worth more to the dryer."""
    prices = [0.20, 0.40, 0.40, 0.40, 0.30, 0.15, 0.15, 0.40]
    slots = _slots(prices)
    deadline = T0 + 20 * HOUR
    dryer = (2 * HOUR, 2.0)
    alone = best_start(slots, EMPTY, 0.0, T0, HOUR, 0.5, deadline)
    assert alone.start == T0 + 5 * HOUR and alone.follow_up is None
    both = best_start(slots, EMPTY, 0.0, T0, HOUR, 0.5, deadline, follow_up=dryer)
    assert both.start == T0 + 4 * HOUR
    assert both.follow_up == ApplianceRun(T0 + 5 * HOUR, T0 + 7 * HOUR, 2.0)
    assert both.cost == pytest.approx(0.5 * 0.30 + 2.0 * 0.15)
    assert both.cost_now == pytest.approx(0.5 * 0.20 + 2.0 * 0.40)
    # The deadline is about the first appliance only.
    limited = best_start(slots, EMPTY, 0.0, T0, HOUR, 0.5, T0 + 4 * HOUR, follow_up=dryer)
    assert limited.start == T0 + 4 * HOUR


def test_follow_up_beyond_the_known_prices() -> None:
    slots = _slots([0.40, 0.20, 0.40])
    choice = best_start(slots, EMPTY, 0.0, T0, HOUR, 0.5, T0 + 9 * HOUR, follow_up=(4 * HOUR, 2.0))
    assert choice.start == T0 + HOUR and choice.follow_up is None

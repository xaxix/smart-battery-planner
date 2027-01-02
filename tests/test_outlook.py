"""Expected solar surplus, written down every hour."""

from custom_components.smart_battery_planner.advice import KEEP
from custom_components.smart_battery_planner.outlook import HOUR, SurplusLog

START = 500_000 * HOUR


def test_one_value_per_hour_survives_a_restart() -> None:
    log = SurplusLog()
    assert log.due(START + 60)
    log.note(START + 60, 3.456)
    assert not log.due(START + 3599)
    assert log.due(START + HOUR)
    log.note(START + HOUR, 2)
    assert log.hours == {START: 3.46, START + HOUR: 2}

    restored = SurplusLog()
    restored.load(log.as_dict())
    assert restored.hours == log.hours
    assert restored.diagnostics() == {"hours": 2, "latest": [3.46, 2]}


def test_old_values_are_forgotten() -> None:
    log = SurplusLog({START: 1.0})
    log.note(START + KEEP + HOUR, 2.0)
    assert list(log.hours.values()) == [2.0]


def test_unreadable_state_is_left_out() -> None:
    log = SurplusLog()
    for stored in (None, [1], {"x": 1}, {"1": None}):
        log.load(stored)
        assert log.hours == {}

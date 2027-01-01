"""Balance: fixed charging targets and the recorded recommendations."""

from datetime import timedelta

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.smart_battery_planner.advice import DAY, KEEP, AdviceLog
from custom_components.smart_battery_planner.balance import (
    Step,
    month_result,
    night_ranks,
    simulate,
)
from custom_components.smart_battery_planner.batteries import TargetBattery
from custom_components.smart_battery_planner.const import DOMAIN, Action, Mode
from custom_components.smart_battery_planner.planner import BatteryParams
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util

from .test_init import OPTIONS
from .test_soc_estimator import _flat_tibber

PARAMS = BatteryParams(2.0, 0.0, 1.0, 1.0, 1.0, 1.0)
START = dt_util.parse_datetime("2026-12-10T12:00:00-08:00").timestamp()  # noon in the test zone


def _step(hour: float, net: float | None, price: float, hours: float = 1.0, **more) -> Step:
    return Step(START + hour * 3600, hours, net or 0.0, net, price, 0.0, **more)


def _day(net: float = 0.5) -> list[Step]:
    """Noon to noon: cheap at 2 and 3 o'clock, expensive from 7 on."""
    price = {14: 0.10, 15: 0.11}
    return [_step(h, net, price.get(h, 0.40 if h >= 19 else 0.30)) for h in range(24)]


def test_night_and_its_cheapest_hours() -> None:
    nights = night_ranks(_day())
    assert len(nights) == 8  # 22 to 6 o'clock
    assert nights[START + 14 * 3600] == ("2026-12-11", 0.0)
    assert nights[START + 15 * 3600] == ("2026-12-11", 1.0)


def test_fixed_target_charges_at_night_and_keeps_it_until_the_morning() -> None:
    steps = _day()
    (month,) = simulate(steps, PARAMS).values()
    result = month_result(month, PARAMS)
    none = result["cost_none"]
    # 70 %: 1.4 kWh bought at 10 and 11 ct, used from 6 o'clock on (one hour at 30, the rest at 40 ct).
    saved = 0.5 * 0.30 + 0.9 * 0.40 - (1.0 * 0.10 + 0.4 * 0.11)
    assert none - result["cost_fixed_70"] == pytest.approx(saved, abs=0.01)
    assert result["cost_fixed_100"] < result["cost_fixed_70"]

    battery = TargetBattery(PARAMS, 1.8, 0.7)
    assert battery.night_step(0.5, 1.0, ("n", 5.0)) == 0.0  # before charging: like any battery
    battery.night_step(0.5, 1.0, ("n", 0.0))
    assert battery.content == pytest.approx(1.4)  # supplies down to the target, not below
    assert battery.night_step(0.5, 1.0, ("n", 6.0)) == 0.5


def test_all_batteries_are_treated_the_same() -> None:
    """Losses, wear, limits and the energy left count alike: same actions, same cost."""
    worn = BatteryParams(2.0, 0.1, 0.9, 0.5, 0.4, 0.8, cycle_cost=0.05, standby_kw=0.01)
    by_day = [_step(h, -0.6 if h < 4 else 0.7, 0.30) for h in range(8)]
    log = AdviceLog([(int(START), "discharge", 1.0)])
    (month,) = simulate(by_day, worn, log=log).values()
    result = month_result(month, worn)
    assert result["cost_simple"] == result["cost_fixed_70"] == result["cost_fixed_100"]
    assert result["advice"]["cost"] == pytest.approx(result["cost_simple"], abs=0.01)
    assert result["advice"]["none"] == result["cost_none"]


def test_hours_without_readings_are_left_out_everywhere() -> None:
    steps = _day()
    gaps = [*steps[:5], _step(5, None, 9.0), *steps[6:]]
    log = AdviceLog([(int(START), "hold", 1.0)])
    (month,) = simulate(gaps, PARAMS, log=log).values()
    result = month_result(month, PARAMS)
    assert result["hours"] == result["advice"]["hours"] == 23
    assert max(result[k] for k in result if k.startswith("cost_")) < 9


def test_recommendations_are_replayed_as_they_were_made() -> None:
    log = AdviceLog()
    assert not log.note(START - 7200, None)  # the planner controls: nothing to write down
    log.note(START, Action.HOLD)
    log.note(START + 14 * 3600, Action.CHARGE, 0.52)
    log.note(START + 15.5 * 3600, Action.DISCHARGE)
    # Nobody foresaw that hour 23 would be very expensive: knowing it now changes nothing.
    steps = _day()
    (month,) = simulate(steps, PARAMS, log=log).values()
    advice = month_result(month, PARAMS)["advice"]
    bought, used = 1.0 * 0.10, 0.25 * 0.11 + 0.75 * 0.30
    assert advice["none"] - advice["cost"] == pytest.approx(used - bought, abs=0.01)
    assert advice["actual"] == advice["none"]  # the real battery did nothing

    # From then on the planner controls again: those hours do not count.
    log.note(START + 20 * 3600, None)
    (month,) = simulate(steps, PARAMS, log=log).values()
    assert month_result(month, PARAMS)["advice"]["hours"] == 20
    assert "advice" not in month_result(next(iter(simulate(steps, PARAMS).values())), PARAMS)


def test_log_keeps_changes_only_and_two_months() -> None:
    log = AdviceLog()
    assert log.note(0, Action.HOLD) and not log.note(60, Action.HOLD, 0.4)
    assert log.note(120, Action.CHARGE, 0.81) and not log.note(180, Action.CHARGE, 0.79)
    spans = log.spans(60, 1 / 30)
    assert spans and [(a.action, a.target) for a in spans] == [
        (Action.HOLD, 1.0),
        (Action.CHARGE, 0.8),
    ]
    assert log.spans(-60, 1) is None
    log.note(KEEP + DAY, Action.DISCHARGE)
    assert [e[1] for e in log.entries] == ["charge", "discharge"]

    copy = AdviceLog()
    copy.months["2026-11"] = {"hours": 5.0}
    copy.entries = log.entries
    again = AdviceLog()
    again.load(copy.as_dict())
    assert again == copy and AdviceLog().as_dict() is None
    for broken in (None, {}, {"entries": [1], "months": {}}, {"entries": [], "months": 3}):
        again.load(broken)
    assert again == copy


def test_result_of_a_month_survives_a_new_calculation() -> None:
    """The recommendations are only kept for two months, their result for good."""
    log = AdviceLog(months={"2026-10": {"hours": 500.0, "cost": 1.0}})
    rows = [{"month": "2026-10", "advice": {"hours": 20.0}}, {"month": "2026-11"}]
    log.merge(rows)
    assert rows[0]["advice"] == {"hours": 500.0, "cost": 1.0} and "advice" not in rows[1]
    log.merge([{"month": "2026-11", "advice": {"hours": 3.0}}])
    assert set(log.months) == {"2026-10", "2026-11"}


async def test_planner_writes_recommendations_down(hass: HomeAssistant) -> None:
    _flat_tibber(hass, lambda i: 0.30)
    hass.states.async_set("sensor.battery_soc", "50", {"unit_of_measurement": "%"})
    entry = MockConfigEntry(domain=DOMAIN, title="B", options=OPTIONS, unique_id="x")
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    coordinator = entry.runtime_data
    assert coordinator.advice.entries == []
    await coordinator.async_set_mode(Mode.RECOMMEND)
    now = dt_util.utcnow()
    spans = coordinator.advice.spans(now.timestamp() + 60, 1)
    assert spans and spans[0].action is coordinator.data.action
    assert coordinator._serialize()["advice"]["entries"]
    await coordinator.async_set_mode(Mode.AUTO)
    assert coordinator.advice.spans((now + timedelta(hours=1)).timestamp(), 1) is None

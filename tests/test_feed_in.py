"""Feed-in compensation that changes during the day."""

from datetime import UTC, datetime, timedelta

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.smart_battery_planner import balance, diagnose, feed_in
from custom_components.smart_battery_planner.const import DOMAIN, Action
from custom_components.smart_battery_planner.feed_in import FeedIn
from custom_components.smart_battery_planner.planner import BatteryParams, Slot, optimize
from custom_components.smart_battery_planner.timeline import block_reason
from custom_components.smart_battery_planner.tracker import SavingsTracker, project_stored_cost
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util

from .test_init import OPTIONS
from .test_soc_estimator import _flat_tibber

NOW = datetime(2026, 6, 1, 6, 0, tzinfo=UTC)
HOUR = timedelta(hours=1)
PARAMS = BatteryParams(5.0, 0.1, 1.0, 2.0, 2.0, 1.0, feed_in_price=0.08, steers_pv=True)
SENSOR = {"feed_in_source": "sensor", "feed_in_entity": "sensor.feed_in"}


def _slots(rates: list[float | None], price: float = 0.30) -> list[Slot]:
    """Two sunny hours per rate, then a dark evening."""
    sunny = [
        Slot(NOW + i * HOUR, NOW + (i + 1) * HOUR, price, 0.0, 2.0, feed_in=rate)
        for i, rate in enumerate(rates)
    ]
    start = sunny[-1].end
    dark = [Slot(start + i * HOUR, start + (i + 1) * HOUR, price, 1.0, 0.0) for i in range(5)]
    return sunny + dark


def test_feeds_in_while_it_pays_and_stores_later() -> None:
    rates = [0.25, 0.25, 0.02, 0.02, 0.02]
    plan = optimize(_slots(rates), PARAMS, 0.1, NOW)
    assert [s.action for s in plan.slots[:2]] == [Action.FEED_IN] * 2
    assert all(s.action is not Action.FEED_IN for s in plan.slots[2:])
    assert plan.slots[1].soc_end == pytest.approx(0.1) and plan.slots[4].soc_end > 0.9
    assert plan.slots[0].grid_export_kwh == pytest.approx(2.0)

    # The other way round, or with the fixed amount, the battery is filled at once.
    for other in ([0.02, 0.02, 0.25, 0.25, 0.25], [None] * 5):
        plan = optimize(_slots(other), PARAMS, 0.1, NOW)
        assert plan.slots[1].soc_end > 0.8
        assert all(s.action is not Action.FEED_IN for s in plan.slots)


def test_no_detour_without_a_gain_or_without_control() -> None:
    nearly = [0.085, 0.085, 0.08, 0.08, 0.08]  # less than the margin
    assert all(
        s.action is not Action.FEED_IN for s in optimize(_slots(nearly), PARAMS, 0.1, NOW).slots
    )
    fixed = BatteryParams(5.0, 0.1, 1.0, 2.0, 2.0, 1.0, feed_in_price=0.08)
    plan = optimize(_slots([0.25, 0.25, 0.02, 0.02, 0.02]), fixed, 0.1, NOW)
    assert all(s.action is not Action.FEED_IN for s in plan.slots)
    # Too little sun later: the evening needs the energy, so nothing is given away.
    short = optimize(_slots([0.25, 0.25]), PARAMS, 0.1, NOW)
    assert all(s.action is not Action.FEED_IN for s in short.slots)


def test_what_the_inverter_cannot_take_still_charges() -> None:
    slots = _slots([0.25, 0.02, 0.02, 0.02])
    slots[0] = Slot(NOW, NOW + HOUR, 0.30, 0.0, 3.0, feed_in=0.25)
    plan = optimize(slots, PARAMS, 0.1, NOW)
    assert plan.slots[0].action is Action.FEED_IN
    assert plan.slots[0].battery_in_kwh == pytest.approx(1.0)
    assert plan.slots[0].grid_export_kwh == pytest.approx(2.0)
    reason = block_reason(plan.slots, 0, 1, PARAMS, None, None)
    assert reason == {"id": "feed_in_pays"}


def test_stored_cost_uses_the_compensation_of_the_slot() -> None:
    slots = optimize(_slots([0.02, 0.25, 0.25]), PARAMS, 0.1, NOW).slots
    values = project_stored_cost(
        SavingsTracker(), slots[:1], feed_in_price=0.08, efficiency=1.0, min_soc=0.1
    )
    assert values[-1] == pytest.approx(0.02)


def test_unknown_hours() -> None:
    """The day before, then the mean, then what the sensor shows."""
    series = [(NOW, NOW + HOUR, 0.10), (NOW + HOUR, NOW + 2 * HOUR, 0.20)]
    known = FeedIn(series, 0.5)
    assert known.at(NOW + timedelta(days=1, hours=1)) == 0.20
    assert known.at(NOW + 5 * HOUR) == pytest.approx(0.15)
    assert known.now(NOW) == 0.10 and known.now(NOW + 5 * HOUR) == 0.5
    assert known.until == NOW + 2 * HOUR
    assert FeedIn([], 0.07).at(NOW) == 0.07
    assert FeedIn().at(NOW) is None and FeedIn().now(NOW) is None and FeedIn().until is None


def _prices(hass: HomeAssistant, day: datetime, value: float) -> None:
    rows = [
        {
            "from": (day + i * HOUR).isoformat(),
            "till": (day + (i + 1) * HOUR).isoformat(),
            "price": value,
        }
        for i in range(24)
    ]
    hass.states.async_set(
        "sensor.feed_in", str(value), {"prices": rows, "unit_of_measurement": "ct/kWh"}
    )


async def test_reading_the_sensor(hass: HomeAssistant) -> None:
    assert feed_in.read(hass, {"feed_in_source": "fixed"}, None, NOW) is None
    assert feed_in.read(hass, {"feed_in_source": "sensor"}, None, NOW) is None
    assert feed_in.read(hass, SENSOR, None, NOW) == FeedIn()  # not there yet
    day = NOW.replace(hour=0)
    _prices(hass, day, 10)
    first = feed_in.read(hass, SENSOR, None, NOW)
    assert first and len(first.series) == 24 and first.at(NOW) == pytest.approx(0.10)
    _prices(hass, day + timedelta(days=1), 20)
    second = feed_in.read(hass, SENSOR, first, NOW + timedelta(days=1))
    assert second and len(second.series) == 48  # yesterday stays known
    hass.states.async_set("sensor.feed_in", "unavailable")
    away = feed_in.read(hass, SENSOR, second, NOW + timedelta(days=1))
    assert away and away.series == second.series and away.state is None


def test_balance_uses_the_compensation_of_the_time() -> None:
    src = balance.Sources(
        grid=[("g", 1.0)], output=["o"], charge=["c"], pv=[], price="p", soc=None, feed_in="f"
    )
    values = {"g": -1.0, "o": 0.0, "c": 0.0, "p": 0.30}
    paid = balance.make_step(0.0, 1.0, values | {"f": 0.20}, src)
    fixed = balance.make_step(3600.0, 1.0, values, src)  # before the sensor existed
    assert paid and fixed and paid.feed_in == 0.20 and fixed.feed_in is None
    (month,) = balance.simulate([paid, fixed], PARAMS).values()
    assert month.cost_actual == pytest.approx(-0.20 - 0.08)
    assert "f" in src.ids and "f" not in src.powers
    without = balance.Sources([("g", 1.0)], ["o"], ["c"], [], "p", None)
    assert balance.cache_key(PARAMS, src) != balance.cache_key(PARAMS, without)


async def _setup(hass: HomeAssistant, options: dict) -> MockConfigEntry:
    _flat_tibber(hass, lambda i: 0.30)
    hass.states.async_set("sensor.battery_soc", "50", {"unit_of_measurement": "%"})
    hass.states.async_set("sensor.pv", "0", {"unit_of_measurement": "W"})
    hass.states.async_set("number.output_power", "0", {"min": 0, "max": 2000, "step": 1})
    entry = MockConfigEntry(domain=DOMAIN, title="B", options=OPTIONS | options, unique_id="x")
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def test_sensor_diagnosis_and_card(hass: HomeAssistant) -> None:
    """The planner's own sensor records the amount; without a changing one it is gone."""
    _prices(hass, dt_util.start_of_local_day(), 12)
    entry = await _setup(hass, {**SENSOR, "pv_production_entity": ["sensor.pv"]})
    coordinator = entry.runtime_data

    def own() -> str | None:
        unique_id = f"{entry.entry_id}_current_feed_in"
        return er.async_get(hass).async_get_entity_id("sensor", DOMAIN, unique_id)

    assert own() and hass.states.get(own()).state == "0.12"
    assert coordinator.battery_params().steers_pv
    fc = hass.states.get("sensor.b_action").attributes["forecast"]
    assert len(fc["fi"]) == len(fc["t"]) and set(fc["fi"]) == {0.12}

    def check() -> str:
        found = diagnose.feed_in_check(coordinator)
        assert found is not None
        return found["id"]

    assert check() == "feed_in_ok"
    coordinator.pv_route = type(coordinator.pv_route)((), False)
    assert check() == "feed_in_stored_first"
    coordinator.feed_in = FeedIn([], 0.1)
    assert check() == "feed_in_now_only"
    coordinator.feed_in = FeedIn()
    assert check() == "feed_in_missing" and coordinator.feed_in_price(dt_util.utcnow()) == 0

    options = {k: v for k, v in entry.options.items() if k not in SENSOR} | {"feed_in_price": 8}
    hass.config_entries.async_update_entry(entry, options=options)
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert own() is None and diagnose.feed_in_check(entry.runtime_data) is None
    assert hass.states.get("sensor.b_action").attributes["forecast"]["fi"] == 0.08
    assert not entry.runtime_data.battery_params().steers_pv

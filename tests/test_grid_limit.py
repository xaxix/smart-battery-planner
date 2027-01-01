"""Limit of the grid import: how fast the battery may charge."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
import json
from pathlib import Path
import re

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_mock_service
import yaml

from custom_components.smart_battery_planner import DOMAIN, diagnose, grid_limit, system_form
from custom_components.smart_battery_planner.const import BatteryPhase, Mode
from custom_components.smart_battery_planner.grid_limit import (
    MARGIN_W,
    GridLimiter,
    Limits,
    LimitState,
    Reading,
    Wanted,
    allowed_w,
    free_w,
    limits_from,
)
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.helpers import entity_registry as er
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util

from .test_init import OPTIONS, _flat_tibber

T0 = datetime(2026, 12, 2, tzinfo=UTC)
TOTAL = Limits(total_w=7000)
WANTED = Wanted(2000, adjustable=True)
SWITCHED = Wanted(1000, adjustable=False)


def _at(seconds: float) -> datetime:
    return T0 + timedelta(seconds=seconds)


def test_settings() -> None:
    assert not limits_from({}).active and not limits_from({"max_grid_import": 0}).active
    assert limits_from({"max_grid_import": 7}) == TOTAL
    # A limit per phase without the sensors of the phases has no effect.
    assert not limits_from({"max_phase_import": 4.6}).active
    options = {"max_phase_import": 4.6, "phase_power_entities": ["a", "b", "c"]}
    assert limits_from(options).phase_w == pytest.approx(4600)
    assert limits_from(options).phase is BatteryPhase.UNKNOWN
    assert Limits(7000, 2000, BatteryPhase.ALL).most_w() == 6000
    assert Limits(5000, 2000, BatteryPhase.ALL).most_w() == 5000
    assert Limits(None, 2000, BatteryPhase.L1).most_w() == 2000


def test_battery_power_is_counted() -> None:
    """6.8 kW import with 1.1 kW from the battery means 7.9 kW once the battery stops."""
    assert allowed_w(TOTAL, Reading(6800, supplying=1100)) == pytest.approx(-900)
    # Its own charging is not the home: 4 kW import with 1.5 kW charging leaves 4.5 kW.
    assert allowed_w(TOTAL, Reading(4000, charging=1500)) == pytest.approx(4500)
    assert allowed_w(TOTAL, Reading(None)) is None


@pytest.mark.parametrize(
    ("phase", "expected"),
    [
        (BatteryPhase.L1, 1000),  # its phase
        (BatteryPhase.L2, 3500),  # total headroom is smaller than 4600 - 500
        (BatteryPhase.ALL, 3000),  # 3 x lowest phase
        (BatteryPhase.UNKNOWN, 1000),  # the strictest
    ],
)
def test_phases(phase: BatteryPhase, expected: float) -> None:
    limits = Limits(8000, 4600, phase)
    reading = Reading(4500, (3600, 500, 400))
    assert allowed_w(limits, reading) == pytest.approx(expected)


def test_missing_phase() -> None:
    reading = Reading(1000, (500, None, 400))
    assert allowed_w(Limits(None, 4600, BatteryPhase.L1), reading) == pytest.approx(4100)
    assert allowed_w(Limits(None, 4600, BatteryPhase.L2), reading) is None
    assert allowed_w(Limits(None, 4600, BatteryPhase.ALL), reading) is None
    assert allowed_w(Limits(None, 4600), Reading(1000)) is None


def test_slows_down_at_once_and_speeds_up_later() -> None:
    limiter = GridLimiter(TOTAL)
    assert limiter.update(_at(0), Reading(1000), WANTED) == 2000
    assert limiter.state is LimitState.FREE
    # The car starts: 6 kW house and 2 kW battery.
    slowed = limiter.update(_at(10), Reading(8000, charging=2000), WANTED)
    assert slowed == 1000 - MARGIN_W and limiter.state is LimitState.SLOWED
    # The same reading again (nothing has arrived yet) does not slow down further.
    assert limiter.update(_at(11), Reading(8000, charging=2000), WANTED) == slowed
    # The meter is ahead of the plug: looks like more room, but only for a moment.
    assert limiter.update(_at(15), Reading(6900, charging=2000), WANTED) == slowed
    assert limiter.update(_at(20), Reading(6900, charging=900), WANTED) == slowed
    # The car is done.
    assert limiter.update(_at(100), Reading(1400, charging=900), WANTED) == slowed
    assert limiter.update(_at(130), Reading(1400, charging=900), WANTED) == slowed
    assert limiter.update(_at(161), Reading(1400, charging=900), WANTED) == 2000
    assert limiter.state is LimitState.FREE
    limiter.reset()
    assert limiter.power is None


def test_steady_load_does_not_swing() -> None:
    """House at 5.8 kW: the power settles and stays, whatever the plug reports late."""
    limiter = GridLimiter(TOTAL)
    power = limiter.update(_at(0), Reading(5800), WANTED)
    history = [power]
    real = plug = 0.0
    for second in range(5, 3600, 5):
        plug, real = real, power  # the plug is one step behind the meter
        reading = Reading(5800 + real + (second % 3) * 10, charging=plug)
        power = limiter.update(_at(second), reading, WANTED)
        history.append(power)
        assert reading.grid is not None and reading.grid <= 7000
    assert len(set(history)) <= 2


def test_switched_battery_does_not_click() -> None:
    """Full power or nothing: paused at once, back only after five quiet minutes."""
    limiter = GridLimiter(TOTAL)
    assert limiter.update(_at(0), Reading(5000), SWITCHED) == 1000
    assert limiter.update(_at(30), Reading(7050, charging=1000), SWITCHED) == 0
    assert limiter.state is LimitState.PAUSED
    switched = 0
    for minute in range(1, 61):  # around the limit: a kettle every four minutes
        house = 6300 if minute % 4 == 0 else 5500
        before = limiter.power
        limiter.update(_at(30 + 60 * minute), Reading(house), SWITCHED)
        switched += before != limiter.power
    assert switched == 0
    for minute in range(61, 68):
        limiter.update(_at(30 + 60 * minute), Reading(5500), SWITCHED)
    assert limiter.power == 1000


def test_house_alone_above_the_limit() -> None:
    limiter = GridLimiter(TOTAL)
    assert limiter.update(_at(0), Reading(7500), WANTED) == 0
    # Slower than the device can: pause.
    weak = Wanted(2000, adjustable=True, minimum=600)
    limiter.reset()
    assert limiter.update(_at(0), Reading(6500), weak) == 0
    assert limiter.update(_at(400), Reading(6200), weak) == 0
    assert limiter.update(_at(701), Reading(6200), weak) == 700


def test_without_a_reading() -> None:
    """A short gap is bridged; then charging pauses until the meter is back."""
    limiter = GridLimiter(TOTAL)
    assert limiter.update(_at(0), Reading(None), WANTED) == 0  # never starts blindly
    assert limiter.state is LimitState.NO_VALUE
    limiter.reset()
    assert limiter.update(_at(0), Reading(1000), WANTED) == 2000
    assert limiter.update(_at(60), Reading(None), WANTED) == 2000
    assert limiter.update(_at(200), Reading(None), WANTED) == 0
    assert limiter.update(_at(230), Reading(1000), WANTED) == 0
    assert limiter.state is LimitState.PAUSED
    assert limiter.update(_at(531), Reading(1000), WANTED) == 2000


def test_three_phases_stay_below_every_limit() -> None:
    limits = Limits(12000, 4600, BatteryPhase.ALL)
    limiter = GridLimiter(limits)
    wanted = Wanted(6000, adjustable=True)
    house = (4000.0, 1000.0, 1000.0)
    power = limiter.update(_at(0), Reading(sum(house), house), wanted)
    assert power == 3 * 600 - MARGIN_W
    phases = tuple(p + power / 3 for p in house)
    assert max(phases) <= 4600 and sum(phases) <= 12000
    assert limiter.update(_at(5), Reading(sum(phases), phases, power), wanted) == power


def test_two_batteries_share_the_room() -> None:
    """Each takes its part, so both together stay below the limit and settle."""
    limiters = [GridLimiter(TOTAL, share=0.5) for _ in range(2)]
    powers = [0.0, 0.0]
    changes = 0
    for second in range(0, 1800, 10):
        reading = Reading(4000 + sum(powers))
        assert reading.grid is not None and reading.grid <= 7000
        new = [
            limiter.update(_at(second), Reading(reading.grid, charging=power), WANTED)
            for limiter, power in zip(limiters, powers, strict=True)
        ]
        changes += new != powers
        powers = new
    assert 2500 < sum(powers) <= 3000 and changes < 12


# --- with Home Assistant -------------------------------------------------------------

LIMITED = OPTIONS | {
    "grid_power_entity": "sensor.grid",
    "battery_ac_charge_power_entity": ["sensor.plug"],
    "charge_power_number": "number.charge_power",
    "max_charge_power": 2000,
    "max_grid_import": 7.0,
}


def _power(hass: HomeAssistant, name: str, watts: float | str) -> None:
    hass.states.async_set(f"sensor.{name}", str(watts), {"unit_of_measurement": "W"})


async def _charging(
    hass: HomeAssistant, options: dict
) -> tuple[MockConfigEntry, list[ServiceCall]]:
    """An entry that charges right now; services change the states."""
    calls: list[ServiceCall] = []

    async def act(call: ServiceCall) -> None:
        calls.append(call)
        entity_id = call.data["entity_id"]
        value = {"turn_on": "on", "turn_off": "off"}.get(call.service, call.data.get("value"))
        hass.states.async_set(entity_id, str(value), hass.states.get(entity_id).attributes)

    for domain, services in {"switch": ("turn_on", "turn_off"), "number": ("set_value",)}.items():
        for service in services:
            hass.services.async_register(domain, service, act)
    _flat_tibber(hass, lambda i: 0.30)
    hass.states.async_set("sensor.battery_soc", "50", {"unit_of_measurement": "%"})
    hass.states.async_set("switch.ac_charging", "off")
    for number in ("charge_power", "output_power"):
        hass.states.async_set(f"number.{number}", "0", {"min": 0, "max": 2000, "step": 1})
    _power(hass, "grid", 1000)
    _power(hass, "plug", 0)
    entry = MockConfigEntry(domain=DOMAIN, title="B", options=options, unique_id="x")
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    await entry.runtime_data.async_set_mode(Mode.FORCE_CHARGE)
    await hass.async_block_till_done()
    return entry, calls


def _state(hass: HomeAssistant, entity_id: str) -> str:
    state = hass.states.get(entity_id)
    assert state is not None
    return state.state


async def test_charging_follows_the_meter(hass: HomeAssistant, freezer) -> None:
    """The meter alone slows charging down, pauses it and lets it go on."""
    entry, calls = await _charging(hass, LIMITED)
    coordinator = entry.runtime_data
    assert _state(hass, "switch.ac_charging") == "on"
    assert float(_state(hass, "number.charge_power")) == 2000
    check = diagnose.limit_check(coordinator)
    assert check is not None and check["id"] == "limit_ok" and check["params"]["free"] == 6000

    _power(hass, "plug", 2000)
    _power(hass, "grid", 8000)
    await hass.async_block_till_done()
    assert float(_state(hass, "number.charge_power")) == 900
    assert (check := diagnose.limit_check(coordinator)) and check["id"] == "limit_slowed"
    assert check["params"]["watts"] == 900

    _power(hass, "plug", 900)
    _power(hass, "grid", 9000)
    await hass.async_block_till_done()
    assert _state(hass, "switch.ac_charging") == "off"
    assert coordinator.data.action.value == "hold"
    assert _state(hass, "sensor.b_action") == "hold"
    assert (check := diagnose.limit_check(coordinator)) and check["id"] == "limit_paused"

    _power(hass, "plug", 0)
    _power(hass, "grid", 1000)
    await hass.async_block_till_done()
    count = len(calls)
    freezer.tick(timedelta(minutes=4))
    _power(hass, "grid", 1010)
    await hass.async_block_till_done()
    assert len(calls) == count and _state(hass, "switch.ac_charging") == "off"
    freezer.tick(timedelta(minutes=2))
    _power(hass, "grid", 1000)
    await hass.async_block_till_done()
    assert _state(hass, "switch.ac_charging") == "on"
    assert float(_state(hass, "number.charge_power")) == 2000

    # The meter fails: charging goes on for a moment, then pauses.
    _power(hass, "grid", "unavailable")
    await hass.async_block_till_done()
    assert _state(hass, "switch.ac_charging") == "on"
    freezer.tick(timedelta(minutes=3))
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert _state(hass, "switch.ac_charging") == "off"
    assert (check := diagnose.limit_check(coordinator)) and check["id"] == "limit_no_value"

    # Not charging any more: the limit is out of the game.
    await coordinator.async_set_mode(Mode.SELF_CONSUMPTION)
    await hass.async_block_till_done()
    assert coordinator.limiter.power is None and coordinator.controller.charge_cap_w is None
    count = len(calls)
    _power(hass, "grid", 9000)
    await hass.async_block_till_done()
    assert not [c for c in calls[count:] if c.data["entity_id"] != "number.output_power"]


async def test_without_a_limit_nothing_changes(hass: HomeAssistant) -> None:
    options = {k: v for k, v in LIMITED.items() if k != "max_grid_import"}
    entry, _calls = await _charging(hass, options)
    coordinator = entry.runtime_data
    assert coordinator.limiter is None and coordinator.battery_params().max_import_kw is None
    assert diagnose.limit_check(coordinator) is None
    _power(hass, "grid", 20000)
    await hass.async_block_till_done()
    assert _state(hass, "switch.ac_charging") == "on"
    assert float(_state(hass, "number.charge_power")) == 2000


def test_free_power_below_the_limit() -> None:
    """What a car may still draw, with and without the charging power of the battery."""
    limits = Limits(7000, 4000, BatteryPhase.ALL)
    reading = Reading(6000, (3500, 1500, 1000), 1800)
    assert free_w(limits, reading) == (1000, (500, 2500, 3000))
    assert free_w(limits, reading, 1800) == (2800, (1100, 3100, 3600))
    one = Limits(None, 4000, BatteryPhase.L2)
    assert free_w(one, reading, 1800) == (None, (500, 4300, 3000))
    unknown = Limits(None, 4000, BatteryPhase.UNKNOWN)  # do not promise power on a wrong phase
    assert free_w(unknown, reading, 1800) == (None, (500, 2500, 3000))
    assert free_w(limits, Reading(8000, (None, 4500, 0))) == (-1000, (None, -500, 4000))
    assert free_w(limits, Reading(None)) == (None, ())


async def test_free_power_sensor(hass: HomeAssistant) -> None:
    """Follows the meter at once; the battery makes room only for its own charging."""
    phases = ["sensor.l1", "sensor.l2", "sensor.l3"]
    for name in ("l1", "l2", "l3"):
        _power(hass, name, 500)
    options = LIMITED | {"phase_power_entities": phases, "max_phase_import": 4.6}
    entry, _calls = await _charging(hass, options | {"battery_phase": "l1"})

    def free(key: str = "free_power") -> tuple[str, int | None]:
        entity_id = er.async_get(hass).async_get_entity_id(
            "sensor", DOMAIN, f"{entry.entry_id}_{key}"
        )
        state = hass.states.get(entity_id)
        return state.state, state.attributes["battery_first"]

    _power(hass, "plug", 2000)
    _power(hass, "grid", 5000)
    _power(hass, "l1", 3000)
    await hass.async_block_till_done()
    assert free() == ("4000", 2000)
    assert free("free_power_l1") == ("3600", 1600)
    assert free("free_power_l2") == ("4100", 4100)
    _power(hass, "grid", "unavailable")
    await hass.async_block_till_done()
    assert free() == ("unknown", None)

    # Solar power the battery stores by itself is not given up, nor anything without control.
    _power(hass, "grid", 5000)
    await entry.runtime_data.async_set_mode(Mode.SELF_CONSUMPTION)
    await hass.async_block_till_done()
    assert free() == ("2000", 2000)

    # Without the limit per phase its sensors disappear.
    hass.config_entries.async_update_entry(entry, options=LIMITED)
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert free()[1] == 2000
    registry = er.async_get(hass)
    assert not registry.async_get_entity_id("sensor", DOMAIN, f"{entry.entry_id}_free_power_l1")


async def test_battery_that_supplies_and_no_plug(hass: HomeAssistant, freezer) -> None:
    """The output ends when charging starts; without a plug the last command counts."""
    options = {k: v for k, v in LIMITED.items() if k != "battery_ac_charge_power_entity"}
    entry, _calls = await _charging(
        hass, options | {"pv_power_entity": ["sensor.inverter"], "max_phase_import": 3}
    )
    coordinator = entry.runtime_data
    params = coordinator.battery_params()
    assert params.max_import_kw == 7.0 and params.max_charge_kw == 2.0
    assert coordinator.grid_reading(dt_util.utcnow()).charging == 0  # just started
    freezer.tick(timedelta(seconds=30))
    assert coordinator.grid_reading(dt_util.utcnow()).charging == 2000
    await coordinator.async_set_mode(Mode.HOLD)
    await hass.async_block_till_done()
    _power(hass, "inverter", 1100)
    _power(hass, "grid", 6800)
    reading = coordinator.grid_reading(dt_util.utcnow())
    assert (reading.charging, reading.supplying) == (0, 1100)
    await coordinator.async_set_mode(Mode.FORCE_CHARGE)
    await hass.async_block_till_done()
    assert _state(hass, "switch.ac_charging") == "off"


def test_form_checks(hass: HomeAssistant) -> None:
    def errors(**data: object) -> dict[str, str]:
        return system_form._grid_limit(hass, data)

    three = ["sensor.a", "sensor.b", "sensor.c"]
    assert not errors() and not errors(max_grid_import=7)
    assert not errors(phase_power_entities=three, max_phase_import=4.6)
    codes = {
        **errors(max_phase_import=4.6),
        **errors(phase_power_entities=three),
    }
    assert codes == {
        "phase_power_entities": "three_phases",
        "max_phase_import": "phase_limit_missing",
    }
    assert errors(phase_power_entities=["sensor.a"] * 3, max_phase_import=4)
    hass.states.async_set("sensor.a", "1", {"unit_of_measurement": "A"})
    assert errors(phase_power_entities=three, max_phase_import=4) == {
        "phase_power_entities": "unit_power"
    }
    folder = Path(grid_limit.__file__).parent / "translations"
    for language in ("de", "en"):
        texts = json.loads((folder / f"{language}.json").read_text(encoding="utf-8"))
        known = texts["config_subentries"]["meter"]["error"]
        assert {*codes.values(), "unit_power"} <= set(known)
        assert set(texts["selector"]["battery_phase"]["options"]) == set(BatteryPhase)


# Limits used (phases, sensors per phase, battery first) -> free watts, amperes now, next.
ONE = (1, 0, False)
WITH_PHASE = (1, 1, False)
THREE = (3, 3, False)
CAR_CASES = [
    (ONE, ["2000"], "8", 9),  # much room: one ampere more
    (ONE, ["500"], "8", None),  # less than one ampere above the reserve: stays
    (ONE, ["100"], "8", 7),  # the reserve is used up
    (ONE, ["-500"], "12", 8),
    (ONE, ["-5000"], "12", 6),
    (ONE, ["3000"], "16", None),
    (ONE, ["unavailable"], "12", 6),
    (WITH_PHASE, ["100", "4000"], "6", None),  # tight for the whole home only
    (WITH_PHASE, ["4000", "100"], "6", None),  # tight on the phase only
    (WITH_PHASE, ["4000", "4000"], "6", 7),
    (WITH_PHASE, ["4000", "unknown"], "12", 6),
    (THREE, ["9000", "100", "4000", "4000"], "6", None),
    (THREE, ["900", "4000", "4000", "4000"], "6", None),  # 200 W for each phase
    (THREE, ["1000", "4000", "4000", "4000"], "6", 7),
    ((3, 3, None), ["", "4000", "4000", "4000"], "6", 7),  # only limits per phase
    ((1, 0, True), ["5000"], "6", None),  # the battery needs it
]


@pytest.mark.parametrize("language", ["de", "en"])
async def test_example_automation_charges_the_car(hass: HomeAssistant, language: str) -> None:
    """The example of the guide: slowly up, at once down, never beyond the tightest limit."""
    guide = (Path(__file__).parent.parent / "docs" / language / "entities.md").read_text("utf-8")
    (example,) = [b for b in re.findall(r"```yaml\n(.*?)```", guide, re.S) if "230" in b]
    names = list(yaml.safe_load(example)["variables"])[:7]
    current, phases, _highest, _reserve, total, per_phase, battery_first = names
    calls = async_mock_service(hass, "number", "set_value")
    configs = []
    for index, ((count, extra, first), free, now, _expected) in enumerate(CAR_CASES):
        config = yaml.safe_load(example)
        config["id"] = config["alias"] = f"case_{index}"
        config["triggers"] = []  # started below; its own clock would now and then add a run
        sensors = [f"sensor.free_{index}_{i}" for i in range(extra + 1)]
        config["variables"] |= {
            current: f"number.car_{index}",
            phases: count,
            total: "" if first is None else sensors[0],
            per_phase: sensors[1:],
            battery_first: bool(first),
        }
        for sensor, value in zip(sensors, free, strict=True):
            hass.states.async_set(sensor, value, {"battery_first": 0})
        hass.states.async_set(f"number.car_{index}", now)
        configs.append(config)
    assert await async_setup_component(hass, "automation", {"automation": configs})
    target = {"entity_id": "all", "skip_condition": False}
    await hass.services.async_call("automation", "trigger", target, blocking=True)
    await hass.async_block_till_done()
    result = {c.data["entity_id"][0]: c.data["value"] for c in calls}
    assert result == {
        f"number.car_{index}": case[3]
        for index, case in enumerate(CAR_CASES)
        if case[3] is not None
    }

"""Appliances: recognize, learn, plan, and the action best_start."""

from datetime import datetime, timedelta
from types import MappingProxyType
from typing import Any

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.smart_battery_planner.appliance_profiles import appliance_type
from custom_components.smart_battery_planner.appliances import CurrentRun, Learned
from custom_components.smart_battery_planner.const import DOMAIN
from custom_components.smart_battery_planner.devices import of_type
from custom_components.smart_battery_planner.planner import ApplianceRun
from custom_components.smart_battery_planner.sensor import _live_devices
from homeassistant.config_entries import (
    SOURCE_RECONFIGURE,
    SOURCE_USER,
    ConfigSubentry,
    ConfigSubentryData,
)
from homeassistant.const import EVENT_HOMEASSISTANT_STOP
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.util import dt as dt_util

from .test_init import OPTIONS
from .test_soc_estimator import _flat_tibber

WASHER = {
    "status_entity": "sensor.washer_status",
    "program_entity": "sensor.washer_program",
    "energy_entity": "sensor.washer_energy",
    "remaining_entity": "sensor.washer_remaining",
    "run_energy": 0.8,
    "run_minutes": 120,
}


def _miele(hass: HomeAssistant) -> str:
    """A washing machine as the Miele integration registers it; returns the device id."""
    entry = MockConfigEntry(domain="miele")
    entry.add_to_hass(hass)
    device = dr.async_get(hass).async_get_or_create(
        config_entry_id=entry.entry_id, identifiers={("miele", "1")}, name="Waschmaschine"
    )
    for name, key in (
        ("status", "status"),
        ("program", "program_id"),
        ("energy", "energy_consumption"),
        ("remaining", "remaining_time"),
        ("forecast", "energy_forecast"),
        ("start", "start"),
        ("start_in", "start_time"),
    ):
        er.async_get(hass).async_get_or_create(
            "sensor",
            "miele",
            f"1-{key}",
            suggested_object_id=f"washer_{name}",
            translation_key=key,
            device_id=device.id,
            config_entry=entry,
        )
    return device.id


def _set(hass: HomeAssistant, status: str, energy: Any = "unknown", left: Any = "unknown") -> None:
    hass.states.async_set("sensor.washer_status", status)
    program = "no_program" if status == "off" else "cottons"
    hass.states.async_set("sensor.washer_program", program)
    hass.states.async_set("sensor.washer_energy", energy, {"unit_of_measurement": "kWh"})
    hass.states.async_set("sensor.washer_remaining", left, {"unit_of_measurement": "min"})


async def _setup(hass: HomeAssistant, *subentries: dict[str, Any]) -> MockConfigEntry:
    hass.states.async_set("sensor.battery_soc", "50", {"unit_of_measurement": "%"})
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Battery",
        options=OPTIONS,
        unique_id="x",
        subentries_data=[
            ConfigSubentryData(
                data=data, subentry_type="appliance", title=f"Washer {i}", unique_id=None
            )
            for i, data in enumerate(subentries)
        ],
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


def _appliance(entry: MockConfigEntry) -> Any:
    return next(iter(entry.runtime_data.appliances.appliances.values()))


async def _best(hass: HomeAssistant, **data: Any) -> dict[str, Any]:
    return await hass.services.async_call(
        DOMAIN, "best_start", data, blocking=True, return_response=True
    )


# --- learned values ---------------------------------------------------------------------


def test_counter_reset_and_offset() -> None:
    """A meter may start anywhere and may be reset by the appliance."""
    run = CurrentRun(dt_util.utcnow(), "")
    for value in (120.0, 120.4, 121.0):  # smart plug: only the increase counts
        run.add_reading(value)
    assert run.energy_kwh == pytest.approx(1.0)
    run = CurrentRun(dt_util.utcnow(), "")
    for value in (0.7, 0.0, 0.3, 0.9):  # value of the previous cycle, then a reset
        run.add_reading(value)
    assert run.energy_kwh == pytest.approx(0.9)


def test_learned_keeps_plausible_runs() -> None:
    learned = Learned()
    assert not learned.add("a", 1.0, 2)  # opened and closed
    assert not learned.add("a", 1.0, 5000)
    for kwh in (9.0, 0.5, 0.6, 0.7, 0.8, 0.9):
        learned.add("a", kwh, 100)
    assert learned.energy("a") == 0.7 and len(learned.runs["a"]) == 5
    learned.add("b", 0.0, 60)  # nothing measured: duration only
    assert learned.energy("b") is None and learned.minutes("b") == 60
    for i in range(40):
        learned.add(f"p{i}", 1.0, 60)
    assert len(learned.runs) == 30 and "a" not in learned.runs
    assert Learned.from_dict(learned.as_dict()).runs == learned.runs
    assert Learned.from_dict({"x": [["?", 1]], "y": 3}).runs == {}
    assert CurrentRun.from_dict({"start": "?"}) is None


# --- a complete run -----------------------------------------------------------------------


async def test_run_is_learned_per_program(hass: HomeAssistant, freezer) -> None:
    freezer.move_to("2026-12-22T10:02:00+00:00")
    _flat_tibber(hass, lambda i: 0.30)
    _miele(hass)
    _set(hass, "off")
    entry = await _setup(hass, WASHER)
    appliance = _appliance(entry)
    sensor = "sensor.washer_0_energy_per_run"
    assert hass.states.get(sensor).state == "0.8"
    assert hass.states.get(sensor).attributes["source"] == "configured"

    _set(hass, "waiting_to_start", left=95)
    assert appliance.expected_minutes(dt_util.utcnow()) == 95  # told by the appliance
    _set(hass, "in_use", 0, 95)
    await hass.async_block_till_done()
    assert appliance.current.program == "cottons"
    freezer.tick(timedelta(minutes=40))
    _set(hass, "in_use", 0.4, 55)
    await hass.async_block_till_done()
    run = appliance.run(dt_util.utcnow())  # the rest counts in the battery plan
    assert run.energy_kwh == pytest.approx(0.4) and run.end - run.start == timedelta(minutes=55)
    hass.states.async_set("sensor.washer_status", "unavailable")  # cloud away: goes on
    await hass.async_block_till_done()
    assert appliance.current is not None
    freezer.tick(timedelta(minutes=50))
    _set(hass, "in_use", 0.6, 5)
    await hass.async_block_till_done()
    _set(hass, "program_ended", 0.6, 0)
    await hass.async_block_till_done()
    assert appliance.current is None
    assert appliance.learned.runs == {"cottons": [(pytest.approx(0.6), 90.0)]}
    await entry.runtime_data.async_refresh()
    state = hass.states.get(sensor)
    assert float(state.state) == 0.6 and state.attributes["source"] == "learned"
    assert state.attributes["programs"]["cottons"]["runs"] == 1
    assert appliance.estimate("silk").source == "learned_other"

    # Learned values survive a restart, unless the energy sensor was exchanged.
    stored = entry.runtime_data.appliances.as_dict()
    entry.runtime_data.appliances.restore(stored)
    assert appliance.learned.energy("cottons") == pytest.approx(0.6)
    stored[appliance.id]["sensor"] = "sensor.other"
    appliance.learned = Learned()
    appliance.restore(stored[appliance.id])
    assert appliance.learned.runs == {}


async def test_dishwasher_measured_by_a_smart_plug(hass: HomeAssistant, freezer) -> None:
    """Recorded Home Connect sequence: the program is unknown when the run begins and ends."""
    freezer.move_to("2026-12-13T14:07:25+00:00")
    _flat_tibber(hass, lambda i: 0.30)
    er.async_get(hass).async_get_or_create(
        "sensor", "home_connect", "1", suggested_object_id="dish_state"
    )

    async def step(status: str, program: str, kwh: float, minutes: float = 0) -> None:
        freezer.tick(timedelta(minutes=minutes))
        hass.states.async_set("select.dish_program", program)
        hass.states.async_set("sensor.plug", kwh, {"unit_of_measurement": "kWh"})
        hass.states.async_set("sensor.dish_state", status)
        await hass.async_block_till_done()

    await step("delayedstart", "eco_50", 36.10)
    entry = await _setup(
        hass,
        {
            "status_entity": "sensor.dish_state",
            "program_entity": "select.dish_program",
            "energy_entity": "sensor.plug",
        },
    )
    appliance = _appliance(entry)
    assert appliance.current is None  # a delayed start is not running yet
    await step("run", "unknown", 36.10)
    await step("run", "eco_50", 36.40, 44)
    await step("unavailable", "unavailable", 36.95, 129)
    await step("run", "eco_50", 36.95)
    await step("finished", "unknown", 37.02, 113)
    await step("ready", "eco_50", 37.02)
    assert appliance.learned.runs == {"eco_50": [(pytest.approx(0.92), 286.0)]}


async def test_run_that_ended_during_a_long_downtime_is_not_learned(
    hass: HomeAssistant, freezer
) -> None:
    _flat_tibber(hass, lambda i: 0.30)
    _miele(hass)
    _set(hass, "in_use", 0.1, 60)
    entry = await _setup(hass, WASHER)
    appliance = _appliance(entry)
    data = appliance.as_dict()
    appliance.current = None
    appliance.restore(data)
    assert appliance.current is not None and not appliance.current.confirmed
    freezer.tick(timedelta(minutes=11))
    _set(hass, "off")
    await hass.async_block_till_done()
    assert appliance.current is None and appliance.learned.runs == {}


async def test_running_appliance_is_saved_at_the_stop(
    hass: HomeAssistant, hass_storage, freezer
) -> None:
    """Without it, the time since the last regular save would make the run uncertain."""
    freezer.move_to("2026-12-25T09:27:00+00:00")
    _flat_tibber(hass, lambda i: 0.30)
    _miele(hass)
    _set(hass, "in_use", 0.1, 60)
    entry = await _setup(hass, WASHER)
    freezer.tick(timedelta(minutes=40))
    hass.bus.async_fire(EVENT_HOMEASSISTANT_STOP)
    await hass.async_block_till_done()
    stored = next(
        value["data"]["appliances"]
        for key, value in hass_storage.items()
        if entry.entry_id in key and "appliances" in value["data"]
    )
    seen = stored[_appliance(entry).id]["current"]["seen"]
    assert seen == "2026-12-25T10:07:00+00:00"


async def test_run_that_ended_during_a_restart_counts(hass: HomeAssistant, freezer) -> None:
    """Washing ends while Home Assistant restarts: learned, and the dryer is expected."""
    freezer.move_to("2026-12-25T09:27:00+00:00")
    _flat_tibber(hass, lambda i: 0.30)
    _miele(hass)
    _set(hass, "in_use", 0.1, 60)
    entry, washer, dryer = await _washer_and_dryer(hass)
    freezer.tick(timedelta(minutes=120))
    data = washer.as_dict()  # written at the stop, long after the last change of the status
    freezer.tick(timedelta(minutes=2))
    washer.current = None
    washer.restore(data)
    hass.states.async_set("sensor.washer_status", "unavailable")
    await hass.async_block_till_done()
    assert washer.current is not None and washer.learned.runs == {}
    freezer.tick(timedelta(minutes=2))
    _set(hass, "program_ended", 0.7, 0)
    await hass.async_block_till_done()
    assert washer.current is None
    ((energy, minutes),) = next(iter(washer.learned.runs.values()))
    assert energy == pytest.approx(0.6) and minutes == 122.0
    now = dt_util.utcnow()
    assert washer.finished() == now - timedelta(minutes=2)
    (expected,) = entry.runtime_data.appliances.expected(now)
    assert (expected.appliance, expected.after) == (dryer, washer)


async def test_flow_card_knows_idle_and_running_appliances(hass: HomeAssistant, freezer) -> None:
    """The energy flow card can show every appliance, with its end only while it runs."""
    freezer.move_to("2026-03-02 12:00:00+00:00")
    _set(hass, "off")
    entry = await _setup(hass, {**WASHER})
    idle = _live_devices(entry.runtime_data)
    assert [(d["kind"], d["type"], d["end"]) for d in idle] == [("appliance", "washer", None)]
    _set(hass, "in_use", 0, 60)
    await hass.async_block_till_done()
    (running,) = _live_devices(entry.runtime_data)
    assert running["end"] == dt_util.utcnow().timestamp() + 3600


async def test_running_without_meter_or_remaining_time(hass: HomeAssistant, freezer) -> None:
    """Only a status: energy and time are estimated from the elapsed time."""
    freezer.move_to("2026-12-22T10:02:00+00:00")
    _flat_tibber(hass, lambda i: 0.30)
    hass.states.async_set("binary_sensor.dryer", "on")
    entry = await _setup(
        hass, {"status_entity": "binary_sensor.dryer", "run_energy": 1.6, "run_minutes": 80}
    )
    appliance = _appliance(entry)
    now = dt_util.utcnow()
    run = appliance.run(now + timedelta(minutes=20))
    assert run.energy_kwh == pytest.approx(1.2) and run.end == now + timedelta(minutes=80)
    late = appliance.run(now + timedelta(hours=3))  # takes longer than expected
    assert late.energy_kwh == 0 and late.end - late.start == timedelta(minutes=5)


# --- delayed start set on the appliance --------------------------------------------------


async def _dishwasher(hass: HomeAssistant, delay_key: str = "start_in_relative") -> Any:
    """A Home Connect appliance that is ready; returns its planner entry."""
    _flat_tibber(hass, lambda i: 0.30)
    source = MockConfigEntry(domain="home_connect")
    source.add_to_hass(hass)
    device = dr.async_get(hass).async_get_or_create(
        config_entry_id=source.entry_id, identifiers={("home_connect", "1")}, name="Dish"
    )
    for domain, name, key in (
        ("sensor", "dish_state", "operation_state"),
        ("number", "dish_delay", delay_key),
    ):
        er.async_get(hass).async_get_or_create(
            domain,
            "home_connect",
            key,
            suggested_object_id=name,
            translation_key=key,
            device_id=device.id,
            config_entry=source,
        )
    hass.states.async_set("sensor.dish_state", "ready")
    _delay(hass, 0)
    return await _setup(
        hass, {"status_entity": "sensor.dish_state", "run_energy": 0.9, "run_minutes": 280}
    )


def _delay(hass: HomeAssistant, seconds: int) -> None:
    hass.states.async_set("number.dish_delay", seconds, {"unit_of_measurement": "s"})


def _in(**delta: float) -> datetime:
    return dt_util.utcnow() + timedelta(**delta)


async def test_delayed_start_is_planned(hass: HomeAssistant, freezer) -> None:
    """Recorded Home Connect sequence: the delay comes first and counts down every minute."""
    freezer.move_to("2026-12-20T21:45:29+00:00")
    entry = await _dishwasher(hass)
    coordinator, appliance = entry.runtime_data, _appliance(entry)
    before = coordinator.data.load_next_24h
    assert appliance.run(dt_util.utcnow()) is None
    changes = []
    coordinator.appliances._on_change = lambda: changes.append(1)

    start = _in(seconds=15300)
    _delay(hass, 15300)
    hass.states.async_set("sensor.dish_state", "delayedstart")
    await hass.async_block_till_done()
    assert len(changes) == 1
    run = appliance.run(dt_util.utcnow())
    assert run.start == start and run.end == start + timedelta(minutes=280)
    assert run.energy_kwh == 0.9
    await coordinator.async_refresh()
    assert coordinator.data.load_next_24h == pytest.approx(before + 0.9, abs=0.02)
    state = hass.states.get("sensor.washer_0_planned_start")
    assert abs(dt_util.parse_datetime(state.state) - start) < timedelta(seconds=1)
    assert state.attributes["latest"] is False
    assert appliance.overview(dt_util.utcnow())["planned"]["latest"] is False

    for left in range(15240, 14700, -60):  # counting down is not a new plan
        freezer.tick(timedelta(seconds=57))
        _delay(hass, left)
        await hass.async_block_till_done()
    assert len(changes) == 1 and appliance.reported == start
    _delay(hass, 3600)  # moved on the appliance
    await hass.async_block_till_done()
    assert len(changes) == 2 and appliance.reported == _in(hours=1)

    for lost in ("unavailable", "unknown"):  # cloud away: the plan stays
        hass.states.async_set("sensor.dish_state", lost)
        hass.states.async_set("number.dish_delay", lost)
        await hass.async_block_till_done()
    assert appliance.run(dt_util.utcnow()) is not None and len(changes) == 2

    freezer.tick(timedelta(hours=1))
    hass.states.async_set("sensor.dish_state", "run")
    await hass.async_block_till_done()
    assert appliance.current is not None and not appliance.waiting
    await coordinator.async_refresh()
    state = hass.states.get("sensor.washer_0_planned_start")
    assert state.state == "unknown" and "latest" not in state.attributes


async def test_cancelled_delayed_start_leaves_the_plan(hass: HomeAssistant, freezer) -> None:
    freezer.move_to("2026-12-20T21:45:29+00:00")
    entry = await _dishwasher(hass)
    appliance = _appliance(entry)
    reserved = ApplianceRun(_in(hours=2), _in(hours=6), 0.9)
    appliance.planned = reserved  # by an automation, just before it sets the delay
    _delay(hass, 0)
    await hass.async_block_till_done()
    assert appliance.run(dt_util.utcnow()) is reserved
    hass.states.async_set("sensor.dish_state", "delayedstart")  # the delay is not known yet
    await hass.async_block_till_done()
    assert appliance.run(dt_util.utcnow()) is reserved
    _delay(hass, 3 * 3600)  # the appliance knows best
    await hass.async_block_till_done()
    assert appliance.run(dt_util.utcnow()).start == _in(hours=3)

    stored = appliance.as_dict()
    hass.states.async_set("sensor.dish_state", "ready")
    await hass.async_block_till_done()
    assert appliance.run(dt_util.utcnow()) is None

    appliance.restore(stored)  # cancelled while Home Assistant was restarting
    assert appliance.waiting and appliance.run(dt_util.utcnow()) is not None
    assert appliance.observe(dt_util.utcnow())
    assert appliance.run(dt_util.utcnow()) is None


async def test_finish_time_instead_of_a_start(hass: HomeAssistant, freezer) -> None:
    """Home Connect washing machines are told when to finish."""
    freezer.move_to("2026-12-20T21:45:00+00:00")
    entry = await _dishwasher(hass, "finish_in_relative")
    _delay(hass, 8 * 3600)
    hass.states.async_set("sensor.dish_state", "delayedstart")
    await hass.async_block_till_done()
    run = _appliance(entry).run(dt_util.utcnow())
    assert run.end == _in(hours=8) and run.start == _in(hours=8, minutes=-280)


async def test_overdue_delayed_start_is_forgotten(hass: HomeAssistant, freezer) -> None:
    freezer.move_to("2026-12-20T21:45:00+00:00")
    entry = await _dishwasher(hass)
    _delay(hass, 3600)
    hass.states.async_set("sensor.dish_state", "delayedstart")
    await hass.async_block_till_done()
    appliance = _appliance(entry)
    assert appliance.run(_in(minutes=80)) is not None
    assert appliance.run(_in(minutes=100)) is None


def _window(hass: HomeAssistant, start: datetime) -> None:
    hass.states.async_set("sensor.washer_start", start.isoformat())


async def test_smart_start_window_is_the_latest_start(hass: HomeAssistant, freezer) -> None:
    """Miele: the reported start ends the window; an automation may start earlier."""
    freezer.move_to("2026-12-22T10:00:00+00:00")
    _flat_tibber(hass, lambda i: 0.30)
    _miele(hass)
    _set(hass, "off")
    entry = await _setup(hass, WASHER)
    appliance = _appliance(entry)
    _window(hass, _in(hours=8))
    _set(hass, "waiting_to_start", left=95)
    await hass.async_block_till_done()
    planned = appliance.overview(dt_util.utcnow())["planned"]
    assert planned["latest"] is True
    assert dt_util.parse_datetime(planned["start"]) == _in(hours=8)
    assert dt_util.parse_datetime(planned["end"]) == _in(hours=8, minutes=95)

    appliance.planned = ApplianceRun(_in(hours=3), _in(hours=5), 0.8)
    assert appliance.run(dt_util.utcnow()) is appliance.planned
    assert appliance.overview(dt_util.utcnow())["planned"]["latest"] is False
    _window(hass, _in(hours=1))  # shortened: the reserved time is too late now
    await hass.async_block_till_done()
    assert appliance.run(dt_util.utcnow()).start == _in(hours=1)

    _set(hass, "not_connected")  # WLAN gone for a moment: not cancelled
    await hass.async_block_till_done()
    assert appliance.waiting and appliance.planned is not None
    _set(hass, "off")
    await hass.async_block_till_done()
    assert appliance.run(dt_util.utcnow()) is None


async def test_lost_connection_does_not_end_a_run(hass: HomeAssistant, freezer) -> None:
    freezer.move_to("2026-12-22T10:00:00+00:00")
    _flat_tibber(hass, lambda i: 0.30)
    _miele(hass)
    _set(hass, "in_use", 0.1, 90)
    entry = await _setup(hass, WASHER)
    appliance = _appliance(entry)
    freezer.tick(timedelta(minutes=30))
    _set(hass, "not_connected")
    await hass.async_block_till_done()
    assert appliance.current is not None and appliance.learned.runs == {}


# --- action -------------------------------------------------------------------------------


def _cheap_at_two(i: int) -> float:
    return 0.20 if i // 4 in (26, 27) else 0.40  # 02:00 to 04:00 the next night


async def test_best_start_reserves_the_run(hass: HomeAssistant, freezer) -> None:
    freezer.move_to("2026-12-22T20:02:00+00:00")
    _flat_tibber(hass, _cheap_at_two)
    device = _miele(hass)
    _set(hass, "waiting_to_start", left=90)
    entry = await _setup(hass, {**WASHER, "appliance_device": device})
    appliance = _appliance(entry)
    coordinator = entry.runtime_data
    before = coordinator.data.load_next_24h

    result = await _best(hass, appliance=device)
    midnight = dt_util.start_of_local_day() + timedelta(days=1)
    start = datetime.fromisoformat(result["start"])
    assert midnight + timedelta(hours=2) <= start <= midnight + timedelta(hours=2.5)
    assert result["duration_minutes"] == 90 and result["energy_kwh"] == 0.8
    assert result["delay_seconds"] == (start - dt_util.utcnow()).total_seconds()
    assert result["energy_source"] == "configured" and result["deadline_met"]
    assert result["savings"] > 0.05 and result["cost"] < result["cost_now"]
    assert appliance.planned is None  # only asked

    own = dr.async_get(hass).async_get_device({(DOMAIN, appliance.id)})
    await _best(hass, appliance=own.id, reserve=True)
    await hass.async_block_till_done()
    assert appliance.planned.start == dt_util.as_utc(start)
    await coordinator.async_refresh()
    assert coordinator.data.load_next_24h == pytest.approx(before + 0.8, abs=0.02)
    planned = hass.states.get("sensor.washer_0_planned_start")
    assert dt_util.parse_datetime(planned.state) == start
    stored = appliance.as_dict()
    appliance.planned = None
    appliance.restore(stored)
    assert appliance.planned.start == dt_util.as_utc(start)

    # Never started: the plan forgets it.
    assert appliance.run(start + timedelta(minutes=20)) is not None
    assert appliance.run(start + timedelta(minutes=40)) is None


async def test_best_start_respects_the_deadline(hass: HomeAssistant, freezer) -> None:
    freezer.move_to("2026-12-22T20:02:00+00:00")
    _flat_tibber(hass, _cheap_at_two)
    await _setup(hass)
    now = dt_util.now()
    run = {"duration": 60, "energy": 1.0}
    end = now + timedelta(hours=3)
    result = await _best(hass, **run, latest_end=end)
    assert datetime.fromisoformat(result["end"]) <= end and result["deadline_met"]
    result = await _best(hass, **run, latest_start=now - timedelta(minutes=5))
    assert result["delay_seconds"] == 0 and not result["deadline_met"]


async def test_best_start_errors(hass: HomeAssistant) -> None:
    async def fails(key: str, error: type[Exception] = ServiceValidationError, **data: Any) -> None:
        with pytest.raises(error) as err:
            await _best(hass, **data)
        assert err.value.translation_key == key

    _flat_tibber(hass, lambda i: 0.30)
    entry = await _setup(hass)
    run = {"duration": 60, "energy": 1.0}
    await fails("run_unknown")
    await fails("appliance_not_found", appliance="nope")
    await fails("entry_not_found", config_entry_id="nope", **run)
    assert (await _best(hass, config_entry_id=entry.entry_id, **run))["energy_source"] == "given"
    entry.runtime_data._plan_inputs = None
    await fails("no_start_found", HomeAssistantError, **run)
    other = MockConfigEntry(domain=DOMAIN, title="Second", options=OPTIONS, unique_id="y")
    other.add_to_hass(hass)
    await fails("entry_ambiguous", **run)
    await fails("entry_not_loaded", config_entry_id=other.entry_id, **run)


# --- adding an appliance ------------------------------------------------------------------


async def test_add_change_and_remove(hass: HomeAssistant) -> None:
    """One question, everything else is recognized; the entry reloads by itself."""
    _flat_tibber(hass, lambda i: 0.30)
    device = _miele(hass)
    entry = await _setup(hass)
    flows = hass.config_entries.subentries
    key = (entry.entry_id, "appliance")
    result = await flows.async_init(key, context={"source": SOURCE_USER})
    assert result["step_id"] == "user"
    result = await flows.async_configure(result["flow_id"], {"appliance_device": device})
    assert result["step_id"] == "details"
    form = {"name": "Waschmaschine", "run_energy": 0.8, "run_minutes": 120}
    result = await flows.async_configure(result["flow_id"], form)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    subentry = of_type(entry, "appliance")[0]
    assert subentry.title == "Waschmaschine"
    assert {k: v for k, v in subentry.data.items() if k.endswith("_entity")} == {
        k: v for k, v in WASHER.items() if k.endswith("_entity")
    }
    assert _appliance(entry).name == "Waschmaschine"
    assert hass.states.get("sensor.waschmaschine_energy_per_run")

    result = await flows.async_init(key, context={"source": SOURCE_USER})
    result = await flows.async_configure(result["flow_id"], {"appliance_device": device})
    assert result["reason"] == "already_configured"

    context = {"source": SOURCE_RECONFIGURE, "subentry_id": subentry.subentry_id}
    result = await flows.async_init(key, context=context)
    assert result["step_id"] == "reconfigure"
    hass.states.async_set("sensor.wrong", "1", {"unit_of_measurement": "W"})
    wrong = {**form, "sensors": {"energy_entity": "sensor.wrong"}}
    result = await flows.async_configure(result["flow_id"], wrong)
    assert result["errors"] == {"base": "unit_energy"}
    result = await flows.async_configure(result["flow_id"], {**form, "name": "WM", "sensors": {}})
    assert result["reason"] == "reconfigure_successful"
    await hass.async_block_till_done()
    assert _appliance(entry).name == "WM" and _appliance(entry).entities == []

    hass.config_entries.async_remove_subentry(entry, subentry.subentry_id)
    await hass.async_block_till_done()
    assert not entry.runtime_data.appliances.appliances
    assert not hass.states.get("sensor.waschmaschine_energy_per_run")


async def test_smart_plug_as_appliance(hass: HomeAssistant) -> None:
    """Unknown device: its only energy meter is used, the sensors are shown."""
    _flat_tibber(hass, lambda i: 0.30)
    entry = await _setup(hass)
    plug = MockConfigEntry(domain="test_plug")
    plug.add_to_hass(hass)
    device = dr.async_get(hass).async_get_or_create(
        config_entry_id=plug.entry_id, identifiers={("test_plug", "1")}, name="Plug"
    )
    er.async_get(hass).async_get_or_create(
        "sensor",
        "test_plug",
        "1",
        suggested_object_id="plug_energy",
        original_device_class="energy",
        device_id=device.id,
    )
    flows = hass.config_entries.subentries
    result = await flows.async_init((entry.entry_id, "appliance"), context={"source": SOURCE_USER})
    result = await flows.async_configure(result["flow_id"], {"appliance_device": device.id})
    section = next(v for k, v in result["data_schema"].schema.items() if k == "sensors")
    assert section.options["collapsed"] is False
    suggested = {str(k): k.description for k in section.schema.schema}
    assert suggested["energy_entity"] == {"suggested_value": "sensor.plug_energy"}


async def test_panel_lists_appliances(hass: HomeAssistant, hass_ws_client, freezer) -> None:
    """The panel gets the current, planned and next run and the learned programs."""
    _flat_tibber(hass, lambda i: 0.30)
    _miele(hass)
    _set(hass, "off")
    entry = await _setup(hass, WASHER, {"run_energy": 1.5, "run_minutes": 90})
    client = await hass_ws_client(hass)

    async def rows() -> list[dict[str, Any]]:
        await client.send_json_auto_id({"type": f"{DOMAIN}/appliances", "entry_id": entry.entry_id})
        return (await client.receive_json())["result"]["appliances"]

    washer, plain = await rows()
    assert washer["integration"] == "miele" and washer["status_entity"] == "sensor.washer_status"
    assert hass.states.get(washer["planned_start_entity"]) is not None
    assert washer["current"] is washer["planned"] is None and washer["programs"] == []
    assert washer["next"]["source"] == "configured" and washer["next"]["energy_kwh"] == 0.8
    assert plain["integration"] is None and plain["status_entity"] is None

    _set(hass, "in_use", 0.0, 120)
    await hass.async_block_till_done()
    freezer.tick(timedelta(minutes=60))
    _set(hass, "in_use", 0.5, 60)
    await hass.async_block_till_done()
    current = (await rows())[0]["current"]
    assert current["energy_kwh"] == pytest.approx(0.5) and current["program"] == "cottons"
    assert dt_util.parse_datetime(current["end"]) == dt_util.utcnow() + timedelta(minutes=60)

    freezer.tick(timedelta(minutes=60))
    _set(hass, "program_ended", 0.7)
    await hass.async_block_till_done()
    washer = (await rows())[0]
    assert washer["current"] is None
    assert washer["programs"] == [
        {"program": "cottons", "runs": 1, "energy_kwh": pytest.approx(0.7), "minutes": 120.0}
    ]
    assert washer["next"]["source"] == "learned"

    appliance = _appliance(entry)
    start = dt_util.utcnow() + timedelta(hours=3)
    appliance.planned = ApplianceRun(start, start + timedelta(hours=2), 0.7)
    planned = (await rows())[0]["planned"]
    assert dt_util.parse_datetime(planned["start"]) == start


async def test_window_from_the_time_left(hass: HomeAssistant, freezer) -> None:
    """Miele: "Start" stays unknown after switching off and on, "Start in" tells the window."""
    freezer.move_to("2026-12-22T10:00:00+00:00")
    _flat_tibber(hass, lambda i: 0.30 if i < 26 else 0.10)  # cheap after the window
    device = _miele(hass)
    _set(hass, "off")
    entry = await _setup(hass, WASHER | {"appliance_device": device})
    hass.states.async_set("sensor.washer_start", "unknown")
    hass.states.async_set("sensor.washer_start_in", "3.5", {"unit_of_measurement": "h"})
    _set(hass, "waiting_to_start", left=95)
    await hass.async_block_till_done()
    planned = _appliance(entry).overview(dt_util.utcnow())["planned"]
    assert planned["latest"] is True
    assert dt_util.parse_datetime(planned["start"]) == _in(hours=3, minutes=30)
    result = await _best(hass, appliance=device)
    assert datetime.fromisoformat(result["start"]) <= _in(hours=3, minutes=30)
    assert result["deadline_met"]
    _set(hass, "off")  # not waiting: the usual 24 hours
    await hass.async_block_till_done()
    assert _appliance(entry).latest_start(dt_util.utcnow()) is None
    result = await _best(hass, appliance=device)
    assert datetime.fromisoformat(result["start"]) > _in(hours=3, minutes=30)


# --- an appliance that usually runs next ----------------------------------------------------


async def _washer_and_dryer(hass: HomeAssistant) -> tuple[MockConfigEntry, Any, Any]:
    """Washer 0 is followed by Washer 1, a dryer with a status only."""
    hass.states.async_set("sensor.dryer_status", "off")
    dryer = {"status_entity": "sensor.dryer_status", "run_energy": 1.5, "run_minutes": 90}
    entry = await _setup(hass, WASHER, dryer)
    first, second = of_type(entry, "appliance")
    hass.config_entries.async_update_subentry(
        entry, first, data={**first.data, "follow_up": second.subentry_id}
    )
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    return entry, *entry.runtime_data.appliances.appliances.values()


async def test_follow_up_is_expected_until_it_runs(hass: HomeAssistant, freezer) -> None:
    freezer.move_to("2026-12-22T10:02:00+00:00")
    _flat_tibber(hass, lambda i: 0.30)
    _miele(hass)
    _set(hass, "in_use", 0, 60)
    entry, _washer, dryer = await _washer_and_dryer(hass)
    manager = entry.runtime_data.appliances
    now = dt_util.utcnow()
    ends = now + timedelta(hours=1)
    (expected,) = manager.expected(now)
    assert (expected.appliance, expected.after) == (dryer, _washer)
    assert expected.run.start == ends and expected.run.energy_kwh == 1.5
    assert expected.run.end == ends + timedelta(minutes=90)
    assert expected.run in manager.runs(now)
    assert manager.runs(now, exclude=_washer.id) == []  # neither the washer nor what follows
    row = manager.timeline(now)[-1]
    assert (row["state"], row["after"], row["energy_kwh"]) == ("expected", "Washer 0", 1.5)
    # The card "planned devices" shows both.
    fc = hass.states.get("sensor.battery_action").attributes["forecast"]
    assert [(r["id"], r["state"]) for r in fc["runs"]] == [
        (_washer.id, "running"),
        (dryer.id, "expected"),
    ]
    assert fc["runs"][1]["start"] == int(ends.timestamp()) and fc["runs"][1]["kwh"] == 1.5
    assert fc["devices"][1] == {"id": dryer.id, "name": dryer.name, "kind": "appliance"}
    shown = manager.overview(now)
    assert shown[0]["expected"] is None and shown[1]["expected"]["after"] == "Washer 0"
    assert shown[1]["planned"] is None

    # Washing is done: the dryer may start any moment, but is not waited for forever.
    freezer.tick(timedelta(hours=1))
    _set(hass, "program_ended", 0.6, 0)
    await hass.async_block_till_done()
    later = dt_util.utcnow() + timedelta(minutes=40)
    assert manager.expected(later)[0].run.start == later
    assert manager.expected(later + timedelta(hours=2)) == []

    # It runs: counted as such, and not expected once more afterwards.
    freezer.tick(timedelta(minutes=20))
    hass.states.async_set("sensor.dryer_status", "on")
    await hass.async_block_till_done()
    assert dryer.current is not None and manager.expected(dt_util.utcnow()) == []
    freezer.tick(timedelta(minutes=30))
    hass.states.async_set("sensor.dryer_status", "off")
    await hass.async_block_till_done()
    assert dryer.current is None and manager.expected(dt_util.utcnow()) == []


async def test_follow_up_with_a_start_of_its_own(hass: HomeAssistant, freezer) -> None:
    freezer.move_to("2026-12-22T10:02:00+00:00")
    _flat_tibber(hass, lambda i: 0.30)
    _miele(hass)
    _set(hass, "in_use", 0, 60)
    entry, _washer, dryer = await _washer_and_dryer(hass)
    manager = entry.runtime_data.appliances
    now = dt_util.utcnow()
    dryer.planned = ApplianceRun(now + timedelta(hours=3), now + timedelta(hours=4), 1.5)
    assert manager.expected(now) == []
    dryer.planned = None
    # Still busy with the load before: the next one has to wait for it.
    hass.states.async_set("sensor.dryer_status", "on")
    await hass.async_block_till_done()
    assert manager.expected(now)[0].run.start == now + timedelta(minutes=90)


async def test_best_start_with_a_follow_up(hass: HomeAssistant, freezer) -> None:
    freezer.move_to("2026-12-22T20:02:00+00:00")
    _flat_tibber(hass, _cheap_at_two)
    _miele(hass)
    _set(hass, "waiting_to_start", left=90)
    entry, washer, dryer = await _washer_and_dryer(hass)
    own = dr.async_get(hass).async_get_device({(DOMAIN, washer.id)})
    result = await _best(hass, appliance=own.id, reserve=True)
    await hass.async_block_till_done()
    second = result["follow_up"]
    assert second["name"] == "Washer 1" and second["energy_kwh"] == 1.5
    assert second["start"] == result["end"]
    midnight = dt_util.start_of_local_day() + timedelta(days=1)
    # The dryer needs more: it gets the cheap hours, the washer runs before them.
    assert datetime.fromisoformat(second["start"]) <= midnight + timedelta(hours=2.5)
    now = dt_util.utcnow()
    (expected,) = entry.runtime_data.appliances.expected(now)
    assert expected.appliance is dryer and expected.run.start == washer.planned.end


async def test_choose_what_runs_next(hass: HomeAssistant) -> None:
    """Only other appliances are offered; the choice can be taken back."""
    _flat_tibber(hass, lambda i: 0.30)
    entry = await _setup(hass, {**WASHER, "appliance_device": "a"})
    flows = hass.config_entries.subentries
    first = of_type(entry, "appliance")[0].subentry_id
    form = {"name": "Washer", "run_energy": 0.8, "run_minutes": 120}

    async def reconfigure() -> tuple[str, dict[str, Any]]:
        result = await flows.async_init(
            (entry.entry_id, "appliance"),
            context={"source": SOURCE_RECONFIGURE, "subentry_id": first},
        )
        return result["flow_id"], {str(k): v for k, v in result["data_schema"].schema.items()}

    flow, fields = await reconfigure()
    assert "follow_up" not in fields  # there is no other one
    flows.async_abort(flow)
    dryer = ConfigSubentry(
        data=MappingProxyType({"appliance_device": "b"}),
        subentry_type="appliance",
        title="Dryer",
        unique_id=None,
    )
    hass.config_entries.async_add_subentry(entry, dryer)
    await hass.async_block_till_done()
    flow, fields = await reconfigure()
    options = fields["follow_up"].config["options"]
    assert options == [{"value": dryer.subentry_id, "label": "Dryer"}]
    await flows.async_configure(flow, {**form, "follow_up": dryer.subentry_id})
    await hass.async_block_till_done()
    manager = entry.runtime_data.appliances
    assert manager.follow_up(manager.appliances[first]).name == "Dryer"
    flow, _fields = await reconfigure()
    await flows.async_configure(flow, form)
    await hass.async_block_till_done()
    assert "follow_up" not in entry.subentries[first].data


async def test_choose_what_runs_next_in_the_panel(hass: HomeAssistant, hass_ws_client) -> None:
    _flat_tibber(hass, lambda i: 0.30)
    entry = await _setup(hass, WASHER, {"run_energy": 1.5, "run_minutes": 90})
    washer, dryer = (sub.subentry_id for sub in of_type(entry, "appliance"))
    client = await hass_ws_client(hass)

    async def send(kind: str, **data: Any) -> dict[str, Any]:
        await client.send_json_auto_id(
            {"type": f"{DOMAIN}/{kind}", "entry_id": entry.entry_id, **data}
        )
        return await client.receive_json()

    assert (await send("follow_up", appliance=washer, follow_up=dryer))["success"]
    await hass.async_block_till_done()
    manager = entry.runtime_data.appliances
    assert manager.follow_up(manager.appliances[washer]).id == dryer
    assert entry.subentries[washer].data == {**WASHER, "follow_up": dryer}
    rows = (await send("appliances"))["result"]["appliances"]
    assert [row["follow_up"] for row in rows] == [dryer, None]

    wrong = await send("follow_up", appliance=washer, follow_up=washer)
    assert wrong["error"]["code"] == "invalid"
    wrong = await send("follow_up", appliance=washer, follow_up="nope")
    assert wrong["error"]["code"] == "invalid"
    wrong = await send("follow_up", appliance="nope", follow_up=None)
    assert wrong["error"]["code"] == "not_found"

    assert (await send("follow_up", appliance=washer, follow_up=None))["success"]
    await hass.async_block_till_done()
    assert dict(entry.subentries[washer].data) == WASHER


@pytest.mark.parametrize(
    ("names", "expected"),
    [
        (("Geschirrspüler",), "dishwasher"),
        (("Spuelmaschine Küche",), "dishwasher"),
        (("Dishwasher",), "dishwasher"),
        (("Lave-vaisselle",), "dishwasher"),
        (("Waschmaschine",), "washer"),
        (("Washing machine",), "washer"),
        (("Waschtrockner",), "washer"),  # washes as well
        (("Washer-dryer",), "washer"),
        (("Wäschetrockner TW 1",), "dryer"),
        (("Tumble dryer",), "dryer"),
        (("Sèche-linge",), "dryer"),
        (("Keller", None, "Trockner"), "dryer"),  # named freely: its device tells
        (("Backofen", None, ""), None),
        ((), None),
    ],
)
def test_type_by_name(names: tuple[str | None, ...], expected: str | None) -> None:
    """The energy flow card shows washer, dryer and dishwasher with their own symbols."""
    assert appliance_type(names) == expected

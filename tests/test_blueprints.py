"""The blueprints: valid, importable, and they start the appliances at the right time."""

import asyncio
from datetime import timedelta
from pathlib import Path
from typing import Any
from unittest.mock import patch

import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_capture_events,
    async_fire_time_changed,
    async_mock_service,
)

from custom_components.smart_battery_planner.const import DOMAIN
from homeassistant.components import automation
from homeassistant.components.automation.config import AUTOMATION_BLUEPRINT_SCHEMA
from homeassistant.components.blueprint import models
from homeassistant.const import EVENT_HOMEASSISTANT_START, EVENT_HOMEASSISTANT_STARTED
from homeassistant.core import CoreState, HomeAssistant, SupportsResponse
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util, yaml as yaml_util

ROOT = Path(__file__).parent.parent / "blueprints" / "automation"
FOLDER = ROOT / "smart_battery_planner"
FILES = sorted(FOLDER.glob("*.yaml"))
REPO = "https://github.com/xaxix/smart-battery-planner/blob/main/blueprints/automation"
START = "2026-12-22T19:00:00+00:00"
PROBLEM = [{"event": "problem", "event_data": {"text": "{{ problem }}"}}]


def _blueprint(path: Path) -> models.Blueprint:
    return models.Blueprint(
        yaml_util.load_yaml_dict(path),
        path=str(path.relative_to(ROOT)),
        expected_domain="automation",
        schema=AUTOMATION_BLUEPRINT_SCHEMA,
    )


@pytest.mark.parametrize("path", FILES, ids=lambda p: p.stem)
def test_blueprint_is_valid(path: Path) -> None:
    """Home Assistant accepts it and finds updates; it reports problems and uses the action."""
    blueprint = _blueprint(path)
    assert blueprint.validate() is None  # supported Home Assistant version
    assert blueprint.metadata["source_url"] == f"{REPO}/{path.relative_to(ROOT)}"
    assert blueprint.name.startswith("Smart Battery Planner: ")
    assert "on_problem" in blueprint.inputs
    text = path.read_text(encoding="utf-8")
    assert "smart_battery_planner.best_start" in text
    assert all(i.get("name") for i in blueprint.metadata["input"].values())


@pytest.mark.parametrize("path", FILES, ids=lambda p: p.stem)
def test_max_exceeded_only_where_runs_are_refused(path: Path) -> None:
    """With 'restart' a new run is never refused: the setting would do nothing."""
    data = yaml_util.load_yaml_dict(path)
    assert "max_exceeded" not in data or data["mode"] != "restart"


# --- running automations --------------------------------------------------------------------


async def _settle() -> None:
    """Let everything run that can; block_till_done would wait for the running automation."""
    for _ in range(60):
        await asyncio.sleep(0)


@pytest.fixture
def planner(hass: HomeAssistant) -> dict[str, Any]:
    """The action best_start: records its calls; the start is two hours away."""
    state: dict[str, Any] = {"calls": [], "delay": 7200}

    async def best_start(call: Any) -> dict[str, Any]:
        state["calls"].append(dict(call.data))
        if state.get("due"):
            left = (state["due"] - dt_util.utcnow()).total_seconds()
            return {"delay_seconds": max(0, round(left)), "start": state["due"].isoformat()}
        if state["delay"] is None:
            raise HomeAssistantError("no prices")
        return {"delay_seconds": state["delay"], "start": "2026-12-22T22:00:00+01:00"}

    hass.services.async_register(
        DOMAIN, "best_start", best_start, supports_response=SupportsResponse.ONLY
    )
    return state


async def _automation(hass: HomeAssistant, name: str, inputs: dict[str, Any]) -> list[Any]:
    """Set the blueprint up as an automation; returns the list of reported problems."""
    path = f"smart_battery_planner/{name}.yaml"
    problems = async_capture_events(hass, "problem")

    def load(_self: Any, requested: str) -> models.Blueprint:
        assert requested == path
        return _blueprint(ROOT / requested)

    with patch.object(models.DomainBlueprints, "_load_blueprint", load):
        config = {"use_blueprint": {"path": path, "input": {**inputs, "on_problem": PROBLEM}}}
        assert await async_setup_component(hass, automation.DOMAIN, {automation.DOMAIN: config})
        await hass.async_block_till_done()
    assert hass.states.async_entity_ids("automation"), "automation was rejected"
    return problems


def _device(hass: HomeAssistant, domain: str, entity: str) -> str:
    entry = MockConfigEntry(domain=domain)
    entry.add_to_hass(hass)
    device = dr.async_get(hass).async_get_or_create(
        config_entry_id=entry.entry_id, identifiers={(domain, "1")}, name="Appliance"
    )
    platform, object_id = entity.split(".")
    er.async_get(hass).async_get_or_create(
        platform, domain, "1", suggested_object_id=object_id, device_id=device.id
    )
    return device.id


async def _later(hass: HomeAssistant, freezer: Any, **delta: float) -> None:
    freezer.tick(timedelta(**delta))
    async_fire_time_changed(hass)
    await _settle()


async def _miele(hass: HomeAssistant) -> tuple[str, list[Any], list[Any]]:
    device = _device(hass, "miele", "sensor.wm_status")
    hass.states.async_set("sensor.wm_status", "on")
    hass.states.async_set("sensor.wm_start", "2026-12-23T05:00:00+00:00")
    presses = async_mock_service(hass, "button", "press")
    problems = await _automation(
        hass,
        "miele",
        {
            "status": "sensor.wm_status",
            "latest_start": "sensor.wm_start",
            "start_button": "button.wm_start",
        },
    )
    hass.states.async_set("sensor.wm_status", "waiting_to_start")
    await _settle()
    return device, presses, problems


def _due(planner: dict[str, Any], when: str) -> None:
    """Let the planner answer with a fixed start time."""
    planner["due"] = dt_util.parse_datetime(when)


async def test_miele_starts_when_the_time_has_come(hass: HomeAssistant, freezer, planner) -> None:
    freezer.move_to(START)
    _due(planner, "2026-12-22T21:00:00+00:00")
    device, presses, problems = await _miele(hass)
    call = planner["calls"][0]
    assert call["appliance"] == device and call["reserve"] is True
    assert dt_util.parse_datetime(str(call["latest_start"])).hour == 5
    for _ in range(3):
        await _later(hass, freezer, minutes=30, seconds=1)
    assert len(planner["calls"]) == 4 and not presses  # looked again every 30 minutes
    await _later(hass, freezer, minutes=28)
    assert not presses
    await _later(hass, freezer, minutes=2)
    assert presses[0].data["entity_id"] == ["button.wm_start"]
    hass.states.async_set("sensor.wm_status", "in_use")
    await _settle()
    await _later(hass, freezer, minutes=40)
    assert len(presses) == 1 and len(planner["calls"]) == 4 and not problems


async def test_miele_follows_new_prices_and_window(hass: HomeAssistant, freezer, planner) -> None:
    """A better time after new prices, or another window set on the appliance, moves the start."""
    freezer.move_to(START)
    _due(planner, "2026-12-22T21:00:00+00:00")
    _dev, presses, problems = await _miele(hass)
    _due(planner, "2026-12-23T01:00:00+00:00")
    for _ in range(6):
        await _later(hass, freezer, minutes=30, seconds=1)
    assert not presses  # 22:00: the first plan would have started at 21:00
    calls = len(planner["calls"])
    _due(planner, "2026-12-22T22:10:00+00:00")
    hass.states.async_set("sensor.wm_start", "2026-12-22T22:30:00+00:00")
    await _settle()
    assert len(planner["calls"]) == calls + 1
    assert dt_util.parse_datetime(str(planner["calls"][-1]["latest_start"])).minute == 30
    planner["delay"] = planner["due"] = None  # prices fail later: the last plan stays valid
    await _later(hass, freezer, minutes=11)
    assert len(presses) == 1 and not problems


async def test_miele_starts_at_once_when_now_is_best(hass: HomeAssistant, freezer, planner) -> None:
    freezer.move_to(START)
    planner["delay"] = 0
    _dev, presses, problems = await _miele(hass)
    await _later(hass, freezer, seconds=1)
    assert len(presses) == 1 and not problems


async def test_miele_already_waiting_at_startup(hass: HomeAssistant, freezer, planner) -> None:
    freezer.move_to(START)
    hass.set_state(CoreState.not_running)
    await _miele(hass)
    assert not planner["calls"]
    hass.set_state(CoreState.running)
    hass.bus.async_fire(EVENT_HOMEASSISTANT_START)
    hass.bus.async_fire(EVENT_HOMEASSISTANT_STARTED)
    await _settle()
    assert len(planner["calls"]) == 1


async def test_miele_repeats_the_start_and_reports(hass: HomeAssistant, freezer, planner) -> None:
    freezer.move_to(START)
    planner["delay"] = 600
    _dev, presses, problems = await _miele(hass)
    await _later(hass, freezer, minutes=10, seconds=1)
    for _ in range(3):
        assert not problems
        await _later(hass, freezer, minutes=3, seconds=1)
    assert len(presses) == 3 and len(problems) == 1


async def test_miele_plans_anew_after_a_lost_connection(
    hass: HomeAssistant, freezer, planner
) -> None:
    freezer.move_to(START)
    _dev, presses, problems = await _miele(hass)
    hass.states.async_set("sensor.wm_status", "unavailable")
    await _later(hass, freezer, minutes=30)
    hass.states.async_set("sensor.wm_status", "waiting_to_start")
    await _settle()
    assert len(planner["calls"]) == 3  # meanwhile, and when it is back
    # Switched off by hand while waiting: nothing is started.
    hass.states.async_set("sensor.wm_status", "off")
    await _later(hass, freezer, hours=3)
    assert not presses and not problems


async def test_miele_without_the_start_time(hass: HomeAssistant, freezer, planner) -> None:
    """Switched off and on again to add laundry: "Start" stays unknown, it is planned anyway."""
    freezer.move_to(START)
    device, presses, problems = await _miele(hass)
    hass.states.async_set("sensor.wm_status", "off")
    hass.states.async_set("sensor.wm_start", "unknown")
    await _settle()
    hass.states.async_set("sensor.wm_status", "waiting_to_start")
    await _settle()
    await _later(hass, freezer, minutes=1, seconds=1)
    assert planner["calls"][-1] == {"appliance": device, "reserve": True}
    hass.states.async_set("sensor.wm_start", "2026-12-23T05:00:00+00:00")
    await _settle()  # the time is back: planned within the window
    assert dt_util.parse_datetime(str(planner["calls"][-1]["latest_start"])).hour == 5
    assert not presses and not problems


async def test_miele_without_a_plan_reports(hass: HomeAssistant, freezer, planner) -> None:
    freezer.move_to(START)
    planner["delay"] = None
    _dev, presses, problems = await _miele(hass)
    assert len(problems) == 1 and "Startzeit" in problems[0].data["text"]
    await _later(hass, freezer, hours=3)
    assert not presses


async def _home_connect(
    hass: HomeAssistant, freezer: Any, **program: str
) -> tuple[str, list[Any], list[Any]]:
    device = _device(hass, "home_connect", "sensor.dish_state")
    hass.states.async_set("sensor.dish_state", "ready")
    hass.states.async_set("select.dish_program", "dishcare_dishwasher_program_eco_50")
    hass.states.async_set("switch.dish_power", "off")
    turned_on = async_mock_service(hass, "switch", "turn_on")
    starts = async_mock_service(hass, "home_connect", "set_program_and_options")
    problems = await _automation(
        hass,
        "home_connect",
        {
            "start_trigger": [{"trigger": "event", "event_type": "plan_it"}],
            "operation_state": "sensor.dish_state",
            **(program or {"program": "select.dish_program", "standard_program": "selected"}),
            "power": "switch.dish_power",
        },
    )
    hass.bus.async_fire("plan_it")
    await _settle()
    assert len(turned_on) == 1 and not starts
    await _later(hass, freezer, seconds=16)
    return device, starts, problems


async def test_home_connect_hands_over_the_delay(hass: HomeAssistant, freezer, planner) -> None:
    freezer.move_to(START)
    device, starts, problems = await _home_connect(hass, freezer)
    call = planner["calls"][0]
    end = dt_util.as_local(dt_util.parse_datetime(str(call["latest_end"])))
    assert call["appliance"] == device and end.hour == 7
    assert timedelta(0) < end - dt_util.now() <= timedelta(days=1)
    assert starts[0].data == {
        "device_id": device,
        "affects_to": "active_program",
        "program": "dishcare_dishwasher_program_eco_50",
        "b_s_h_common_option_start_in_relative": 7200,
    }
    hass.states.async_set("sensor.dish_state", "delayedstart")
    await _settle()
    hass.bus.async_fire("plan_it")  # already planned: not again
    await _later(hass, freezer, minutes=5)
    assert len(starts) == 1 and not problems


async def test_home_connect_starts_the_standard_program(
    hass: HomeAssistant, freezer, planner
) -> None:
    """One press is enough: nothing has to be selected on the appliance."""
    freezer.move_to(START)
    hass.states.async_set("select.dish_program", "unknown")
    quick = "dishcare_dishwasher_program_quick_45"
    _dev, starts, problems = await _home_connect(hass, freezer, standard_program=quick)
    assert planner["calls"][0]["program"] == quick  # its learned energy and duration
    assert starts[0].data["program"] == quick and not problems


async def _switched_on(hass: HomeAssistant, **inputs: Any) -> tuple[list[Any], list[Any]]:
    """Set up planning after switching on and switch the appliance on by hand."""
    _device(hass, "home_connect", "sensor.dish_state")
    hass.states.async_set("sensor.dish_state", "ready")
    hass.states.async_set("select.dish_program", "dishcare_dishwasher_program_eco_50")
    hass.states.async_set("switch.dish_power", "off")
    async_mock_service(hass, "switch", "turn_on")
    starts = async_mock_service(hass, "home_connect", "set_program_and_options")
    problems = await _automation(
        hass,
        "home_connect",
        {
            "operation_state": "sensor.dish_state",
            "program": "select.dish_program",
            "power": "switch.dish_power",
            **inputs,
        },
    )
    hass.states.async_set("switch.dish_power", "on")
    await _settle()
    return starts, problems


async def test_home_connect_plans_after_switching_on(hass: HomeAssistant, freezer, planner) -> None:
    """The program left on the appliance is planned, not the standard program."""
    freezer.move_to(START)
    starts, problems = await _switched_on(hass, auto_plan=True)
    await _later(hass, freezer, minutes=4)
    quick = "dishcare_dishwasher_program_quick_45"
    hass.states.async_set("select.dish_program", quick)
    await _settle()
    assert not starts
    await _later(hass, freezer, minutes=1, seconds=1)
    assert planner["calls"][0]["program"] == quick
    assert [start.data["program"] for start in starts] == [quick]
    hass.states.async_set("sensor.dish_state", "delayedstart")
    await _settle()
    hass.states.async_set("sensor.dish_state", "ready")  # cancelled by hand: stays cancelled
    await _later(hass, freezer, minutes=10)
    assert len(starts) == 1 and not problems


async def test_home_connect_started_or_switched_off_by_hand(
    hass: HomeAssistant, freezer, planner
) -> None:
    freezer.move_to(START)
    starts, problems = await _switched_on(hass, auto_plan=True)
    hass.states.async_set("sensor.dish_state", "run")
    await _later(hass, freezer, minutes=6)
    hass.states.async_set("sensor.dish_state", "ready")
    hass.states.async_set("switch.dish_power", "off")
    await _settle()
    hass.states.async_set("switch.dish_power", "on")
    await _later(hass, freezer, minutes=2)
    hass.states.async_set("switch.dish_power", "off")
    await _later(hass, freezer, minutes=10)
    assert not starts and not problems


async def test_home_connect_switching_on_is_ignored_by_default(
    hass: HomeAssistant, freezer, planner
) -> None:
    freezer.move_to(START)
    starts, problems = await _switched_on(hass)
    await _later(hass, freezer, minutes=10)
    assert not starts and not problems


async def test_home_connect_needs_no_power_switch(hass: HomeAssistant, freezer, planner) -> None:
    """With the defaults a trigger and the operation state are enough."""
    freezer.move_to(START)
    _device(hass, "home_connect", "sensor.dish_state")
    hass.states.async_set("sensor.dish_state", "ready")
    starts = async_mock_service(hass, "home_connect", "set_program_and_options")
    trigger = [{"trigger": "event", "event_type": "plan_it"}]
    inputs = {"start_trigger": trigger, "operation_state": "sensor.dish_state"}
    await _automation(hass, "home_connect", inputs)
    hass.bus.async_fire("plan_it")
    await _settle()
    assert starts[0].data["program"] == "dishcare_dishwasher_program_eco_50"


async def test_home_connect_reports_a_refused_start(hass: HomeAssistant, freezer, planner) -> None:
    freezer.move_to(START)
    _dev, starts, problems = await _home_connect(hass, freezer)
    await _later(hass, freezer, seconds=31)
    assert len(starts) == 2 and not problems
    await _later(hass, freezer, seconds=91)
    assert len(starts) == 2 and len(problems) == 1
    assert "Fernstart" in problems[0].data["text"]


async def test_home_connect_tries_again_after_a_refusal(
    hass: HomeAssistant, freezer, planner
) -> None:
    """The door was still open: the second try keeps the start time and nothing is reported."""
    freezer.move_to(START)
    _dev, starts, problems = await _home_connect(hass, freezer)
    await _later(hass, freezer, seconds=31)
    delays = [start.data["b_s_h_common_option_start_in_relative"] for start in starts]
    assert delays == [7200, 7169]
    hass.states.async_set("sensor.dish_state", "delayedstart")
    await _settle()
    await _later(hass, freezer, minutes=5)
    assert len(starts) == 2 and not problems


async def _any(hass: HomeAssistant, **inputs: Any) -> tuple[list[Any], list[Any]]:
    device = _device(hass, DOMAIN, "sensor.own")
    starts = async_capture_events(hass, "my_start")
    action = [{"event": "my_start", "event_data": {"delay": "{{ plan.delay_seconds }}"}}]
    problems = await _automation(
        hass,
        "any_appliance",
        {
            "appliance": device,
            "start_trigger": [{"trigger": "event", "event_type": "plan_it"}],
            "start_action": action,
            **inputs,
        },
    )
    hass.bus.async_fire("plan_it")
    await _settle()
    return starts, problems


async def test_any_appliance_waits_and_starts(hass: HomeAssistant, freezer, planner) -> None:
    """Without a status entity the action runs once."""
    freezer.move_to(START)
    starts, problems = await _any(hass)
    assert not starts
    await _later(hass, freezer, hours=2, seconds=1)
    await _later(hass, freezer, minutes=10)
    assert len(starts) == 1 and not problems


async def test_any_appliance_hands_over_the_delay(hass: HomeAssistant, freezer, planner) -> None:
    """The user's action gets the delay; an unchanged status repeats it and is reported."""
    freezer.move_to(START)
    hass.states.async_set("sensor.lg", "standby")
    starts, problems = await _any(hass, method="delay", status="sensor.lg")
    assert starts[0].data["delay"] == 7200
    for _ in range(3):
        await _later(hass, freezer, minutes=3, seconds=1)
    assert len(starts) == 3 and len(problems) == 1


async def test_any_appliance_changed_by_hand_is_left_alone(
    hass: HomeAssistant, freezer, planner
) -> None:
    freezer.move_to(START)
    hass.states.async_set("sensor.lg", "standby")
    starts, problems = await _any(hass, status="sensor.lg")
    hass.states.async_set("sensor.lg", "running")
    await _later(hass, freezer, hours=3)
    assert not starts and not problems


async def test_any_appliance_without_a_plan(hass: HomeAssistant, freezer, planner) -> None:
    freezer.move_to(START)
    planner["delay"] = None
    starts, problems = await _any(hass)
    assert len(problems) == 1 and not starts

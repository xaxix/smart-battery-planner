"""Robustness: plan vs. measurement, broken device integrations, failing controls."""

from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

from pytest_homeassistant_custom_component.common import MockConfigEntry, async_mock_service

from custom_components.smart_battery_planner import diagnose
from custom_components.smart_battery_planner.const import DOMAIN, Action
from custom_components.smart_battery_planner.controller import BatteryController
from custom_components.smart_battery_planner.coordinator import SmartBatteryCoordinator
from custom_components.smart_battery_planner.health import (
    MISMATCH_AFTER,
    Watchdog,
    broken_device_entries,
    charge_without_power,
    holding_but_discharging,
)
from custom_components.smart_battery_planner.repairs import ReloadEntryFlow, async_create_fix_flow
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er, issue_registry as ir

NOW = datetime(2026, 12, 13, 14, tzinfo=UTC)


def test_watchdog_counts_only_lasting_conditions() -> None:
    dog = Watchdog()
    assert not dog.lasting("x", True, NOW, MISMATCH_AFTER)
    assert dog.lasting("x", True, NOW + MISMATCH_AFTER, MISMATCH_AFTER)
    assert dog.minutes("x", NOW + MISMATCH_AFTER) == 10
    assert not dog.lasting("x", False, NOW + MISMATCH_AFTER, MISMATCH_AFTER)
    assert dog.minutes("x", NOW) == 0


def test_mismatch_conditions() -> None:
    assert charge_without_power(True, 3.0, 0.5, 1.0)
    assert not charge_without_power(True, 205.0, 0.5, 1.0)
    assert not charge_without_power(True, 0.0, 0.99, 1.0)  # full: the BMS stops by itself
    assert not charge_without_power(False, 0.0, 0.5, 1.0)
    assert not charge_without_power(True, None, 0.5, 1.0)  # no plug measured
    assert holding_but_discharging(True, 350.0, 20.0)
    assert not holding_but_discharging(True, 250.0, 240.0)  # PV passed through
    assert not holding_but_discharging(True, None, None)
    assert not holding_but_discharging(False, 350.0, 0.0)


async def test_broken_device_entries(hass: HomeAssistant) -> None:
    """Only loaded-but-failed, enabled entries of the used entities count."""
    broken = MockConfigEntry(domain="ecoflow_cloud", title="Home_internal")
    broken.add_to_hass(hass)
    broken.mock_state(hass, ConfigEntryState.SETUP_ERROR)
    fine = MockConfigEntry(domain="test_plug", title="Plug")
    fine.add_to_hass(hass)
    fine.mock_state(hass, ConfigEntryState.LOADED)
    registry = er.async_get(hass)
    registry.async_get_or_create(
        "number", "ecoflow_cloud", "a", config_entry=broken, suggested_object_id="ac_power"
    )
    registry.async_get_or_create(
        "sensor", "ecoflow_cloud", "b", config_entry=broken, suggested_object_id="soc"
    )
    registry.async_get_or_create(
        "switch", "test_plug", "c", config_entry=fine, suggested_object_id="plug"
    )
    found = broken_device_entries(
        hass, ["number.ac_power", "sensor.soc", "switch.plug", "sensor.unknown"]
    )
    assert [e.entry_id for e in found] == [broken.entry_id]


async def test_failing_commands_are_timed(hass: HomeAssistant) -> None:
    """A failing command is remembered with its first time, and forgotten once it works."""
    hass.states.async_set("switch.plug", "off")

    async def fail(_call):
        raise HomeAssistantError("offline")

    hass.services.async_register("switch", "turn_on", fail)
    ctrl = BatteryController(hass, {"charge_switch": "switch.plug"})
    await ctrl.async_apply(Action.CHARGE)
    first = ctrl.failing["switch.plug"]
    await ctrl.async_apply(Action.CHARGE, force=True)
    assert ctrl.failing["switch.plug"] == first
    hass.services.async_remove("switch", "turn_on")
    async_mock_service(hass, "switch", "turn_on")
    await ctrl.async_apply(Action.CHARGE, force=True)
    assert ctrl.failing == {}


def _coordinator(hass: HomeAssistant, entry: MockConfigEntry) -> SimpleNamespace:
    c = SimpleNamespace(hass=hass, config_entry=entry, _health_issues=set())
    c.watchdog = Watchdog()
    c.controller = SimpleNamespace(
        failing={},
        controlled_entities=["number.ac_power"],
        last_action=Action.CHARGE,
        pulse_active=False,
    )
    c._started = NOW - timedelta(hours=1)
    c.options = {}
    return c


async def test_health_issues_are_created_and_removed(hass: HomeAssistant) -> None:
    """Problems become repair issues; solved ones disappear again."""
    own = MockConfigEntry(domain=DOMAIN, title="Balkon")
    own.add_to_hass(hass)
    device = MockConfigEntry(domain="ecoflow_cloud", title="Home_internal")
    device.add_to_hass(hass)
    c = _coordinator(hass, own)
    issues = ir.async_get(hass)
    C = SmartBatteryCoordinator
    C._sync_health_issues(c, {"charge_no_power": {"minutes": 12}}, [device])
    assert issues.async_get_issue(DOMAIN, f"charge_no_power_{own.entry_id}") is not None
    fixable = issues.async_get_issue(DOMAIN, f"device_not_loaded_{device.entry_id}_{own.entry_id}")
    assert (
        fixable is not None and fixable.is_fixable and fixable.data == {"entry_id": device.entry_id}
    )
    C._sync_health_issues(c, {}, [])
    assert issues.async_get_issue(DOMAIN, f"charge_no_power_{own.entry_id}") is None
    assert c._health_issues == set()


async def test_failing_controls_after_twenty_minutes(hass: HomeAssistant) -> None:
    own = MockConfigEntry(domain=DOMAIN, title="Balkon")
    c = _coordinator(hass, own)
    c.controller.failing = {"number.out": NOW - timedelta(minutes=5)}
    assert SmartBatteryCoordinator._failing_controls(c, NOW) is None
    c.controller.failing = {"number.out": NOW - timedelta(minutes=25), "switch.plug": NOW}
    assert SmartBatteryCoordinator._failing_controls(c, NOW) == {
        "entities": "number.out",
        "minutes": 25,
    }
    c._started = NOW
    assert SmartBatteryCoordinator._broken_devices(c, NOW) == []  # still starting


async def test_reload_fix_flow(hass: HomeAssistant, monkeypatch) -> None:
    """Confirming the repair reloads the device integration."""
    device = MockConfigEntry(domain="ecoflow_cloud", title="Home_internal")
    device.add_to_hass(hass)
    reloaded = []

    async def reload(entry_id):
        reloaded.append(entry_id)
        return True

    monkeypatch.setattr(hass.config_entries, "async_reload", reload)
    flow = await async_create_fix_flow(hass, "x", {"entry_id": device.entry_id})
    assert isinstance(flow, ReloadEntryFlow)
    flow.hass = hass
    form = await flow.async_step_init()
    assert form["step_id"] == "confirm" and form["description_placeholders"] == {
        "name": "Home_internal"
    }
    done = await flow.async_step_confirm({})
    assert done["type"] == "create_entry" and reloaded == [device.entry_id]


def test_health_checks() -> None:
    checks = diagnose.health_checks(
        {
            "charge_no_power": {"minutes": 12},
            "device_abc": {"name": "EcoFlow", "domain": "ecoflow_cloud"},
        }
    )
    assert [(c["id"], c["level"]) for c in checks] == [
        ("charge_no_power", "warn"),
        ("device_not_loaded", "error"),
    ]

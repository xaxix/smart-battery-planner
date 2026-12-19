"""Battery controller: regulation, release, unavailable entities and failing services."""

from unittest.mock import patch

from pytest_homeassistant_custom_component.common import async_mock_service

from custom_components.smart_battery_planner import controller as controller_module
from custom_components.smart_battery_planner.const import Action
from custom_components.smart_battery_planner.controller import BatteryController
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.exceptions import HomeAssistantError

NUMBER = {"min": 0, "max": 800, "step": 1}
MODES = ["Storage", "Supply"]
FOLLOW = {
    "discharge_power_number": "number.out",
    "discharge_mode": "follow_grid",
    "max_discharge_power": 800,
    "discharge_fixed_power": 250,
}
FIXED = {
    "discharge_power_number": "number.out",
    "discharge_mode": "fixed",
    "discharge_fixed_power": 200,
    "max_discharge_power": 600,
}


def _values(calls: list[ServiceCall]) -> list[float]:
    return [call.data["value"] for call in calls]


def test_controlled_entities_only_lists_configured_ones(hass: HomeAssistant) -> None:
    ctrl = BatteryController(
        hass, {"charge_switch": "switch.charge", "discharge_power_number": "number.out"}
    )
    assert ctrl.controlled_entities == ["switch.charge", "number.out"]
    assert BatteryController(hass, {}).controlled_entities == []


async def test_charge_power_number_follows_the_action(hass: HomeAssistant) -> None:
    hass.states.async_set("number.charge", "0", {"min": 0, "max": 1200, "step": 1})
    calls = async_mock_service(hass, "number", "set_value")
    ctrl = BatteryController(
        hass, {"charge_power_number": "number.charge", "max_charge_power": 600}
    )
    await ctrl.async_apply(Action.CHARGE)
    assert _values(calls) == [600]
    hass.states.async_set("number.charge", "600", {"min": 0, "max": 1200, "step": 1})
    await ctrl.async_apply(Action.HOLD)
    assert _values(calls) == [600, 0]


async def test_regulate_follows_grid_while_discharging(hass: HomeAssistant) -> None:
    hass.states.async_set("number.out", "100", NUMBER)
    calls = async_mock_service(hass, "number", "set_value")
    ctrl = BatteryController(hass, FOLLOW)
    await ctrl.async_apply(Action.DISCHARGE, grid_power_w=5)
    assert calls == []  # within the deadband: output stays at 100 W
    await ctrl.async_regulate(300)
    assert _values(calls) == [390]  # 100 + 300 - 10 W import bias
    await ctrl.async_regulate(500)
    assert _values(calls) == [390]  # rate limited


async def test_regulate_ignores_other_states(hass: HomeAssistant) -> None:
    hass.states.async_set("number.out", "100", NUMBER)
    calls = async_mock_service(hass, "number", "set_value")
    await BatteryController(hass, FIXED).async_regulate(300)  # fixed output
    ctrl = BatteryController(hass, FOLLOW)
    ctrl.last_action = Action.CHARGE
    await ctrl.async_regulate(300)
    ctrl.last_action = Action.HOLD
    await ctrl.async_regulate(300)  # holding without a PV sensor: nothing to pass through
    assert calls == []


async def test_regulate_while_holding_passes_pv_through(hass: HomeAssistant) -> None:
    hass.states.async_set("number.out", "0", NUMBER)
    calls = async_mock_service(hass, "number", "set_value")
    ctrl = BatteryController(hass, FOLLOW)
    await ctrl.async_regulate_feed_in(150)
    ctrl.last_action = Action.HOLD
    await ctrl.async_regulate(400)
    assert _values(calls) == [150]  # demand 390 W, but never more than PV


async def test_regulate_feed_in(hass: HomeAssistant) -> None:
    hass.states.async_set("number.out", "0", NUMBER)
    calls = async_mock_service(hass, "number", "set_value")
    ctrl = BatteryController(hass, FIXED)
    ctrl.last_action = Action.FEED_IN
    await ctrl.async_regulate_feed_in(900)
    assert _values(calls) == [600]  # capped at the maximum discharge power

    ctrl = BatteryController(hass, FIXED)
    ctrl.last_action = Action.HOLD
    await ctrl.async_regulate_feed_in(120)
    assert _values(calls) == [600, 120]  # PV below the fixed output

    ctrl = BatteryController(hass, FIXED)
    ctrl.last_action = Action.CHARGE
    await ctrl.async_regulate_feed_in(500)
    assert _values(calls) == [600, 120]


async def test_regulate_feed_in_without_output_number(hass: HomeAssistant) -> None:
    calls = async_mock_service(hass, "number", "set_value")
    ctrl = BatteryController(hass, {"charge_switch": "switch.charge"})
    ctrl.last_action = Action.FEED_IN
    await ctrl.async_regulate_feed_in(500)
    assert calls == []


async def test_feed_in_without_pv_reading_stops_output(hass: HomeAssistant) -> None:
    hass.states.async_set("number.out", "300", NUMBER)
    calls = async_mock_service(hass, "number", "set_value")
    await BatteryController(hass, FIXED).async_apply(Action.FEED_IN)
    assert _values(calls) == [0]


async def test_feed_in_without_max_power_passes_all_pv(hass: HomeAssistant) -> None:
    hass.states.async_set("number.out", "0", {"min": 0, "max": 2000, "step": 1})
    calls = async_mock_service(hass, "number", "set_value")
    ctrl = BatteryController(hass, {"discharge_power_number": "number.out"})
    await ctrl.async_apply(Action.FEED_IN, pv_production_w=1500)
    assert _values(calls) == [1500]


async def test_discharge_without_grid_reading(hass: HomeAssistant) -> None:
    """No grid reading: keep the current output, or start with the fixed power."""
    hass.states.async_set("number.out", "0", NUMBER)
    calls = async_mock_service(hass, "number", "set_value")
    await BatteryController(hass, FOLLOW).async_apply(Action.DISCHARGE)
    assert _values(calls) == [250]
    hass.states.async_set("number.out", "150", NUMBER)
    await BatteryController(hass, FOLLOW).async_apply(Action.DISCHARGE)
    assert _values(calls) == [250]


async def test_non_numeric_output_counts_as_zero(hass: HomeAssistant) -> None:
    hass.states.async_set("number.out", "n/a", NUMBER)
    calls = async_mock_service(hass, "number", "set_value")
    await BatteryController(hass, FOLLOW).async_apply(Action.DISCHARGE, grid_power_w=300)
    assert _values(calls) == [290]


async def test_missing_output_number_is_skipped(hass: HomeAssistant) -> None:
    calls = async_mock_service(hass, "number", "set_value")
    ctrl = BatteryController(hass, FOLLOW)
    ctrl.last_action = Action.DISCHARGE
    await ctrl.async_regulate(300)
    assert calls == []


async def test_unavailable_is_skipped_unknown_is_written(hass: HomeAssistant) -> None:
    """Unavailable: the device is gone. Unknown: it is there, only the value is missing."""
    hass.states.async_set("switch.charge", "unavailable")
    hass.states.async_set("select.mode", "unknown", {"options": MODES})
    switch_calls = async_mock_service(hass, "switch", "turn_on")
    select_calls = async_mock_service(hass, "select", "select_option")
    ctrl = BatteryController(
        hass,
        {
            "charge_switch": "switch.charge",
            "mode_select": "select.mode",
            "select_option_charge": "Storage",
        },
    )
    await ctrl.async_apply(Action.CHARGE)
    assert switch_calls == []
    assert [c.data["option"] for c in select_calls] == ["Storage"]
    await ctrl.async_apply(Action.CHARGE, force=True)
    assert len(select_calls) == 1  # unknown values are retried every few minutes only


async def test_unknown_number_and_switch_get_their_target(hass: HomeAssistant) -> None:
    """After a restart a cloud device's setting can stay unknown until it is written."""
    hass.states.async_set("number.output", "unknown", {"min": 0, "max": 800, "step": 1})
    hass.states.async_set("switch.charge", "unknown")
    numbers = async_mock_service(hass, "number", "set_value")
    offs = async_mock_service(hass, "switch", "turn_off")
    ctrl = BatteryController(
        hass, {"discharge_power_number": "number.output", "charge_switch": "switch.charge"}
    )
    await ctrl.async_apply(Action.HOLD)
    assert [c.data["value"] for c in numbers] == [0]
    assert [c.data["entity_id"] for c in offs] == ["switch.charge"]
    await ctrl.async_apply(Action.HOLD)
    assert len(numbers) == 1 and len(offs) == 1


async def test_select_skips_current_and_unknown_options(hass: HomeAssistant) -> None:
    hass.states.async_set("select.mode", "Storage", {"options": MODES})
    calls = async_mock_service(hass, "select", "select_option")
    ctrl = BatteryController(
        hass,
        {
            "mode_select": "select.mode",
            "select_option_charge": "Storage",
            "select_option_discharge": "Turbo",  # not offered by the select
        },
    )
    await ctrl.async_apply(Action.CHARGE)
    await ctrl.async_apply(Action.DISCHARGE)
    assert calls == []


async def test_release_resets_charge_power_and_mode(hass: HomeAssistant) -> None:
    hass.states.async_set("number.charge", "500", {"min": 0, "max": 1200, "step": 1})
    hass.states.async_set("select.mode", "Storage", {"options": MODES})
    numbers = async_mock_service(hass, "number", "set_value")
    selects = async_mock_service(hass, "select", "select_option")
    ctrl = BatteryController(
        hass,
        {
            "charge_power_number": "number.charge",
            "mode_select": "select.mode",
            "select_option_charge": "Storage",
            "select_option_hold": "Supply",
        },
    )
    ctrl.last_action = Action.CHARGE
    await ctrl.async_release()
    assert _values(numbers) == [0]
    assert [call.data["option"] for call in selects] == ["Supply"]  # hold option as fallback
    assert ctrl.last_action is None


async def test_release_keeps_mode_when_not_charging(hass: HomeAssistant) -> None:
    hass.states.async_set("select.mode", "Supply", {"options": MODES})
    selects = async_mock_service(hass, "select", "select_option")
    ctrl = BatteryController(
        hass,
        {
            "mode_select": "select.mode",
            "select_option_charge": "Storage",
            "select_option_discharge": "Supply",
        },
    )
    await ctrl.async_release()
    assert selects == []


async def test_failing_service_is_reported_once_and_recovery_logged(
    hass: HomeAssistant,
) -> None:
    hass.states.async_set("switch.charge", "off")
    attempts: list[str] = []
    healthy = False

    async def turn_on(call: ServiceCall) -> None:
        attempts.append(call.data["entity_id"])
        if not healthy:
            raise HomeAssistantError("cloud offline")

    hass.services.async_register("switch", "turn_on", turn_on)
    async_mock_service(hass, "switch", "turn_off")
    ctrl = BatteryController(hass, {"charge_switch": "switch.charge"})
    with patch.object(controller_module, "_LOGGER") as logger:
        await ctrl.async_apply(Action.CHARGE)  # error is swallowed
        await ctrl.async_apply(Action.HOLD)
        await ctrl.async_apply(Action.CHARGE)  # fails again: no second warning
        assert logger.warning.call_count == 1
        assert logger.info.call_count == 0
        healthy = True
        await ctrl.async_apply(Action.HOLD)
        await ctrl.async_apply(Action.CHARGE)
        assert logger.info.call_count == 1  # "works again"
        healthy = False
        await ctrl.async_apply(Action.HOLD)
        await ctrl.async_apply(Action.CHARGE)
        assert logger.warning.call_count == 2  # a new failure is reported again
    assert attempts == ["switch.charge"] * 4


async def test_charge_power_stays_at_maximum_with_a_switch(hass: HomeAssistant) -> None:
    """With a switch for charging, the power setting is never lowered (offline-safe)."""
    hass.states.async_set("number.charge", "200", {"min": 200, "max": 2400, "step": 100})
    hass.states.async_set("switch.plug", "off")
    calls = async_mock_service(hass, "number", "set_value")
    async_mock_service(hass, "switch", "turn_on")
    async_mock_service(hass, "switch", "turn_off")
    ctrl = BatteryController(
        hass,
        {
            "charge_switch": "switch.plug",
            "charge_power_number": "number.charge",
            "max_charge_power": 2400,
        },
    )
    assert ctrl.keeps_charge_power
    await ctrl.async_apply(Action.HOLD)
    assert _values(calls) == [2400]  # set to the maximum while not charging, too
    hass.states.async_set("number.charge", "2400", {"min": 200, "max": 2400, "step": 100})
    await ctrl.async_apply(Action.CHARGE)
    await ctrl.async_apply(Action.HOLD)
    assert _values(calls) == [2400]  # nothing to change
    # Changed elsewhere (app) or back online with a lower value: set again right away.
    hass.states.async_set("number.charge", "200", {"min": 200, "max": 2400, "step": 100})
    await ctrl.async_apply(Action.HOLD, force=True)
    assert _values(calls) == [2400, 2400]
    # Unloading switches charging off but keeps the power setting.
    await ctrl.async_release()
    assert _values(calls) == [2400, 2400]

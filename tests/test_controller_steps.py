"""Number steps: coarse steps (e.g. EcoFlow 'Custom Load Power', 100 W) are UI hints."""

import pytest
from pytest_homeassistant_custom_component.common import async_mock_service

from custom_components.smart_battery_planner.const import Action
from custom_components.smart_battery_planner.controller import BatteryController
from homeassistant.core import HomeAssistant

OPTIONS = {
    "discharge_power_number": "number.load",
    "discharge_mode": "follow_grid",
    "max_discharge_power": 800,
}


async def _apply(hass: HomeAssistant, step: float, pv: float) -> list[float]:
    hass.states.async_set("number.load", "0", {"min": 0, "max": 800, "step": step})
    calls = async_mock_service(hass, "number", "set_value")
    controller = BatteryController(hass, OPTIONS)
    await controller.async_apply(Action.HOLD, grid_power_w=300, pv_production_w=pv)
    return [call.data["value"] for call in calls]


async def test_hold_passes_pv_through_despite_coarse_step(hass: HomeAssistant) -> None:
    """Holding with 45 W PV sets 45 W - not 0 W rounded to a 100 W step."""
    assert await _apply(hass, 100, 45) == [45]


async def test_fine_steps_are_still_respected(hass: HomeAssistant) -> None:
    """A fine step that a device really needs (here 5 W) is kept."""
    assert await _apply(hass, 5, 47) == [45]


@pytest.mark.parametrize(
    ("options", "target"),
    [
        ({"layout": "hybrid"}, 0),
        ({"battery_power_entity": "sensor.battery"}, 0),  # settings from before 2.0
        ({"layout": "other", "battery_power_entity": "sensor.battery"}, 0),
        ({"layout": "portable", "battery_power_entity": "sensor.battery"}, 200),
        ({"layout": "portable"}, 200),
        ({}, 200),
    ],
)
async def test_hybrid_inverter_holds_without_discharging(
    hass: HomeAssistant, options: dict[str, str], target: float
) -> None:
    """The setting of a hybrid inverter limits the battery only: PV needs no share of it."""
    hass.states.async_set("number.load", "100", {"min": 0, "max": 5000, "step": 1})
    calls = async_mock_service(hass, "number", "set_value")
    controller = BatteryController(hass, OPTIONS | options)
    for action in (Action.HOLD, Action.FEED_IN):
        calls.clear()
        controller._last_write.clear()
        await controller.async_apply(action, grid_power_w=300, pv_production_w=200)
        assert [call.data["value"] for call in calls] == [target]
    # The regulation that follows the meter and PV does not raise it either.
    await controller.async_apply(Action.HOLD, grid_power_w=300, pv_production_w=200)
    calls.clear()
    controller._last_write.clear()
    await controller.async_regulate(300)
    await controller.async_regulate_feed_in(200)
    assert {call.data["value"] for call in calls} == {target}


async def test_hybrid_inverter_still_supplies_the_house(hass: HomeAssistant) -> None:
    """While discharging the battery follows the grid meter as before."""
    hass.states.async_set("number.load", "0", {"min": 0, "max": 5000, "step": 1})
    calls = async_mock_service(hass, "number", "set_value")
    controller = BatteryController(hass, OPTIONS | {"layout": "hybrid"})
    await controller.async_apply(Action.DISCHARGE, grid_power_w=300, pv_production_w=200)
    assert [call.data["value"] for call in calls] == [290]

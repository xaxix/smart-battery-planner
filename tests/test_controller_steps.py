"""Number steps: coarse steps (e.g. EcoFlow 'Custom Load Power', 100 W) are UI hints."""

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

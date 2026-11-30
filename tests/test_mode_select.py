"""Mode select (e.g. EcoFlow PowerStream 'Power supply mode') and PV pass-through."""

from pytest_homeassistant_custom_component.common import async_mock_service

from custom_components.smart_battery_planner.config_flow import suggest_select_mapping
from custom_components.smart_battery_planner.const import DOMAIN, Action
from custom_components.smart_battery_planner.controller import BatteryController
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType

ECOFLOW = ["Prioritize power supply", "Prioritize power storage"]


def test_suggest_mapping_ecoflow():
    """Grid charging stores; holding uses the supply option when the output is controllable."""
    with_setpoint = suggest_select_mapping(ECOFLOW, True)
    assert with_setpoint == {
        "select_option_charge": "Prioritize power storage",
        "select_option_hold": "Prioritize power supply",
        "select_option_discharge": "Prioritize power supply",
        "select_option_feed_in": "Prioritize power supply",
    }
    assert (
        suggest_select_mapping(ECOFLOW, False)["select_option_hold"] == "Prioritize power storage"
    )


async def test_controller_select_and_hold_pass_through(hass: HomeAssistant) -> None:
    """Hold: storage option, output = min(PV, base load). Discharge: supply option."""
    hass.states.async_set("select.mode", "Prioritize power supply", {"options": ECOFLOW})
    hass.states.async_set("number.out", "0", {"min": 0, "max": 800, "step": 1})
    select = async_mock_service(hass, "select", "select_option")
    number = async_mock_service(hass, "number", "set_value")
    ctrl = BatteryController(
        hass,
        {
            "mode_select": "select.mode",
            "select_option_hold": "Prioritize power storage",
            "select_option_discharge": "Prioritize power supply",
            "discharge_power_number": "number.out",
            "discharge_fixed_power": 200,
            "max_discharge_power": 800,
        },
    )
    await ctrl.async_apply(Action.HOLD, pv_production_w=500)
    assert select[-1].data["option"] == "Prioritize power storage"
    assert number[-1].data["value"] == 200  # PV covers the base load, rest charges

    await ctrl.async_apply(Action.HOLD, pv_production_w=120)
    # rate limit applies within the same action; force a new action cycle
    hass.states.async_set("select.mode", "Prioritize power storage", {"options": ECOFLOW})
    await ctrl.async_apply(Action.DISCHARGE)
    assert select[-1].data["option"] == "Prioritize power supply"
    assert number[-1].data["value"] == 200


async def test_hold_without_pv_sensor_holds_fully(hass: HomeAssistant) -> None:
    hass.states.async_set("number.out", "300", {"min": 0, "max": 800, "step": 1})
    number = async_mock_service(hass, "number", "set_value")
    ctrl = BatteryController(
        hass, {"discharge_power_number": "number.out", "discharge_fixed_power": 200}
    )
    await ctrl.async_apply(Action.HOLD)
    assert number[-1].data["value"] == 0


async def test_flow_mode_select_step(hass: HomeAssistant) -> None:
    """Choosing a mode select opens the mapping step with suggestions."""
    hass.states.async_set("sensor.soc", "50", {"unit_of_measurement": "%"})
    hass.states.async_set("sensor.price", "0.3", {"unit_of_measurement": "EUR/kWh"})
    hass.states.async_set(
        "select.mode",
        "Prioritize power storage",
        {"options": ECOFLOW, "friendly_name": "Power supply mode"},
    )
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})  # assistant
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {
            "name": "x",
            "soc_entity": "sensor.soc",
            "capacity_kwh": 4,
            "min_soc": 10,
            "max_soc": 100,
            "max_charge_power": 2400,
            "max_discharge_power": 800,
            "round_trip_efficiency": 85,
            "use_measured_efficiency": True,
        },
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"price_source": "sensor", "price_entity": "sensor.price"}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"mode_select": "select.mode"}
    )
    assert result["step_id"] == "control_select"
    assert result["description_placeholders"]["entity"] == "Power supply mode"
    suggested = {
        str(k): (k.description or {}).get("suggested_value") for k in result["data_schema"].schema
    }
    assert suggested["select_option_hold"] == "Prioritize power storage"
    assert suggested["select_option_discharge"] == "Prioritize power supply"
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["errors"] == {"base": "select_mapping_required"}
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {
            "select_option_hold": "Prioritize power storage",
            "select_option_discharge": "Prioritize power supply",
        },
    )
    assert result["step_id"] == "measurement"
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["options"]["select_option_hold"] == "Prioritize power storage"

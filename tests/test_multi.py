"""Several battery systems in one installation."""

from pytest_homeassistant_custom_component.common import MockConfigEntry, async_mock_service

from custom_components.smart_battery_planner.const import DOMAIN
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import entity_registry as er

from .test_init import _flat_tibber

BASE = {
    "capacity_kwh": 2.0,
    "max_charge_power": 800,
    "max_discharge_power": 800,
    "price_source": "tibber",
    "grid_power_entity": "sensor.grid_power",
    "discharge_mode": "follow_grid",
    "load_share": 50,
    "base_load": 300,
}


async def test_two_instances_share_household(hass: HomeAssistant) -> None:
    """Both run side by side with own entities; load and regulation are split."""
    _flat_tibber(hass, lambda i: 0.30)
    hass.states.async_set("sensor.grid_power", "400", {"unit_of_measurement": "W"})
    for name in ("a", "b"):
        hass.states.async_set(f"sensor.soc_{name}", "60", {"unit_of_measurement": "%"})
        hass.states.async_set(f"number.output_{name}", "0", {"min": 0, "max": 800, "step": 1})
    async_mock_service(hass, "number", "set_value")

    entries = []
    for name in ("a", "b"):
        entry = MockConfigEntry(
            domain=DOMAIN,
            title=f"Battery {name.upper()}",
            unique_id=f"sensor.soc_{name}",
            options={
                **BASE,
                "soc_entity": f"sensor.soc_{name}",
                "discharge_power_number": f"number.output_{name}",
            },
        )
        entry.add_to_hass(hass)
        entries.append(entry)
        assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    assert all(e.state is ConfigEntryState.LOADED for e in entries)
    assert hass.states.get("sensor.battery_a_action") is not None
    assert hass.states.get("sensor.battery_b_action") is not None
    # 300 W base load * 24 h * 50 %
    assert entries[0].runtime_data.data.load_next_24h == 3.6
    # Rarely used sensors are disabled by default.
    assert hass.states.get("sensor.battery_a_consumption_forecast_24_h") is None
    # Each instance regulates only its share of the grid exchange.
    assert entries[0].runtime_data._grid_power() == 200
    # Unique ids differ per instance
    ids = {
        e.unique_id
        for e in er.async_get(hass).entities.values()
        if e.platform == DOMAIN and e.unique_id.endswith("_action")
    }
    assert len(ids) == 2


async def test_second_instance_flow(hass: HomeAssistant) -> None:
    """Default name is numbered, detection skips the used battery, controls are exclusive."""
    MockConfigEntry(
        domain=DOMAIN,
        title="Smart Battery Planner",
        unique_id="sensor.soc_a",
        options={**BASE, "soc_entity": "sensor.soc_a", "charge_switch": "switch.plug_a"},
    ).add_to_hass(hass)
    ent = er.async_get(hass)
    for name in ("a", "b"):
        entry = ent.async_get_or_create(
            "sensor",
            "my_battery",
            f"soc_{name}",
            suggested_object_id=f"battery_{name}_state_of_charge",
            original_name="State of Charge",
            original_device_class="battery",
        )
        hass.states.async_set(entry.entity_id, "50", {"unit_of_measurement": "%"})
    # first instance uses battery a
    hass.config_entries.async_update_entry(
        hass.config_entries.async_entries(DOMAIN)[0],
        options={
            **BASE,
            "soc_entity": "sensor.battery_a_state_of_charge",
            "charge_switch": "switch.plug_a",
        },
    )
    hass.states.async_set("switch.plug_a", "off")

    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})

    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})  # assistant
    assert result["type"] is FlowResultType.FORM
    schema_defaults = {
        str(k): k.default()
        for k in result["data_schema"].schema
        if callable(getattr(k, "default", None))
    }
    assert schema_defaults["name"] == "Smart Battery Planner 2"
    suggested = {
        str(k): (k.description or {}).get("suggested_value") for k in result["data_schema"].schema
    }
    assert suggested["soc_entity"] == "sensor.battery_b_state_of_charge"

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {
            "name": "Zweite",
            "soc_entity": "sensor.battery_b_state_of_charge",
            "capacity_kwh": 2,
            "min_soc": 10,
            "max_soc": 100,
            "max_charge_power": 800,
            "max_discharge_power": 800,
            "round_trip_efficiency": 85,
            "use_measured_efficiency": True,
        },
    )
    hass.states.async_set("sensor.price", "0.3", {"unit_of_measurement": "EUR/kWh"})
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"price_source": "sensor", "price_entity": "sensor.price"}
    )
    assert result["step_id"] == "control"
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"charge_switch": "switch.plug_a"}
    )
    assert result["errors"] == {"charge_switch": "entity_in_use"}

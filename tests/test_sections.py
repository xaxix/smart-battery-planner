"""Collapsed 'Advanced' sections keep the setup short."""

from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.smart_battery_planner.const import DOMAIN
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType, section


def _visible(result) -> list[str]:
    return [str(k) for k, v in result["data_schema"].schema.items() if not isinstance(v, section)]


async def test_setup_with_visible_fields_only(hass: HomeAssistant) -> None:
    """Only the visible fields are filled in; advanced settings get their defaults."""
    hass.states.async_set("sensor.soc", "50", {"unit_of_measurement": "%"})
    hass.states.async_set("sensor.price", "0.3", {"unit_of_measurement": "EUR/kWh"})
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    assert _visible(result) == [
        "name",
        "soc_entity",
        "capacity_kwh",
        "max_charge_power",
        "max_discharge_power",
    ]
    assert "advanced" in [str(k) for k in result["data_schema"].schema]
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {
            "name": "x",
            "soc_entity": "sensor.soc",
            "capacity_kwh": 2,
            "max_charge_power": 800,
            "max_discharge_power": 800,
        },
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"price_source": "sensor", "price_entity": "sensor.price"}
    )
    assert result["step_id"] == "control"  # strategy is configured later in the options
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    options = result["options"]
    assert options["min_soc"] == 10 and options["max_soc"] == 100
    assert options["round_trip_efficiency"] == 85
    assert options["soc_estimate"] is True
    assert "advanced" not in options  # stored flat, as before


async def test_options_prefill_inside_sections(hass: HomeAssistant) -> None:
    """Values of collapsed fields are pre-filled in the options."""
    hass.states.async_set("sensor.soc", "50", {"unit_of_measurement": "%"})
    entry = MockConfigEntry(
        domain=DOMAIN,
        unique_id="sensor.soc",
        options={
            "soc_entity": "sensor.soc",
            "capacity_kwh": 4.0,
            "max_charge_power": 2400,
            "max_discharge_power": 800,
            "min_soc": 5,
            "price_source": "tibber",
        },
    )
    entry.add_to_hass(hass)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"next_step_id": "battery"}
    )
    advanced = next(v for k, v in result["data_schema"].schema.items() if str(k) == "advanced")
    suggested = {
        str(k): (k.description or {}).get("suggested_value") for k in advanced.schema.schema
    }
    assert suggested["min_soc"] == 5


async def test_options_prefill_defaults_for_missing_settings(hass: HomeAssistant) -> None:
    """Settings an older version did not store are shown with their default."""
    hass.states.async_set("sensor.soc", "50", {"unit_of_measurement": "%"})
    entry = MockConfigEntry(
        domain=DOMAIN,
        unique_id="sensor.soc",
        options={
            "soc_entity": "sensor.soc",
            "capacity_kwh": 4.0,
            "max_charge_power": 2400,
            "max_discharge_power": 800,
            "price_source": "tibber",
            "grid_charge_energy_entity": "sensor.grid_charged",
            "learning_days": 14,
        },
    )
    entry.add_to_hass(hass)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"next_step_id": "measurement"}
    )
    advanced = next(v for k, v in result["data_schema"].schema.items() if str(k) == "advanced")
    suggested = {
        str(k): (k.description or {}).get("suggested_value") for k in advanced.schema.schema
    }
    assert suggested["base_load"] == 300
    assert suggested["load_share"] == 100
    assert suggested["learning_days"] == 14  # stored value wins over the default
    assert suggested["grid_charge_energy_entity"] == "sensor.grid_charged"

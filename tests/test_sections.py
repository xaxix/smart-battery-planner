"""Collapsed 'Advanced' sections keep the setup short."""

from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.smart_battery_planner import devices, schemas as cf, settings
from custom_components.smart_battery_planner.const import DOMAIN
from custom_components.smart_battery_planner.settings import serialize
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType, section

from .device_helpers import change_device, frontend_initial_data, suggested


def _visible(result) -> list[str]:
    return [str(k) for k, v in result["data_schema"].schema.items() if not isinstance(v, section)]


async def test_setup_with_visible_fields_only(hass: HomeAssistant) -> None:
    """Only the visible fields are filled in; advanced settings get their defaults."""
    hass.states.async_set("sensor.soc", "50", {"unit_of_measurement": "%"})
    hass.states.async_set("sensor.price", "0.3", {"unit_of_measurement": "EUR/kWh"})
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})  # assistant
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
    result = await change_device(hass, entry, "battery")
    values = suggested(result)
    assert values["min_soc"] == 5
    assert values["max_soc"] == 100  # default of a setting an older version did not store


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
        result["flow_id"], {"next_step_id": "consumption"}
    )
    values = suggested(result)
    assert values["base_load"] == 300
    assert values["load_share"] == 100
    assert values["learning_days"] == 14  # stored value wins over the default


async def test_frontend_shows_stored_values_inside_sections(hass: HomeAssistant) -> None:
    """The form as the frontend fills it contains the stored advanced values."""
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
            "battery_ac_charge_power_entity": ["sensor.plug"],
        },
    )
    entry.add_to_hass(hass)
    result = await change_device(hass, entry, "battery")
    shown = frontend_initial_data(serialize(result["data_schema"]))
    assert shown["advanced"]["grid_charge_energy_entity"] == "sensor.grid_charged"
    assert shown["battery_ac_charge_power_entity"] == ["sensor.plug"]
    assert shown["advanced"]["round_trip_efficiency"] == 85

    # Saving the form unchanged keeps every value.
    before = dict(entry.options)
    result = await hass.config_entries.subentries.async_configure(result["flow_id"], shown)
    assert result["reason"] == "reconfigure_successful"
    assert devices.sync(hass, entry)
    assert {k: entry.options[k] for k in before} == before


def test_sections_stay_next_to_their_setting() -> None:
    """Options of a rule follow the rule; 'Advanced' comes last."""
    names = [str(m) for m in cf.sectioned(cf.strategy_schema()).schema]
    assert names.index("cheap_fill_options") == names.index("cheap_fill") + 1
    assert names.index("grid_friendly_options") == names.index("grid_friendly") + 1
    assert names[-1] == "advanced"


def test_panel_strategy_blocks() -> None:
    """In the panel every strategy rule is its own collapsible block, in order."""
    schema = cf.sectioned(cf.strategy_schema(), settings.GROUP_SECTIONS)
    assert [str(m) for m in schema.schema] == [
        "block_always_charge",
        "block_negative_prices",
        "block_cheap_fill",
        "block_load_margin",
        "block_full_charge",
        "block_grid_friendly",
        "advanced",
    ]
    data = {"block_cheap_fill": {"cheap_fill": "off", "cheap_fill_hours": 3}, "x": 1}
    assert cf.flatten(data, settings.SECTION_NAMES) == {
        "cheap_fill": "off",
        "cheap_fill_hours": 3,
        "x": 1,
    }

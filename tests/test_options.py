"""Options flow: menu, every section reachable, never stuck."""

from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.smart_battery_planner.const import DOMAIN
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType

OPTS = {
    "soc_entity": "sensor.soc",
    "capacity_kwh": 2.0,
    "min_soc": 10,
    "max_soc": 100,
    "max_charge_power": 800,
    "max_discharge_power": 800,
    "round_trip_efficiency": 85,
    "use_measured_efficiency": True,
    "price_source": "sensor",
    "price_entity": "sensor.price",
    "charge_energy_entity": "sensor.charged",  # v0.1 style single entity
}
BATTERY = {
    k: OPTS[k]
    for k in (
        "soc_entity",
        "capacity_kwh",
        "min_soc",
        "max_soc",
        "max_charge_power",
        "max_discharge_power",
        "round_trip_efficiency",
        "use_measured_efficiency",
    )
}


async def _open(hass: HomeAssistant, entry: MockConfigEntry):
    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["type"] is FlowResultType.MENU
    assert result["menu_options"] == [
        "installation",
        "battery",
        "prices",
        "strategy",
        "control",
        "measurement",
        "save",
    ]
    return result


async def _go(hass, result, option):
    return await hass.config_entries.options.async_configure(
        result["flow_id"], {"next_step_id": option}
    )


async def test_unavailable_soc_does_not_block(hass: HomeAssistant) -> None:
    """Cloud battery offline: battery settings can still be changed and saved."""
    hass.states.async_set("sensor.soc", "unavailable")
    entry = MockConfigEntry(domain=DOMAIN, options=OPTS, unique_id="sensor.soc")
    entry.add_to_hass(hass)
    result = await _go(hass, await _open(hass, entry), "battery")
    assert result["step_id"] == "battery"
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {**BATTERY, "capacity_kwh": 2.5}
    )
    assert result["type"] is FlowResultType.MENU
    result = await _go(hass, result, "save")
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options["capacity_kwh"] == 2.5
    assert entry.options["charge_energy_entity"] == ["sensor.charged"]


async def test_jump_directly_to_strategy(hass: HomeAssistant) -> None:
    """A later section is reachable without walking through the others."""
    hass.states.async_set("sensor.soc", "55", {"unit_of_measurement": "%"})
    entry = MockConfigEntry(domain=DOMAIN, options=OPTS, unique_id="sensor.soc")
    entry.add_to_hass(hass)
    result = await _go(hass, await _open(hass, entry), "strategy")
    assert result["step_id"] == "strategy"
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"always_charge_price": 8.0}
    )
    assert result["type"] is FlowResultType.MENU
    result = await _go(hass, result, "save")
    assert entry.options["always_charge_price"] == 8.0
    assert entry.options["capacity_kwh"] == 2.0  # untouched sections kept


async def test_change_soc_sensor(hass: HomeAssistant) -> None:
    """The SoC sensor can be replaced; it may not belong to another instance."""
    for entity in ("sensor.soc", "sensor.soc_new", "sensor.soc_other"):
        hass.states.async_set(entity, "50", {"unit_of_measurement": "%"})
    MockConfigEntry(
        domain=DOMAIN,
        options={**OPTS, "soc_entity": "sensor.soc_other"},
        unique_id="sensor.soc_other",
    ).add_to_hass(hass)
    entry = MockConfigEntry(domain=DOMAIN, options=OPTS, unique_id="sensor.soc")
    entry.add_to_hass(hass)

    result = await _go(hass, await _open(hass, entry), "battery")
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {**BATTERY, "soc_entity": "sensor.soc_other"}
    )
    assert result["errors"] == {"soc_entity": "entity_in_use"}
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {**BATTERY, "soc_entity": "sensor.soc_new"}
    )
    result = await _go(hass, result, "save")
    assert entry.options["soc_entity"] == "sensor.soc_new"
    assert entry.unique_id == "sensor.soc_new"


async def test_hidden_field_error_is_shown_as_base(hass: HomeAssistant) -> None:
    """Grid friendly without discharge control: error is visible in measurement step."""
    hass.states.async_set("sensor.soc", "55", {"unit_of_measurement": "%"})
    entry = MockConfigEntry(
        domain=DOMAIN, options={**OPTS, "grid_friendly": True}, unique_id="sensor.soc"
    )
    entry.add_to_hass(hass)
    result = await _go(hass, await _open(hass, entry), "measurement")
    result = await hass.config_entries.options.async_configure(result["flow_id"], {})
    assert result["type"] is FlowResultType.FORM
    assert result["errors"]["base"] == "grid_friendly_needs_discharge_number"

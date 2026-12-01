"""Sidebar panel: websocket API for overview and settings."""

from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.smart_battery_planner import PANEL_URL
from custom_components.smart_battery_planner.const import DOMAIN
from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component

from .test_init import OPTIONS, _flat_tibber


async def _setup(hass: HomeAssistant) -> MockConfigEntry:
    _flat_tibber(hass, lambda i: 0.30)
    hass.states.async_set("sensor.battery_soc", "50", {"unit_of_measurement": "%"})
    hass.states.async_set("sensor.soc_b", "60", {"unit_of_measurement": "%"})
    entry = MockConfigEntry(domain=DOMAIN, title="Balkon", options=OPTIONS, unique_id="x")
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def test_entries_and_settings(hass: HomeAssistant, hass_ws_client) -> None:
    """The panel lists instances and gets every section with current values."""
    entry = await _setup(hass)
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": f"{DOMAIN}/entries"})
    result = (await client.receive_json())["result"]["entries"]
    assert result[0]["title"] == "Balkon"
    assert result[0]["action"] == "sensor.balkon_action"
    assert hass.states.get(result[0]["soc"]) is not None
    assert hass.states.get(result[0]["stored_cost"]) is not None
    for key in ("charged_grid", "charged_pv", "discharged"):  # history tab
        assert hass.states.get(result[0][key]) is not None

    await client.send_json_auto_id({"type": f"{DOMAIN}/settings", "entry_id": entry.entry_id})
    sections = {s["name"]: s for s in (await client.receive_json())["result"]["sections"]}
    assert list(sections)[:3] == ["battery", "grid_charging", "discharging"]
    assert {"consumption", "solar", "prices", "strategy"} <= set(sections)
    battery = sections["battery"]
    # Labels keep the texts of the setup step the field comes from.
    assert battery["labels"]["capacity_kwh"] == "options.step.battery"
    assert battery["labels"]["min_soc"] == "options.step.battery.sections.advanced"
    advanced = next(f for f in battery["schema"] if f["name"] == "advanced")
    assert "wake_pulse" in [f["name"] for f in advanced["schema"]]  # wake-up sits with the battery
    assert battery["labels"]["wake_pulse"] == "options.step.control.sections.advanced"
    charging = sections["grid_charging"]
    assert charging["data"]["charge_switch"] == "switch.ac_charging"
    assert "battery_ac_charge_power_entity" in [f["name"] for f in charging["schema"]]
    assert battery["data"]["soc_entity"] == "sensor.battery_soc"
    assert battery["data"]["advanced"]["min_soc"] == 10  # default shown
    assert any(f.get("type") == "expandable" for f in battery["schema"])


async def test_save_section_validates_and_stores(hass: HomeAssistant, hass_ws_client) -> None:
    """Saving validates like the options flow; valid data is stored and reloads."""
    entry = await _setup(hass)
    client = await hass_ws_client(hass)

    data = {
        "soc_entity": "sensor.battery_soc",
        "capacity_kwh": 4.0,
        "advanced": {"min_soc": 5, "max_soc": 100},
    }
    await client.send_json_auto_id(
        {"type": f"{DOMAIN}/save", "entry_id": entry.entry_id, "section": "battery", "data": data}
    )
    assert (await client.receive_json())["result"]["errors"] == {}
    await hass.async_block_till_done()
    assert entry.options["capacity_kwh"] == 4.0
    assert entry.options["min_soc"] == 5
    assert entry.options["charge_switch"] == "switch.ac_charging"  # other sections untouched

    await client.send_json_auto_id(
        {
            "type": f"{DOMAIN}/save",
            "entry_id": entry.entry_id,
            "section": "prices",
            "data": {"price_source": "sensor"},  # sensor source without a sensor
        }
    )
    errors = (await client.receive_json())["result"]["errors"]
    assert errors and entry.options["price_source"] == "tibber"


async def test_cleared_optional_field_is_removed(hass: HomeAssistant, hass_ws_client) -> None:
    """A field emptied in the panel is removed from the options."""
    entry = await _setup(hass)
    client = await hass_ws_client(hass)
    await client.send_json_auto_id(
        {
            "type": f"{DOMAIN}/save",
            "entry_id": entry.entry_id,
            "section": "grid_charging",
            "data": {"max_charge_power": 800},
        }
    )
    assert (await client.receive_json())["result"]["errors"] == {}
    await hass.async_block_till_done()
    assert "charge_switch" not in entry.options


async def test_panel_needs_admin(
    hass: HomeAssistant, hass_ws_client, hass_read_only_access_token
) -> None:
    """Only administrators may read or change settings."""
    await _setup(hass)
    client = await hass_ws_client(hass, hass_read_only_access_token)
    await client.send_json_auto_id({"type": f"{DOMAIN}/entries"})
    assert (await client.receive_json())["error"]["code"] == "unauthorized"


async def test_panel_file_is_served(hass: HomeAssistant, hass_client) -> None:
    """The panel module is served like the card."""
    assert await async_setup_component(hass, "http", {})
    await _setup(hass)
    response = await (await hass_client()).get(PANEL_URL)
    assert response.status == 200
    assert "smart-battery-planner-panel" in await response.text()

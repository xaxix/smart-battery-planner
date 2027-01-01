"""Sidebar panel: websocket API for overview and settings."""

from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.smart_battery_planner import PANEL_URL
from custom_components.smart_battery_planner.const import DOMAIN
from custom_components.smart_battery_planner.devices import of_type
from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component

from .test_init import OPTIONS, _flat_tibber


async def _setup(hass: HomeAssistant, **more: object) -> MockConfigEntry:
    _flat_tibber(hass, lambda i: 0.30)
    hass.states.async_set("sensor.battery_soc", "50", {"unit_of_measurement": "%"})
    hass.states.async_set("sensor.soc_b", "60", {"unit_of_measurement": "%"})
    options = OPTIONS | more
    entry = MockConfigEntry(domain=DOMAIN, title="Balkon", options=options, unique_id="x")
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
    result = (await client.receive_json())["result"]
    sections = {s["name"]: s for s in result["sections"]}
    assert list(sections) == ["consumption", "prices", "strategy"]
    assert sections["consumption"]["labels"]["presence_entity"] == "options.step.consumption"
    devices = {s["kind"]: s for s in result["devices"]}
    assert list(devices) == [k for k in ("battery", "inverter", "pv", "meter") if k in devices]
    battery = devices["battery"]
    # Labels are the texts of the dialog.
    base = "config_subentries.battery.step.reconfigure"
    assert battery["labels"]["capacity_kwh"] == base
    assert battery["labels"]["min_soc"] == f"{base}.sections.advanced"
    assert battery["section_titles"] == {"advanced": f"{base}.sections.advanced.name"}
    advanced = next(f for f in battery["schema"] if f["name"] == "advanced")
    assert "wake_pulse" in [f["name"] for f in advanced["schema"]]
    assert battery["data"]["charge_switch"] == "switch.ac_charging"
    assert "battery_ac_charge_power_entity" in [f["name"] for f in battery["schema"]]
    assert battery["data"]["soc_entity"] == "sensor.battery_soc"
    assert battery["data"]["advanced"]["min_soc"] == 10  # default shown


def _save(entry: MockConfigEntry, form: dict, **values) -> dict:
    return {
        "type": f"{DOMAIN}/save_device",
        "entry_id": entry.entry_id,
        "device": form["name"],
        "shape": form["shape"],
        "data": {**form["data"], **values},
    }


async def _device(client, entry: MockConfigEntry, kind: str) -> dict:
    await client.send_json_auto_id({"type": f"{DOMAIN}/settings", "entry_id": entry.entry_id})
    devices = (await client.receive_json())["result"]["devices"]
    return next(d for d in devices if d["kind"] == kind)


async def test_save_device_validates_and_stores(hass: HomeAssistant, hass_ws_client) -> None:
    """Saving validates like the dialog; valid data is stored and reloads."""
    entry = await _setup(hass)
    client = await hass_ws_client(hass)
    form = await _device(client, entry, "battery")
    advanced = {**form["data"]["advanced"], "min_soc": 5}
    msg = _save(entry, form, name="Akku", capacity_kwh=4.0, advanced=advanced)
    await client.send_json_auto_id(msg)
    assert (await client.receive_json())["result"] == {"errors": {}}
    await hass.async_block_till_done()
    assert of_type(entry, "battery")[0].title == "Akku"
    assert entry.options["capacity_kwh"] == 4.0
    assert entry.options["min_soc"] == 5
    assert entry.options["charge_switch"] == "switch.ac_charging"
    assert entry.runtime_data.battery_params().capacity_kwh == 4.0

    msg = _save(entry, form, soc_entity="sensor.missing")
    await client.send_json_auto_id(msg)
    errors = (await client.receive_json())["result"]["errors"]
    assert errors == {"soc_entity": "entity_not_found"}

    await client.send_json_auto_id(
        {
            "type": f"{DOMAIN}/save",
            "entry_id": entry.entry_id,
            "section": "prices",
            "shape": "sensor",
            "data": {"price_source": "sensor"},  # sensor source without a sensor
        }
    )
    errors = (await client.receive_json())["result"]["errors"]
    assert errors and entry.options["price_source"] == "tibber"


async def test_price_source_shows_its_fields_first(hass: HomeAssistant, hass_ws_client) -> None:
    """Another source returns the fitting form; only that one is saved."""
    entry = await _setup(hass)
    hass.states.async_set("sensor.price", "0.3", {"unit_of_measurement": "EUR/kWh"})
    client = await hass_ws_client(hass)
    msg = {"type": f"{DOMAIN}/save", "entry_id": entry.entry_id, "section": "prices"}

    async def save(shape: str, data: dict) -> dict:
        await client.send_json_auto_id({**msg, "shape": shape, "data": data})
        return (await client.receive_json())["result"]

    result = await save("tibber", {"price_source": "nordpool"})
    assert result == {"errors": {"price_source": "nordpool_missing"}}
    result = await save("tibber", {"price_source": "sensor"})
    assert result["saved"] is False and result["form"]["shape"] == "sensor"
    assert "price_entity" in [f["name"] for f in result["form"]["schema"]]
    assert entry.options["price_source"] == "tibber"
    data = {"price_source": "sensor", "price_entity": "sensor.price"}
    result = await save("sensor", {**data, "advanced": {"price_markup": 2}})
    assert result["saved"] is True
    await hass.async_block_till_done()
    assert entry.options["price_entity"] == "sensor.price" and entry.options["price_markup"] == 2
    # Tibber needs nothing else and is saved right away; a surcharge that is set stays visible.
    result = await save("sensor", {**data, "price_source": "tibber"})
    assert result["saved"] is True and result["form"]["shape"] == "tibber"
    await hass.async_block_till_done()
    assert entry.options["price_source"] == "tibber"

    # A changing feed-in compensation: first its sensor, then it is saved; the fixed amount stays.
    result = await save("tibber", {"price_source": "tibber", "feed_in_source": "sensor"})
    assert result["saved"] is False and result["form"]["shape"] == "tibber+feed_in"
    names = [f["name"] for f in result["form"]["schema"]]
    assert "feed_in_entity" in names and "feed_in_price" not in names
    data = {"price_source": "tibber", "feed_in_source": "sensor"}
    result = await save("tibber+feed_in", data)
    assert result == {"errors": {"feed_in_entity": "feed_in_entity_required"}}
    result = await save("tibber+feed_in", {**data, "feed_in_entity": "sensor.battery_soc"})
    assert result == {"errors": {"feed_in_entity": "unit_price"}}
    result = await save("tibber+feed_in", {**data, "feed_in_entity": "sensor.price"})
    assert result["saved"] is True
    await hass.async_block_till_done()
    assert entry.options["feed_in_entity"] == "sensor.price"


async def test_save_settings(hass: HomeAssistant, hass_ws_client) -> None:
    """A group of settings is stored and leaves the devices alone."""
    entry = await _setup(hass)
    devices = {k: dict(sub.data) for k, sub in entry.subentries.items()}
    client = await hass_ws_client(hass)
    data = {"advanced": {"base_load": 150}}
    msg = {"type": f"{DOMAIN}/save", "entry_id": entry.entry_id, "section": "consumption"}
    await client.send_json_auto_id({**msg, "data": data})
    assert (await client.receive_json())["result"] == {"errors": {}}
    await hass.async_block_till_done()
    assert entry.options["base_load"] == 150
    assert {k: dict(sub.data) for k, sub in entry.subentries.items()} == devices


async def test_other_control_shows_other_fields_first(hass: HomeAssistant, hass_ws_client) -> None:
    """A new answer returns the fitting form; only that one is saved."""
    entry = await _setup(hass)
    hass.states.async_set("select.mode", "Self use", {"options": ["Self use", "Force charge"]})
    client = await hass_ws_client(hass)
    form = await _device(client, entry, "inverter")
    stored = dict(entry.options)
    await client.send_json_auto_id(_save(entry, form, inverter_control="mode"))
    form = (await client.receive_json())["result"]["form"]
    names = [f["name"] for f in form["schema"]]
    assert "mode_select" in names and "select_option_charge" not in names
    await client.send_json_auto_id(_save(entry, form, mode_select="select.mode"))
    form = (await client.receive_json())["result"]["form"]
    assert form["data"]["select_option_charge"] == "Force charge"  # suggested
    assert entry.options == stored
    await client.send_json_auto_id(_save(entry, form))
    assert (await client.receive_json())["result"] == {"errors": {}}
    await hass.async_block_till_done()
    assert entry.options["mode_select"] == "select.mode"
    assert entry.options["select_option_charge"] == "Force charge"

    form = await _device(client, entry, "inverter")
    await client.send_json_auto_id(_save(entry, form, inverter_control="none"))
    form = (await client.receive_json())["result"]["form"]
    await client.send_json_auto_id(_save(entry, form))
    assert (await client.receive_json())["result"] == {"errors": {}}
    await hass.async_block_till_done()
    assert not {"mode_select", "select_option_charge", "discharge_power_number"} & {*entry.options}


async def test_cleared_optional_field_is_removed(hass: HomeAssistant, hass_ws_client) -> None:
    """A field emptied in the panel is removed from the options."""
    entry = await _setup(hass)
    client = await hass_ws_client(hass)
    form = await _device(client, entry, "battery")
    del form["data"]["charge_switch"]
    await client.send_json_auto_id(_save(entry, form))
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


async def test_import_limit_is_saved_and_removed(hass: HomeAssistant, hass_ws_client) -> None:
    """The limit is part of the grid meter; an emptied field removes it."""
    entry = await _setup(hass, grid_power_entity="sensor.grid")
    client = await hass_ws_client(hass)
    form = await _device(client, entry, "meter")
    advanced = next(f for f in form["schema"] if f["name"] == "advanced")
    fields = [f["name"] for f in advanced["schema"]]
    assert fields == [
        "max_grid_import",
        "phase_power_entities",
        "max_phase_import",
        "battery_phase",
    ]
    assert entry.runtime_data.limiter is None

    async def save(**values) -> dict:
        advanced = {"battery_phase": "unknown", **values}
        await client.send_json_auto_id(_save(entry, form, advanced=advanced))
        result = (await client.receive_json())["result"]
        await hass.async_block_till_done()
        return result["errors"]

    assert await save(max_phase_import=4.6) == {"phase_power_entities": "three_phases"}
    assert await save(max_grid_import=7) == {}
    assert entry.options["max_grid_import"] == 7
    assert entry.runtime_data.limiter.limits.total_w == 7000
    assert await save() == {}
    assert "max_grid_import" not in entry.options and entry.runtime_data.limiter is None

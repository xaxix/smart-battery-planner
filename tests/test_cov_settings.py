"""Sidebar panel websocket API: unknown entries, mode select mapping, bad input."""

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry
import voluptuous as vol

from custom_components.smart_battery_planner import settings
from custom_components.smart_battery_planner.const import DOMAIN
from homeassistant.core import HomeAssistant

from .test_init import OPTIONS, _flat_tibber
from .test_panel import _setup


async def _call(client, msg: dict) -> dict:
    await client.send_json_auto_id(msg)
    return await client.receive_json()


@pytest.mark.parametrize(
    ("command", "extra", "message"),
    [
        ("settings", {}, "Entry not found"),
        ("save", {"section": "battery", "data": {}}, "Entry not found"),
        ("diagnose", {}, "Entry not loaded"),
        ("timeline", {}, "Entry not loaded"),
        ("appliances", {}, "Entry not loaded"),
        ("reset", {"what": "savings"}, "Entry not loaded"),
    ],
)
async def test_unknown_entry(
    hass: HomeAssistant, hass_ws_client, command: str, extra: dict, message: str
) -> None:
    """Missing entries and entries of other integrations are reported, not touched."""
    await _setup(hass)
    # The Tibber entry from _setup: exists, but belongs to another integration.
    other_id = hass.config_entries.async_entries("tibber")[0].entry_id
    client = await hass_ws_client(hass)
    for entry_id in ("does_not_exist", other_id):
        msg = {"type": f"{DOMAIN}/{command}", "entry_id": entry_id, **extra}
        response = await _call(client, msg)
        assert response["success"] is False
        assert response["error"] == {"code": "not_found", "message": message}


@pytest.mark.parametrize(
    ("command", "extra"),
    [("diagnose", {}), ("timeline", {}), ("appliances", {}), ("reset", {"what": "efficiency"})],
)
async def test_entry_not_loaded(
    hass: HomeAssistant, hass_ws_client, command: str, extra: dict
) -> None:
    """Diagnosis, timeline and reset need a running instance."""
    await _setup(hass)
    idle = MockConfigEntry(domain=DOMAIN, title="Idle", options=OPTIONS, unique_id="idle")
    idle.add_to_hass(hass)  # added but never set up
    client = await hass_ws_client(hass)
    msg = {"type": f"{DOMAIN}/{command}", "entry_id": idle.entry_id, **extra}
    response = await _call(client, msg)
    assert response["error"]["code"] == "not_found"


async def test_mode_select_mapping_offers_its_options(hass: HomeAssistant, hass_ws_client) -> None:
    """With a mode select the device mode group maps each action to one of its options."""
    _flat_tibber(hass, lambda i: 0.30)
    hass.states.async_set("sensor.battery_soc", "50", {"unit_of_measurement": "%"})
    hass.states.async_set(
        "select.inverter_mode", "Self use", {"options": ["Self use", "Force charge", "Backup"]}
    )
    options = {**OPTIONS, "mode_select": "select.inverter_mode"}
    options["select_option_charge"] = "Force charge"
    entry = MockConfigEntry(domain=DOMAIN, title="Balkon", options=options, unique_id="x")
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    client = await hass_ws_client(hass)
    msg = {"type": f"{DOMAIN}/settings", "entry_id": entry.entry_id}
    sections = {s["name"]: s for s in (await _call(client, msg))["result"]["sections"]}
    group = sections["device_mode"]
    names = [f["name"] for f in group["schema"]]
    assert names[0] == "mode_select"
    assert "select_option_charge" in names
    field = next(f for f in group["schema"] if f["name"] == "select_option_charge")
    offered = field["selector"]["select"]["options"]
    assert offered == ["Self use", "Force charge", "Backup"]
    assert group["data"]["select_option_charge"] == "Force charge"
    assert group["labels"]["select_option_charge"] == "options.step.control_select"


async def test_mode_select_missing_entity_offers_no_options(
    hass: HomeAssistant, hass_ws_client
) -> None:
    """A configured mode select that does not exist (yet) leaves the mapping empty."""
    _flat_tibber(hass, lambda i: 0.30)
    hass.states.async_set("sensor.battery_soc", "50", {"unit_of_measurement": "%"})
    options = {**OPTIONS, "mode_select": "select.gone"}
    entry = MockConfigEntry(domain=DOMAIN, title="Balkon", options=options, unique_id="x")
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    client = await hass_ws_client(hass)
    msg = {"type": f"{DOMAIN}/settings", "entry_id": entry.entry_id}
    sections = {s["name"]: s for s in (await _call(client, msg))["result"]["sections"]}
    field = next(f for f in sections["device_mode"]["schema"] if f["name"] == "select_option_hold")
    assert field["selector"]["select"]["options"] == []


async def test_save_rejects_invalid_value(hass: HomeAssistant, hass_ws_client) -> None:
    """A value the form schema rejects marks that field and changes nothing."""
    entry = await _setup(hass)
    client = await hass_ws_client(hass)
    data = {"soc_entity": "sensor.battery_soc", "capacity_kwh": "lots"}
    msg = {"type": f"{DOMAIN}/save", "entry_id": entry.entry_id, "section": "battery"}
    response = await _call(client, {**msg, "data": data})
    assert response["result"] == {"errors": {"capacity_kwh": "invalid"}}

    # Inside a collapsible section the field itself is named, not the section.
    data = {"soc_entity": "sensor.battery_soc", "capacity_kwh": 4.0, "advanced": {"min_soc": "x"}}
    response = await _call(client, {**msg, "data": data})
    assert response["result"] == {"errors": {"min_soc": "invalid"}}
    assert entry.options["capacity_kwh"] == OPTIONS["capacity_kwh"]


async def test_group_without_fields(
    hass: HomeAssistant, hass_ws_client, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A group none of whose fields exist for this entry is hidden and cannot be saved."""
    entry = await _setup(hass)
    monkeypatch.setitem(settings.GROUPS, "solar", ["not_an_option"])
    client = await hass_ws_client(hass)

    msg = {"type": f"{DOMAIN}/settings", "entry_id": entry.entry_id}
    names = [s["name"] for s in (await _call(client, msg))["result"]["sections"]]
    assert "solar" not in names and "battery" in names

    msg = {"type": f"{DOMAIN}/save", "entry_id": entry.entry_id, "section": "solar", "data": {}}
    response = await _call(client, msg)
    assert response["error"]["code"] == "not_available"


def test_serialize_plain_validator() -> None:
    """Fields without a selector are offered as text, with default and description."""
    schema = vol.Schema(
        {
            vol.Required("name", default="Akku", description={"suggested_value": "x"}): str,
            vol.Optional("note"): str,
        }
    )
    assert settings.serialize(schema) == [
        {
            "name": "name",
            "required": True,
            "default": "Akku",
            "description": {"suggested_value": "x"},
            "type": "string",
        },
        {"name": "note", "required": False, "type": "string"},
    ]

"""Short report for the forum: only values from fixed lists."""

from __future__ import annotations

import inspect
import re

from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.smart_battery_planner import diagnose, flow_check, report
from custom_components.smart_battery_planner.const import DOMAIN
from homeassistant.config_entries import ConfigSubentryData
from homeassistant.core import HomeAssistant

from .test_init import OPTIONS, _flat_tibber
from .test_panel import _setup

SECRET = "secretperson"


def _personal(value: object) -> object:
    """Every text of the options tells something personal."""
    if isinstance(value, str):
        domain, dot, _ = value.partition(".")
        return f"{domain}.{SECRET}" if dot else value
    if isinstance(value, list):
        return [_personal(v) for v in value]
    return value


async def _report(client, entry: MockConfigEntry) -> str:
    await client.send_json_auto_id({"type": f"{DOMAIN}/report", "entry_id": entry.entry_id})
    return (await client.receive_json())["result"]["text"]


async def test_report_tells_nothing_personal(hass: HomeAssistant, hass_ws_client) -> None:
    """Names in the options, devices, consumers and appliances do not show up."""
    _flat_tibber(hass, lambda i: 0.30)
    options = {k: _personal(v) for k, v in OPTIONS.items()} | {
        "tibber_home": SECRET,
        "layout": SECRET,
        "presence_entity": f"person.{SECRET}",
        "price_entity": f"sensor.{SECRET}",
    }
    consumer = {
        "name": SECRET,
        "consumer_kind": "wallbox",
        "consumer_power_entity": f"sensor.{SECRET}",
    }
    entry = MockConfigEntry(
        domain=DOMAIN,
        title=SECRET,
        options=options,
        unique_id="x",
        subentries_data=[
            ConfigSubentryData(
                data=consumer, subentry_type="consumer", title=SECRET, unique_id=None
            ),
        ],
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    text = await _report(await hass_ws_client(hass), entry)
    assert "1 x wallbox" in text and "a sensor does not exist" in text
    for word in (SECRET, "sensor.", "switch.", entry.entry_id):
        assert word not in text


async def test_report_is_short(hass: HomeAssistant, hass_ws_client) -> None:
    entry = await _setup(hass)
    client = await hass_ws_client(hass)
    text = await _report(client, entry)
    lines = text.splitlines()
    assert len(lines) == 12 and len(text) < 1200
    assert lines[2].startswith("- Version: ") and "Home Assistant 20" in lines[2]
    assert "- Mode: automatic" in lines
    await client.send_json_auto_id({"type": f"{DOMAIN}/report", "entry_id": "unknown"})
    assert (await client.receive_json())["error"]["code"] == "not_found"


def test_warnings_and_balance() -> None:
    checks = [
        {"id": "sensor_missing", "level": "error", "params": {"entity": f"sensor.{SECRET}"}},
        {"id": "sensor_missing", "level": "error", "params": {"field": "soc_entity"}},
        {"id": "sensor_missing", "level": "error", "params": {"field": SECRET}},
        {"id": SECRET, "level": "warn", "params": {}},
        {"id": "pv_ready", "level": "ok", "params": {}},
    ]
    assert report.warnings(checks) == [
        "a sensor does not exist",
        "a sensor does not exist (soc_entity)",
    ]
    month = {"cost_none": 3.0, "saved_battery": 1.0, "planning_gain": 0.5}
    hours = {"hours": 9.0, "total_hours": 10.0}
    months = {"months": [month | hours, month | hours, {"month": "2026-01"}]}
    assert report._balance(months, "EUR") == (
        "2 months, saved 2.00 EUR, of which planning 1.00 EUR, 90% of the hours compared"
    )
    assert report._balance(None, "EUR") == "no comparison yet"


def test_every_warning_has_a_text() -> None:
    """A new warning of the diagnosis needs a text here as well."""
    source = inspect.getsource(diagnose)
    direct = re.findall(r'_check\(\s*"\w+",\s*"(\w+)",\s*"(?:warn|error)"', source)
    flows = re.findall(r'Finding\(\s*"(\w+)"', inspect.getsource(flow_check))
    assert len(direct) > 15
    dynamic = {"charge_no_power", "hold_discharging", "control_failed", "device_not_loaded"}
    assert {*direct, *flows, *dynamic} <= set(report.WARNINGS)

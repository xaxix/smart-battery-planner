"""Setup side effects: dashboard card, sidebar panel, diagnostics download."""

from unittest.mock import patch

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.components.diagnostics import (
    get_diagnostics_for_config_entry,
)

from custom_components.smart_battery_planner import (
    CARD_URL,
    DEVICES_CARD_URL,
    FLOW_CARD_URL,
    PANEL_PATH,
    PANEL_URL,
    PRICE_CARD_URL,
    languages,
)
from custom_components.smart_battery_planner.const import DOMAIN
from homeassistant.components.frontend import (
    DATA_EXTRA_MODULE_URL,
    DATA_PANELS,
    UrlManager,
)
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.loader import async_get_integration
from homeassistant.setup import async_setup_component

from .test_init import OPTIONS, _flat_tibber


async def _with_frontend(hass: HomeAssistant) -> list[tuple[str, str]]:
    """Web server plus the parts of the frontend the integration talks to.

    The real frontend needs the hass_frontend package (not installed for tests),
    card and panel only use its URL list and panel registry.
    """
    assert await async_setup_component(hass, "http", {})
    changes: list[tuple[str, str]] = []
    hass.data[DATA_EXTRA_MODULE_URL] = UrlManager(lambda *c: changes.append(c), [])
    hass.config.components.add("frontend")
    return changes


async def _setup_entry(hass: HomeAssistant, title: str, soc: str) -> MockConfigEntry:
    hass.states.async_set(soc, "50", {"unit_of_measurement": "%"})
    entry = MockConfigEntry(
        domain=DOMAIN, title=title, options={**OPTIONS, "soc_entity": soc}, unique_id=soc
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def test_card_and_panel_registered_once(hass: HomeAssistant) -> None:
    """Card URL is loaded in the frontend and the admin panel appears in the sidebar."""
    url_changes = await _with_frontend(hass)
    _flat_tibber(hass, lambda i: 0.30)
    entry = await _setup_entry(hass, "Balkon", "sensor.battery_soc")
    version = (await async_get_integration(hass, DOMAIN)).version

    assert f"{CARD_URL}?v={version}" in hass.data[DATA_EXTRA_MODULE_URL].urls
    assert f"{PRICE_CARD_URL}?v={version}" in hass.data[DATA_EXTRA_MODULE_URL].urls
    assert f"{DEVICES_CARD_URL}?v={version}" in hass.data[DATA_EXTRA_MODULE_URL].urls
    assert f"{FLOW_CARD_URL}?v={version}" in hass.data[DATA_EXTRA_MODULE_URL].urls
    panel = hass.data[DATA_PANELS][PANEL_PATH]
    assert panel.require_admin is True
    assert panel.sidebar_title == "Battery planner"
    assert panel.config["_panel_custom"]["module_url"] == f"{PANEL_URL}?v={version}"

    # A reload must not register card or panel a second time (that would raise).
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.LOADED
    assert url_changes == [
        ("added", f"{CARD_URL}?v={version}"),
        ("added", f"{PRICE_CARD_URL}?v={version}"),
        ("added", f"{DEVICES_CARD_URL}?v={version}"),
        ("added", f"{FLOW_CARD_URL}?v={version}"),
    ]
    assert PANEL_PATH in hass.data[DATA_PANELS]


async def test_panel_removed_with_last_instance(hass: HomeAssistant) -> None:
    """The sidebar entry stays while another instance exists and goes with the last one."""
    await _with_frontend(hass)
    _flat_tibber(hass, lambda i: 0.30)
    first = await _setup_entry(hass, "Balkon", "sensor.battery_soc")
    second = await _setup_entry(hass, "Keller", "sensor.soc_b")
    assert PANEL_PATH in hass.data[DATA_PANELS]

    assert await hass.config_entries.async_remove(first.entry_id)
    await hass.async_block_till_done()
    assert PANEL_PATH in hass.data[DATA_PANELS]

    assert await hass.config_entries.async_remove(second.entry_id)
    await hass.async_block_till_done()
    assert PANEL_PATH not in hass.data[DATA_PANELS]
    assert f"{DOMAIN}_panel" not in hass.data


async def test_panel_failure_does_not_break_setup(hass: HomeAssistant) -> None:
    """A sidebar panel that cannot be registered only costs the panel, not the planner."""
    await _with_frontend(hass)
    hass.data[DATA_PANELS] = {PANEL_PATH: object()}  # path already taken -> ValueError
    _flat_tibber(hass, lambda i: 0.30)
    entry = await _setup_entry(hass, "Balkon", "sensor.battery_soc")
    assert entry.state is ConfigEntryState.LOADED
    assert f"{DOMAIN}_panel" not in hass.data
    assert hass.states.get("sensor.balkon_action") is not None


async def test_panel_api_failure_does_not_break_setup(hass: HomeAssistant) -> None:
    """If the panel's websocket API cannot be registered, no panel is offered."""
    await _with_frontend(hass)
    _flat_tibber(hass, lambda i: 0.30)
    with patch(
        "custom_components.smart_battery_planner.settings.async_register",
        side_effect=KeyError("websocket_api"),
    ):
        entry = await _setup_entry(hass, "Balkon", "sensor.battery_soc")
    assert entry.state is ConfigEntryState.LOADED
    assert f"{DOMAIN}_ws" not in hass.data
    assert PANEL_PATH not in hass.data.get(DATA_PANELS, {})


async def test_diagnostics(hass: HomeAssistant, hass_client) -> None:
    """The diagnostics download contains settings, plan, learned data and control state."""
    assert await async_setup_component(hass, "http", {})
    _flat_tibber(hass, lambda i: 0.30)
    hass.states.async_set("switch.ac_charging", "off")
    entry = await _setup_entry(hass, "Balkon", "sensor.battery_soc")
    coordinator = entry.runtime_data

    private = {"tibber_home": "Musterstr. 1", "presence_entity": "person.someone"}
    private["grid_signal_entity"] = "sensor.musterstr_1_price"  # Tibber names it after the home
    hass.config_entries.async_update_entry(entry, options={**entry.options, **private})
    await hass.async_block_till_done()

    diag = await get_diagnostics_for_config_entry(hass, hass_client, entry)
    assert diag["options"]["soc_entity"] == "sensor.battery_soc"
    assert diag["options"]["capacity_kwh"] == 2.0
    # The household's address and persons are not part of the download.
    assert diag["options"]["tibber_home"] == "**REDACTED**"
    assert diag["options"]["presence_entity"] == "**REDACTED**"
    assert diag["options"]["grid_signal_entity"] == "**REDACTED**"
    devices = {d["type"]: d for d in diag["devices"]}
    assert devices["battery"]["capacity_kwh"] == 2.0 and "inverter" in devices
    assert diag["mode"] == "auto"
    assert diag["soc"] == coordinator.data.soc
    assert diag["price"] == 0.30
    plan = diag["plan"]
    assert len(plan["slots"]) == len(coordinator.data.plan.slots) > 0
    first = plan["slots"][0]
    assert set(first) == {"start", "action", "price", "soc_end", "import_kwh"}
    assert first["action"] == coordinator.data.plan.slots[0].action.value
    assert first["price"] == 0.30
    assert first["start"] == coordinator.data.plan.slots[0].start.isoformat()
    assert {"switch.ac_charging", "number.output_power"} <= set(diag["controller"]["entities"])
    assert diag["controller"]["last_action"] == coordinator.controller.last_action
    assert isinstance(diag["load_profile"], dict)
    assert isinstance(diag["tracker"], dict)


async def test_names_follow_the_server_language(
    hass: HomeAssistant, tmp_path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Sidebar and new devices use the texts of the language, else English."""
    assert languages.names(hass) == languages.Names()
    hass.config.language = "de"
    await languages.async_load(hass)
    german = languages.names(hass)
    assert german.sidebar == "Batterieplaner" and german.devices["pv"] == "PV-Anlage"
    assert languages.read_names("en") == languages.read_names("fr-CA") == languages.Names()

    # A new language is its file, even if not everything is translated yet.
    monkeypatch.setattr(languages, "TEXTS_DIR", tmp_path)
    (tmp_path / "nl.json").write_text('{"panel": {"system": {"kinds": {"battery": "Accu"}}}}')
    names = languages.read_names("nl-BE")
    assert names.devices["battery"] == "Accu" and names.devices["pv"] == "PV system"
    assert names.sidebar == "Battery planner"
    (tmp_path / "xx.json").write_text("[]")
    assert languages.read_names("xx") == languages.read_names("../nl") == languages.Names()

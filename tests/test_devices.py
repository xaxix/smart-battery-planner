"""The energy system as devices: created from the options, kept equal, options unchanged."""

from datetime import timedelta
from types import MappingProxyType
from typing import Any

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.smart_battery_planner import SUBENTRIES, devices, sources
from custom_components.smart_battery_planner.const import DOMAIN
from custom_components.smart_battery_planner.devices import flatten, of_type
from custom_components.smart_battery_planner.pv_learning import PvLearning
from custom_components.smart_battery_planner.sensor import _live_devices
from custom_components.smart_battery_planner.settings import serialize
from homeassistant.config_entries import ConfigEntryState, ConfigSubentry
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import device_registry as dr, entity_registry as er, issue_registry as ir
from homeassistant.util import dt as dt_util

from .device_helpers import add_device, change_device, frontend_initial_data, submit, suggested
from .test_init import _flat_tibber

HOUSE = {"price_source": "tibber", "base_load": 250, "grid_friendly": False, "cheap_fill": "off"}
PLUG = {
    **HOUSE,
    "layout": "portable",
    "soc_entity": "sensor.battery_soc",
    "capacity_kwh": 4.0,
    "min_soc": 5,
    "max_soc": 100,
    "max_charge_power": 2400,
    "max_discharge_power": 800,
    "soc_fallback_entity": "sensor.soc_2",
    "charge_switch": "switch.ac_charging",
    "charge_power_number": "number.ac_power",
    "battery_ac_charge_power_entity": ["sensor.plug"],
    "wake_pulse": True,
    "wake_pulse_seconds": 15,
    "discharge_power_number": "number.feed_in",
    "discharge_mode": "follow_grid",
    "pv_power_entity": ["sensor.inverter"],
    "grid_power_entity": "sensor.grid_power",
    "grid_export_power_entity": "sensor.grid_export",
    "pv_production_entity": ["sensor.pv1", "sensor.pv2"],
    "pv_forecast_factor": 0.8,
    "pv_forecast_learning": True,
}
HYBRID = {
    **HOUSE,
    "layout": "hybrid",
    "soc_entity": "sensor.battery_soc",
    "capacity_kwh": 10,
    "max_charge_power": 5000,
    "max_discharge_power": 5000,
    "mode_select": "select.mode",
    "select_option_charge": "Force charge",
    "select_option_discharge": "Self use",
    "battery_power_entity": ["sensor.battery_power"],
    "battery_power_charge_positive": True,
    "wake_pulse": False,
    "pv_power_entity": "sensor.inverter",  # stored by version 0.1
    "grid_power_entity": "sensor.grid_power",
}
RECOMMEND = {
    **HOUSE,
    "layout": "recommend_only",
    "soc_entity": "sensor.battery_soc",
    "capacity_kwh": 2,
    "max_charge_power": 800,
    "max_discharge_power": 800,
    "pv_forecast_factor": 1.0,  # default stored without any PV system
}


async def _setup(hass: HomeAssistant, options: dict[str, Any], **kwargs: Any) -> MockConfigEntry:
    _flat_tibber(hass, lambda i: 0.30)
    hass.states.async_set("sensor.battery_soc", "50", {"unit_of_measurement": "%"})
    entry = MockConfigEntry(
        domain=DOMAIN, title="House", options=options, unique_id="sensor.battery_soc", **kwargs
    )
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


def _types(entry: MockConfigEntry) -> list[str]:
    return [sub.subentry_type for sub in entry.subentries.values()]


def _add(hass: HomeAssistant, entry: MockConfigEntry, kind: str, data: dict[str, Any]) -> str:
    sub = ConfigSubentry(
        data=MappingProxyType(data), subentry_type=kind, title=kind, unique_id=None
    )
    hass.config_entries.async_add_subentry(entry, sub)
    return sub.subentry_id


def _change(hass: HomeAssistant, entry: MockConfigEntry, kind: str, **values: Any) -> None:
    sub = of_type(entry, kind)[0]
    hass.config_entries.async_update_subentry(entry, sub, data={**sub.data, **values})


@pytest.mark.parametrize(
    ("options", "types", "kinds"),
    [
        (PLUG, ["battery", "inverter", "pv", "meter"], ("own", "power")),
        (HYBRID, ["battery", "inverter", "meter"], ("inverter", "mode")),
        (RECOMMEND, ["battery", "inverter"], ("own", "none")),
    ],
)
async def test_existing_installation_moves_by_itself(
    hass: HomeAssistant, options: dict[str, Any], types: list[str], kinds: tuple[str, str]
) -> None:
    """The devices appear on the first start and stand for exactly the same options."""
    entry = await _setup(hass, options)
    assert entry.state is ConfigEntryState.LOADED
    assert _types(entry) == types
    assert dict(entry.options) == options
    flat = flatten((s.subentry_type, s.data) for s in entry.subentries.values())
    assert flat == {key: options[key] for key in flat}
    assert of_type(entry, "battery")[0].data["battery_charging"] == kinds[0]
    assert of_type(entry, "inverter")[0].data["inverter_control"] == kinds[1]

    ids = list(entry.subentries)
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert list(entry.subentries) == ids and dict(entry.options) == options


def test_every_key_belongs_to_one_device() -> None:
    keys = [key for keys in devices.DEVICE_KEYS.values() for key in keys]
    assert len(keys) == len(set(keys)) == 43


async def test_devices_are_named_like_the_real_ones(hass: HomeAssistant) -> None:
    """The device behind the sensor gives the name, otherwise the type in the server language."""
    source = MockConfigEntry(domain="ecoflow")
    source.add_to_hass(hass)
    device = dr.async_get(hass).async_get_or_create(
        config_entry_id=source.entry_id, identifiers={("ecoflow", "1")}, name="Delta 2 Max"
    )
    er.async_get(hass).async_get_or_create(
        "sensor", "ecoflow", "soc", suggested_object_id="battery_soc", device_id=device.id
    )
    hass.config.language = "de"
    entry = await _setup(hass, RECOMMEND)
    assert [s.title for s in entry.subentries.values()] == ["Delta 2 Max", "Wechselrichter"]


async def test_changed_device_changes_the_options(hass: HomeAssistant) -> None:
    """The entry reloads by itself; emptied fields disappear from the options."""
    entry = await _setup(hass, PLUG)
    _change(hass, entry, "battery", capacity_kwh=5.5)
    await hass.async_block_till_done()
    assert entry.options == {**PLUG, "capacity_kwh": 5.5}
    assert entry.runtime_data.battery_params().capacity_kwh == 5.5

    hass.config_entries.async_remove_subentry(entry, of_type(entry, "meter")[0].subentry_id)
    await hass.async_block_till_done()
    assert "grid_power_entity" not in entry.options
    assert "grid_export_power_entity" not in entry.options
    assert entry.state is ConfigEntryState.LOADED and "meter" not in _types(entry)


async def test_options_changed_by_an_older_version_win(hass: HomeAssistant) -> None:
    """Back to 1.x, settings changed there, forward again: the devices follow."""
    entry = await _setup(hass, PLUG)
    battery = of_type(entry, "battery")[0].subentry_id
    options = {**PLUG, "capacity_kwh": 6.0}
    del options["grid_power_entity"], options["grid_export_power_entity"]
    hass.config_entries.async_update_entry(entry, options=options)
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.options == options
    assert entry.subentries[battery].data["capacity_kwh"] == 6.0
    assert _types(entry) == ["battery", "inverter", "pv"]


@pytest.mark.parametrize("kinds", [("battery", "inverter", "pv", "meter"), ("battery",), ("pv",)])
async def test_devices_removed_under_an_older_version_come_back(
    hass: HomeAssistant, kinds: tuple[str, ...]
) -> None:
    """Version 1.x lists the devices without using them; tidying up there loses nothing."""
    entry = await _setup(hass, PLUG)
    before = _types(entry)
    await hass.config_entries.async_unload(entry.entry_id)
    for kind in kinds:
        hass.config_entries.async_remove_subentry(entry, of_type(entry, kind)[0].subentry_id)
    hass.data[SUBENTRIES].clear()  # Home Assistant starts again with this version
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.LOADED
    assert dict(entry.options) == PLUG
    assert sorted(_types(entry)) == sorted(before)


async def test_second_pv_system_removed_under_an_older_version(hass: HomeAssistant) -> None:
    """Its sensors are kept, now with the first PV system."""
    entry = await _setup(hass, PLUG)
    further = _add(hass, entry, "pv", {"pv_production_entity": ["sensor.pv3"]})
    await hass.async_block_till_done()
    await hass.config_entries.async_unload(entry.entry_id)
    hass.config_entries.async_remove_subentry(entry, further)
    hass.data[SUBENTRIES].clear()
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    sensors = ["sensor.pv1", "sensor.pv2", "sensor.pv3"]
    assert entry.options["pv_production_entity"] == sensors
    assert of_type(entry, "pv")[0].data["pv_production_entity"] == sensors


async def test_a_removed_battery_stops_planning_until_there_is_a_new_one(
    hass: HomeAssistant,
) -> None:
    entry = await _setup(hass, PLUG)
    old = of_type(entry, "battery")[0]
    issues = ir.async_get(hass)
    hass.config_entries.async_remove_subentry(entry, old.subentry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.SETUP_ERROR
    assert "soc_entity" not in entry.options and entry.options["base_load"] == 250
    assert issues.async_get_issue(DOMAIN, f"battery_missing_{entry.entry_id}")

    hass.states.async_set("sensor.new_soc", "40", {"unit_of_measurement": "%"})
    _add(hass, entry, "battery", {**old.data, "soc_entity": "sensor.new_soc"})
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.LOADED
    assert entry.unique_id == "sensor.new_soc"
    assert not issues.async_get_issue(DOMAIN, f"battery_missing_{entry.entry_id}")

    hass.config_entries.async_remove_subentry(entry, of_type(entry, "inverter")[0].subentry_id)
    await hass.async_block_till_done()
    assert issues.async_get_issue(DOMAIN, f"inverter_missing_{entry.entry_id}")
    await hass.config_entries.async_remove(entry.entry_id)
    assert not issues.async_get_issue(DOMAIN, f"inverter_missing_{entry.entry_id}")


async def test_several_inverters_and_pv_systems(hass: HomeAssistant) -> None:
    """Outputs are summed, control stays with the first; every PV system has its factor."""
    entry = await _setup(hass, PLUG)
    _add(hass, entry, "inverter", {"pv_power_entity": ["sensor.garage"], "max_discharge_power": 1})
    pv = _add(
        hass,
        entry,
        "pv",
        {"pv_production_entity": ["sensor.pv3"], "pv_forecast_factor": 1.2},
    )
    await hass.async_block_till_done()
    assert entry.options["pv_power_entity"] == ["sensor.inverter", "sensor.garage"]
    assert entry.options["max_discharge_power"] == 800
    assert entry.options["pv_production_entity"] == ["sensor.pv1", "sensor.pv2", "sensor.pv3"]
    assert [s["pv_forecast_factor"] for s in entry.options["pv_systems"]] == [0.8, 1.2]
    assert entry.runtime_data.pv_correction.manual_factor == 1.0
    # The energy flow card can show each of them.
    rows = [d for d in _live_devices(entry.runtime_data) if d["kind"] == "pv"]
    assert [d["power"] for d in rows] == [["sensor.pv1", "sensor.pv2"], ["sensor.pv3"]]
    assert len(_live_devices(entry.runtime_data)) == 4  # and both inverters

    # An older version adds a sensor and drops another: the further devices keep theirs.
    sensors = ["sensor.pv1", "sensor.pv3", "sensor.pv4"]
    hass.config_entries.async_update_entry(
        entry, options={**entry.options, "pv_production_entity": sensors}
    )
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    first, second = of_type(entry, "pv")
    assert first.data["pv_production_entity"] == ["sensor.pv1", "sensor.pv4"]
    assert second.data["pv_production_entity"] == ["sensor.pv3"]
    assert sorted(entry.options["pv_production_entity"]) == sensors

    hass.config_entries.async_remove_subentry(entry, pv)
    await hass.async_block_till_done()
    assert "pv_systems" not in entry.options
    assert entry.runtime_data.pv_correction.manual_factor == 0.8


async def test_nothing_changes_if_the_devices_would_differ(
    hass: HomeAssistant, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The comparison fails: no devices, planning goes on, a repair issue tells it."""
    monkeypatch.setattr(devices, "flatten", lambda _devices: {"capacity_kwh": 99})
    entry = await _setup(hass, PLUG)
    assert entry.state is ConfigEntryState.LOADED
    assert not entry.subentries and dict(entry.options) == PLUG
    assert ir.async_get(hass).async_get_issue(DOMAIN, f"devices_not_created_{entry.entry_id}")


async def test_forecast_with_a_factor_per_pv_system(
    hass: HomeAssistant, monkeypatch: pytest.MonkeyPatch
) -> None:
    start = dt_util.utcnow()
    end = start + timedelta(hours=1)

    async def fetch(_hass: HomeAssistant, entry_id: str):
        return [(start, end, {"south": 2.0, "west": 1.0}[entry_id])]

    monkeypatch.setattr(sources, "_async_fetch_entry", fetch)
    systems = [
        {"pv_forecast_entry": ["south"], "pv_forecast_factor": 0.5},
        {"pv_forecast_entry": ["west"], "pv_forecast_factor": 2.0},
    ]
    series = await sources.async_fetch_pv_forecast(hass, {"pv_systems": systems})
    assert series == [(start, end, 3.0)]


async def test_forecast_of_every_pv_system_is_kept(
    hass: HomeAssistant, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Once per day and with the factor of the system; one without a forecast has none."""
    noon = dt_util.as_utc(dt_util.start_of_local_day() + timedelta(hours=12))

    async def fetch(_hass: HomeAssistant, entry_id: str):
        if entry_id == "broken":
            raise sources.SourceError("gone")
        return [(noon, noon + timedelta(hours=1), 2.0)]

    monkeypatch.setattr(sources, "_async_fetch_entry", fetch)
    entry = await _setup(hass, PLUG)
    assert entry.runtime_data.pv_correction.learning.systems == {}  # one system is the total

    bare = _add(hass, entry, "pv", {"pv_production_entity": ["sensor.pv3"]})
    west = _add(hass, entry, "pv", {"pv_forecast_entry": ["west"], "pv_forecast_factor": 0.5})
    await hass.async_block_till_done()
    coordinator = entry.runtime_data
    coordinator.pv_correction.reset()
    await coordinator._async_note_pv_systems()
    learning = coordinator.pv_correction.learning
    kept = learning.systems[dt_util.now().date().isoformat()]
    assert kept[west] == 1.0
    assert bare not in kept
    assert PvLearning.from_dict(learning.as_dict()).systems == learning.systems

    _add(hass, entry, "pv", {"pv_forecast_entry": ["broken"]})
    await hass.async_block_till_done()
    coordinator = entry.runtime_data
    coordinator.pv_correction.reset()
    await coordinator._async_note_pv_systems()
    assert coordinator.pv_correction.learning.systems == {}


# --- dialogs ------------------------------------------------------------------------------


def _device(hass: HomeAssistant, name: str, sensors: dict[str, tuple[str, str, str]]) -> str:
    """A device with sensors: object id -> (domain, device class, unit)."""
    source = MockConfigEntry(domain="shelly", title=name)
    source.add_to_hass(hass)
    device = dr.async_get(hass).async_get_or_create(
        config_entry_id=source.entry_id, identifiers={("shelly", name)}, name=name
    )
    for object_id, (domain, device_class, unit) in sensors.items():
        er.async_get(hass).async_get_or_create(
            domain,
            "shelly",
            object_id,
            suggested_object_id=object_id,
            original_device_class=device_class,
            original_name=object_id.replace("_", " "),
            device_id=device.id,
        )
        hass.states.async_set(f"{domain}.{object_id}", "5", {"unit_of_measurement": unit})
    return device.id


async def test_add_a_meter_with_its_sensors(hass: HomeAssistant) -> None:
    """The chosen device is searched first; a second meter is refused."""
    _device(hass, "Other", {"house_total_power": ("sensor", "power", "W")})
    chosen = _device(hass, "3EM", {"main_total_power": ("sensor", "power", "W")})
    entry = await _setup(hass, RECOMMEND)
    result = await add_device(hass, entry, "meter", system_device=chosen)
    assert result["step_id"] == "details"
    assert suggested(result)["name"] == "3EM"
    assert suggested(result)["grid_power_entity"] == "sensor.main_total_power"
    result = await submit(
        hass, result, {"name": "Main meter", "grid_power_entity": "sensor.main_total_power"}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert entry.options["grid_power_entity"] == "sensor.main_total_power"
    assert of_type(entry, "meter")[0].title == "Main meter"
    for kind in ("meter", "battery"):
        assert (await add_device(hass, entry, kind))["reason"] == "single_device"


async def test_add_a_second_inverter_and_pv_system(hass: HomeAssistant) -> None:
    """Further devices only ask for what they add, without guesses from elsewhere."""
    entry = await _setup(hass, PLUG)
    result = await add_device(hass, entry, "inverter")
    assert set(suggested(result)) == {"name", "pv_power_entity"}
    assert suggested(result)["name"] == "Inverter 2"
    hass.states.async_set("sensor.garage", "5", {"unit_of_measurement": "kWh"})
    data = {"name": "Garage", "pv_power_entity": ["sensor.garage"]}
    result = await submit(hass, result, data)
    assert result["errors"] == {"pv_power_entity": "unit_power"}
    hass.states.async_set("sensor.garage", "5", {"unit_of_measurement": "W"})
    await submit(hass, result, data)
    await hass.async_block_till_done()
    assert entry.options["pv_power_entity"] == ["sensor.inverter", "sensor.garage"]

    MockConfigEntry(domain="forecast_solar", entry_id="west", title="West").add_to_hass(hass)
    result = await add_device(hass, entry, "pv")
    shown = suggested(result)
    assert set(shown) == {
        "name",
        "pv_production_entity",
        "pv_through_discharge_power",
        "pv_forecast_entry",
        "pv_forecast_factor",
    }
    assert shown["pv_forecast_entry"] == ["west"]
    await submit(
        hass, result, {"name": "West", "pv_forecast_entry": ["west"], "pv_forecast_factor": 0.5}
    )
    await hass.async_block_till_done()
    assert entry.options["pv_forecast_entry"] == ["west"]
    assert entry.options["pv_systems"][1]["pv_forecast_factor"] == 0.5


async def test_change_the_control_of_the_inverter(hass: HomeAssistant) -> None:
    """Another control shows its fields before it is saved; the old ones disappear."""
    entry = await _setup(hass, PLUG)
    modes = {"options": ["Self use", "Force charge"]}
    hass.states.async_set("select.mode", "Self use", modes)
    result = await change_device(hass, entry, "inverter")
    assert result["step_id"] == "reconfigure"
    values = {"name": "Inverter", "max_discharge_power": 800, "inverter_control": "power"}
    result = await submit(hass, result, values)
    assert result["errors"] == {"base": "control_required"}
    result = await submit(hass, result, {**values, "inverter_control": "mode"})
    assert result["errors"] == {"base": "fields_changed"}
    values |= {"inverter_control": "mode", "mode_select": "select.mode"}
    result = await submit(hass, result, values)
    assert result["errors"] == {"base": "fields_changed"}
    assert suggested(result)["select_option_charge"] == "Force charge"
    assert (await submit(hass, result, values))["errors"] == {"base": "select_mapping_required"}
    values["select_option_charge"] = "Force charge"
    result = await submit(hass, result, values)
    assert result["reason"] == "reconfigure_successful"
    await hass.async_block_till_done()
    assert entry.options["select_option_charge"] == "Force charge"
    assert "discharge_power_number" not in entry.options
    assert entry.options["discharge_mode"] == "follow_grid"  # the section was not sent


async def test_battery_charged_by_the_inverter(hass: HomeAssistant) -> None:
    """Without a switch of its own the fields for it are gone."""
    entry = await _setup(hass, PLUG)
    result = await change_device(hass, entry, "battery")
    values = {
        "name": "Battery",
        "battery_charging": "inverter",
        "soc_entity": "sensor.battery_soc",
        "capacity_kwh": 4,
        "max_charge_power": 2400,
    }
    result = await submit(hass, result, values)
    assert result["errors"] == {"base": "fields_changed"}
    assert not {"charge_switch", "wake_pulse"} & set(suggested(result))
    await submit(hass, result, values)
    await hass.async_block_till_done()
    assert not {"charge_switch", "charge_power_number", "wake_pulse"} & set(entry.options)
    assert entry.options["min_soc"] == 5
    assert entry.state is ConfigEntryState.LOADED


async def test_further_devices_are_numbered(hass: HomeAssistant) -> None:
    entry = await _setup(hass, PLUG)
    assert devices.new_name(hass, entry, "pv") == "PV system 2"
    for title in ("PV system 2", "PV system 3"):
        hass.config_entries.async_add_subentry(
            entry,
            ConfigSubentry(
                data=MappingProxyType({}), subentry_type="pv", title=title, unique_id=None
            ),
        )
    assert devices.new_name(hass, entry, "pv") == "PV system 4"
    hass.config_entries.async_remove_subentry(entry, of_type(entry, "meter")[0].subentry_id)
    assert devices.new_name(hass, entry, "meter") == "Grid meter"


async def test_names_without_known_devices(hass: HomeAssistant) -> None:
    """Sensors that belong to no device: named after the type."""
    entry = await _setup(hass, PLUG)
    assert [s.title for s in entry.subentries.values()] == [
        "Battery",
        "Inverter",
        "PV system",
        "Grid meter",
    ]


@pytest.mark.parametrize("options", [PLUG, HYBRID])
async def test_saving_every_device_unchanged_keeps_the_options(
    hass: HomeAssistant, options: dict[str, Any]
) -> None:
    """Also with mode and power together and a forecast stored by version 0.1."""
    MockConfigEntry(domain="forecast_solar", entry_id="fc", title="Roof").add_to_hass(hass)
    modes = {"options": ["Self use", "Force charge"]}
    hass.states.async_set("select.mode", "Self use", modes)
    options = {
        **options,
        "mode_select": "select.mode",
        "select_option_charge": "Force charge",
        "select_option_discharge": "Self use",
        "pv_forecast_entry": "fc",
    }
    entry = await _setup(hass, options)
    for sub in list(entry.subentries.values()):
        result = await change_device(hass, entry, sub.subentry_type)
        shown = frontend_initial_data(serialize(result["data_schema"]))
        result = await hass.config_entries.subentries.async_configure(result["flow_id"], shown)
        assert result.get("reason") == "reconfigure_successful", (sub.subentry_type, result)
        await hass.async_block_till_done()
    lists = {"pv_forecast_entry", "pv_power_entity"}
    if options["layout"] == "hybrid":
        options.pop("wake_pulse")  # off and not offered: the inverter charges the battery
    kept = {k: devices.as_list(v) if k in lists else v for k, v in options.items()}
    assert {key: entry.options.get(key) for key in kept} == kept


@pytest.mark.parametrize(
    ("changes", "charging"),
    [
        ({"mode_select": None}, "inverter"),  # controlled by an automation of the user
        ({"battery_power_entity": None}, "inverter"),
        ({"mode_select": None, "battery_power_entity": None}, "own"),
        ({"charge_switch": "switch.charger"}, "own"),
        ({"layout": "portable"}, "own"),
    ],
)
async def test_hybrid_inverter_without_a_named_installation(
    hass: HomeAssistant, changes: dict[str, Any], charging: str
) -> None:
    """Older settings do not say "hybrid", the sensors do; only the inverter gets its name."""
    source = MockConfigEntry(domain="sungrow")
    source.add_to_hass(hass)
    device = dr.async_get(hass).async_get_or_create(
        config_entry_id=source.entry_id, identifiers={("sungrow", "1")}, name="Sungrow"
    )
    for name in ("battery_soc", "grid_power", "inverter"):
        er.async_get(hass).async_get_or_create(
            "sensor", "sungrow", name, suggested_object_id=name, device_id=device.id
        )
    options = {**HYBRID, "layout": "other", **changes}
    if options["mode_select"]:
        er.async_get(hass).async_get_or_create(
            "select", "sungrow", "mode", suggested_object_id="mode", device_id=device.id
        )
    entry = await _setup(hass, {k: v for k, v in options.items() if v is not None})
    assert of_type(entry, "battery")[0].data["battery_charging"] == charging
    assert [s.title for s in entry.subentries.values()] == ["Battery", "Sungrow", "Grid meter"]

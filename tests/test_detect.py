"""Auto-detection tests."""

from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.smart_battery_planner.detect import async_detect, async_detect_device
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr, entity_registry as er

KWH = {"unit_of_measurement": "kWh"}


def _add(
    hass,
    domain,
    platform,
    object_id,
    name,
    device_class=None,
    device_id=None,
    state="1",
    attrs=None,
):
    ent = er.async_get(hass)
    entry = ent.async_get_or_create(
        domain,
        platform,
        f"{platform}_{object_id}",
        suggested_object_id=object_id,
        original_name=name,
        original_device_class=device_class,
        device_id=device_id,
    )
    hass.states.async_set(entry.entity_id, state, attrs or {})
    return entry.entity_id


def _device(hass, domain, ident):
    entry = MockConfigEntry(domain=domain)
    entry.add_to_hass(hass)
    return (
        dr.async_get(hass)
        .async_get_or_create(config_entry_id=entry.entry_id, identifiers={(domain, ident)})
        .id
    )


async def test_detect_ecoflow_tibber_shelly(hass: HomeAssistant) -> None:
    """Typical balcony setup plus noise from phones and zigbee sensors."""
    delta = _device(hass, "ecoflow_cloud", "delta2")
    stream = _device(hass, "ecoflow_cloud", "powerstream")
    MockConfigEntry(domain="tibber").add_to_hass(hass)
    MockConfigEntry(domain="forecast_solar", title="Balkon").add_to_hass(hass)

    soc = _add(
        hass,
        "sensor",
        "ecoflow_cloud",
        "delta_2_main_battery_level",
        "Main Battery Level",
        "battery",
        delta,
    )
    _add(
        hass,
        "sensor",
        "ecoflow_cloud",
        "delta_2_slave_battery_level",
        "Slave Battery Level",
        "battery",
        delta,
    )
    _add(
        hass,
        "sensor",
        "ecoflow_cloud",
        "powerstream_battery_charge",
        "Battery Charge",
        "battery",
        stream,
    )
    chg_ac = _add(
        hass,
        "sensor",
        "ecoflow_cloud",
        "delta_2_battery_charge_energy_from_ac",
        "Battery Charge Energy from AC",
        "energy",
        delta,
    )
    chg_dc = _add(
        hass,
        "sensor",
        "ecoflow_cloud",
        "delta_2_battery_charge_energy_from_dc",
        "Battery Charge Energy from DC",
        "energy",
        delta,
    )
    dsg_ac = _add(
        hass,
        "sensor",
        "ecoflow_cloud",
        "delta_2_battery_discharge_energy_to_ac",
        "Battery Discharge Energy to AC",
        "energy",
        delta,
    )
    dsg_dc = _add(
        hass,
        "sensor",
        "ecoflow_cloud",
        "delta_2_battery_discharge_energy_to_dc",
        "Battery Discharge Energy to DC",
        "energy",
        delta,
    )
    ac_chg = _add(
        hass,
        "number",
        "ecoflow_cloud",
        "delta_2_ac_charging_power",
        "AC Charging Power",
        None,
        delta,
        "400",
        {"min": 200, "max": 1200},
    )
    _add(hass, "switch", "ecoflow_cloud", "delta_2_ac_enabled", "AC Enabled", None, delta)
    load = _add(
        hass,
        "number",
        "ecoflow_cloud",
        "powerstream_custom_load_power",
        "Custom Load Power",
        None,
        stream,
        "150",
        {"min": 0, "max": 800},
    )
    mode = _add(
        hass,
        "select",
        "ecoflow_cloud",
        "powerstream_power_supply_mode",
        "Power supply mode",
        None,
        stream,
        "Prioritize power storage",
        {"options": ["Prioritize power supply", "Prioritize power storage"]},
    )
    inv = _add(
        hass,
        "sensor",
        "ecoflow_cloud",
        "powerstream_inverter_output_watts",
        "Inverter Output Watts",
        "power",
        stream,
    )
    pv1 = _add(
        hass,
        "sensor",
        "ecoflow_cloud",
        "powerstream_solar_1_watts",
        "Solar 1 Watts",
        "power",
        stream,
    )
    pv2 = _add(
        hass,
        "sensor",
        "ecoflow_cloud",
        "powerstream_solar_2_watts",
        "Solar 2 Watts",
        "power",
        stream,
    )

    grid = _add(hass, "sensor", "tibber", "zuhause_power", "Power", "power")
    export = _add(hass, "sensor", "tibber", "zuhause_power_production", "Power production", "power")
    _add(hass, "sensor", "shelly", "shellyem3_channel_a_power", "Channel A power", "power")

    _add(hass, "sensor", "mobile_app", "pixel_battery_level", "Battery level", "battery")
    _add(hass, "sensor", "zha", "motion_kitchen_battery", "Battery", "battery")

    result = await async_detect(hass)
    s = result.suggestions
    assert s["soc_entity"] == soc
    assert sorted(s["charge_energy_entity"]) == sorted([chg_ac, chg_dc])
    assert sorted(s["discharge_energy_entity"]) == sorted([dsg_ac, dsg_dc])
    assert s["grid_charge_energy_entity"] == chg_ac
    assert s["charge_power_number"] == ac_chg
    assert "charge_switch" not in s  # "AC Enabled" is AC output, not charging
    assert s["discharge_power_number"] == load
    assert s["mode_select"] == mode
    assert s["pv_power_entity"] == [inv]
    assert sorted(s["pv_production_entity"]) == sorted([pv1, pv2])
    assert s["grid_power_entity"] == grid
    assert s["grid_export_power_entity"] == export
    assert s["max_charge_power"] == 1200
    assert s["max_discharge_power"] == 800
    assert s["price_source"] == "tibber"
    assert "pv_forecast_entry" in s
    assert len(result.integrations) >= 3


async def test_detect_other_brand_and_price_sensor(hass: HomeAssistant) -> None:
    """Brand neutral: unknown integration with sensible names + EPEX Spot sensor."""
    soc = _add(
        hass,
        "sensor",
        "my_battery",
        "storage_state_of_charge",
        "Storage State of Charge",
        "battery",
    )
    meter = _add(hass, "sensor", "homewizard", "p1_meter_net_power", "Net power", "power")
    price = "sensor.epex_spot_price"
    hass.states.async_set(
        price,
        "0.21",
        {
            "unit_of_measurement": "EUR/kWh",
            "data": [{"start_time": "2026-11-29T00:00:00+00:00", "price_per_kwh": 0.21}],
        },
    )
    s = (await async_detect(hass)).suggestions
    assert s["soc_entity"] == soc
    assert s["grid_power_entity"] == meter
    assert s["price_source"] == "sensor"
    assert s["price_entity"] == price


async def test_detect_nothing(hass: HomeAssistant) -> None:
    """Empty installation: no suggestions, no crash."""
    result = await async_detect(hass)
    assert "soc_entity" not in result.suggestions
    assert result.summary("–") == "–"


async def test_counters_of_other_things_are_not_the_battery(hass: HomeAssistant) -> None:
    """An e-bike and the planner's own sensors count energy too, but not this battery's."""
    bike = _device(hass, "ebike", "bike")
    planner = _device(hass, "smart_battery_planner", "planner")
    inverter = _device(hass, "modbus_manager", "inverter")

    def energy(platform: str, object_id: str, name: str, device: str) -> str:
        return _add(hass, "sensor", platform, object_id, name, "energy", device, "5", KWH)

    energy("ebike", "performance_line_geladene_energie", "Geladene Energie", bike)
    energy("smart_battery_planner", "planner_entladen", "Entladen", planner)
    keys = ["charge_energy_entity", "discharge_energy_entity"]
    assert await async_detect_device(hass, keys, inverter, set()) == {}
    assert not set(keys) & (await async_detect(hass)).suggestions.keys()

    charged = energy("modbus_manager", "sh10_charge", "Total battery charge", inverter)
    energy("modbus_manager", "sh10_charge_pv", "Total battery charge from PV", inverter)
    out = energy("modbus_manager", "sh10_discharge", "Total battery discharge", inverter)
    expected = {keys[0]: [charged], keys[1]: [out]}
    assert await async_detect_device(hass, keys, inverter, set()) == expected
    found = (await async_detect(hass)).suggestions
    assert {key: found[key] for key in keys} == expected


async def test_helper_without_a_device_is_suggested(hass: HomeAssistant) -> None:
    """A counter the user built (helper, YAML) has no device and says what it counts."""
    hass.states.async_set("sensor.geladene_energie", "5", {"device_class": "energy", **KWH})
    found = await async_detect_device(hass, ["charge_energy_entity"], None, set())
    assert found == {"charge_energy_entity": ["sensor.geladene_energie"]}

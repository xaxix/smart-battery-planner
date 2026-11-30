"""Setup assistant: questions about the installation narrow and pre-fill the detection."""

from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.smart_battery_planner.const import DOMAIN
from custom_components.smart_battery_planner.detect import Installation, async_detect
from custom_components.smart_battery_planner.planner import extend_blocks
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType

from .test_detect import _add, _device


def test_extend_blocks_covers_the_whole_cheap_period() -> None:
    """A charging block grows by neighbours that are not more expensive."""
    prices = [0.30, 0.10, 0.10, 0.10, 0.12, 0.30]
    assert extend_blocks([False, False, True, False, False, False], prices) == [
        False,
        True,
        True,
        True,
        False,
        False,
    ]


def _setup_two_batteries(hass: HomeAssistant) -> dict[str, str]:
    """Two battery brands, a meter and two smart plugs."""
    delta = _device(hass, "ecoflow_cloud", "delta")
    stream = _device(hass, "ecoflow_cloud", "powerstream")
    other = _device(hass, "zendure_ha", "hyper")
    plug_bat = _device(hass, "shelly", "plug_battery")
    plug_inv = _device(hass, "shelly", "plug_inverter")
    meter = _device(hass, "shelly", "3em")
    ids = {
        "delta_soc": _add(
            hass,
            "sensor",
            "ecoflow_cloud",
            "delta_battery_level",
            "Battery Level",
            "battery",
            delta,
        ),
        "stream_soc": _add(
            hass,
            "sensor",
            "ecoflow_cloud",
            "stream_battery_charge",
            "Battery Charge",
            "battery",
            stream,
        ),
        "zendure_soc": _add(
            hass, "sensor", "zendure_ha", "hyper_electric_level", "Electric Level", "battery", other
        ),
        "load_power": _add(
            hass,
            "number",
            "ecoflow_cloud",
            "stream_custom_load_power",
            "Custom Load Power",
            None,
            stream,
            "100",
            {"max": 800},
        ),
        "plug_switch": _add(
            hass, "switch", "shelly", "plug_battery_switch", "Switch", None, plug_bat
        ),
        "plug_power": _add(
            hass, "sensor", "shelly", "plug_battery_power", "Power", "power", plug_bat
        ),
        "plug_energy": _add(
            hass, "sensor", "shelly", "plug_battery_energy", "Energy", "energy", plug_bat
        ),
        "inv_power": _add(
            hass, "sensor", "shelly", "plug_inverter_power", "Power", "power", plug_inv
        ),
        "grid": _add(
            hass, "sensor", "shelly", "em_total_active_power", "Total active power", "power", meter
        ),
    }
    ids.update(plug_bat=plug_bat, plug_inv=plug_inv)
    return ids


async def test_installation_narrows_and_fills(hass: HomeAssistant) -> None:
    """Battery integration, smart plugs and layout decide the suggestions."""
    ids = _setup_two_batteries(hass)
    inst = Installation(
        layout="portable",
        battery="zendure_ha",
        meter="shelly",
        battery_plug=ids["plug_bat"],
        inverter_plug=ids["plug_inv"],
    )
    s = (await async_detect(hass, installation=inst)).suggestions
    assert s["soc_entity"] == ids["zendure_soc"]  # only the chosen battery integration
    assert s["charge_switch"] == ids["plug_switch"]
    assert s["battery_ac_charge_power_entity"] == [ids["plug_power"]]
    assert s["grid_charge_energy_entity"] == ids["plug_energy"]
    assert s["pv_power_entity"] == [ids["inv_power"]]
    assert s["grid_power_entity"] == ids["grid"]


async def test_portable_layout_adds_second_soc_and_zero_export(hass: HomeAssistant) -> None:
    """Power station + micro inverter: inverter SoC as fallback, follow the grid meter."""
    ids = _setup_two_batteries(hass)
    inst = Installation(layout="portable", battery="ecoflow_cloud")
    s = (await async_detect(hass, installation=inst)).suggestions
    assert {s["soc_entity"], s["soc_fallback_entity"]} == {ids["delta_soc"], ids["stream_soc"]}
    assert s["discharge_power_number"] == ids["load_power"]
    assert s["discharge_mode"] == "follow_grid"


async def test_recommend_only_suggests_no_control(hass: HomeAssistant) -> None:
    """Recommendations only: control fields stay empty."""
    ids = _setup_two_batteries(hass)
    inst = Installation(layout="recommend_only", battery_plug=ids["plug_bat"])
    s = (await async_detect(hass, installation=inst)).suggestions
    assert "charge_switch" not in s and "discharge_power_number" not in s
    assert s["battery_ac_charge_power_entity"] == [ids["plug_power"]]  # measurement stays


async def test_assistant_is_first_step_and_stored(hass: HomeAssistant) -> None:
    """The setup starts with the assistant; its answers pre-fill the battery step."""
    ids = _setup_two_batteries(hass)
    MockConfigEntry(domain="tibber").add_to_hass(hass)
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    assert result["step_id"] == "installation"
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {
            "layout": "portable",
            "installation_battery": "zendure_ha",
            "battery_plug_device": ids["plug_bat"],
        },
    )
    assert result["type"] is FlowResultType.FORM and result["step_id"] == "user"
    suggested = {
        str(k): (k.description or {}).get("suggested_value") for k in result["data_schema"].schema
    }
    assert suggested["soc_entity"] == ids["zendure_soc"]


async def test_assistant_in_options_applies_detection_after_save(hass: HomeAssistant) -> None:
    """Options: 'Installation & assistant' re-detects; saving stores answers and values."""
    ids = _setup_two_batteries(hass)
    entry = MockConfigEntry(
        domain=DOMAIN,
        unique_id=ids["delta_soc"],
        options={
            "soc_entity": ids["delta_soc"],
            "capacity_kwh": 2.0,
            "max_charge_power": 800,
            "max_discharge_power": 800,
            "price_source": "tibber",
        },
    )
    entry.add_to_hass(hass)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"next_step_id": "installation"}
    )
    assert result["step_id"] == "installation"
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"layout": "portable", "battery_plug_device": ids["plug_bat"]}
    )
    assert result["type"] is FlowResultType.MENU
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"next_step_id": "save"}
    )
    assert entry.options["layout"] == "portable"
    assert entry.options["charge_switch"] == ids["plug_switch"]
    assert entry.options["battery_ac_charge_power_entity"] == [ids["plug_power"]]

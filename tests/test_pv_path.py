"""Does the PV power run through the discharge power? Holding depends on it."""

from typing import Any

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_mock_service

from custom_components.smart_battery_planner import diagnose, system_form
from custom_components.smart_battery_planner.const import DOMAIN, Action
from custom_components.smart_battery_planner.devices import of_type, sync
from custom_components.smart_battery_planner.pv_path import PvRoute, pv_route
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr, entity_registry as er

from .device_helpers import change_device, submit, suggested
from .test_init import OPTIONS, _flat_tibber

KEY = "pv_through_discharge_power"
BASE = {"discharge_power_number": "number.load", "pv_production_entity": ["sensor.pv"]}
WATTS = {"unit_of_measurement": "W", "device_class": "power"}
ALL = PvRoute(("sensor.pv",), False)
ASSUMED = PvRoute(("sensor.pv",), True)
NONE = PvRoute((), False)


def _on_one_device(hass: HomeAssistant, *entities: str) -> None:
    source = MockConfigEntry(domain="maker")
    source.add_to_hass(hass)
    device = dr.async_get(hass).async_get_or_create(
        config_entry_id=source.entry_id, identifiers={("maker", "1")}, name="Inverter"
    )
    for entity in entities:
        domain, name = entity.split(".")
        er.async_get(hass).async_get_or_create(
            domain, "maker", name, suggested_object_id=name, device_id=device.id
        )


@pytest.mark.parametrize(
    ("options", "route"),
    [
        ({"layout": "portable"}, ALL),
        ({"layout": "hybrid"}, NONE),
        ({"battery_power_entity": ["sensor.battery"]}, NONE),  # settings from before 2.0
        ({"layout": "ac_battery", "battery_power_entity": ["sensor.battery"]}, ASSUMED),
        ({"layout": "ac_battery"}, ASSUMED),
        ({}, ASSUMED),
        # The answer always wins.
        ({"layout": "hybrid", KEY: "through"}, ALL),
        ({"layout": "portable", KEY: "separate"}, NONE),
        ({"layout": "ac_battery", KEY: "separate"}, NONE),
        ({"layout": "ac_battery", KEY: "auto"}, ASSUMED),
        # Nothing to limit or nothing measured.
        ({"discharge_power_number": None}, NONE),
        ({"pv_production_entity": None}, NONE),
    ],
)
def test_route(hass: HomeAssistant, options: dict[str, Any], route: PvRoute) -> None:
    assert pv_route(hass, BASE | options) == route


async def test_sensors_of_the_controlled_device(hass: HomeAssistant) -> None:
    """Module sensors of the device that is controlled: the PV power runs through it."""
    _on_one_device(hass, "number.load", "sensor.pv")
    assert pv_route(hass, BASE) == pv_route(hass, BASE | {"layout": "ac_battery"}) == ALL
    assert pv_route(hass, BASE | {"layout": "hybrid"}) == NONE  # limits the battery only
    systems = [
        {"pv_production_entity": ["sensor.pv"], KEY: "auto"},
        {"pv_production_entity": ["sensor.roof"], KEY: "auto"},
        {"pv_production_entity": [], KEY: "auto"},  # forecast only
    ]
    options = BASE | {"layout": "portable", "pv_systems": systems}
    assert pv_route(hass, options) == PvRoute(("sensor.pv", "sensor.roof"), True)
    systems[1][KEY] = "separate"
    assert pv_route(hass, options) == ALL


async def _setup(hass: HomeAssistant, **more: Any) -> MockConfigEntry:
    _flat_tibber(hass, lambda i: 0.30)
    hass.states.async_set("sensor.battery_soc", "50", {"unit_of_measurement": "%"})
    for name, value in (("pv", 200), ("roof", 400), ("grid", 900), ("out", 200)):
        hass.states.async_set(f"sensor.{name}", str(value), WATTS)
    hass.states.async_set("number.load", "100", {"min": 0, "max": 5000, "step": 1})
    options = {
        **OPTIONS,
        **BASE,
        "discharge_mode": "follow_grid",
        "grid_power_entity": "sensor.grid",
        "pv_power_entity": ["sensor.out"],
        **more,
    }
    entry = MockConfigEntry(domain=DOMAIN, title="B", options=options, unique_id="x")
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


@pytest.mark.parametrize(
    ("layout", "answer", "target"),
    [
        ("portable", "auto", 200),
        ("hybrid", "auto", 0),
        ("hybrid", "through", 200),  # the setting limits the whole inverter
        ("ac_battery", "separate", 0),
        ("ac_battery", "through", 200),
    ],
)
async def test_holding_and_feeding_in(
    hass: HomeAssistant, layout: str, answer: str, target: float
) -> None:
    """Only the PV power that runs through the setting is let through."""
    entry = await _setup(hass, layout=layout, **{KEY: answer})
    coordinator = entry.runtime_data
    calls = async_mock_service(hass, "number", "set_value")
    for action in (Action.HOLD, Action.FEED_IN):
        calls.clear()
        coordinator.controller._last_write.clear()
        await coordinator.controller.async_apply(
            action, coordinator._grid_power(), coordinator._pv_through()
        )
        assert [call.data["value"] for call in calls] == [target]
    # A new PV value does not raise it either; discharging follows the meter as before.
    coordinator.controller._last_write.clear()
    hass.states.async_set("sensor.pv", "250", WATTS)
    await hass.async_block_till_done()
    assert {call.data["value"] for call in calls} <= {target, target and 250}
    calls.clear()
    coordinator.controller._last_write.clear()
    await coordinator.controller.async_apply(Action.DISCHARGE, 300, coordinator._pv_through())
    assert [call.data["value"] for call in calls] == [390]


async def test_second_system_has_its_own_answer(hass: HomeAssistant) -> None:
    """The roof with its own inverter does not count; the diagnosis asks until it is answered."""
    _on_one_device(hass, "number.load", "sensor.pv")
    entry = await _setup(hass, layout="portable")
    assert sync(hass, entry)
    result = await hass.config_entries.subentries.async_init(
        (entry.entry_id, "pv"), context={"source": "user"}
    )
    result = await hass.config_entries.subentries.async_configure(result["flow_id"], {})
    data = {"name": "Roof", "pv_production_entity": ["sensor.roof"], "pv_forecast_factor": 1}
    assert KEY in [str(marker) for marker in result["data_schema"].schema]  # not collapsed
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"],
        {k: v for k, v in data.items() if k != "pv_forecast_factor"} | {KEY: "auto"},
    )
    await hass.async_block_till_done()
    coordinator = entry.runtime_data
    assert coordinator._pv_through() == 600
    assert diagnose.pv_path_check(coordinator)["id"] == "pv_path_unsure"

    result = await change_device(hass, entry, "pv", 1)
    assert KEY in [str(marker) for marker in result["data_schema"].schema]
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"],
        {"name": "Roof", "pv_production_entity": ["sensor.roof"], KEY: "separate"},
    )
    assert result["reason"] == "reconfigure_successful"
    await hass.async_block_till_done()
    coordinator = entry.runtime_data
    assert of_type(entry, "pv")[1].data[KEY] == "separate"
    assert coordinator._pv_through() == 200 and coordinator._pv_production() == 600
    assert diagnose.pv_path_check(coordinator) is None


async def test_question_only_where_it_matters(hass: HomeAssistant) -> None:
    """Recognized: collapsed. No discharge power: not there, an earlier answer is kept."""
    entry = await _setup(hass, layout="hybrid")
    result = await change_device(hass, entry, "pv")
    assert KEY not in [str(marker) for marker in result["data_schema"].schema]
    assert suggested(result)[KEY] == "auto"
    shown = {k: v for k, v in suggested(result).items() if v is not None}
    result = await submit(hass, result, shown | {KEY: "through"})
    assert result["reason"] == "reconfigure_successful"
    await hass.async_block_till_done()
    assert entry.runtime_data._pv_through() == 200

    bare = MockConfigEntry(domain=DOMAIN, options={})
    schema = await system_form.form_schema(hass, bare, "pv", {KEY: "through"}, False)
    assert KEY not in [str(marker) for marker in schema.schema]
    assert system_form.clean("pv", {KEY: "through"}, True) == {KEY: "through"}


@pytest.mark.parametrize(
    ("options", "held"),
    [
        ({"layout": "portable"}, (200, 200)),
        ({"layout": "ac_battery", KEY: "separate"}, (200, None)),  # all from the battery
        ({"layout": "hybrid"}, (200, 200)),  # the output is the PV power
        (
            {
                "layout": "ac_battery",
                KEY: "separate",
                "pv_power_entity": ["sensor.out", "sensor.roof"],
            },
            (600, 200),
        ),
        ({"layout": "ac_battery", "pv_power_entity": None}, (None, None)),
        ({"layout": "hybrid", "battery_power_entity": ["sensor.roof"]}, (400, None)),
    ],
)
async def test_what_the_battery_supplies_while_holding(
    hass: HomeAssistant, options: dict[str, Any], held: tuple[float | None, float | None]
) -> None:
    """The warning "should hold, but supplies power" compares the right values."""
    entry = await _setup(hass, **options)
    coordinator = entry.runtime_data
    assert coordinator._held_output(coordinator.output_w()) == held

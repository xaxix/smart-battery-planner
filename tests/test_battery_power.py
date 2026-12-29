"""Battery power of hybrid systems: signed, counted as output or charging."""

from datetime import timedelta
from types import SimpleNamespace

import pytest

from custom_components.smart_battery_planner.balance import Sources, make_step, sources
from custom_components.smart_battery_planner.coordinator import SmartBatteryCoordinator as C
from custom_components.smart_battery_planner.sources import load_signs
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util

from .test_cov_coordinator import _setup
from .test_init import _flat_tibber

HYBRID = {
    "grid_power_entity": "sensor.grid",
    "pv_power_entity": ["sensor.pv_ac"],
    "battery_power_entity": ["sensor.battery"],
}


def _coordinator(hass: HomeAssistant, options: dict) -> SimpleNamespace:
    c = SimpleNamespace(hass=hass, options=options)
    c._float_state = lambda e: C._float_state(c, e)
    c._sum_states = lambda e: C._sum_states(c, e)
    c.battery_power_w = lambda: C.battery_power_w(c)
    c._with_battery = lambda key, sign: C._with_battery(c, key, sign)
    return c


@pytest.mark.parametrize(
    ("value", "charge_positive", "output", "charging"),
    [
        ("0.6", False, 1600.0, 0.0),  # discharging 0.6 kW, PV 1 kW
        ("-0.4", False, 1000.0, 400.0),  # charging
        ("0.4", True, 1000.0, 400.0),  # same, sensor counts charging as positive
    ],
)
async def test_battery_power_splits_into_output_and_charging(
    hass: HomeAssistant, value: str, charge_positive: bool, output: float, charging: float
) -> None:
    hass.states.async_set("sensor.pv_ac", "1000", {"unit_of_measurement": "W"})
    hass.states.async_set("sensor.battery", value, {"unit_of_measurement": "kW"})
    c = _coordinator(hass, {**HYBRID, "battery_power_charge_positive": charge_positive})
    assert C.output_w(c) == pytest.approx(output)
    assert C.charging_w(c) == pytest.approx(charging)


async def test_without_battery_power_nothing_changes(hass: HomeAssistant) -> None:
    hass.states.async_set("sensor.pv_ac", "1000", {"unit_of_measurement": "W"})
    c = _coordinator(hass, {"pv_power_entity": ["sensor.pv_ac"]})
    assert C.battery_power_w(c) is None
    assert C.output_w(c) == 1000.0 and C.charging_w(c) is None
    hass.states.async_set("sensor.battery", "unavailable")
    c = _coordinator(hass, HYBRID)
    assert C.output_w(c) == 1000.0  # battery unknown: the inverters alone


def test_load_signs_count_the_battery_power() -> None:
    """House load = grid + inverter output + battery power (discharging positive)."""
    assert load_signs(HYBRID, "sensor.grid") == {
        "sensor.grid": 1.0,
        "sensor.pv_ac": 1.0,
        "sensor.battery": 1.0,
    }
    flipped = load_signs({**HYBRID, "battery_power_charge_positive": True}, "sensor.grid")
    assert flipped["sensor.battery"] == -1.0


def test_balance_counts_the_battery_power() -> None:
    """Demand without battery = grid + inverter output - PV + battery power."""
    src = sources({**HYBRID, "pv_production_entity": ["sensor.pv"]}, "sensor.price", None, 1.0)
    assert src.comparable and src.battery == [("sensor.battery", 1.0)]
    values = {"sensor.grid": 0.1, "sensor.pv_ac": 1.0, "sensor.pv": 1.0, "sensor.battery": 0.5}
    step = make_step(0.0, 1.0, {**values, "sensor.price": 0.3}, src)
    assert step is not None and step.net == pytest.approx(0.6)  # house 1.6 kW, PV 1 kW
    missing = make_step(0.0, 1.0, {"sensor.grid": 0.1, "sensor.price": 0.3}, src)
    assert missing is not None and missing.net is None
    plain = Sources([("sensor.grid", 1.0)], [], [], [], "sensor.price", None)
    assert not plain.comparable


@pytest.mark.parametrize(("grid_counter", "grid_kwh"), [(False, 1.5), (True, 0.0)])
async def test_savings_follow_the_measured_import(
    hass: HomeAssistant, freezer, grid_counter: bool, grid_kwh: float
) -> None:
    """Hybrid charging outside the plan: only the surplus is PV energy."""
    freezer.move_to("2026-12-07T01:00:00+00:00")
    _flat_tibber(hass, lambda i: 0.30)

    async def put(entity: str, value: float, unit: str = "W") -> None:
        hass.states.async_set(entity, str(value), {"unit_of_measurement": unit})
        await hass.async_block_till_done()

    options = {
        **HYBRID,
        "charge_energy_entity": ["sensor.charged"],
        "discharge_energy_entity": ["sensor.discharged"],
    }
    if grid_counter:
        options["grid_charge_energy_entity"] = "sensor.grid_charged"
        await put("sensor.grid_charged", 5, "kWh")
    await put("sensor.battery_soc", 30, "%")
    await put("sensor.charged", 100, "kWh")
    await put("sensor.discharged", 90, "kWh")
    await put("sensor.grid", 1500)
    await put("sensor.battery", -2000)
    entry = await _setup(hass, options)
    coordinator = entry.runtime_data
    await coordinator.async_refresh()
    freezer.tick(timedelta(minutes=60))
    await put("sensor.battery", -2001)
    await put("sensor.charged", 102, "kWh")
    await coordinator.async_refresh()
    tracker = coordinator.tracker
    assert tracker.charged_grid_kwh == pytest.approx(grid_kwh, abs=0.01)
    assert tracker.charged_pv_kwh == pytest.approx(2 - grid_kwh, abs=0.01)


@pytest.mark.parametrize("plug", [False, True])
async def test_solar_power_does_not_disturb_the_direct_measurement(
    hass: HomeAssistant, freezer, plug: bool
) -> None:
    """Battery power measured itself: no PV counted that would discard the efficiency sample."""
    freezer.move_to("2026-12-07T10:00:00+00:00")
    _flat_tibber(hass, lambda i: 0.30)
    watts = {"unit_of_measurement": "W"}
    for entity, value in (("battery", 2000), ("pv_ac", 3000), ("pv", 3000), ("plug", 0)):
        hass.states.async_set(f"sensor.{entity}", str(value), watts)
    hass.states.async_set("sensor.battery_soc", "50", {"unit_of_measurement": "%"})
    options = {**HYBRID, "pv_production_entity": ["sensor.pv"]}
    if plug:
        options["battery_ac_charge_power_entity"] = ["sensor.plug"]
    coordinator = (await _setup(hass, options)).runtime_data
    before = list(coordinator.tracker.ac_totals)
    coordinator._sample_powers(dt_util.utcnow())
    freezer.tick(timedelta(minutes=30))
    coordinator._sample_powers(dt_util.utcnow())
    delta = [b - a for a, b in zip(before, coordinator.tracker.ac_totals, strict=True)]
    assert delta == pytest.approx([0.0, 1.0, 1.5 if plug else 0.0], abs=0.01)

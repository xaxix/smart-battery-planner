"""Energy balance estimate of the state of charge during sensor outages."""

from datetime import UTC, datetime, timedelta

from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.smart_battery_planner.const import DOMAIN
from custom_components.smart_battery_planner.soc_estimator import SocEstimator
from homeassistant.core import HomeAssistant

from .test_init import OPTIONS, _flat_tibber

T0 = datetime(2026, 11, 30, 22, 0, tzinfo=UTC)


def test_discharge_and_ac_charge():
    est = SocEstimator(4.0, 0.85, timedelta(hours=12))
    est.reset(0.5, T0)
    est.sample(T0, ac_charge_w=0, output_w=400, pv_w=0)
    est.sample(T0 + timedelta(hours=1), ac_charge_w=1000, output_w=0, pv_w=0)
    # 400 W for 1 h out of the battery (/ sqrt(0.85)) = 0.434 kWh = 10.85 % of 4 kWh
    assert abs(est.estimate(T0 + timedelta(hours=1)) - (0.5 - 0.4 / 0.922 / 4)) < 0.002
    # then 1000 W AC charging for 30 min (* sqrt(0.85))
    value = est.estimate(T0 + timedelta(hours=1, minutes=30))
    expected = 0.5 - 0.4 / 0.922 / 4 + 0.5 * 0.922 / 4
    assert abs(value - expected) < 0.002


def test_pv_surplus_charges_and_pv_covers_output():
    est = SocEstimator(4.0, 0.81, timedelta(hours=12))
    est.reset(0.5, T0)
    est.sample(T0, ac_charge_w=0, output_w=200, pv_w=200)  # PV passes through: no change
    assert est.estimate(T0 + timedelta(minutes=30)) == 0.5
    est.sample(T0 + timedelta(minutes=30), ac_charge_w=0, output_w=0, pv_w=400)
    assert est.estimate(T0 + timedelta(hours=1)) > 0.5


def test_expires_and_ignores_long_gaps():
    est = SocEstimator(4.0, 0.85, timedelta(hours=12))
    est.reset(0.5, T0)
    est.sample(T0, 0, 400, 0)
    est.sample(T0 + timedelta(hours=3), 0, 400, 0)  # no samples for 3 h: not integrated
    assert est.estimate(T0 + timedelta(hours=3)) == 0.5
    assert est.estimate(T0 + timedelta(hours=13)) is None


OPTS = {
    **OPTIONS,
    "soc_fallback_entity": "sensor.ps_soc",
    "battery_ac_charge_power_entity": ["sensor.ac_in"],
    "pv_power_entity": ["sensor.inverter_out"],
    "capacity_kwh": 4.0,
}


async def test_fallback_then_estimate(hass: HomeAssistant, freezer) -> None:
    freezer.move_to("2026-11-30T21:00:00+00:00")
    _flat_tibber(hass, lambda i: 0.30)
    hass.states.async_set("sensor.battery_soc", "50", {"unit_of_measurement": "%"})
    hass.states.async_set("sensor.ps_soc", "48", {"unit_of_measurement": "%"})
    hass.states.async_set("sensor.ac_in", "0", {"unit_of_measurement": "W"})
    hass.states.async_set("sensor.inverter_out", "400", {"unit_of_measurement": "W"})
    entry = MockConfigEntry(domain=DOMAIN, title="Battery", options=OPTS, unique_id="x")
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    coordinator = entry.runtime_data
    assert coordinator.data.soc_source == "sensor"

    # Primary offline, fallback online -> fallback
    hass.states.async_set("sensor.battery_soc", "unavailable")
    await coordinator.async_refresh()
    assert coordinator.data.soc_source == "fallback"
    assert abs(coordinator.data.soc - 0.48) < 1e-9
    assert hass.states.get("sensor.battery_action").attributes["status"] == "soc_fallback"

    # Fallback goes offline and reports 0 -> ignored, estimate from the energy balance
    hass.states.async_set("sensor.ps_soc", "0", {"unit_of_measurement": "%"})
    freezer.tick(timedelta(minutes=30))
    await coordinator.async_refresh()
    freezer.tick(timedelta(minutes=30))
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    data = coordinator.data
    assert data.soc_source == "estimated"
    # 1 h at 400 W from 48 %: about 48 - 10.85 = 37 %
    assert abs(data.soc - (0.48 - 0.4 / 0.922 / 4)) < 0.01
    assert hass.states.get("sensor.battery_action").attributes["status"] == "soc_estimated"


async def test_frozen_primary_newer_fallback_wins(hass: HomeAssistant, freezer) -> None:
    """Cloud device keeps its old value: the more recently reported source is used."""
    freezer.move_to("2026-11-30T09:00:00+00:00")
    _flat_tibber(hass, lambda i: 0.30)
    hass.states.async_set("sensor.battery_soc", "99", {"unit_of_measurement": "%"})
    hass.states.async_set("sensor.ps_soc", "98", {"unit_of_measurement": "%"})
    hass.states.async_set("sensor.ac_in", "0", {"unit_of_measurement": "W"})
    hass.states.async_set("sensor.inverter_out", "0", {"unit_of_measurement": "W"})
    entry = MockConfigEntry(domain=DOMAIN, title="Battery", options=OPTS, unique_id="x")
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    coordinator = entry.runtime_data

    freezer.tick(timedelta(minutes=40))  # primary silent ever since (keeps "99")
    hass.states.async_set("sensor.ps_soc", "94", {"unit_of_measurement": "%"})
    await coordinator.async_refresh()
    assert coordinator.data.soc_source == "fallback"
    assert abs(coordinator.data.soc - 0.94) < 1e-9


async def test_fresh_primary_beats_newer_fallback(hass: HomeAssistant, freezer) -> None:
    """Both sensors report: the main sensor stays the source while it is fresh."""
    freezer.move_to("2026-11-30T09:00:00+00:00")
    _flat_tibber(hass, lambda i: 0.30)
    hass.states.async_set("sensor.battery_soc", "7", {"unit_of_measurement": "%"})
    hass.states.async_set("sensor.ps_soc", "7", {"unit_of_measurement": "%"})
    hass.states.async_set("sensor.ac_in", "0", {"unit_of_measurement": "W"})
    hass.states.async_set("sensor.inverter_out", "0", {"unit_of_measurement": "W"})
    entry = MockConfigEntry(domain=DOMAIN, title="Battery", options=OPTS, unique_id="x")
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    coordinator = entry.runtime_data

    freezer.tick(timedelta(minutes=10))
    hass.states.async_set("sensor.ps_soc", "6", {"unit_of_measurement": "%"})  # steps first
    await coordinator.async_refresh()
    assert coordinator.data.soc_source == "sensor"
    assert abs(coordinator.data.soc - 0.07) < 1e-9


async def test_frozen_primary_detected_by_energy_balance(hass: HomeAssistant, freezer) -> None:
    """Only one sensor, frozen while the battery discharges: switch to the estimate."""
    freezer.move_to("2026-11-30T21:00:00+00:00")
    _flat_tibber(hass, lambda i: 0.30)
    options = {k: v for k, v in OPTS.items() if k != "soc_fallback_entity"}
    hass.states.async_set("sensor.battery_soc", "50", {"unit_of_measurement": "%"})
    hass.states.async_set("sensor.ac_in", "0", {"unit_of_measurement": "W"})
    hass.states.async_set("sensor.inverter_out", "400", {"unit_of_measurement": "W"})
    entry = MockConfigEntry(domain=DOMAIN, title="Battery", options=options, unique_id="x")
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    coordinator = entry.runtime_data

    freezer.tick(timedelta(minutes=30))
    await coordinator.async_refresh()
    assert coordinator.data.soc_source == "sensor"  # within 30 min: still trusted
    freezer.tick(timedelta(minutes=30))
    await coordinator.async_refresh()
    assert coordinator.data.soc_source == "estimated"
    assert abs(coordinator.data.soc - (0.5 - 0.4 / 0.922 / 4)) < 0.01


async def test_idle_battery_with_silent_sensor_stays_trusted(hass: HomeAssistant, freezer) -> None:
    """No energy flow: an unchanged, silent sensor is still valid (reports only on change)."""
    freezer.move_to("2026-11-30T21:00:00+00:00")
    _flat_tibber(hass, lambda i: 0.30)
    options = {k: v for k, v in OPTS.items() if k != "soc_fallback_entity"}
    hass.states.async_set("sensor.battery_soc", "80", {"unit_of_measurement": "%"})
    hass.states.async_set("sensor.ac_in", "0", {"unit_of_measurement": "W"})
    hass.states.async_set("sensor.inverter_out", "0", {"unit_of_measurement": "W"})
    entry = MockConfigEntry(domain=DOMAIN, title="Battery", options=options, unique_id="x")
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    freezer.tick(timedelta(hours=2))
    await entry.runtime_data.async_refresh()
    assert entry.runtime_data.data.soc_source == "sensor"

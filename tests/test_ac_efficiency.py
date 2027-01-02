"""Efficiency measured with smart plugs (AC side) and counters after a restart."""

from datetime import datetime, timedelta

import pytest

from custom_components.smart_battery_planner.ac_meter import AcMeter
from custom_components.smart_battery_planner.diagnose import efficiency_check
from custom_components.smart_battery_planner.tracker import EfficiencyEstimator, SavingsTracker
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util

from .test_cov_coordinator import _setup
from .test_init import _flat_tibber

T0 = datetime(2026, 12, 7, 0, 0, tzinfo=dt_util.UTC)
AC = {
    "battery_ac_charge_power_entity": ["sensor.charger_w"],
    "pv_power_entity": ["sensor.inverter_w"],
    "pv_production_entity": ["sensor.pv_w"],
}


def test_meter_integrates_battery_share_only() -> None:
    """Charging power in; inverter output minus PV out; long gaps are skipped."""
    meter = AcMeter()
    assert meter.sample(T0, 1000, 0, 0) == (0.0, 0.0, 0.0)  # first sample
    assert meter.sample(T0 + timedelta(minutes=30), 0, 600, 100) == (0.5, 0.0, 0.0)
    energy_in, energy_out, pv = meter.sample(T0 + timedelta(hours=1), 0, 0, 0)
    assert (energy_in, round(energy_out, 3), round(pv, 3)) == (0.0, 0.25, 0.05)
    assert meter.sample(T0 + timedelta(hours=3), 0, 0, 0) == (0.0, 0.0, 0.0)  # gap
    assert meter.sample(T0 + timedelta(hours=3), 0, 0, 0) == (0.0, 0.0, 0.0)  # same time


def _cycle(pv_during: float) -> float | None:
    """Charge 2.5 kWh from 30 %, discharge 2.1 kWh back to 30 %."""
    estimator = EfficiencyEstimator()
    estimator.update(30, 0.0, 0.0, 4.0, 0.0)
    estimator.update(90, 2.5, 0.0, 4.0, 0.0)
    return estimator.update(30, 2.5, 2.1, 4.0, pv_during)


def test_sample_only_without_much_pv() -> None:
    """A cycle counts while PV stayed below 10 % of the charged energy."""
    assert _cycle(0.1) == pytest.approx(0.84)
    assert _cycle(0.5) is None


def test_details_of_a_sample_survive_a_restart(freezer) -> None:
    """Date and energy of a measurement are kept; older ones have none."""
    freezer.move_to("2027-01-02T12:00:00+00:00")
    tracker = SavingsTracker()
    tracker.efficiency = EfficiencyEstimator(samples=[0.8])
    tracker.efficiency.update(30, 0.0, 0.0, 4.0)
    tracker.efficiency.update(30, 2.5, 2.1, 4.0)
    restored = SavingsTracker.from_dict(tracker.as_dict()).efficiency
    assert restored.samples == [0.8, 0.84]
    assert restored.details == [[1798891200, 2.5, 2.1]]


def test_anchor_of_other_kind_is_replaced() -> None:
    """Anchors from the battery counters are not compared with AC totals."""
    estimator = EfficiencyEstimator(anchors={"30": [100.0, 90.0]})
    assert estimator.update(30, 0.0, 0.0, 4.0, 0.0) is None
    assert estimator.anchors["30"] == [0.0, 0.0, 0.0]


def test_tracker_measures_from_ac_totals_without_battery_counters() -> None:
    """With plugs the efficiency needs no battery counters."""
    tracker = SavingsTracker()
    common = {
        "today": T0.date(),
        "charged_total": None,
        "discharged_total": None,
        "grid_charged_total": None,
        "grid_charging_active": False,
        "price": 0.3,
        "feed_in_price": 0.0,
        "efficiency": 0.85,
        "capacity_kwh": 4.0,
        "min_soc": 0.05,
        "ac_efficiency": True,
    }
    tracker.update(soc=0.3, **common)
    tracker.add_ac(2.5, 0.0, 0.0)
    tracker.update(soc=0.9, **common)
    tracker.add_ac(0.0, 2.0, 0.0)
    tracker.update(soc=0.3, **common)
    assert tracker.efficiency.samples == [0.8]
    assert SavingsTracker.from_dict(tracker.as_dict()).ac_totals == [2.5, 2.0, 0.0]


def test_diagnosis_names_the_plugs() -> None:
    """Learning with plugs has its own explanation; no counters needed."""
    check = efficiency_check([], 0.85, True, False, 4.0, ac=True)
    assert check["id"] == "eff_learning_ac"
    assert efficiency_check([], 0.85, True, False, 4.0)["id"] == "eff_no_counters"


async def _set(hass: HomeAssistant, entity_id: str, value: str) -> None:
    unit = "%" if entity_id == "sensor.battery_soc" else "W"
    hass.states.async_set(entity_id, value, {"unit_of_measurement": unit})
    await hass.async_block_till_done()


async def test_coordinator_measures_with_plugs(hass: HomeAssistant, freezer) -> None:
    """Power changes of the plugs are integrated and the cycle gives a sample."""
    freezer.move_to("2026-12-07T01:00:00+00:00")
    _flat_tibber(hass, lambda i: 0.30)
    for entity in ("sensor.charger_w", "sensor.inverter_w", "sensor.pv_w"):
        hass.states.async_set(entity, "0", {"unit_of_measurement": "W"})
    await _set(hass, "sensor.battery_soc", "30")
    entry = await _setup(hass, {**AC, "soc_estimate": False})
    coordinator = entry.runtime_data

    await _set(hass, "sensor.charger_w", "1250")
    freezer.tick(timedelta(minutes=60))
    await _set(hass, "sensor.charger_w", "1250.0")
    freezer.tick(timedelta(minutes=60))
    await _set(hass, "sensor.charger_w", "0")
    await _set(hass, "sensor.battery_soc", "90")
    await coordinator.async_refresh()

    await _set(hass, "sensor.inverter_w", "700")
    for _ in range(3):
        freezer.tick(timedelta(minutes=60))
        await _set(hass, "sensor.pv_w", "0.1")
        await _set(hass, "sensor.pv_w", "0")
    await _set(hass, "sensor.inverter_w", "0")
    await _set(hass, "sensor.battery_soc", "30")
    await coordinator.async_refresh()
    assert coordinator.tracker.efficiency.samples == [0.84]
    assert coordinator._setup_keys()["efficiency"][0] == "ac"


async def test_restart_does_not_count_the_old_counter(hass: HomeAssistant, hass_storage) -> None:
    """After a restart the repeated old total is no counter change."""
    _flat_tibber(hass, lambda i: 0.30)
    hass.states.async_set("sensor.battery_soc", "40", {"unit_of_measurement": "%"})
    hass.states.async_set("sensor.charged", "312.68", {"unit_of_measurement": "kWh"})
    hass.states.async_set("sensor.discharged", "305.66", {"unit_of_measurement": "kWh"})
    seen = "2026-12-03T22:59:41+00:00"
    options = {
        "charge_energy_entity": "sensor.charged",
        "discharge_energy_entity": "sensor.discharged",
    }
    entry = await _setup(hass, options)
    await hass.config_entries.async_unload(entry.entry_id)
    key = f"smart_battery_planner.{entry.entry_id}"
    hass_storage[key]["data"]["counter"] = {"v": 312.68, "t": seen, "soc": 0.64}
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    coordinator = entry.runtime_data
    assert coordinator.charge_counter.seen == (dt_util.parse_datetime(seen), 0.64)
    assert "40" not in coordinator.tracker.efficiency.anchors


def test_progress_of_the_running_cycle() -> None:
    estimator = EfficiencyEstimator()
    estimator.update(50, 0.0, 0.0, 2.0)
    assert estimator.progress == 0.0
    estimator.update(90, 0.8, 0.0, 2.0)  # charged, nothing discharged yet
    assert estimator.progress == 0.0
    estimator.update(60, 0.8, 0.5, 2.0)
    assert estimator.progress == 0.5
    estimator.update(50, 1.2, 1.1, 2.0)  # back at 50 %: sample taken
    assert estimator.samples == [0.9167]
    assert estimator.progress == 0.0
    estimator.update(40, 1.2, 1.4, 2.0)  # new anchor at 40 %, only 0.3 out since 50 %
    assert estimator.progress == 0.0


def test_progress_survives_restart() -> None:
    tracker = SavingsTracker(anchors_version=1)
    tracker.efficiency.update(50, 0.0, 0.0, 2.0)
    tracker.efficiency.update(60, 0.8, 0.5, 2.0)
    restored = SavingsTracker.from_dict(tracker.as_dict())
    assert restored.efficiency.progress == 0.5


def test_planning_value_needs_three_samples_and_uses_the_recent_median() -> None:
    """One slow cycle does not move the planning efficiency on its own."""
    est = EfficiencyEstimator(samples=[0.845, 0.648])
    assert est.value == pytest.approx(0.7465) and est.planning_value is None
    est.samples.append(0.84)
    assert est.planning_value == pytest.approx(0.84)
    est.samples[:] = [0.5, 0.5, 0.86, 0.88, 0.84, 0.65, 0.87]
    assert est.recent == [0.86, 0.88, 0.84, 0.65, 0.87] and est.value == pytest.approx(0.86)

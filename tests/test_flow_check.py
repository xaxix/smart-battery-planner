"""Power sensors that contradict each other: charging, discharging or PV counted wrongly."""

from typing import Any
from unittest.mock import patch

import pytest

from custom_components.smart_battery_planner import diagnose, diagnostics
from custom_components.smart_battery_planner.const import (
    CONF_BATTERY_AC_CHARGE_POWER,
    CONF_BATTERY_POWER,
    CONF_BATTERY_POWER_CHARGE_POSITIVE,
    CONF_GRID_POWER,
    CONF_PV_POWER,
    CONF_PV_PRODUCTION,
)
from custom_components.smart_battery_planner.flow_check import (
    Table,
    async_flows,
    find_mismatches,
    totals,
)
from homeassistant.core import HomeAssistant

from .test_init import _flat_tibber
from .test_panel import _setup

HYBRID: dict[str, Any] = {
    CONF_GRID_POWER: "sensor.grid",
    CONF_BATTERY_POWER: ["sensor.battery"],
    CONF_PV_POWER: ["sensor.output"],
    CONF_PV_PRODUCTION: ["sensor.pv"],
}
AC = {CONF_BATTERY_AC_CHARGE_POWER: ["sensor.charge"]}


def _day(**flows: float) -> Table:
    """Two hours each: charging at night, PV at noon, discharging in the evening."""
    table: Table = {}
    for i in range(72):
        battery = (-4.0, 0.0, 1.0)[i // 24]
        pv = 1.5 if i // 24 == 1 else 0.0
        table[i * 300.0] = {
            "sensor.grid": 0.5 - battery - pv,
            "sensor.battery": battery,
            "sensor.pv": pv,
            "sensor.output": pv * flows.get("output", 1.0)
            + max(0.0, battery) * flows.get("discharge", 0.0),
            "sensor.charge": max(0.0, -battery) * flows.get("charge", 0.0)
            + (1.5 if pv and "other" in flows else 0.0),
        }
    return table


def _ids(table: Table, options: dict[str, Any]) -> list[str]:
    return [f.check_id for f in find_mismatches(table, options)]


def test_fitting_sensors_are_not_reported() -> None:
    assert _ids(_day(), HYBRID) == []
    assert _ids(_day(output=0.93), HYBRID) == []  # conversion losses
    assert _ids(_day(other=1), {**HYBRID, **AC}) == []  # a second battery with its own charger
    assert _ids({}, HYBRID) == []
    # Without a battery power sensor the output contains the battery by design.
    plain = {k: v for k, v in HYBRID.items() if k != CONF_BATTERY_POWER}
    assert _ids(_day(output=0.2, discharge=1), {**plain, **AC}) == []


def test_charging_in_two_fields() -> None:
    options = {**HYBRID, **AC}
    found = find_mismatches(_day(charge=1.05), options)
    assert [f.check_id for f in found] == ["charge_twice"]
    assert found[0].first == pytest.approx(8.4) and found[0].second == pytest.approx(8.0)
    flipped = {
        start: {**row, "sensor.battery": -row["sensor.battery"]}
        for start, row in _day(charge=1).items()
    }
    assert _ids(flipped, {**options, CONF_BATTERY_POWER_CHARGE_POSITIVE: True}) == ["charge_twice"]
    short = dict(list(_day(charge=1).items())[:2])
    assert _ids(short, options) == []  # too little energy to tell


def test_discharging_in_the_output() -> None:
    assert _ids(_day(discharge=0.95), HYBRID) == ["discharge_twice"]


def test_pv_missing_in_one_field() -> None:
    found = find_mismatches(_day(output=0.4), HYBRID)
    assert [f.check_id for f in found] == ["pv_mismatch"]
    assert found[0].first == pytest.approx(1.2) and found[0].second == pytest.approx(3.0)
    no_output = {k: v for k, v in HYBRID.items() if k != CONF_PV_POWER}
    assert _ids(_day(), no_output) == ["pv_mismatch"]
    gaps = {s: {k: v for k, v in row.items() if k != "sensor.pv"} for s, row in _day().items()}
    assert _ids(gaps, HYBRID) == []  # no values to compare


def test_totals_per_sensor() -> None:
    rows = {r["entity"]: r for r in totals(_day(), {**HYBRID, CONF_GRID_POWER: ["sensor.grid"]})}
    battery = rows["sensor.battery"]
    assert battery["hours"] == 6.0
    assert battery["positive_kwh"] == 2.0 and battery["negative_kwh"] == -8.0
    assert totals({}, HYBRID)[0]["hours"] == 0


async def test_statistics_become_a_table(hass: HomeAssistant) -> None:
    assert await async_flows(hass, {}) == {}

    class Recorder:
        async def async_add_executor_job(self, func: Any, *args: Any) -> Any:
            assert args[3] == {"sensor.grid", "sensor.battery", "sensor.output", "sensor.pv"}
            return {
                "sensor.grid": [{"start": 0.0, "mean": 0.5}, {"start": 300.0, "mean": None}],
                "sensor.pv": [{"start": 0.0, "mean": 1.0}],
            }

    with patch(
        "custom_components.smart_battery_planner.flow_check.get_instance", return_value=Recorder()
    ):
        table = await async_flows(hass, HYBRID)
    assert table == {0.0: {"sensor.grid": 0.5, "sensor.pv": 1.0}}


async def test_diagnosis_warns(hass: HomeAssistant) -> None:
    with patch.object(diagnose, "async_flows", return_value=_day(charge=1)):
        checks = await diagnose._flow_checks(hass, {**HYBRID, **AC})
    assert checks == [
        {
            "group": "sensors",
            "id": "charge_twice",
            "level": "warn",
            "params": {"first_kwh": 8.0, "second_kwh": 8.0, "days": 10},
        }
    ]


async def test_diagnostics_file_contains_balance_and_flows(hass: HomeAssistant) -> None:
    _flat_tibber(hass, lambda i: 0.30)
    entry = await _setup(hass)
    hass.config_entries.async_update_entry(entry, options={**entry.options, **HYBRID, **AC})
    await hass.async_block_till_done()
    months = {"months": [{"month": "2026-12", "wear": 0.94}], "comparable": True}
    with (
        patch.object(diagnostics, "async_flows", return_value=_day(charge=1)),
        patch.object(diagnostics, "async_entry_balance", return_value=months),
    ):
        data = await diagnostics.async_get_config_entry_diagnostics(hass, entry)
    statistics = data["statistics"]
    assert statistics["balance"] == months
    assert statistics["mismatches"][0]["check_id"] == "charge_twice"
    assert {r["entity"] for r in statistics["power_sensors"]} >= {"sensor.grid", "sensor.charge"}
    # Without the recorder the rest of the file is still there.
    with patch.object(diagnostics, "async_flows", side_effect=KeyError("recorder")):
        data = await diagnostics.async_get_config_entry_diagnostics(hass, entry)
    assert data["statistics"] == {"error": "KeyError"} and data["options"]

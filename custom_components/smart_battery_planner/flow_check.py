"""Do the power sensors fit together? For the diagnosis and the diagnostics file.

Works on the mean values of the last days. With a hybrid system the battery has
its own power sensor, so its charging and discharging must not be contained in
the other fields as well, and the inverter output has to be the PV power.

Pure Python apart from ``async_flows``.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import timedelta
from typing import Any

from homeassistant.components.recorder.statistics import statistics_during_period
from homeassistant.core import HomeAssistant
from homeassistant.helpers.recorder import get_instance
from homeassistant.util import dt as dt_util

from .const import (
    CONF_BATTERY_AC_CHARGE_POWER,
    CONF_BATTERY_POWER,
    CONF_BATTERY_POWER_CHARGE_POSITIVE,
    CONF_GRID_EXPORT_POWER,
    CONF_GRID_POWER,
    CONF_PV_POWER,
    CONF_PV_PRODUCTION,
)

FLOW_KEYS = (
    CONF_GRID_POWER,
    CONF_GRID_EXPORT_POWER,
    CONF_PV_POWER,
    CONF_BATTERY_AC_CHARGE_POWER,
    CONF_BATTERY_POWER,
    CONF_PV_PRODUCTION,
)
DAYS = 10  # the recorder keeps 5-minute means for about this long
STEP_HOURS = 5 / 60
MIN_KW = 0.05  # below: idle
MIN_KWH = 1.0  # less energy says nothing
SAME = 0.8  # two flows that overlap this much are the same one
PV_MATCH = 0.7  # inverter output and PV production may differ by the conversion losses

Table = dict[float, dict[str, float]]  # start -> statistic id -> kW


@dataclass(frozen=True, slots=True)
class Finding:
    """A pair of fields that does not fit, with the energy (kWh) of both."""

    check_id: str
    first: float
    second: float


def _ids(options: Mapping[str, Any], key: str) -> list[str]:
    value = options.get(key)
    if not value:
        return []
    return [value] if isinstance(value, str) else list(value)


async def async_flows(hass: HomeAssistant, options: Mapping[str, Any]) -> Table:
    """Mean power (kW) of all configured power sensors per 5 minutes."""
    ids = {e for key in FLOW_KEYS for e in _ids(options, key)}
    if not ids:
        return {}
    stats = await get_instance(hass).async_add_executor_job(
        statistics_during_period,
        hass,
        dt_util.utcnow() - timedelta(days=DAYS),
        None,
        ids,
        "5minute",
        {"power": "kW"},
        {"mean"},
    )
    table: Table = {}
    for entity_id, rows in stats.items():
        for row in rows:
            if (mean := row.get("mean")) is not None:
                table.setdefault(row["start"], {})[entity_id] = mean
    return table


def totals(table: Table, options: Mapping[str, Any]) -> list[dict[str, Any]]:
    """Energy per power sensor, separately for positive and negative values."""
    result = []
    for key in FLOW_KEYS:
        for entity_id in _ids(options, key):
            values = [row[entity_id] for row in table.values() if entity_id in row]
            result.append(
                {
                    "field": key,
                    "entity": entity_id,
                    "hours": round(len(values) * STEP_HOURS, 1),
                    "positive_kwh": round(sum(v for v in values if v > 0) * STEP_HOURS, 2),
                    "negative_kwh": round(sum(v for v in values if v < 0) * STEP_HOURS, 2),
                }
            )
    return result


def _same(pairs: list[tuple[float, float]]) -> tuple[float, float] | None:
    """Energy of two flows if they run at the same time with the same power."""
    first = sum(a for a, _b in pairs) * STEP_HOURS
    second = sum(b for _a, b in pairs) * STEP_HOURS
    common = sum(min(a, b) for a, b in pairs)
    either = sum(max(a, b) for a, b in pairs)
    if second < MIN_KWH or common < SAME * either:
        return None
    return first, second


def _rows(table: Table, options: Mapping[str, Any]) -> list[tuple[float, float, float, float]]:
    """Battery (discharging positive), charging, output and PV where all have values."""
    fields = [
        _ids(options, key)
        for key in (
            CONF_BATTERY_POWER,
            CONF_BATTERY_AC_CHARGE_POWER,
            CONF_PV_POWER,
            CONF_PV_PRODUCTION,
        )
    ]
    sign = -1.0 if options.get(CONF_BATTERY_POWER_CHARGE_POSITIVE) else 1.0
    needed = {e for ids in fields for e in ids}
    rows = []
    for row in table.values():
        if needed <= row.keys():
            battery, charge, output, pv = (sum(row[e] for e in ids) for ids in fields)
            rows.append((battery * sign, max(0.0, charge), max(0.0, output), max(0.0, pv)))
    return rows


def find_mismatches(table: Table, options: Mapping[str, Any]) -> list[Finding]:
    """Flows of a hybrid battery counted twice, and PV that is not in both fields."""
    if not _ids(options, CONF_BATTERY_POWER):
        return []
    rows = _rows(table, options)
    found = []
    if same := _same([(charge, -b) for b, charge, _o, _p in rows if b < -MIN_KW]):
        found.append(Finding("charge_twice", *same))
    if same := _same([(max(0.0, o - p), b) for b, _c, o, p in rows if b > MIN_KW]):
        found.append(Finding("discharge_twice", *same))
        return found  # the output contains the battery: no use comparing it with the PV
    output = sum(o for _b, _c, o, _p in rows) * STEP_HOURS
    pv = sum(p for _b, _c, _o, p in rows) * STEP_HOURS
    if max(output, pv) >= MIN_KWH and min(output, pv) < PV_MATCH * max(output, pv):
        found.append(Finding("pv_mismatch", output, pv))
    return found

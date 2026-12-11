"""Monthly balance: what the battery saved, and what the planning added.

Computed on request from Home Assistant's long-term statistics (5-minute means
where the recorder still keeps them, hourly means before). For every step:

    net demand without a battery  N = grid + inverter output - PV production - AC charging
    real grid exchange            G = grid (measured, import positive)

Three scenarios are priced with the same prices (import x price, export x
feed-in tariff, credited):

    no battery      N
    simple battery  N, minus a simulated battery that only stores PV surplus
                    and supplies the house whenever it can (no prices, no grid
                    charging) - what a battery without planning would do
    planned         G, what really happened

Energy that is still in a battery at the end of a month (compared with its
start) is valued at that month's mean price, so a month that ends with a full
battery is not counted as more expensive. The planned battery's content comes
from the planner's state-of-charge sensor; the simple battery starts with the
same content.

The energy and savings sums per month come from the planner's own sensors
(charged from grid / PV, discharged, savings), the export from the grid meter.

Pure Python apart from ``async_balance``.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any

from homeassistant.components.recorder.statistics import statistics_during_period
from homeassistant.core import HomeAssistant
from homeassistant.helpers.recorder import get_instance
from homeassistant.util import dt as dt_util

from .const import (
    CONF_BATTERY_AC_CHARGE_POWER,
    CONF_GRID_EXPORT_POWER,
    CONF_GRID_POWER,
    CONF_PV_POWER,
    CONF_PV_PRODUCTION,
)
from .planner import BatteryParams

MONTHS = 12
FIVE_MINUTES = 300.0
HOUR = 3600.0
# Planner sensors whose monthly change is shown (key -> sensor key of the planner).
SUM_KEYS = ("charged_grid", "charged_pv", "discharged", "savings_grid", "savings_pv")


@dataclass(slots=True)
class Step:
    """Mean values of one statistics period (kW, currency/kWh, SoC 0..1)."""

    start: float  # UTC timestamp
    hours: float
    grid: float  # import positive, export negative
    net: float | None  # demand without battery; None when it cannot be derived
    price: float
    soc: float | None


@dataclass(slots=True)
class Month:
    """Sums of one calendar month."""

    month: str  # YYYY-MM (local)
    hours: float = 0.0
    import_kwh: float = 0.0
    export_kwh: float = 0.0
    cost_actual: float = 0.0
    cost_none: float = 0.0
    cost_simple: float = 0.0
    price_sum: float = 0.0
    compared_hours: float = 0.0
    content: dict[str, float] = field(default_factory=dict)  # first/last real and simple content
    sums: dict[str, float] = field(default_factory=dict)

    def note_content(self, real: float | None, simple: float) -> None:
        """Remember the battery contents at the first and the last step of the month."""
        if real is None:
            return
        self.content.setdefault("real_start", real)
        self.content.setdefault("simple_start", simple)
        self.content["real_end"] = real
        self.content["simple_end"] = simple


class SimpleBattery:
    """A battery without planning: stores PV surplus, covers the house when it can."""

    def __init__(self, params: BatteryParams, content: float) -> None:
        """Start with ``content`` kWh above the minimum state of charge."""
        self.eta = params.eta
        self.max_content = max(0.0, (params.max_soc - params.min_soc) * params.capacity_kwh)
        self.max_charge = params.max_charge_kw or float("inf")
        self.max_discharge = params.max_discharge_kw or float("inf")
        self.content = min(self.max_content, max(0.0, content))

    def step(self, net_kw: float, hours: float) -> float:
        """Grid exchange (kW) for a net demand ``net_kw`` over ``hours``."""
        if hours <= 0:
            return net_kw
        if net_kw < 0:  # surplus: store what fits
            room = (self.max_content - self.content) / self.eta / hours
            charge = min(-net_kw, self.max_charge, max(0.0, room))
            self.content += charge * hours * self.eta
            return net_kw + charge
        supply = min(net_kw, self.max_discharge, max(0.0, self.content * self.eta / hours))
        self.content -= supply * hours / self.eta
        return net_kw - supply


def _cost(grid_kw: float, hours: float, price: float, feed_in: float) -> float:
    energy = grid_kw * hours
    return energy * price if energy > 0 else energy * feed_in


def month_key(ts: float) -> str:
    """Local calendar month of a UTC timestamp."""
    return dt_util.as_local(dt_util.utc_from_timestamp(ts)).strftime("%Y-%m")


def simulate(steps: Sequence[Step], params: BatteryParams) -> dict[str, Month]:
    """Price the three scenarios per month (steps sorted by time)."""
    months: dict[str, Month] = {}
    feed_in = params.feed_in_price
    simple: SimpleBattery | None = None
    for step in steps:
        month = months.setdefault(month_key(step.start), Month(month_key(step.start)))
        real = _content(step.soc, params)
        month.hours += step.hours
        month.price_sum += step.price * step.hours
        energy = step.grid * step.hours
        month.import_kwh += max(0.0, energy)
        month.export_kwh += max(0.0, -energy)
        if step.net is None:
            continue
        if simple is None:
            simple = SimpleBattery(params, real or 0.0)
        month.compared_hours += step.hours
        month.cost_actual += _cost(step.grid, step.hours, step.price, feed_in)
        month.cost_none += _cost(step.net, step.hours, step.price, feed_in)
        month.cost_simple += _cost(
            simple.step(step.net, step.hours), step.hours, step.price, feed_in
        )
        month.note_content(real, simple.content)
    return months


def _content(soc: float | None, params: BatteryParams) -> float | None:
    if soc is None:
        return None
    return max(0.0, (soc - params.min_soc) * params.capacity_kwh)


def month_result(month: Month, params: BatteryParams) -> dict[str, Any]:
    """Rounded figures of one month for the panel."""
    result: dict[str, Any] = {
        "month": month.month,
        "import": round(month.import_kwh, 2),
        "export": round(month.export_kwh, 2),
        **{key: round(value, 3) for key, value in month.sums.items()},
    }
    if month.compared_hours < 1:
        return result
    # Energy left in a battery is worth what it saves later: the month's mean price.
    value = month.price_sum / month.hours * params.eta if month.hours else 0.0
    c = month.content
    real_gain = (c.get("real_end", 0.0) - c.get("real_start", 0.0)) * value
    simple_gain = (c.get("simple_end", 0.0) - c.get("simple_start", 0.0)) * value
    actual = month.cost_actual - real_gain
    simple = month.cost_simple - simple_gain
    result |= {
        "hours": round(month.compared_hours, 1),
        "cost_none": round(month.cost_none, 2),
        "cost_simple": round(simple, 2),
        "cost_actual": round(actual, 2),
        "saved_battery": round(month.cost_none - actual, 2),
        "saved_simple": round(month.cost_none - simple, 2),
        "planning_gain": round(simple - actual, 2),
    }
    return result


# --- statistics -------------------------------------------------------------------


def _ts(value: Any) -> float:
    return value.timestamp() if isinstance(value, datetime) else float(value)


def _entities(value: Any) -> list[str]:
    if not value:
        return []
    return [value] if isinstance(value, str) else list(value)


@dataclass(slots=True)
class Sources:
    """Statistic ids of the values a step needs."""

    grid: list[tuple[str, float]]  # (id, sign)
    output: list[str]
    charge: list[str]
    pv: list[str]
    price: str
    soc: str | None
    share: float = 1.0

    @property
    def ids(self) -> set[str]:
        """All statistic ids."""
        ids = {e for e, _s in self.grid} | set(self.output) | set(self.charge) | set(self.pv)
        ids.add(self.price)
        if self.soc:
            ids.add(self.soc)
        return ids

    @property
    def comparable(self) -> bool:
        """The battery's own flows are measured, so the demand without it is known."""
        return bool(self.output and self.charge)


def sources(options: Mapping[str, Any], price: str, soc: str | None, share: float) -> Sources:
    """Statistic ids from the planner's options."""
    grid = [(e, 1.0) for e in _entities(options.get(CONF_GRID_POWER))]
    grid += [(e, -1.0) for e in _entities(options.get(CONF_GRID_EXPORT_POWER))]
    return Sources(
        grid=grid,
        output=_entities(options.get(CONF_PV_POWER)),
        charge=_entities(options.get(CONF_BATTERY_AC_CHARGE_POWER)),
        pv=_entities(options.get(CONF_PV_PRODUCTION)),
        price=price,
        soc=soc,
        share=share,
    )


def _means(stats: Mapping[str, Sequence[Mapping[str, Any]]]) -> dict[float, dict[str, float]]:
    """Mean per period start and statistic id."""
    table: dict[float, dict[str, float]] = {}
    for statistic_id, rows in stats.items():
        for row in rows:
            if (mean := row.get("mean")) is not None:
                table.setdefault(_ts(row["start"]), {})[statistic_id] = float(mean)
    return table


def _total(values: Mapping[str, float], ids: list[str]) -> float | None:
    if any(e not in values for e in ids):
        return None
    return sum(values[e] for e in ids)


def make_step(start: float, hours: float, values: Mapping[str, float], src: Sources) -> Step | None:
    """One step, or None when the grid or the price is missing."""
    if src.price not in values or any(e not in values for e, _s in src.grid):
        return None
    grid = sum(values[e] * sign for e, sign in src.grid) * src.share
    net: float | None = None
    output = _total(values, src.output)
    charge = _total(values, src.charge)
    pv = _total(values, src.pv) if src.pv else 0.0
    if src.comparable and output is not None and charge is not None and pv is not None:
        # Without the battery the house would get all PV and none of the battery's output.
        net = grid + output - pv - charge
    soc = values.get(src.soc) if src.soc else None
    return Step(start, hours, grid, net, values[src.price], None if soc is None else soc / 100)


def build_steps(
    fine: Mapping[str, Sequence[Mapping[str, Any]]],
    hourly: Mapping[str, Sequence[Mapping[str, Any]]],
    src: Sources,
) -> list[Step]:
    """5-minute steps where the recorder still has them, hourly steps before."""
    fine_table = _means(fine)
    covered = {start - start % HOUR for start in fine_table}
    steps = [make_step(s, FIVE_MINUTES / HOUR, v, src) for s, v in fine_table.items()]
    steps += [make_step(s, 1.0, v, src) for s, v in _means(hourly).items() if s not in covered]
    return sorted((s for s in steps if s is not None), key=lambda s: s.start)


def add_sums(
    months: dict[str, Month],
    changes: Mapping[str, Sequence[Mapping[str, Any]]],
    ids: Mapping[str, str],
) -> None:
    """Monthly change of the planner's own energy and savings sensors."""
    for key, statistic_id in ids.items():
        for row in changes.get(statistic_id, []):
            if (change := row.get("change")) is None:
                continue
            # Month rows start at local midnight; a few hours later is safely inside.
            month = month_key(_ts(row["start"]) + 6 * HOUR)
            months.setdefault(month, Month(month)).sums[key] = float(change)


def first_month(now: datetime) -> datetime:
    """Local start of the oldest month shown."""
    index = now.year * 12 + now.month - 1 - (MONTHS - 1)
    return now.replace(
        year=index // 12, month=index % 12 + 1, day=1, hour=0, minute=0, second=0, microsecond=0
    )


async def async_balance(
    hass: HomeAssistant,
    params: BatteryParams,
    src: Sources,
    sum_ids: Mapping[str, str],
) -> dict[str, Any]:
    """Balance of the last 12 months, newest first."""
    start = dt_util.as_utc(first_month(dt_util.now()))
    end = dt_util.utcnow()
    recorder = get_instance(hass)
    power = {"power": "kW"}
    hourly = await recorder.async_add_executor_job(
        statistics_during_period, hass, start, end, src.ids, "hour", power, {"mean"}
    )
    fine = await recorder.async_add_executor_job(
        statistics_during_period,
        hass,
        end - timedelta(days=11),
        end,
        src.ids,
        "5minute",
        power,
        {"mean"},
    )
    changes = await recorder.async_add_executor_job(
        statistics_during_period, hass, start, end, set(sum_ids.values()), "month", None, {"change"}
    )
    months = simulate(build_steps(fine, hourly, src), params)
    add_sums(months, changes, sum_ids)
    rows = [month_result(months[key], params) for key in sorted(months, reverse=True)]
    return {"months": rows, "comparable": src.comparable}

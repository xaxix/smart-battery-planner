"""Monthly balance: what the battery saved, and what the planning added.

Computed on request from Home Assistant's long-term statistics (5-minute means
where the recorder still keeps them, hourly means before). For every step:

    net demand without a battery  N = grid + inverter output - PV production - AC charging
                                      + battery power of a hybrid system (discharging positive)
    real grid exchange            G = grid (measured, import positive)

Several scenarios are priced with the same prices (import x price, export x
feed-in tariff, credited):

    no battery      N
    simple battery  N, minus a simulated battery that only stores PV surplus
                    and supplies the house whenever it can (no prices, no grid
                    charging) - what a battery without planning would do
    fixed rule      a common price automation: in the cheapest 10 % of each
                    day charge from the grid up to the room the PV surplus of
                    the next 24 hours will not fill, in the cheapest 30 % keep
                    the charge, otherwise store PV surplus and supply the house
    fixed target    every night (22 to 6 o'clock) charged to a fixed level in the cheapest
                    hours, which is then kept until the morning; otherwise like the simple
                    battery
    planned         G, what really happened

In the mode "Recommend only" the planner does not control the battery. There the
recommendations are replayed as they were made (see ``advice``), compared with the same
hours of the other scenarios only.

A power sensor whose value stands still (not zero) for an hour or more is
stuck - typically Home Assistant kept the last value of a device that had gone
offline. Its periods are left out, so a frozen reading cannot fake costs. A sensor
that is both inverter output and PV production cancels out of N: it is not used,
so a standing value (e.g. 3 W all night) does not cost any periods.

Wear counts in every scenario: each kWh a battery supplies costs the planner's
minimum price advantage (``cycle_cost``), so a scenario that cycles more does
not look better than it is. Hours in which the real battery was not reachable
(its own state-of-charge sensors report nothing) are left out of the comparison:
the simulated batteries could not have done anything there either.

Energy that is still in a battery at the end of a month (compared with its
start) is valued at that month's mean price, so a month that ends with a full
battery is not counted as more expensive. The planned battery's content comes
from the planner's state-of-charge sensor; the simple battery starts with the
same content.

The hours in which the real battery held its charge (neither charged nor supplied,
and was not empty) are counted as well. With the measured standby consumption they
tell what holding cost. That is an estimate for information only: the real grid
exchange already contains it, so it is not subtracted from anything.

The energy and savings sums per month come from the planner's own sensors
(charged from grid / PV, discharged, savings), the export from the grid meter.

Closed months do not change any more: their results are kept (persisted by the
caller) together with the contents of the simulated batteries at their end, so
a request only reads and simulates the running month. All months are kept. When a
setting they depend on changes (sensors, battery limits, wear, feed-in tariff), only
the current year is computed again: past years stay as they were. A new
``CACHE_VERSION`` or the button of the panel computes everything again, year by year.

Pure Python apart from ``async_balance``.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime, timedelta
import hashlib
import json
from typing import Any, Literal

from homeassistant.components.recorder.statistics import statistics_during_period
from homeassistant.core import HomeAssistant
from homeassistant.helpers.recorder import get_instance
from homeassistant.util import dt as dt_util

from .advice import Advice, AdviceLog
from .batteries import AdviceBattery, Night, RuleBattery, SimpleBattery, TargetBattery
from .const import (
    CONF_BATTERY_AC_CHARGE_POWER,
    CONF_BATTERY_POWER,
    CONF_BATTERY_POWER_CHARGE_POSITIVE,
    CONF_GRID_EXPORT_POWER,
    CONF_GRID_POWER,
    CONF_PV_POWER,
    CONF_PV_PRODUCTION,
    CONF_SOC_ENTITY,
    CONF_SOC_FALLBACK,
)
from .planner import RESUME_SOC, BatteryParams
from .standby import IDLE_W, holding_loss

CACHE_VERSION = 4  # raise when the calculation changes: cached months are recomputed
CLOSING = timedelta(hours=2)  # the last statistics of a month arrive a little later
FIVE_MINUTES = 300.0
HOUR = 3600.0
# Planner sensors whose monthly change is shown (key -> sensor key of the planner).
SUM_KEYS = ("charged_grid", "charged_pv", "discharged", "savings_grid", "savings_pv")
EMPTY = RESUME_SOC  # this close to the minimum state of charge a battery counts as empty
FROZEN_AFTER = HOUR  # a non-zero power value that stays exactly the same this long is stuck
FIXED_TARGETS = (0.7, 1.0)  # fixed target: states of charge every night
NIGHT = (22, 6)  # local hours
PV_LOOKAHEAD = 24 * HOUR  # fixed rule: PV surplus expected within this time
STAT_TYPES: set[Literal["max", "mean", "min"]] = {"mean", "min", "max"}


@dataclass(slots=True)
class Step:
    """Mean values of one statistics period (kW, currency/kWh, SoC 0..1)."""

    start: float  # UTC timestamp
    hours: float
    grid: float  # import positive, export negative
    net: float | None  # demand without battery; None when it cannot be derived
    price: float
    soc: float | None
    discharged: float = 0.0  # kW the real battery supplied (for its wear)
    offline: bool = False  # the real battery was not reachable
    idle: bool = False  # the real battery neither charged nor supplied
    feed_in: float | None = None  # compensation at that time; None: the fixed one


@dataclass(slots=True)
class Month:
    """Sums of one calendar month."""

    month: str  # YYYY-MM (local)
    hours: float = 0.0
    import_kwh: float = 0.0
    export_kwh: float = 0.0
    cost_actual: float = 0.0
    cost_none: float = 0.0
    costs: dict[str, float] = field(default_factory=dict)  # per simulated battery
    wear: float = 0.0  # part of cost_actual
    price_sum: float = 0.0
    recorded_hours: float = 0.0  # the planner was running (its price was recorded)
    compared_hours: float = 0.0
    hold_hours: float = 0.0  # real battery held its charge
    offline_hours: float = 0.0  # real battery unreachable: not compared
    sim_end: dict[str, float] | None = None  # simulated contents after the last step
    advice: dict[str, float] = field(default_factory=dict)  # sums while only recommending
    content: dict[str, float] = field(default_factory=dict)  # first/last content per scenario
    sums: dict[str, float] = field(default_factory=dict)

    def note_content(self, real: float | None, end: bool, **simulated: float) -> None:
        """Remember the battery contents before the first and after the last step."""
        if real is None:
            return
        for name, value in {"real": real, **simulated}.items():
            if end:
                self.content[f"{name}_end"] = value
            else:
                self.content.setdefault(f"{name}_start", value)

    def stored_gain(self, name: str, value: float) -> float:
        """Worth of the energy a scenario's battery gained over the month."""
        c = self.content
        return (c.get(f"{name}_end", 0.0) - c.get(f"{name}_start", 0.0)) * value


def _local_day(ts: float) -> str:
    return dt_util.as_local(dt_util.utc_from_timestamp(ts)).strftime("%Y-%m-%d")


def price_ranks(steps: Sequence[Step]) -> dict[float, float]:
    """Share of the local day (by time) that is cheaper than each step: 0 = cheapest."""
    days: dict[str, list[Step]] = {}
    for step in steps:
        if step.net is not None:
            days.setdefault(_local_day(step.start), []).append(step)
    ranks: dict[float, float] = {}
    for day in days.values():
        total = sum(s.hours for s in day)
        cheaper = 0.0
        for step in sorted(day, key=lambda s: s.price):
            ranks[step.start] = cheaper / total if total else 1.0
            cheaper += step.hours
    return ranks


def night_ranks(steps: Sequence[Step]) -> dict[float, Night]:
    """The night of each step and how many of its hours are cheaper (none by day)."""
    nights: dict[str, list[Step]] = {}
    evening, morning = NIGHT
    for step in steps:
        local = dt_util.as_local(dt_util.utc_from_timestamp(step.start))
        if step.net is not None and not morning <= local.hour < evening:
            day = local + timedelta(days=1) if local.hour >= evening else local
            nights.setdefault(day.strftime("%Y-%m-%d"), []).append(step)
    ranks: dict[float, Night] = {}
    for name, night in nights.items():
        cheaper = 0.0
        for step in sorted(night, key=lambda s: s.price):
            ranks[step.start] = (name, cheaper)
            cheaper += step.hours
    return ranks


def coming_pv(steps: Sequence[Step]) -> list[float]:
    """PV surplus (kWh) within ``PV_LOOKAHEAD`` from each step on - a perfect forecast."""
    surplus = [max(0.0, -(s.net or 0.0)) * s.hours for s in steps]
    result = []
    total = 0.0
    end = 0
    for index, step in enumerate(steps):
        while end < len(steps) and steps[end].start < step.start + PV_LOOKAHEAD:
            total += surplus[end]
            end += 1
        result.append(total)
        total -= surplus[index]
    return result


def _cost(grid_kw: float, hours: float, price: float, feed_in: float) -> float:
    energy = grid_kw * hours
    return energy * price if energy > 0 else energy * feed_in


def month_key(ts: float) -> str:
    """Local calendar month of a UTC timestamp."""
    return dt_util.as_local(dt_util.utc_from_timestamp(ts)).strftime("%Y-%m")


def _count_energy(month: Month, step: Step) -> None:
    month.hours += step.hours
    month.price_sum += step.price * step.hours
    energy = step.grid * step.hours
    month.import_kwh += max(0.0, energy)
    month.export_kwh += max(0.0, -energy)


def target_key(soc: float) -> str:
    """Name of the scenario that charges to a fixed level."""
    return f"fixed_{soc * 100:.0f}"


class Scenarios:
    """The simulated batteries; all of them have the limits, losses and wear of the real one."""

    def __init__(self, params: BatteryParams, contents: Mapping[str, float], real: float) -> None:
        """Continue with ``contents`` (kWh); a battery without one starts like the real one."""
        self.params = params
        self.simple = SimpleBattery(params, contents.get("simple", real))
        self.rule = RuleBattery(params, contents.get("rule", real))
        self.fixed = {
            target_key(soc): TargetBattery(params, contents.get(target_key(soc), real), soc)
            for soc in FIXED_TARGETS
        }
        self.batteries: dict[str, SimpleBattery] = {
            "simple": self.simple,
            "rule": self.rule,
            **self.fixed,
        }
        self.advice: AdviceBattery | None = None  # only while the planner just recommends
        if "advice" in contents:
            self.advice = AdviceBattery(params, contents["advice"])
        self.real_before: float | None = None  # content of the real battery one step ago

    def contents(self) -> dict[str, float]:
        """Contents to continue from."""
        found = {name: battery.content for name, battery in self.batteries.items()}
        return found | ({"advice": self.advice.content} if self.advice else {})

    def compare(
        self, month: Month, step: Step, rule: tuple[float, float], night: Night | None
    ) -> None:
        """Price one step in all scenarios, wear included."""
        h, wear = step.hours, self.params.cycle_cost
        net = step.net or 0.0
        real = _content(step.soc, self.params)
        month.note_content(real, False, **self._stored())
        month.compared_hours += h
        if step.idle and step.soc is not None and step.soc > self.params.min_soc + EMPTY:
            month.hold_hours += h
        month.cost_actual += self._price(step, step.grid) + step.discharged * h * wear
        month.wear += step.discharged * h * wear
        month.cost_none += self._price(step, net)
        supplied = {name: battery.supplied_kwh for name, battery in self.batteries.items()}
        grids = {
            "simple": self.simple.step(net, h),
            "rule": self.rule.rule_step(net, h, *rule),
            **{name: battery.night_step(net, h, night) for name, battery in self.fixed.items()},
        }
        for name, grid in grids.items():
            worn = (self.batteries[name].supplied_kwh - supplied[name]) * wear
            month.costs[name] = month.costs.get(name, 0.0) + self._price(step, grid) + worn
        month.note_content(real, True, **self._stored())

    def recommend(self, month: Month, step: Step, spans: Sequence[Advice] | None) -> None:
        """Price a step with the recommendations given for it, next to what happened."""
        if spans is None:
            self.advice = self.real_before = None
            return
        real = _content(step.soc, self.params)
        if step.net is None:
            self.real_before = None  # neither battery counts here
            return
        if self.advice is None:
            self.advice = AdviceBattery(self.params, real or 0.0)
        before, supplied = self.advice.content, self.advice.supplied_kwh
        cost = sum(self._price(step, self.advice.follow(step.net, a), a.hours) for a in spans)
        wear = self.params.cycle_cost
        for key, value in {
            "hours": step.hours,
            "none": self._price(step, step.net),
            "actual": self._price(step, step.grid) + step.discharged * step.hours * wear,
            "cost": cost + (self.advice.supplied_kwh - supplied) * wear,
            "kept": self.advice.content - before,
            "kept_real": 0.0
            if real is None or self.real_before is None
            else real - self.real_before,
        }.items():
            month.advice[key] = month.advice.get(key, 0.0) + value
        self.real_before = real

    def _stored(self) -> dict[str, float]:
        return {name: battery.content for name, battery in self.batteries.items()}

    def _price(self, step: Step, grid_kw: float, hours: float | None = None) -> float:
        feed_in = self.params.feed_in_price if step.feed_in is None else step.feed_in
        return _cost(grid_kw, step.hours if hours is None else hours, step.price, feed_in)


def simulate(
    steps: Sequence[Step],
    params: BatteryParams,
    start: Mapping[str, float] | None = None,
    log: AdviceLog | None = None,
) -> dict[str, Month]:
    """Price the scenarios per month (steps sorted by time).

    ``start``: contents of the simulated batteries to continue from (the end of the last
    cached month); without them they start like the real battery.
    """
    months: dict[str, Month] = {}
    ranks = price_ranks(steps)
    nights = night_ranks(steps)
    pv_ahead = coming_pv(steps)
    scenarios: Scenarios | None = None
    for step, pv_kwh in zip(steps, pv_ahead, strict=True):
        month = months.setdefault(month_key(step.start), Month(month_key(step.start)))
        _count_energy(month, step)
        if step.offline:
            month.offline_hours += step.hours
        if scenarios is None and (step.net is not None or start is not None):
            scenarios = Scenarios(params, start or {}, _content(step.soc, params) or 0.0)
        if scenarios is None:
            continue
        if log is not None:
            scenarios.recommend(month, step, log.spans(step.start, step.hours))
        if step.net is not None:
            rule = (ranks.get(step.start, 1.0), pv_kwh)
            scenarios.compare(month, step, rule, nights.get(step.start))
            month.sim_end = scenarios.contents()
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
    actual = month.cost_actual - month.stored_gain("real", value)
    costs = {name: cost - month.stored_gain(name, value) for name, cost in month.costs.items()}
    simple, rule = costs["simple"], costs["rule"]
    result |= {
        "hours": round(month.compared_hours, 1),
        "total_hours": round(max(month.recorded_hours, month.hours), 1),
        "cost_none": round(month.cost_none, 2),
        **{f"cost_{name}": round(cost, 2) for name, cost in costs.items()},
        "cost_actual": round(actual, 2),
        "saved_battery": round(month.cost_none - actual, 2),
        "saved_simple": round(month.cost_none - simple, 2),
        "saved_rule": round(month.cost_none - rule, 2),
        "planning_gain": round(simple - actual, 2),
        "rule_gain": round(rule - actual, 2),
        "offline_hours": round(month.offline_hours, 1),
        "hold_hours": round(month.hold_hours, 2),
        "stored_value": round(value, 5),
        # Parts of cost_actual, for the diagnostics file.
        "wear": round(month.wear, 2),
        "stored_gain": round(month.stored_gain("real", value), 2),
    }
    if (advice := month.advice).get("hours", 0.0) >= 1:
        result["advice"] = {
            "hours": round(advice["hours"], 1),
            "none": round(advice["none"], 2),
            "actual": round(advice["actual"] - advice["kept_real"] * value, 2),
            "cost": round(advice["cost"] - advice["kept"] * value, 2),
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
    battery: list[tuple[str, float]] = field(default_factory=list)  # (id, sign), hybrid systems
    reach: list[str] = field(default_factory=list)  # battery SoC sensors: reachable?
    feed_in: str | None = None  # the planner's own sensor of a changing compensation
    paired: bool = False  # output sensors that are PV production as well were left out

    @property
    def ids(self) -> set[str]:
        """All statistic ids."""
        ids = {e for e, _s in self.grid} | set(self.output) | set(self.charge) | set(self.pv)
        ids |= {e for e, _s in self.battery} | set(self.reach)
        ids.add(self.price)
        if self.soc:
            ids.add(self.soc)
        if self.feed_in:
            ids.add(self.feed_in)
        return ids

    @property
    def powers(self) -> set[str]:
        """Power sensors that can get stuck (price and state of charge may stand still)."""
        return self.ids - {self.price, self.soc, self.feed_in} - set(self.reach)

    @property
    def comparable(self) -> bool:
        """The battery's own flows are measured, so the demand without it is known."""
        return bool(((self.output or self.paired) and self.charge) or self.battery)


def sources(options: Mapping[str, Any], price: str, soc: str | None, share: float) -> Sources:
    """Statistic ids from the planner's options."""
    grid = [(e, 1.0) for e in _entities(options.get(CONF_GRID_POWER))]
    grid += [(e, -1.0) for e in _entities(options.get(CONF_GRID_EXPORT_POWER))]
    battery_sign = -1.0 if options.get(CONF_BATTERY_POWER_CHARGE_POSITIVE) else 1.0
    output, pv = _entities(options.get(CONF_PV_POWER)), _entities(options.get(CONF_PV_PRODUCTION))
    both = set(output) & set(pv)
    return Sources(
        grid=grid,
        output=[e for e in output if e not in both],
        charge=_entities(options.get(CONF_BATTERY_AC_CHARGE_POWER)),
        pv=[e for e in pv if e not in both],
        price=price,
        soc=soc,
        share=share,
        battery=[(e, battery_sign) for e in _entities(options.get(CONF_BATTERY_POWER))],
        reach=_entities(options.get(CONF_SOC_ENTITY)) + _entities(options.get(CONF_SOC_FALLBACK)),
        paired=bool(both),
    )


def _flat_value(row: Mapping[str, Any]) -> float | None:
    """The value of a period in which a sensor did not change at all (not zero)."""
    low, high = row.get("min"), row.get("max")
    if low is None or high is None or low != high or low == 0:
        return None
    return float(low)


def frozen_starts(rows: Sequence[Mapping[str, Any]], period: float) -> set[float]:
    """Starts of periods in which a value stood still for ``FROZEN_AFTER`` or longer."""
    frozen: set[float] = set()
    run: list[float] = []
    value: float | None = None

    def close() -> None:
        if run and run[-1] + period - run[0] >= FROZEN_AFTER:
            frozen.update(run)

    for row in sorted(rows, key=lambda r: _ts(r["start"])):
        start, flat = _ts(row["start"]), _flat_value(row)
        if flat is None or flat != value or (run and start - run[-1] > period):
            close()
            run = []
        value = flat
        if flat is not None:
            run.append(start)
    close()
    return frozen


def _means(
    stats: Mapping[str, Sequence[Mapping[str, Any]]],
    period: float = HOUR,
    powers: frozenset[str] | set[str] = frozenset(),
) -> dict[float, dict[str, float]]:
    """Mean per period start and statistic id, without stuck power values."""
    table: dict[float, dict[str, float]] = {}
    for statistic_id, rows in stats.items():
        stuck = frozen_starts(rows, period) if statistic_id in powers else set()
        for row in rows:
            start = _ts(row["start"])
            if (mean := row.get("mean")) is not None and start not in stuck:
                table.setdefault(start, {})[statistic_id] = float(mean)
    return table


def _total(values: Mapping[str, float], ids: list[str]) -> float | None:
    if any(e not in values for e in ids):
        return None
    return sum(values[e] for e in ids)


def _battery(values: Mapping[str, float], ids: list[tuple[str, float]]) -> float | None:
    if any(e not in values for e, _s in ids):
        return None
    return sum(values[e] * sign for e, sign in ids)


def _flows(
    values: Mapping[str, float], src: Sources, grid: float
) -> tuple[float, float, float] | None:
    """Demand without the battery (all PV, none of its flows), its output and its charging."""
    parts = [
        _total(values, src.output) if src.output else 0.0,
        _total(values, src.pv) if src.pv else 0.0,
        _total(values, src.charge) if src.charge else 0.0,
        _battery(values, src.battery),
    ]
    if any(p is None for p in parts):
        return None
    output, pv, charge, battery = (p or 0.0 for p in parts)
    supplied = max(0.0, output - pv) + max(0.0, battery)
    charging = charge + max(0.0, -battery)
    return grid + output - pv - charge + battery, supplied, charging


def _reachable(values: Mapping[str, float], src: Sources) -> bool:
    """The battery's own state-of-charge sensor (or a non-zero fallback) reported."""
    if not src.reach:
        return True
    main, *fallbacks = src.reach
    return main in values or any(values.get(e, 0.0) > 0 for e in fallbacks)


def make_step(start: float, hours: float, values: Mapping[str, float], src: Sources) -> Step | None:
    """One step, or None when the grid or the price is missing."""
    if src.price not in values or any(e not in values for e, _s in src.grid):
        return None
    grid = sum(values[e] * sign for e, sign in src.grid) * src.share
    soc = values.get(src.soc) if src.soc else None
    step = Step(start, hours, grid, None, values[src.price], None if soc is None else soc / 100)
    step.feed_in = values.get(src.feed_in) if src.feed_in else None
    if not src.comparable:
        return step
    if not _reachable(values, src):
        step.offline = True
    elif flows := _flows(values, src, grid):
        step.net, step.discharged, charging = flows
        step.idle = max(step.discharged, charging) < IDLE_W / 1000
    return step


async def async_net_demand(
    hass: HomeAssistant, src: Sources, start: datetime, end: datetime
) -> float | None:
    """Mean demand without the battery (kW) between two times of the last days.

    None unless every 5-minute mean of the time is there and none of them is stuck.
    """
    stats = await get_instance(hass).async_add_executor_job(
        statistics_during_period,
        hass,
        start - timedelta(seconds=FROZEN_AFTER),  # to recognise a value that stands still
        end,
        src.powers,
        "5minute",
        {"power": "kW"},
        STAT_TYPES,
    )
    first, last = start.timestamp(), end.timestamp()
    demand = []
    for begin, values in _means(stats, FIVE_MINUTES, src.powers).items():
        if not first <= begin < last or any(e not in values for e, _s in src.grid):
            continue
        grid = sum(values[e] * sign for e, sign in src.grid) * src.share
        if (flows := _flows(values, src, grid)) is not None:
            demand.append(flows[0])
    if not demand or len(demand) < round((last - first) / FIVE_MINUTES):
        return None
    return sum(demand) / len(demand)


type Period = tuple[float, float, dict[str, float]]  # start, hours, mean per statistic id


def periods(
    fine: Mapping[str, Sequence[Mapping[str, Any]]],
    hourly: Mapping[str, Sequence[Mapping[str, Any]]],
    src: Sources,
) -> list[Period]:
    """5-minute means where the recorder still has them, hourly means before."""
    fine_table = _means(fine, FIVE_MINUTES, src.powers)
    covered = {start - start % HOUR for start in fine_table}
    result = [(s, FIVE_MINUTES / HOUR, v) for s, v in fine_table.items()]
    hourly_table = _means(hourly, HOUR, src.powers)
    result += [(s, 1.0, v) for s, v in hourly_table.items() if s not in covered]
    return sorted(result, key=lambda p: p[0])


def build_steps(rows: Sequence[Period], src: Sources) -> list[Step]:
    """The periods that have a price and a grid value."""
    steps = (make_step(start, hours, values, src) for start, hours, values in rows)
    return [s for s in steps if s is not None]


def note_recorded(months: Mapping[str, Month], rows: Sequence[Period], src: Sources) -> None:
    """Hours the planner was running, to show how much of them could be compared."""
    for start, hours, values in rows:
        if src.price in values and (month := months.get(month_key(start))) is not None:
            month.recorded_hours += hours


def add_holding(result: dict[str, Any], watts: float | None, params: BatteryParams) -> None:
    """What holding cost per month, from the standby consumption measured up to now."""
    result["standby_measured"] = watts is not None
    if watts is None:
        return
    for row in result["months"]:
        if "hold_loss" not in row and (hours := row.get("hold_hours")) is not None:
            row["hold_loss"] = holding_loss(watts, hours, params.capacity_kwh, row["stored_value"])


def add_sums(
    rows: dict[str, dict[str, Any]],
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
            target = rows.setdefault(month, {"month": month, "import": 0.0, "export": 0.0})
            target[key] = round(float(change), 3)


def first_month(now: datetime, back: int = 0) -> datetime:
    """Local start of the month ``back`` months ago."""
    index = now.year * 12 + now.month - 1 - back
    return now.replace(
        year=index // 12, month=index % 12 + 1, day=1, hour=0, minute=0, second=0, microsecond=0
    )


def month_after(key: str, now: datetime) -> datetime:
    """Local start of the month after ``key`` (YYYY-MM)."""
    year, month = (int(part) for part in key.split("-"))
    return first_month(now, now.year * 12 + now.month - 1 - (year * 12 + month))


def cache_key(params: BatteryParams, src: Sources) -> str:
    """Fingerprint of everything a closed month's result depends on.

    The measured efficiency and standby are left out: they drift a little with
    every measurement, and a closed month keeps the values it was computed with.
    """
    parts = [
        sorted(src.grid),
        sorted(src.output),
        sorted(src.charge),
        sorted(src.pv),
        sorted(src.battery),
        src.reach,
        src.share,
        params.capacity_kwh,
        params.min_soc,
        params.max_soc,
        params.max_charge_kw,
        params.max_discharge_kw,
        params.cycle_cost,
        params.feed_in_price,
        *([src.feed_in] if src.feed_in else []),  # a cache without it stays valid
    ]
    return hashlib.sha256(json.dumps(parts).encode()).hexdigest()[:16]


@dataclass(slots=True)
class Resume:
    """Where a request starts: cached closed months and the state after them.

    Without ``start`` everything is computed, from the oldest statistics on.
    """

    rows: dict[str, dict[str, Any]]
    start: datetime | None
    contents: dict[str, float] | None = None
    after: str | None = None


def _until(
    months: Mapping[str, Mapping[str, Any]], end: str, last: bool = False
) -> dict[str, dict[str, Any]]:
    """Copies of the months before ``end`` (or up to it)."""
    return {m: dict(row) for m, row in months.items() if m < end or (last and m == end)}


def resume_point(cache: Mapping[str, Any] | None, key: str, now: datetime) -> Resume:
    """Continue after the cached months; other settings only change the current year."""
    closing = now - CLOSING
    current = closing.strftime("%Y-%m")
    cache = cache or {}
    rows = _until(cache.get("months") or {}, current)
    if cache.get("version") != CACHE_VERSION:
        # Computed again; a month without statistics by now stays as it was.
        return Resume(rows, None)
    state = cache.get("state") or {}
    after = state.get("after")
    if cache.get("key") == key and after and after < current:
        contents = {k: v for k, v in state.items() if k != "after"} or None
        return Resume(_until(rows, after, True), month_after(after, now), contents, after)
    past = _until(rows, f"{closing.year:04d}-01")
    return Resume(past, month_after(max(past), now) if past else None)


def new_cache(
    key: str,
    resume: Resume,
    computed: Mapping[str, dict[str, float] | None],
    rows: Mapping[str, Mapping[str, Any]],
    now: datetime,
) -> dict[str, Any]:
    """Closed months and the simulated contents after the last one.

    ``computed``: the months of this request with the contents at their end.
    """
    closing = now - CLOSING
    current, year = closing.strftime("%Y-%m"), f"{closing.year:04d}-01"
    after, contents = resume.after, resume.contents
    for m in sorted(m for m in computed if m < current):
        after, contents = m, computed[m] or contents
    state: dict[str, Any] = {}
    if after is not None:
        state["after"] = after
        if contents is not None:
            state |= contents
    months = {}
    for m, row in rows.items():
        if m < year or (after is not None and m <= after):
            # The loss of the current year follows the measured standby consumption.
            months[m] = {k: v for k, v in row.items() if k != "hold_loss" or m < year}
    return {"version": CACHE_VERSION, "key": key, "months": months, "state": state}


def years(start: datetime, end: datetime) -> list[tuple[datetime, datetime]]:
    """Split a period at the turn of the year (local time)."""
    parts = []
    while start.year < end.year:
        turn = first_month(start.replace(year=start.year + 1, month=1, day=1))
        parts.append((start, turn))
        start = turn
    return [*parts, (start, end)]


async def _oldest_month(
    hass: HomeAssistant, src: Sources, sum_ids: Mapping[str, str], now: datetime
) -> datetime:
    """Local start of the first month with statistics of the planner."""
    ids = {src.price, *sum_ids.values()}
    found = await get_instance(hass).async_add_executor_job(
        statistics_during_period,
        hass,
        dt_util.utc_from_timestamp(0),
        dt_util.as_utc(now),
        ids,
        "month",
        None,
        {"change", "mean"},
    )
    starts = [_ts(rows[0]["start"]) for rows in found.values() if rows]
    if not starts:
        return first_month(now)
    return first_month(dt_util.as_local(dt_util.utc_from_timestamp(min(starts) + 6 * HOUR)))


async def _simulate_period(
    hass: HomeAssistant,
    params: BatteryParams,
    src: Sources,
    period: tuple[datetime, datetime],
    contents: Mapping[str, float] | None,
    log: AdviceLog | None,
) -> dict[str, Month]:
    """Read and simulate a period without blocking Home Assistant."""
    start, end = (dt_util.as_utc(moment) for moment in period)
    recorder = get_instance(hass)
    power = {"power": "kW"}
    hourly = await recorder.async_add_executor_job(
        statistics_during_period, hass, start, end, src.ids, "hour", power, STAT_TYPES
    )
    fine: dict[str, Any] = {}
    fine_start = max(start, dt_util.utcnow() - timedelta(days=11))
    if fine_start < end:
        fine = await recorder.async_add_executor_job(
            statistics_during_period, hass, fine_start, end, src.ids, "5minute", power, STAT_TYPES
        )

    def compute() -> dict[str, Month]:
        rows = periods(fine, hourly, src)
        months = simulate(build_steps(rows, src), params, contents, log)
        note_recorded(months, rows, src)
        return months

    return await hass.async_add_executor_job(compute)


async def async_balance(
    hass: HomeAssistant,
    params: BatteryParams,
    src: Sources,
    sum_ids: Mapping[str, str],
    cache: Mapping[str, Any] | None = None,
    watts: float | None = None,
    log: AdviceLog | None = None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Balance of all months (newest first) and the updated cache."""
    now = dt_util.now()
    key = cache_key(params, src)
    resume = resume_point(cache, key, now)
    start = resume.start or await _oldest_month(hass, src, sum_ids, now)
    contents = resume.contents
    results: dict[str, dict[str, Any]] = {}
    computed: dict[str, dict[str, float] | None] = {}
    for period in years(start, now):
        months = await _simulate_period(hass, params, src, period, contents, log)
        for m, month in sorted(months.items()):
            results[m] = month_result(month, params)
            computed[m] = month.sim_end
            contents = month.sim_end or contents
    changes = await get_instance(hass).async_add_executor_job(
        statistics_during_period,
        hass,
        dt_util.as_utc(start),
        dt_util.as_utc(now),
        set(sum_ids.values()),
        "month",
        None,
        {"change"},
    )
    rows = resume.rows | results
    add_sums(rows, changes, sum_ids)
    listed = [rows[m] for m in sorted(rows, reverse=True)]
    result = {"months": listed, "comparable": src.comparable}
    add_holding(result, watts, params)
    if log is not None:
        log.merge(listed)
    return result, new_cache(key, resume, computed, rows, now)

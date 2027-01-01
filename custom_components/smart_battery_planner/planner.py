"""Battery schedule optimizer.

Pure Python (no numpy/pandas) dynamic programming over discretized state of
charge. A typical horizon (36 h of 15 min slots, 101 SoC steps, 3 actions)
needs ~45k cheap evaluations and well below 1 MB of memory, so it runs in a
few milliseconds even on a Raspberry Pi.
"""

from __future__ import annotations

from bisect import bisect_right
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field, replace
from datetime import datetime, timedelta
import math
from typing import Any

from .const import Action

SOC_STEPS = 100
TERMINAL_QUANTILE = 0.0  # lowest known price
TAIL = timedelta(hours=24)  # lookahead after the horizon (guessed day, see build_tail)
TAIL_WEIGHT = 0.5  # the copy is a guess: half its value, half the conservative lowest price
TAIL_MARGIN = 0.02  # and it must promise at least 2 ct/kWh more than it costs
START_TOLERANCE = 0.005  # appliance starts costing the same within half a cent: the earliest
MIN_CHARGING_KWH = 0.01  # less car charging than this does not affect a slot
RESUME_SOC = 0.02  # charging or discharging only starts for at least this much of the capacity
FILL_PENALTY = 10.0  # currency per kWh missing at a 'must be full' boundary
_TIE_ORDER = (Action.HOLD, Action.DISCHARGE, Action.FEED_IN, Action.CHARGE)
# Feeding in now and storing later relies on the sun of later hours: it has to pay off.
FEED_IN_MARGIN = 0.01  # currency/kWh


# Feeding solar power in instead of storing it is added where the system can do it.
ALLOWED = (Action.HOLD, Action.DISCHARGE, Action.CHARGE)


@dataclass(slots=True, frozen=True)
class Slot:
    """Forecast for one time slot."""

    start: datetime
    end: datetime
    price: float  # currency / kWh imported
    load_kwh: float  # household consumption in this slot
    pv_kwh: float  # PV energy available in this slot
    shielded_kwh: float = 0.0  # further consumption the battery must not supply (car)
    held: bool = False  # the battery can only be held while the car charges
    feed_in: float | None = None  # compensation in this slot; None: the fixed one

    @property
    def hours(self) -> float:
        """Slot duration in hours."""
        return (self.end - self.start).total_seconds() / 3600


@dataclass(slots=True, frozen=True)
class BatteryParams:
    """Battery limits and economics."""

    capacity_kwh: float
    min_soc: float  # 0..1
    max_soc: float  # 0..1
    max_charge_kw: float
    max_discharge_kw: float
    round_trip_efficiency: float  # 0..1
    cycle_cost: float = 0.0  # currency / kWh discharged
    feed_in_price: float = 0.0  # currency / kWh exported
    standby_kw: float = 0.0  # the battery's own consumption, drawn around the clock
    max_import_kw: float | None = None  # charging keeps the grid import below this
    steers_pv: bool = False  # solar power can be sent past the battery

    @property
    def eta(self) -> float:
        """One-way efficiency (charge == discharge)."""
        return math.sqrt(max(0.01, min(1.0, self.round_trip_efficiency)))


@dataclass(slots=True)
class PlannedSlot:
    """Result of the optimizer for one slot."""

    start: datetime
    end: datetime
    action: Action
    price: float
    soc_start: float  # 0..1
    soc_end: float  # 0..1
    grid_import_kwh: float
    grid_export_kwh: float
    battery_in_kwh: float
    battery_out_kwh: float
    cost: float
    load_kwh: float = 0.0  # including the shielded part
    pv_kwh: float = 0.0
    shielded_kwh: float = 0.0
    feed_in: float | None = None


@dataclass(slots=True)
class Plan:
    """Complete optimized schedule."""

    slots: list[PlannedSlot] = field(default_factory=list)
    cost: float = 0.0
    baseline_cost: float = 0.0
    terminal_price: float = 0.0
    marginal_value: float = 0.0  # value of one extra kWh stored right now

    @property
    def expected_savings(self) -> float:
        """Savings vs. no battery, corrected for the change in stored energy."""
        if not self.slots:
            return 0.0
        return self.baseline_cost - self.cost

    @property
    def current(self) -> PlannedSlot | None:
        """Slot that is active now (first slot)."""
        return self.slots[0] if self.slots else None

    def blocks(self) -> list[dict[str, Any]]:
        """Compress the slot list into contiguous action blocks."""
        result: list[dict[str, Any]] = []
        for slot in self.slots:
            if result and result[-1]["action"] == slot.action:
                block = result[-1]
                block["end"] = slot.end
                block["soc_end"] = slot.soc_end
                block["min_price"] = min(block["min_price"], slot.price)
                block["max_price"] = max(block["max_price"], slot.price)
            else:
                result.append(
                    {
                        "start": slot.start,
                        "end": slot.end,
                        "action": slot.action,
                        "soc_start": slot.soc_start,
                        "soc_end": slot.soc_end,
                        "min_price": slot.price,
                        "max_price": slot.price,
                    }
                )
        return result

    def next_start_of(self, action: Action) -> datetime | None:
        """Start of the next block with the given action (excluding the current one)."""
        for block in self.blocks()[1:]:
            if block["action"] == action:
                start: datetime = block["start"]
                return start
        return None


@dataclass(slots=True)
class _Step:
    soc_next: float  # kWh
    cost: float
    grid_import: float
    grid_export: float
    batt_in: float
    batt_out: float


def feed_in_price(slot: Slot, params: BatteryParams) -> float:
    """Compensation in a slot."""
    return params.feed_in_price if slot.feed_in is None else slot.feed_in


def _simulate(
    action: Action,
    stored: float,
    slot: Slot,
    fraction: float,
    params: BatteryParams,
    e_min: float,
    e_max: float,
) -> _Step:
    """Simulate one slot for a given action. Energies in kWh, stored on the cell side."""
    eta = params.eta
    hours = slot.hours * fraction
    load = slot.load_kwh * fraction
    pv = slot.pv_kwh * fraction
    net = load + slot.shielded_kwh * fraction - pv
    deficit = max(0.0, net)
    surplus = max(0.0, -net)

    max_in = params.max_charge_kw * hours
    max_out = params.max_discharge_kw * hours
    room = max(0.0, (e_max - stored) / eta)  # AC/DC-side energy that still fits
    available = max(0.0, (stored - e_min) * eta)  # usable output energy

    batt_in = 0.0
    batt_out = 0.0
    grid_import = deficit
    grid_export = surplus

    # PV surplus charges the battery first, unless it is to be fed in. What the
    # inverter cannot take still reaches the battery.
    pv_in = min(surplus, room)  # DC PV charging is not limited by AC charger
    if action is Action.FEED_IN:
        pv_in = min(pv_in, max(0.0, pv - max_out)) if max_out else 0.0
    batt_in += pv_in
    grid_export -= pv_in
    room -= pv_in

    if action is Action.CHARGE:
        grid_in = max(0.0, min(max_in - pv_in, room))
        if params.max_import_kw is not None:
            grid_in = min(grid_in, max(0.0, params.max_import_kw * hours - grid_import))
        batt_in += grid_in
        grid_import += grid_in
    elif action is Action.DISCHARGE and deficit > 0 and not slot.held:
        batt_out = min(max(0.0, load - pv), max_out, available)
        grid_import -= batt_out

    standby = params.standby_kw * hours if stored > e_min else 0.0
    soc_next = stored + batt_in * eta - batt_out / eta - standby
    soc_next = min(e_max, max(min(e_min, stored), soc_next))
    earned = grid_export * feed_in_price(slot, params)
    cost = grid_import * slot.price - earned + batt_out * params.cycle_cost
    return _Step(soc_next, cost, grid_import, grid_export, batt_in, batt_out)


def _quantile(values: list[float], q: float) -> float:
    """Simple quantile (linear interpolation), values need not be sorted."""
    ordered = sorted(values)
    pos = (len(ordered) - 1) * q
    low = int(pos)
    high = min(low + 1, len(ordered) - 1)
    return ordered[low] + (ordered[high] - ordered[low]) * (pos - low)


def _interp(values: list[float], pos: float) -> float:
    """Linear interpolation into a value table indexed 0..SOC_STEPS."""
    if pos <= 0:
        return values[0]
    if pos >= SOC_STEPS:
        return values[SOC_STEPS]
    low = int(pos)
    frac = pos - low
    return values[low] + (values[low + 1] - values[low]) * frac


@dataclass(slots=True)
class _Ctx:
    """Everything the passes of the optimizer share."""

    slots: list[Slot]
    params: BatteryParams
    e_min: float
    e_max: float
    step: float
    fractions: list[float]
    forced: list[bool]
    allowed: tuple[Action, ...]
    targets: set[int]

    def actions(self, t: int) -> tuple[Action, ...]:
        """Actions allowed in slot ``t``."""
        if self.forced[t]:
            return (Action.CHARGE,)
        if not self.params.steers_pv or Action.HOLD not in self.allowed:
            return self.allowed
        slot = self.slots[t]
        surplus = slot.pv_kwh - slot.load_kwh - slot.shielded_kwh
        pays = surplus > 0 and feed_in_price(slot, self.params) > FEED_IN_MARGIN
        return (*self.allowed, Action.FEED_IN) if pays else self.allowed

    def total(self, action: Action, sim: _Step, nxt: list[float]) -> float:
        """Cost of a step and of everything after it, to compare the actions."""
        margin = FEED_IN_MARGIN * sim.grid_export if action is Action.FEED_IN else 0.0
        return sim.cost + margin + _interp(nxt, sim.soc_next / self.step)

    def worthwhile(self, t: int, stored: float, previous: Action | None) -> list[Action]:
        """The allowed actions without starts that would move next to nothing.

        Topping up the standby losses of a full battery or releasing the last bit of an
        empty one gains nothing, but switches the battery back and forth. What already
        runs goes on to the end, and a battery that must be full is filled.
        """
        actions = sorted(self.actions(t), key=_TIE_ORDER.index)
        if Action.HOLD not in actions:
            return actions
        least = RESUME_SOC * self.params.capacity_kwh
        idle = set()
        if self.e_max - stored < least and not self.targets:
            idle.add(Action.CHARGE)
        if stored - self.e_min < least:
            idle.add(Action.DISCHARGE)
        return [a for a in actions if a not in idle or a is previous]

    def simulate(self, action: Action, stored: float, t: int) -> _Step:
        """Simulate ``action`` in slot ``t`` starting from ``stored`` kWh."""
        return _simulate(
            action, stored, self.slots[t], self.fractions[t], self.params, self.e_min, self.e_max
        )

    def with_target(self, boundary: int, row: list[float]) -> list[float]:
        """Penalize states below full at a 'must be full' boundary."""
        if boundary not in self.targets:
            return row
        return [
            value + FILL_PENALTY * max(0.0, self.e_max - i * self.step)
            for i, value in enumerate(row)
        ]


def _backward_row(ctx: _Ctx, t: int, nxt: list[float]) -> list[float]:
    """Minimal cost from slot t on per SoC level, given the row of the next slot."""
    row = [
        min(
            ctx.total(action, ctx.simulate(action, i * ctx.step, t), nxt)
            for action in ctx.actions(t)
        )
        for i in range(SOC_STEPS + 1)
    ]
    return ctx.with_target(t, row)


def _backward_pass(ctx: _Ctx, terminal_value: list[float]) -> list[list[float]]:
    """values[t][i]: minimal cost from slot t on, starting with SoC level i."""
    count = len(ctx.slots)
    values: list[list[float]] = [[] for _ in range(count + 1)]
    values[count] = ctx.with_target(count, terminal_value)
    for t in range(count - 1, -1, -1):
        values[t] = _backward_row(ctx, t, values[t + 1])
    return values


def _choose(
    ctx: _Ctx, t: int, stored: float, nxt: list[float], previous: Action | None
) -> tuple[Action, _Step]:
    """Best action for the exact state; on ties the order of ``_TIE_ORDER`` counts."""
    best: tuple[Action, _Step] | None = None
    best_total = math.inf
    for action in ctx.worthwhile(t, stored, previous):
        sim = ctx.simulate(action, stored, t)
        total = ctx.total(action, sim, nxt)
        if total < best_total - 1e-9:
            best_total, best = total, (action, sim)
    if best is None:
        raise ValueError("no allowed action")
    return best


def _planned_slot(slot: Slot, action: Action, sim: _Step, stored: float, cap: float) -> PlannedSlot:
    return PlannedSlot(
        start=slot.start,
        end=slot.end,
        action=action,
        price=slot.price,
        soc_start=stored / cap,
        soc_end=sim.soc_next / cap,
        grid_import_kwh=sim.grid_import,
        grid_export_kwh=sim.grid_export,
        battery_in_kwh=sim.batt_in,
        battery_out_kwh=sim.batt_out,
        cost=sim.cost,
        load_kwh=slot.load_kwh + slot.shielded_kwh,
        pv_kwh=slot.pv_kwh,
        shielded_kwh=slot.shielded_kwh,
        feed_in=slot.feed_in,
    )


def _terminal_value(ctx: _Ctx, terminal_price: float, tail: list[Slot] | None) -> list[float]:
    """Cost-to-go after the horizon per state of charge (lower = more valuable).

    Without a lookahead, energy left at the end counts at the lowest known price
    (conservative). With one - the day after the horizon, guessed from the prices
    of the day before at the same time of day (see ``build_tail``) - it is solved
    backwards once, as in Akkudoktor-EOS: the first kWh covers the most expensive
    hour, further ones cheaper hours, and energy beyond what the house needs is
    worth no more than recharging it cheaply. The guess counts half (the other half
    stays at the lowest known price) and its prices 2 ct lower: no speculative
    buying at the end of an expensive day.
    """
    eta = ctx.params.eta
    linear = [
        -max(0.0, i * ctx.step - ctx.e_min) * eta * terminal_price for i in range(SOC_STEPS + 1)
    ]
    if not tail:
        return linear
    tail = [replace(s, price=s.price - TAIL_MARGIN) for s in tail]
    tail_ctx = _Ctx(
        slots=tail,
        params=ctx.params,
        e_min=ctx.e_min,
        e_max=ctx.e_max,
        step=ctx.step,
        fractions=[1.0] * len(tail),
        forced=[False] * len(tail),
        allowed=ctx.allowed,
        targets=set(),
    )
    tail_value = _backward_pass(tail_ctx, linear)[0]
    return [lin + TAIL_WEIGHT * (val - lin) for lin, val in zip(linear, tail_value, strict=True)]


def _context(
    slots: list[Slot],
    params: BatteryParams,
    now: datetime,
    allowed_actions: tuple[Action, ...],
    force_charge: list[bool] | None,
    fill_by: set[int] | None,
) -> _Ctx:
    """Shared state of the optimizer; a slot that is partly over counts with its rest."""
    count = len(slots)
    first = slots[0]
    fraction0 = 1.0
    if first.start < now < first.end:
        fraction0 = (first.end - now).total_seconds() / (first.end - first.start).total_seconds()
    return _Ctx(
        slots=slots,
        params=params,
        e_min=params.capacity_kwh * params.min_soc,
        e_max=params.capacity_kwh * params.max_soc,
        step=params.capacity_kwh / SOC_STEPS,
        fractions=[fraction0] + [1.0] * (count - 1),
        forced=force_charge or [False] * count,
        allowed=allowed_actions,
        targets=fill_by or set(),
    )


def optimize(
    slots: list[Slot],
    params: BatteryParams,
    soc_now: float,
    now: datetime,
    allowed_actions: tuple[Action, ...] = ALLOWED,
    force_charge: list[bool] | None = None,
    fill_by: set[int] | None = None,
    tail: list[Slot] | None = None,
    running: Action | None = None,
) -> Plan:
    """Find the cost minimal action per slot.

    ``soc_now`` is 0..1. The first slot may already be partially over; it is
    weighted by its remaining fraction. Slots flagged in ``force_charge`` only
    allow charging. ``fill_by`` holds slot boundaries (index of the slot that
    starts there) at which the battery must be full, e.g. the end of a phase of
    negative prices: the optimizer then fills it in the cheapest way - usually
    in the most negative slots - and as far as physically possible. ``tail``: the
    guessed day after the horizon, to value the energy left at its end. ``running``:
    what the battery does right now.
    """
    if not slots or params.capacity_kwh <= 0:
        return Plan()

    cap = params.capacity_kwh
    eta = params.eta
    ctx = _context(slots, params, now, allowed_actions, force_charge, fill_by)
    e_min, e_max, step = ctx.e_min, ctx.e_max, ctx.step

    terminal_price = _quantile([s.price for s in slots], TERMINAL_QUANTILE)
    values = _backward_pass(ctx, _terminal_value(ctx, terminal_price, tail))

    # Forward pass with the exact (continuous) state of charge.
    plan = Plan(terminal_price=terminal_price)
    stored = min(e_max, max(0.0, soc_now * cap))
    for t, slot in enumerate(slots):
        previous = plan.slots[-1].action if plan.slots else running
        action, sim = _choose(ctx, t, stored, values[t + 1], previous)
        baseline = _simulate(Action.HOLD, e_min, slot, ctx.fractions[t], params, e_min, e_min)
        plan.baseline_cost += baseline.cost
        plan.cost += sim.cost
        plan.slots.append(_planned_slot(slot, action, sim, stored, cap))
        stored = sim.soc_next

    # Account for the change of stored energy so savings are not inflated by
    # simply emptying the battery (or deflated by filling it).
    start_energy = max(0.0, soc_now * cap - e_min)
    end_energy = max(0.0, stored - e_min)
    plan.cost -= (end_energy - start_energy) * eta * terminal_price

    # Marginal value of stored energy now = slope of the cost-to-go function.
    if ctx.targets:
        # The fill penalty is a rule, not a price: report the economic value.
        plan.marginal_value = optimize(
            slots, params, soc_now, now, allowed_actions, force_charge, tail=tail
        ).marginal_value
    else:
        pos = min(SOC_STEPS - 1, max(0, int(soc_now * cap / step)))
        plan.marginal_value = max(0.0, (values[0][pos] - values[0][pos + 1]) / step)
    return plan


@dataclass(slots=True, frozen=True)
class Scenario:
    """One possible course of the next days."""

    slots: list[Slot]
    tail: list[Slot]


class Outlook:
    """The planner's decision for the current slot, for one or several scenarios.

    The cost-to-go does not depend on the state of charge, so one outlook answers for
    any number of batteries. With one scenario only it decides like ``optimize``.
    """

    def __init__(
        self,
        scenarios: Sequence[Scenario],
        params: BatteryParams,
        now: datetime,
        fill_by: set[int] | None = None,
    ) -> None:
        """Solve every scenario backwards from its end to the end of the current slot."""
        self._parts: list[tuple[_Ctx, list[float]]] = []
        for scenario in scenarios:
            slots = scenario.slots
            ctx = _context(slots, params, now, ALLOWED, None, fill_by)
            lowest = _quantile([s.price for s in slots], TERMINAL_QUANTILE)
            row = ctx.with_target(len(slots), _terminal_value(ctx, lowest, scenario.tail))
            for t in range(len(slots) - 1, 0, -1):
                row = _backward_row(ctx, t, row)
            self._parts.append((ctx, row))

    def decide(
        self,
        soc: float,
        running: Action | None,
        weights: Sequence[float] = (1.0,),
        premium: float = 0.0,
    ) -> Action:
        """Cheapest action on average over the scenarios, each with its weight.

        ``premium``: what one more kWh in the battery after this slot may cost extra.
        """
        ctx = self._parts[0][0]
        stored = min(ctx.e_max, max(0.0, soc * ctx.params.capacity_kwh))
        options = [
            (action, *self._outcome(action, stored, weights))
            for action in ctx.worthwhile(0, stored, running)
        ]
        best, best_total = options[0][0], math.inf
        for action, cost, left in options:
            if cost - premium * left < best_total - 1e-9:
                best, best_total = action, cost - premium * left
        return best

    def _outcome(
        self, action: Action, stored: float, weights: Sequence[float]
    ) -> tuple[float, float]:
        """Expected cost from now on and expected content after the slot."""
        cost = left = 0.0
        for weight, (ctx, row) in zip(weights, self._parts, strict=True):
            sim = ctx.simulate(action, stored, 0)
            cost += weight * (sim.cost + _interp(row, sim.soc_next / ctx.step))
            left += weight * sim.soc_next
        return cost, left


def apply_action(
    action: Action, soc: float, slot: Slot, params: BatteryParams
) -> tuple[float, float]:
    """State of charge after a slot in which the battery did ``action``, and the cost."""
    cap = params.capacity_kwh
    sim = _simulate(
        action, soc * cap, slot, 1.0, params, params.min_soc * cap, params.max_soc * cap
    )
    return sim.soc_next / cap, sim.cost


@dataclass(slots=True, frozen=True)
class ApplianceRun:
    """Consumption of an appliance: ``energy_kwh`` spread evenly over the run."""

    start: datetime
    end: datetime
    energy_kwh: float

    def energy_between(self, start: datetime, end: datetime) -> float:
        """Part of the energy that falls between two times (kWh)."""
        overlap = (min(end, self.end) - max(start, self.start)).total_seconds()
        total = (self.end - self.start).total_seconds()
        return self.energy_kwh * overlap / total if overlap > 0 and total > 0 else 0.0


def add_runs(slots: list[Slot], runs: Sequence[ApplianceRun], now: datetime) -> list[Slot]:
    """The slots with the consumption of appliance runs on top of the household load."""
    if not runs:
        return slots
    return [
        replace(slot, load_kwh=slot.load_kwh + extra)
        if (extra := _extra(slot, runs, now))
        else slot
        for slot in slots
    ]


def _extra(slot: Slot, runs: Sequence[ApplianceRun], now: datetime) -> float:
    """Energy of the runs in a slot, as if the whole slot were still to come.

    The optimizer counts a slot that is partly over with its remaining share only.
    """
    begin = max(slot.start, now) if slot.end > now else slot.start
    extra = sum(run.energy_between(begin, slot.end) for run in runs)
    return extra * (slot.end - slot.start).total_seconds() / (slot.end - begin).total_seconds()


def add_charging(
    slots: list[Slot], runs: Sequence[ApplianceRun], now: datetime, *, held: bool
) -> list[Slot]:
    """The slots with a charging car the battery must not supply.

    ``held``: the output of the battery cannot be limited, so it does not supply the
    house either while the car charges.
    """
    if not runs:
        return slots
    return [
        replace(slot, shielded_kwh=slot.shielded_kwh + extra, held=slot.held or held)
        if (extra := _extra(slot, runs, now)) > MIN_CHARGING_KWH
        else slot
        for slot in slots
    ]


def spread_cheapest(
    prices: list[tuple[datetime, datetime, float]],
    start: datetime,
    end: datetime,
    energy_kwh: float,
    power_kw: float,
) -> list[ApplianceRun]:
    """Energy in the cheapest parts of a time window, at most ``power_kw``.

    What does not fit - or a window without prices - is spread evenly.
    """
    hours = (end - start).total_seconds() / 3600
    if hours <= 0 or energy_kwh <= 0:
        return []
    parts = [
        (price, max(s, start), min(e, end))
        for s, e, price in resample_prices(prices)
        if s < end and e > start
    ]
    known = sum((e - s).total_seconds() for _p, s, e in parts) / 3600
    if known < hours - 1e-6 or energy_kwh >= power_kw * hours:
        return [ApplianceRun(start, end, energy_kwh)]
    left = energy_kwh
    chosen: list[ApplianceRun] = []
    for _price, s, e in sorted(parts):
        if left <= 1e-6:
            break
        energy = min(left, power_kw * (e - s).total_seconds() / 3600)
        chosen.append(ApplianceRun(s, e, energy))
        left -= energy
    return _merge_runs(sorted(chosen, key=lambda run: run.start))


def _merge_runs(runs: list[ApplianceRun]) -> list[ApplianceRun]:
    """Join runs that follow each other without a gap."""
    merged: list[ApplianceRun] = []
    for run in runs:
        if merged and merged[-1].end == run.start:
            last = merged.pop()
            energy = last.energy_kwh + run.energy_kwh
            merged.append(ApplianceRun(last.start, run.end, energy))
        else:
            merged.append(run)
    return merged


@dataclass(slots=True, frozen=True)
class StartChoice:
    """Best start of an appliance, planned together with the battery."""

    start: datetime
    cost: float  # what the run adds to the electricity cost (currency)
    cost_now: float  # the same when starting right now
    follow_up: ApplianceRun | None = None  # the run right after it, included in the costs


def best_start(
    slots: list[Slot],
    params: BatteryParams,
    soc_now: float,
    now: datetime,
    duration: timedelta,
    energy_kwh: float,
    latest_start: datetime,
    *,
    fill_by: set[int] | None = None,
    tail: list[Slot] | None = None,
    follow_up: tuple[timedelta, float] | None = None,
) -> StartChoice | None:
    """Start time with the lowest total cost of house, appliance and battery.

    "Start now or wait" is one more decision of the battery optimizer: from every
    possible start the run is solved backwards with its consumption on top, and
    before it the cheaper of starting and waiting is kept. So the battery may
    supply the appliance, or charge for it, wherever that is cheapest. Of starts
    that cost the same within ``START_TOLERANCE`` the earliest wins. None: the
    known prices do not cover a whole run.

    ``follow_up`` is the duration and energy of a second appliance that starts when
    the first one is done (washing machine, then dryer): the start is the best one
    for both. It is left out if the known prices do not cover both runs.
    """
    if not slots or params.capacity_kwh <= 0 or duration <= timedelta(0):
        return None
    starts = [max(now, slots[0].start), *(s.start for s in slots[1:])]
    latest = max(latest_start, starts[0])

    def covered(span: timedelta) -> int:
        return sum(1 for s in starts if s <= latest and s + span <= slots[-1].end)

    count = covered(duration + follow_up[0]) if follow_up else 0
    if not count:
        follow_up, count = None, covered(duration)
    if not count:
        return None

    def runs(start: datetime) -> list[ApplianceRun]:
        done = start + duration
        first = ApplianceRun(start, done, energy_kwh)
        return (
            [first, ApplianceRun(done, done + follow_up[0], follow_up[1])] if follow_up else [first]
        )

    ctx = _context(slots, params, now, ALLOWED, None, fill_by)
    price = _quantile([s.price for s in slots], TERMINAL_QUANTILE)
    idle = _backward_pass(ctx, _terminal_value(ctx, price, tail))
    started = [_started_row(ctx, idle, t, runs(starts[t]), now) for t in range(count)]
    waiting: list[list[float]] = [[] for _ in range(count)]
    waiting[-1] = started[-1]
    for t in range(count - 2, -1, -1):
        wait = _backward_row(ctx, t, waiting[t + 1])
        waiting[t] = [min(a, b) for a, b in zip(started[t], wait, strict=True)]

    stored = min(ctx.e_max, max(0.0, soc_now * params.capacity_kwh))
    without = _interp(idle[0], stored / ctx.step)
    cost_now = _interp(started[0], stored / ctx.step) - without
    index, total = _earliest_good_start(ctx, started, waiting, stored)
    second = runs(starts[index])[1] if follow_up else None
    return StartChoice(starts[index], total - without, cost_now, second)


def _earliest_good_start(
    ctx: _Ctx, started: list[list[float]], waiting: list[list[float]], stored: float
) -> tuple[int, float]:
    """Slot and total cost of the earliest start within the tolerance of the optimum."""
    limit = _interp(waiting[0], stored / ctx.step) + START_TOLERANCE
    spent = 0.0
    best = (0, math.inf)
    action: Action | None = None
    for t, row in enumerate(started):
        total = spent + _interp(row, stored / ctx.step)
        if total < best[1]:
            best = (t, total)
        if total <= limit or t == len(started) - 1:
            break
        action, sim = _choose(ctx, t, stored, waiting[t + 1], action)
        spent += sim.cost
        stored = sim.soc_next
    return best


def _started_row(
    ctx: _Ctx, idle: list[list[float]], t: int, runs: list[ApplianceRun], now: datetime
) -> list[float]:
    """Cost-to-go per SoC level when the appliance starts in slot t."""
    end = next(i for i, slot in enumerate(ctx.slots) if slot.end >= runs[-1].end) + 1
    loaded = replace(
        ctx, slots=[*ctx.slots[:t], *add_runs(ctx.slots[t:end], runs, now), *ctx.slots[end:]]
    )
    row = idle[end]
    for i in range(end - 1, t - 1, -1):
        row = _backward_row(loaded, i, row)
    return row


def resample_prices(
    prices: list[tuple[datetime, datetime, float]],
) -> list[tuple[datetime, datetime, float]]:
    """Sort prices, drop duplicates and overlapping entries."""
    result: list[tuple[datetime, datetime, float]] = []
    for start, end, price in sorted(prices, key=lambda item: item[0]):
        if result and start < result[-1][1]:
            continue
        result.append((start, end, price))
    return result


def energy_in_window(
    series: list[tuple[datetime, datetime, float]],
    start: datetime,
    end: datetime,
) -> float:
    """Sum energy of an interval series (kWh per interval) overlapping [start, end)."""
    if not series:
        return 0.0
    starts = [item[0] for item in series]
    index = max(0, bisect_right(starts, start) - 1)
    total = 0.0
    while index < len(series):
        s_start, s_end, value = series[index]
        if s_start >= end:
            break
        overlap = (min(end, s_end) - max(start, s_start)).total_seconds()
        span = (s_end - s_start).total_seconds()
        if overlap > 0 and span > 0:
            total += value * overlap / span
        index += 1
    return total


def build_slots(
    prices: list[tuple[datetime, datetime, float]],
    now: datetime,
    load_kwh_per_hour: Callable[[datetime], float],
    pv_series: list[tuple[datetime, datetime, float]],
    max_horizon: timedelta = timedelta(hours=48),
) -> list[Slot]:
    """Combine prices, load profile and PV forecast to optimizer slots."""
    slots: list[Slot] = []
    limit = now + max_horizon
    for start, end, price in resample_prices(prices):
        if end <= now or start >= limit:
            continue
        hours = (end - start).total_seconds() / 3600
        load = load_kwh_per_hour(start) * hours
        pv = energy_in_window(pv_series, start, end)
        slots.append(Slot(start, end, price, load, pv))
    # Only keep a gapless sequence starting with the current slot.
    gapless: list[Slot] = []
    for slot in slots:
        if gapless and slot.start != gapless[-1].end:
            break
        gapless.append(slot)
    return gapless


def fill_window_flags(slots: list[Slot], soc: float, params: BatteryParams) -> list[bool]:
    """Cheapest window long enough to fill the battery once (from ``soc``)."""
    energy = max(0.0, params.max_soc - soc) * params.capacity_kwh / params.eta
    # One slot of headroom: the current slot is partly over, charging ramps up.
    hours = energy / max(0.05, params.max_charge_kw) + max(s.hours for s in slots[:2])
    return cheapest_window_flags(slots, hours)


def build_tail(
    prices: list[tuple[datetime, datetime, float]],
    horizon_end: datetime,
    load_kwh_per_hour: Callable[[datetime], float],
    pv_series: list[tuple[datetime, datetime, float]],
) -> list[Slot]:
    """Guess the day after the horizon: each slot gets the price of the same time
    one day earlier (two days if that is not known), the load profile and the PV
    forecast - or yesterday's PV at that time if the forecast ends earlier."""
    day = timedelta(days=1)
    guessed: dict[datetime, tuple[datetime, float]] = {}
    for days_back in (2, 1):  # one day back wins
        for start, end, price in resample_prices(prices):
            shifted = start + days_back * day
            if horizon_end <= shifted < horizon_end + TAIL:
                guessed[shifted] = (end + days_back * day, price)
    covered = pv_series[-1][1] if pv_series else horizon_end
    tail: list[Slot] = []
    for start in sorted(guessed):
        end, price = guessed[start]
        if start != (tail[-1].end if tail else horizon_end):
            break  # only a gapless continuation
        hours = (end - start).total_seconds() / 3600
        pv = (
            energy_in_window(pv_series, start, end)
            if end <= covered
            else energy_in_window(pv_series, start - day, end - day)
        )
        tail.append(Slot(start, end, price, load_kwh_per_hour(start) * hours, pv))
    return tail


def grid_friendly_feed_in(
    slots: list[Slot],
    plan: Plan,
    need_kwh: float,
    reserve: float,
    max_out_kw: float,
    day_end: datetime,
    usefulness: Callable[[Slot], float] | None = None,
) -> set[datetime]:
    """Slots (start times) in which PV should go to the grid instead of the battery.

    ``usefulness`` rates how helpful feeding in is in a slot (higher = more
    helpful, e.g. the day-ahead price). The battery absorbs PV in the slots
    where feeding in helps *least*; ties (and the default) prefer the largest
    PV surplus, i.e. the midday peak. Slots are chosen until
    ``need_kwh * (1 + reserve)`` is covered; if the forecast surplus until
    ``day_end`` can not cover that, nothing is fed in early (safety first).
    The result is recomputed every few minutes with the actual state of charge.
    """
    if need_kwh <= 0.01:
        return set()
    by_start = {p.start: p for p in plan.slots}
    candidates: list[tuple[float, float, Slot]] = []
    for slot in slots:
        if slot.start >= day_end:
            break
        surplus = slot.pv_kwh - slot.load_kwh - slot.shielded_kwh
        if surplus <= 0:
            continue
        planned = by_start.get(slot.start)
        if planned is not None and planned.action is Action.CHARGE:
            continue  # grid charging / forced slots stay untouched
        # Even when feeding in, PV above the inverter limit still reaches the battery.
        overflow = max(0.0, slot.pv_kwh - max_out_kw * slot.hours)
        candidates.append((surplus, overflow, slot))
    target = need_kwh * (1 + reserve)
    if sum(surplus for surplus, _, _ in candidates) < target:
        return set()

    def order(item: tuple[float, float, Slot]) -> tuple[float, float]:
        surplus, _, slot = item
        return (usefulness(slot) if usefulness else 0.0, -surplus)

    absorbed = sum(overflow for _, overflow, _ in candidates)
    charge: set[datetime] = set()
    for surplus, overflow, slot in sorted(candidates, key=order):
        if absorbed >= target:
            break
        absorbed += surplus - overflow
        charge.add(slot.start)
    return {slot.start for _, _, slot in candidates if slot.start not in charge}


def phase_ends(eligible: list[bool]) -> set[int]:
    """Boundary indices at which a phase of eligible slots ends."""
    ends: set[int] = set()
    for index, flag in enumerate(eligible):
        if flag and (index + 1 == len(eligible) or not eligible[index + 1]):
            ends.add(index + 1)
    return ends


def cheapest_hours_flags(
    slots: list[Slot], hours: float, day_of: Callable[[datetime], object]
) -> list[bool]:
    """Mark the cheapest ``hours`` of every (local) day among the known slots."""
    by_day: dict[object, list[int]] = {}
    for index, slot in enumerate(slots):
        by_day.setdefault(day_of(slot.start), []).append(index)
    flags = [False] * len(slots)
    for indices in by_day.values():
        budget = hours
        for index in sorted(indices, key=lambda i: (slots[i].price, i)):
            if budget <= 1e-9:
                break
            flags[index] = True
            budget -= slots[index].hours
    return flags


def cheapest_window_flags(slots: list[Slot], hours: float) -> list[bool]:
    """Mark the cheapest contiguous window of ``hours`` within the first day of slots."""
    flags = [False] * len(slots)
    if not slots or hours <= 0:
        return flags
    horizon = slots[0].start + timedelta(hours=24)
    best: tuple[float, int, int] | None = None
    for start in range(len(slots)):
        if slots[start].start >= horizon:
            break
        duration = cost = 0.0
        end = start
        while end < len(slots) and duration < hours - 1e-9:
            duration += slots[end].hours
            cost += slots[end].price * slots[end].hours
            end += 1
        if duration < hours - 1e-9:
            break  # not enough known prices left
        if best is None or cost / duration < best[0] - 1e-9:
            best = (cost / duration, start, end)
    if best is not None:
        for index in range(best[1], best[2]):
            flags[index] = True
    return flags


def below_average_flags(slots: list[Slot], percent: float) -> list[bool]:
    """Mark slots at least ``percent`` below the average price of the next 24 hours."""
    flags = []
    for slot in slots:
        horizon = slot.start + timedelta(hours=24)
        window = [other.price for other in slots if slot.start <= other.start < horizon]
        average = sum(window) / len(window)
        flags.append(slot.price <= average - abs(average) * percent / 100)
    return flags


def extend_blocks(flags: list[bool], prices: list[float]) -> list[bool]:
    """Grow every block of flagged slots by neighbours that are not more expensive.

    A planned charging block may cover only part of a cheap period; "fill up when
    charging" should use the whole period, so the block may end full.
    """
    result = list(flags)
    index = 0
    while index < len(flags):
        if not flags[index]:
            index += 1
            continue
        end = index
        while end + 1 < len(flags) and flags[end + 1]:
            end += 1
        limit = max(prices[index : end + 1]) + 1e-9
        start = index
        while start > 0 and prices[start - 1] <= limit:
            start -= 1
        stop = end
        while stop + 1 < len(prices) and prices[stop + 1] <= limit:
            stop += 1
        result[start : stop + 1] = [True] * (stop - start + 1)
        index = end + 1
    return result

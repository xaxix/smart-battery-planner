"""Planned blocks for the "History & plan" table of the sidebar panel.

The plan is a list of 15/60 minute slots; the panel shows one row per run of
the same action - with energy, average price, expected savings (same model as
the savings tracker) and a short reason why the plan does that.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

from .const import Action
from .planner import RESUME_SOC, BatteryParams, PlannedSlot
from .standby import holding_loss
from .tracker import SavingsTracker, project_stored_cost, usable_cost

ACTION_CODES = {Action.CHARGE: "c", Action.HOLD: "h", Action.DISCHARGE: "d", Action.FEED_IN: "f"}
LOOKAHEAD = timedelta(hours=24)  # where a reason looks for the hours the energy is used
EMPTY = RESUME_SOC  # SoC above min that still counts as empty


@dataclass(slots=True)
class Rules:
    """Strategy settings a reason may refer to."""

    always_charge_price: float | None = None
    negative_price_charge: bool = True
    charge_once: bool = False


def _iso(when: datetime) -> str:
    return when.isoformat()


def _runs(slots: list[PlannedSlot]) -> list[tuple[int, int]]:
    """Index ranges [start, end) of consecutive slots with the same action."""
    runs: list[tuple[int, int]] = []
    start = 0
    for index in range(1, len(slots) + 1):
        if index == len(slots) or slots[index].action is not slots[start].action:
            runs.append((start, index))
            start = index
    return runs


def _use_after(slots: list[PlannedSlot], index: int) -> PlannedSlot | None:
    """Most expensive later slot in which the battery supplies the house."""
    if index >= len(slots):
        return None
    horizon = slots[index].start + LOOKAHEAD
    later = [s for s in slots[index:] if s.start < horizon and s.battery_out_kwh > 0.001]
    return max(later, key=lambda s: s.price) if later else None


def _charge_reason(
    block: list[PlannedSlot], use: PlannedSlot | None, rules: Rules
) -> dict[str, Any]:
    low = min(s.price for s in block)
    if rules.charge_once:
        return {"id": "charge_once"}
    if low < 0 and rules.negative_price_charge:
        return {"id": "charge_negative"}
    if rules.always_charge_price is not None and low <= rules.always_charge_price:
        return {"id": "charge_threshold", "params": {"limit": rules.always_charge_price}}
    if use is not None:
        return {"id": "charge_for", "params": {"at": _iso(use.start), "price": use.price}}
    return {"id": "charge_fill"}


def _hold_reason(
    block: list[PlannedSlot], use: PlannedSlot | None, min_soc: float
) -> dict[str, Any]:
    if block[0].soc_start <= min_soc + EMPTY:
        return {"id": "hold_empty"}
    if use is not None:
        return {"id": "hold_for", "params": {"at": _iso(use.start), "price": use.price}}
    return {"id": "hold"}


def block_reason(
    slots: list[PlannedSlot],
    start: int,
    end: int,
    params: BatteryParams,
    rules: Rules,
    stored_cost: float | None,
) -> dict[str, Any]:
    """Why the plan does what it does in slots[start:end]."""
    block = slots[start:end]
    action = block[0].action
    use = _use_after(slots, end)
    if action is Action.CHARGE:
        return _charge_reason(block, use, rules)
    if action is Action.HOLD:
        return _hold_reason(block, use, params.min_soc)
    if action is Action.FEED_IN:
        paid = params.steers_pv and block[0].feed_in is not None
        return {"id": "feed_in_pays" if paid else "feed_in"}
    if block[0].soc_start <= params.min_soc + EMPTY and not any(s.battery_out_kwh for s in block):
        return {"id": "discharge_empty"}
    return {"id": "discharge", "params": {"cost": stored_cost}}


def mean_price(slots: list[PlannedSlot], start: datetime, end: datetime) -> float | None:
    """Average price of the plan between two times, None if the plan does not reach that far."""
    total = seconds = 0.0
    for slot in slots:
        part = (min(end, slot.end) - max(start, slot.start)).total_seconds()
        if part > 0:
            total += slot.price * part
            seconds += part
    if seconds < (end - start).total_seconds() - 1:
        return None
    return round(total / seconds, 4) if seconds else None


def _hold_loss(
    block: list[PlannedSlot], params: BatteryParams, watts: float | None, price: float | None
) -> dict[str, float] | None:
    """What the battery loses in a planned hold; None: not holding, empty or not measured."""
    if block[0].action is not Action.HOLD or watts is None or price is None:
        return None
    if block[0].soc_start <= params.min_soc + EMPTY:
        return None
    hours = (block[-1].end - block[0].start).total_seconds() / 3600
    if watts > 0:  # it cannot lose more than it has
        left = (block[0].soc_start - params.min_soc) * params.capacity_kwh
        hours = min(hours, left / watts * 1000)
    return holding_loss(watts, hours, params.capacity_kwh, price * params.eta)


def holding_basis(
    slots: list[PlannedSlot], params: BatteryParams, watts: float | None
) -> dict[str, float] | None:
    """What the panel needs to tell the loss of a past hold; None: not measured or no prices.

    The energy is worth the same as in the planned rows: the mean price of the plan, less losses.
    """
    if watts is None or not slots or params.capacity_kwh <= 0:
        return None
    if (price := mean_price(slots, slots[0].start, slots[-1].end)) is None:
        return None
    return {
        "watts": round(watts, 2),
        "capacity_kwh": params.capacity_kwh,
        "empty_soc": round((params.min_soc + EMPTY) * 100, 1),
        "min_soc": round(params.min_soc * 100, 1),
        "value": round(max(0.0, price * params.eta), 5),
    }


def plan_blocks(
    slots: list[PlannedSlot], params: BatteryParams, tracker: SavingsTracker, rules: Rules
) -> list[dict[str, Any]]:
    """One row per run of the same planned action."""
    if not slots:
        return []
    costs = project_stored_cost(
        tracker,
        slots,
        feed_in_price=params.feed_in_price,
        efficiency=params.round_trip_efficiency,
        min_soc=params.min_soc,
    )
    eff = max(0.3, min(1.0, params.round_trip_efficiency))
    price = mean_price(slots, slots[0].start, slots[-1].end)
    rows = []
    for start, end in _runs(slots):
        block = slots[start:end]
        grid = pv = out = savings = weighted = 0.0
        for offset, slot in enumerate(block):
            pv_part = min(slot.battery_in_kwh, max(0.0, slot.pv_kwh - slot.load_kwh))
            pv += pv_part
            grid += slot.battery_in_kwh - pv_part
            out += slot.battery_out_kwh
            cost = costs[start + offset] or 0.0
            savings += slot.battery_out_kwh * (slot.price - cost / eff)
            weighted += slot.price * (slot.end - slot.start).total_seconds()
        seconds = (block[-1].end - block[0].start).total_seconds()
        rows.append(
            {
                "start": _iso(block[0].start),
                "end": _iso(block[-1].end),
                "code": ACTION_CODES.get(block[0].action, "h"),
                "soc_start": round(block[0].soc_start * 100, 1),
                "soc_end": round(block[-1].soc_end * 100, 1),
                "grid": round(grid, 3),
                "pv": round(pv, 3),
                "out": round(out, 3),
                "price": round(weighted / seconds, 4) if seconds else None,
                "savings": round(savings, 4),
                "loss": _hold_loss(block, params, tracker.standby.watts, price),
                "reason": block_reason(
                    slots,
                    start,
                    end,
                    params,
                    rules,
                    usable_cost(costs[start], params.round_trip_efficiency, params.cycle_cost),
                ),
            }
        )
    return rows

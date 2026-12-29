"""Silent test: would a reserve for cloudy days have paid off?

Three simulated batteries run next to the real one, with its limits and losses:

    normal    decides like the planner: the cheapest plan for the forecast
    average   decides with a low, the normal and a high solar forecast: what is
              cheapest on average wins
    reserve   the same, but one more kWh in the battery may cost ``PREMIUM`` extra

At the start of every price slot all decide with what the planner knows at that
moment. When the slot is over, the decisions are priced with the measured demand.
How far the solar forecast may be off comes from its comparison with the measured
production of the last weeks. The real plan and the control do not know about any
of this; the result only appears in the diagnostics file.

``SilentTest`` keeps the numbers (pure Python), ``SilentTestRunner`` feeds it.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field, replace
from datetime import datetime, timedelta
import logging
from statistics import quantiles
from typing import TYPE_CHECKING, Any

from homeassistant.core import CALLBACK_TYPE, callback
from homeassistant.helpers.event import async_track_time_change
from homeassistant.util import dt as dt_util

from . import balance
from .const import Action
from .planner import BatteryParams, Outlook, Scenario, Slot, add_runs, apply_action
from .pv_learning import MIN_DAYS

if TYPE_CHECKING:
    from .coordinator import PlanInputs, SmartBatteryCoordinator

_LOGGER = logging.getLogger(__name__)

VERSION = 1  # raise when the calculation changes: the test starts anew
PREMIUM = 0.01  # currency per kWh that stays in the battery
# Low, normal and high forecast: 10th, 50th and 90th percentile with Swanson's weights.
WEIGHTS = (0.3, 0.4, 0.3)
ONLY_NORMAL = (0.0, 1.0, 0.0)
RATIO_MAX = 3.0  # a day with a tiny forecast must not promise a multiple of it
DECIDE_WITHIN = timedelta(minutes=2)  # after the start of the slot
KEEP_DAYS = 60  # single days in the diagnostics file; the totals cover everything
VARIANTS = ("normal", "average", "reserve")


def solar_factors(ratios: Sequence[float]) -> tuple[float, float] | None:
    """Low and high solar forecast as a share of the normal one; None: too few days."""
    if len(ratios) < MIN_DAYS:
        return None
    cuts = quantiles(ratios, n=10, method="inclusive")
    return min(1.0, cuts[0]), min(RATIO_MAX, max(1.0, cuts[-1]))


def with_sun(slots: Sequence[Slot], factor: float) -> list[Slot]:
    """The slots with more or less solar power."""
    return [replace(slot, pv_kwh=slot.pv_kwh * factor) for slot in slots]


def decide(
    inputs: PlanInputs,
    slots: list[Slot],
    factors: tuple[float, float],
    socs: Sequence[float],
    running: Sequence[Action | None],
) -> list[Action]:
    """What each battery (see ``VARIANTS``) does in the first slot."""
    low, high = factors
    scenarios = [
        Scenario(with_sun(slots, factor), with_sun(inputs.tail, factor))
        for factor in (low, 1.0, high)
    ]
    outlook = Outlook(scenarios, inputs.params, slots[0].start, inputs.fill_by)
    rules = ((ONLY_NORMAL, 0.0), (WEIGHTS, 0.0), (WEIGHTS, PREMIUM))
    return [
        outlook.decide(soc, last, weights, premium)
        for soc, last, (weights, premium) in zip(socs, running, rules, strict=True)
    ]


def measured_slot(slot: Slot, demand_kw: float) -> Slot:
    """The slot with what was really needed instead of the forecast."""
    demand = demand_kw * slot.hours
    shielded = min(slot.shielded_kwh, max(0.0, demand))  # a charging car
    return replace(
        slot,
        load_kwh=max(0.0, demand) - shielded,
        pv_kwh=max(0.0, -demand),
        shielded_kwh=shielded,
    )


@dataclass(slots=True)
class Tally:
    """Sums of a day or of the whole test."""

    slots: int = 0
    skipped: int = 0  # no measurement
    different: int = 0  # the batteries did not all do the same
    price_sum: float = 0.0
    cost: list[float] = field(default_factory=lambda: [0.0] * len(VARIANTS))
    gained: list[float] = field(
        default_factory=lambda: [0.0] * len(VARIANTS)
    )  # kWh more in the battery

    def result(self, eta: float) -> dict[str, Any]:
        """Rounded figures; what a battery gained counts at the mean price."""
        value = self.price_sum / self.slots * eta if self.slots else 0.0
        costs = [c - g * value for c, g in zip(self.cost, self.gained, strict=True)]
        return {
            "slots": self.slots,
            "skipped": self.skipped,
            "different": self.different,
            **{f"cost_{name}": round(c, 3) for name, c in zip(VARIANTS, costs, strict=True)},
            **{
                f"advantage_{name}": round(costs[0] - c, 3)
                for name, c in zip(VARIANTS[1:], costs[1:], strict=True)
            },
        }

    def as_dict(self) -> dict[str, Any]:
        """Serialize."""
        return {
            "n": self.slots,
            "s": self.skipped,
            "d": self.different,
            "p": round(self.price_sum, 5),
            "c": [round(v, 5) for v in self.cost],
            "g": [round(v, 5) for v in self.gained],
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Tally:
        """Deserialize."""
        return cls(
            slots=int(data["n"]),
            skipped=int(data["s"]),
            different=int(data["d"]),
            price_sum=float(data["p"]),
            cost=[float(v) for v in data["c"]],
            gained=[float(v) for v in data["g"]],
        )


@dataclass(slots=True, frozen=True)
class Pending:
    """Decisions for a slot, made before it was measured."""

    slot: Slot
    params: BatteryParams
    actions: list[Action]


def fingerprint(params: BatteryParams) -> list[float]:
    """Settings the figures depend on; efficiency and standby drift with every measurement."""
    return [
        VERSION,
        params.capacity_kwh,
        params.min_soc,
        params.max_soc,
        params.max_discharge_kw,
        params.cycle_cost,
        params.feed_in_price,
    ]


class SilentTest:
    """The simulated batteries and what they cost."""

    def __init__(self) -> None:
        """Start without any figures."""
        self.clear()

    def clear(self) -> None:
        """Forget everything."""
        self.key: list[float] = []
        self.socs: list[float] | None = None
        self.running: list[Action | None] = [None] * len(VARIANTS)
        self.pending: Pending | None = None
        self.total = Tally()
        self.days: dict[str, Tally] = {}

    def begin(self, params: BatteryParams, soc: float) -> list[float]:
        """Contents of the batteries; all start like the real one, also after other settings."""
        key = fingerprint(params)
        if self.socs is None or self.key != key:
            self.clear()
            self.key = key
            self.socs = [soc] * len(VARIANTS)
        return self.socs

    def record(self, pending: Pending) -> None:
        """Remember the decisions until the slot has been measured."""
        self.pending = pending
        self.running = list(pending.actions)

    def settle(self, demand_kw: float | None, day: str) -> None:
        """Price the pending decisions with the measured demand."""
        pending, self.pending = self.pending, None
        if pending is None or self.socs is None:
            return
        tallies = (self.total, self.days.setdefault(day, Tally()))
        for old in sorted(self.days)[:-KEEP_DAYS]:
            del self.days[old]
        if demand_kw is None:
            for tally in tallies:
                tally.skipped += 1
            return
        slot = measured_slot(pending.slot, demand_kw)
        for tally in tallies:
            tally.slots += 1
            tally.different += len(set(pending.actions)) > 1
            tally.price_sum += slot.price
        for index, action in enumerate(pending.actions):
            before = self.socs[index]
            after, cost = apply_action(action, before, slot, pending.params)
            self.socs[index] = after
            for tally in tallies:
                tally.cost[index] += cost
                tally.gained[index] += (after - before) * pending.params.capacity_kwh

    def as_dict(self) -> dict[str, Any] | None:
        """Serialize; a pending decision is not kept over a restart."""
        if self.socs is None:
            return None
        return {
            "key": self.key,
            "socs": [round(v, 5) for v in self.socs],
            "total": self.total.as_dict(),
            "days": {day: tally.as_dict() for day, tally in self.days.items()},
        }

    def load(self, data: Any) -> None:
        """Restore; figures that cannot be read are dropped."""
        try:
            key, socs = [float(v) for v in data["key"]], [float(v) for v in data["socs"]]
            total = Tally.from_dict(data["total"])
            days = {str(day): Tally.from_dict(tally) for day, tally in data["days"].items()}
        except (KeyError, TypeError, ValueError, AttributeError):
            return
        if len(socs) == len(VARIANTS):
            self.key, self.socs, self.total, self.days = key, socs, total, days


class SilentTestRunner:
    """Feeds the test with the planner's inputs and the measurements."""

    def __init__(self, coordinator: SmartBatteryCoordinator) -> None:
        """Initialize."""
        self._coordinator = coordinator
        self.test = SilentTest()
        self.status = "waiting"
        self.factors: tuple[float, float] | None = None

    @callback
    def async_start(self) -> CALLBACK_TYPE:
        """Run a minute after every quarter hour: planned anew, and the slot before is recorded."""
        return async_track_time_change(
            self._coordinator.hass, self._async_run, minute=(1, 16, 31, 46), second=0
        )

    async def _async_run(self, _now: datetime) -> None:
        try:
            await self.async_step(dt_util.utcnow())
        except Exception:  # noqa: BLE001 - must never disturb the planner
            self.test.pending = None
            self.status = "error"
            _LOGGER.debug("Silent test failed", exc_info=True)

    async def async_step(self, now: datetime) -> None:
        """Price the slot that is over, then decide for the current one."""
        src = balance.sources(self._coordinator.options, "", None, self._coordinator.load_share)
        if not src.comparable:
            self.status = "not_measured"  # demand without the battery is unknown
            return
        await self._async_settle(src, now)
        if self.test.pending is None:
            await self._async_decide(now)

    async def _async_settle(self, src: balance.Sources, now: datetime) -> None:
        pending = self.test.pending
        if pending is None or pending.slot.end > now:
            return
        slot = pending.slot
        demand = await balance.async_net_demand(self._coordinator.hass, src, slot.start, slot.end)
        self.test.settle(demand, dt_util.as_local(slot.start).date().isoformat())
        self._coordinator.async_schedule_save()

    async def _async_decide(self, now: datetime) -> None:
        coordinator = self._coordinator
        inputs = coordinator.plan_inputs_at(now)
        soc = coordinator.data.soc
        today = dt_util.as_local(now).date().isoformat()
        self.factors = solar_factors(coordinator.pv_correction.day_ratios(today))
        if inputs is None or not inputs.slots or soc is None or self.factors is None:
            self.status = "waiting"
            return
        if now - inputs.slots[0].start > DECIDE_WITHIN:
            return  # e.g. after a restart: this slot is partly known already
        slots = add_runs(inputs.slots, coordinator.appliances.runs(now), now)
        socs = list(self.test.begin(inputs.params, soc))
        actions = await coordinator.hass.async_add_executor_job(
            decide, inputs, slots, self.factors, socs, list(self.test.running)
        )
        self.test.record(Pending(slots[0], inputs.params, actions))
        self.status = "running"

    def diagnostics(self) -> dict[str, Any]:
        """Result for the diagnostics file."""
        eta = self._coordinator.battery_params().eta
        return {
            "status": self.status,
            "solar_factors": self.factors and [round(f, 2) for f in self.factors],
            "total": self.test.total.result(eta),
            "days": {day: tally.result(eta) for day, tally in sorted(self.test.days.items())},
        }

"""Simulated batteries the balance compares the planning with.

All of them have the limits, losses and standby consumption of the real battery; they only
differ in when they charge, hold and supply. Pure Python, no Home Assistant imports.
"""

from __future__ import annotations

from .advice import Advice
from .const import Action
from .planner import BatteryParams

RULE_CHARGE = 0.10  # fixed rule: charge from the grid in the cheapest 10 % of each day
RULE_HOLD = 0.30  # fixed rule: do not discharge in the cheapest 30 %


class SimpleBattery:
    """A battery without planning: stores PV surplus, covers the house when it can."""

    def __init__(self, params: BatteryParams, content: float) -> None:
        """Start with ``content`` kWh above the minimum state of charge."""
        self.eta = params.eta
        self.min_soc = params.min_soc
        self.capacity = params.capacity_kwh
        self.max_content = max(0.0, (params.max_soc - params.min_soc) * params.capacity_kwh)
        self.max_charge = params.max_charge_kw or float("inf")
        self.max_discharge = params.max_discharge_kw or float("inf")
        self.standby_kw = params.standby_kw
        self.content = min(self.max_content, max(0.0, content))
        self.supplied_kwh = 0.0  # for the wear

    def drain(self, hours: float) -> None:
        """The battery's own consumption, as measured for the real one."""
        self.content = max(0.0, self.content - self.standby_kw * hours)

    def level(self, soc: float) -> float:
        """Content (kWh) at a state of charge, within the limits of the battery."""
        return min(self.max_content, max(0.0, (soc - self.min_soc) * self.capacity))

    def step(self, net_kw: float, hours: float, floor: float = 0.0) -> float:
        """Grid exchange (kW) for a net demand ``net_kw`` over ``hours``.

        ``floor``: content (kWh) the battery keeps.
        """
        if hours <= 0:
            return net_kw
        self.drain(hours)
        if net_kw < 0:  # surplus: store what fits
            room = (self.max_content - self.content) / self.eta / hours
            charge = min(-net_kw, self.max_charge, max(0.0, room))
            self.content += charge * hours * self.eta
            return net_kw + charge
        usable = max(0.0, self.content - floor)
        supply = min(net_kw, self.max_discharge, usable * self.eta / hours)
        self.content -= supply * hours / self.eta
        self.supplied_kwh += supply * hours
        return net_kw - supply

    def charge(self, net_kw: float, hours: float, target: float) -> float:
        """Grid exchange (kW) while charging from the grid up to ``target`` kWh.

        The house runs on the grid, surplus solar power is stored as usual.
        """
        if hours <= 0:
            return net_kw
        self.drain(hours)
        power = 0.0
        if self.content < target:
            power = min(self.max_charge, (target - self.content) / self.eta / hours)
        if net_kw < 0:
            room = max(0.0, (self.max_content - self.content) / self.eta / hours)
            power = max(power, min(-net_kw, self.max_charge, room))
        self.content += power * hours * self.eta
        return net_kw + power


class RuleBattery(SimpleBattery):
    """Fixed rule: the simple battery plus grid charging and holding in cheap periods."""

    def rule_step(self, net_kw: float, hours: float, rank: float, pv_kwh: float) -> float:
        """Grid exchange for a step whose price ranks ``rank`` (0 = cheapest) in its day."""
        if rank < RULE_CHARGE:
            return self.charge(net_kw, hours, self.max_content - pv_kwh * self.eta)
        return self.step(net_kw, hours, self.max_content if rank < RULE_HOLD else 0.0)


type Night = tuple[str, float]  # the night a step belongs to, hours of it that are cheaper


class TargetBattery(SimpleBattery):
    """Fixed target: charged to the same level every night, in the cheapest hours."""

    def __init__(self, params: BatteryParams, content: float, soc: float) -> None:
        """``soc``: state of charge (0..1) for the morning."""
        super().__init__(params, content)
        self.target = self.level(soc)
        # As long as an empty battery needs: what a timer would be set to.
        self.fill_hours = max(1.0, self.target / self.eta / self.max_charge)
        self.charged = ""  # the night in which charging has begun

    def night_step(self, net_kw: float, hours: float, night: Night | None) -> float:
        """Grid exchange for a step; ``night`` is None during the day."""
        if night is None:
            return self.step(net_kw, hours)
        name, cheaper = night
        if cheaper < self.fill_hours:
            self.charged = name
            if self.content < self.target:
                return self.charge(net_kw, hours, self.target)
        return self.step(net_kw, hours, self.target if name == self.charged else 0.0)


class AdviceBattery(SimpleBattery):
    """A battery that follows the recommendations."""

    def follow(self, net_kw: float, advice: Advice) -> float:
        """Grid exchange while one recommendation is valid."""
        if advice.action is Action.CHARGE:
            return self.charge(net_kw, advice.hours, self.level(advice.target))
        if advice.action is Action.FEED_IN and net_kw < 0:
            self.drain(advice.hours)
            return net_kw
        return self.step(
            net_kw, advice.hours, self.max_content if advice.action is Action.HOLD else 0.0
        )

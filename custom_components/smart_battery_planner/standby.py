"""Measure a battery's standby consumption (its own and the inverter's).

Devices such as power stations and micro inverters draw a few watts from the
battery around the clock. That loss depends on time, not on the energy cycled,
so it must not end up in the round-trip efficiency (the plan would then treat
every charged kWh as more expensive than it is).

While the battery is idle - no charging, no output, no PV - every drop of the
state of charge is standby consumption:

    standby power = state-of-charge drop (kWh) / idle hours

The state of charge moves in 1 % steps; over many idle hours the steps average
out. Older hours count less (the totals are halved once they reach a week), so
the value follows seasons and firmware changes.

Pure Python, serializable to a small JSON dict.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any

IDLE_W = 15.0  # below this, charging, output and PV count as "off"
MAX_STEP_HOURS = 0.5  # longer gaps between updates are not counted
MIN_HOURS = 12.0  # idle hours needed for a value
MIN_DROP_STEPS = 3  # and at least this many 1 % steps of the state of charge
HALVE_AFTER_HOURS = 168.0  # halve the totals after a week of idle time
MAX_STANDBY_W = 150.0  # larger values are not plausible as standby
# Near empty the device may switch off, near full a charger may top up.
SOC_LOW = 0.01
SOC_HIGH = 0.99


def holding_loss(watts: float, hours: float, capacity_kwh: float, value: float) -> dict[str, float]:
    """What a battery loses while it holds: kWh, share of its capacity (%) and money.

    ``value``: worth of a kWh in the battery - what it saves when it is supplied later.
    """
    kwh = watts / 1000 * hours
    return {
        "kwh": round(kwh, 3),
        "percent": round(kwh / capacity_kwh * 100, 1) if capacity_kwh > 0 else 0.0,
        "cost": round(kwh * max(0.0, value), 4),
    }


@dataclass(slots=True)
class StandbyMeter:
    """Idle hours and the state-of-charge drop measured in them."""

    hours: float = 0.0
    drop_kwh: float = 0.0
    capacity_kwh: float = 0.0
    last_time: float | None = None  # UTC timestamp of the previous idle update
    last_soc: float | None = None  # 0..1, lowest state of charge seen in this idle window

    @property
    def watts(self) -> float | None:
        """Measured standby power (W), once there are enough idle hours."""
        if self.hours < MIN_HOURS or self.capacity_kwh <= 0:
            return None
        if self.drop_kwh < MIN_DROP_STEPS * self.capacity_kwh / 100:
            return None
        return min(MAX_STANDBY_W, self.drop_kwh / self.hours * 1000)

    @property
    def progress(self) -> float:
        """Share of the idle hours needed for a first value (0..1)."""
        return round(min(1.0, self.hours / MIN_HOURS), 2)

    def update(
        self,
        now: float,
        soc: float | None,
        capacity_kwh: float,
        *,
        charge_w: float | None,
        output_w: float | None,
        pv_w: float | None,
    ) -> None:
        """Feed one reading; ``soc`` only from a real sensor (not estimated)."""
        idle = (
            soc is not None
            and SOC_LOW < soc < SOC_HIGH
            and all(v is not None and v < IDLE_W for v in (charge_w, output_w, pv_w))
        )
        if not idle or soc is None:
            self.last_time = self.last_soc = None
            return
        self.capacity_kwh = capacity_kwh
        if self.last_time is None or self.last_soc is None:
            self.last_time, self.last_soc = now, soc
            return
        step = (now - self.last_time) / 3600
        if step <= 0:
            return
        if step > MAX_STEP_HOURS or soc > self.last_soc + 0.005:
            # A gap or a rise (e.g. unmeasured charging): start a new window.
            self.last_time, self.last_soc = now, soc
            return
        self.hours += step
        if soc < self.last_soc:
            self.drop_kwh += (self.last_soc - soc) * capacity_kwh
            self.last_soc = soc
        self.last_time = now
        if self.hours >= HALVE_AFTER_HOURS:
            self.hours /= 2
            self.drop_kwh /= 2

    def as_dict(self) -> dict[str, Any]:
        """Serialize."""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any] | None) -> StandbyMeter:
        """Deserialize, tolerating missing or unknown keys."""
        if not data:
            return cls()
        known = {k: data[k] for k in ("hours", "drop_kwh", "capacity_kwh") if k in data}
        return cls(**{k: float(v) for k, v in known.items()})

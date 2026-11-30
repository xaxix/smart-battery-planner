"""Estimate the state of charge from an energy balance while the sensor is offline.

Cloud connected batteries regularly lose their connection for hours. Locally
measured power sensors (smart plugs, inverter output, PV) usually keep
working, so the state of charge can be carried forward:

    battery power = AC charging * eta
                  + (PV - inverter output) * eta        if PV exceeds the output
                  - (inverter output - PV) / eta         otherwise

Pure Python; the coordinator feeds power samples and resets the estimate as
soon as a real reading is available again.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta


@dataclass(slots=True)
class _Sample:
    when: datetime
    ac_charge_w: float
    output_w: float
    pv_w: float


class SocEstimator:
    """Carry the state of charge forward between real readings."""

    def __init__(self, capacity_kwh: float, efficiency: float, max_age: timedelta) -> None:
        """Initialize with usable capacity, round-trip efficiency (0..1) and max age."""
        self.capacity_kwh = capacity_kwh
        self.eta = max(0.3, min(1.0, efficiency)) ** 0.5
        self.max_age = max_age
        self._soc: float | None = None  # 0..1
        self._anchor_time: datetime | None = None
        self._last: _Sample | None = None

    def reset(self, soc: float, when: datetime) -> None:
        """A real reading: start a new estimate from here."""
        self._soc = soc
        self._anchor_time = when
        if self._last is not None:
            self._last.when = when

    def sample(self, when: datetime, ac_charge_w: float, output_w: float, pv_w: float) -> None:
        """Integrate the energy since the previous sample (left Riemann sum)."""
        if self._last is not None and self._soc is not None and when > self._last.when:
            hours = (when - self._last.when).total_seconds() / 3600
            # Long gaps without samples are not integrated (no reliable data).
            if hours <= 1:
                self._soc = self._integrate(self._soc, self._last, hours)
        self._last = _Sample(when, max(0.0, ac_charge_w), max(0.0, output_w), max(0.0, pv_w))

    def _integrate(self, soc: float, s: _Sample, hours: float) -> float:
        if self.capacity_kwh <= 0:
            return soc
        net_dc = s.pv_w - s.output_w
        battery_w = s.ac_charge_w * self.eta
        battery_w += net_dc * self.eta if net_dc > 0 else net_dc / self.eta
        soc += battery_w / 1000 * hours / self.capacity_kwh
        return max(0.0, min(1.0, soc))

    def estimate(self, now: datetime) -> float | None:
        """Current estimate (0..1) or None if there is no recent anchor."""
        if self._soc is None or self._anchor_time is None:
            return None
        if now - self._anchor_time > self.max_age:
            return None
        if self._last is not None and now > self._last.when:
            hours = (now - self._last.when).total_seconds() / 3600
            if hours <= 1:
                return self._integrate(self._soc, self._last, hours)
        return self._soc

    @property
    def anchor_time(self) -> datetime | None:
        """Time of the last real reading."""
        return self._anchor_time

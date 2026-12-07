"""Measure the battery's AC energy from smart plugs and the inverter output.

The battery's own energy counters are often unsuitable for the round-trip
efficiency: cloud devices may report them rarely (or not at all), and they count
on the DC side. Smart plugs in front of the charger and behind the inverter
measure what matters for planning - energy from the socket in, energy into the
house out - and they report live.

    energy in  = AC charging power (plug in front of the charger)
    energy out = inverter output - PV production (only the battery's share)
    PV         = PV production, to skip measurements PV would distort

Pure Python; the coordinator feeds power samples on every change and adds the
returned energy to the persisted totals.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

# Gaps without samples longer than this are not integrated (no reliable data).
MAX_GAP_HOURS = 1.0


@dataclass(slots=True, frozen=True)
class _Sample:
    when: datetime
    charge_w: float
    output_w: float
    pv_w: float


class AcMeter:
    """Integrate AC charging, battery output and PV power (left Riemann sum)."""

    def __init__(self) -> None:
        """Start without a previous sample."""
        self._last: _Sample | None = None

    def sample(
        self, when: datetime, charge_w: float, output_w: float, pv_w: float
    ) -> tuple[float, float, float]:
        """Energy (kWh) in, out and PV since the previous sample; then remember this one."""
        last = self._last
        self._last = _Sample(when, max(0.0, charge_w), max(0.0, output_w), max(0.0, pv_w))
        if last is None or when <= last.when:
            return 0.0, 0.0, 0.0
        hours = (when - last.when).total_seconds() / 3600
        if hours > MAX_GAP_HOURS:
            return 0.0, 0.0, 0.0
        battery_out_w = max(0.0, last.output_w - last.pv_w)
        return (
            last.charge_w / 1000 * hours,
            battery_out_w / 1000 * hours,
            last.pv_w / 1000 * hours,
        )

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
# The origin of charged energy counts if at least this share of it was measured.
MIN_MEASURED_SHARE = 0.5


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


class ChargeOrigin:
    """How much of the charging the grid supplied (left Riemann sum).

    Without the battery the house would have used the PV energy first and only
    exported the rest. So charging costs the feed-in price only as far as it uses
    up a surplus; as long as the house imports, it costs the import price.
    """

    def __init__(self) -> None:
        """Start without a previous sample."""
        self._last: tuple[datetime, float, float] | None = None
        self.charged_kwh = 0.0
        self.import_kwh = 0.0

    def sample(self, when: datetime, charge_w: float | None, grid_w: float | None) -> None:
        """Add the energy since the previous sample; ``grid_w``: export is negative."""
        last = self._last
        self._last = None
        if charge_w is not None and grid_w is not None:
            charge_w = max(0.0, charge_w)
            self._last = (when, charge_w, min(charge_w, max(0.0, grid_w)))
        if last is None:
            return
        hours = (when - last[0]).total_seconds() / 3600
        if 0 < hours <= MAX_GAP_HOURS:
            self.charged_kwh += last[1] / 1000 * hours
            self.import_kwh += last[2] / 1000 * hours

    def drain(self) -> tuple[float, float]:
        """Measured energy (from grid, from PV) while the battery's counter is missing."""
        charged, imported = self.charged_kwh, self.import_kwh
        self.charged_kwh = self.import_kwh = 0.0
        return imported, charged - imported

    def take(self, counted_kwh: float) -> float | None:
        """Imported share (0..1) of what the battery's counter added; then start over.

        None if too little of it was measured, e.g. after a restart.
        """
        charged, imported = self.charged_kwh, self.import_kwh
        self.charged_kwh = self.import_kwh = 0.0
        if charged <= 0 or charged < counted_kwh * MIN_MEASURED_SHARE:
            return None
        return imported / charged

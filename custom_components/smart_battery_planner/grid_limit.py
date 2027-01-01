"""Slow down grid charging so the home does not draw more than allowed.

The home without the battery is what the grid meter shows, minus what the battery
charges, plus what it supplies right now (that ends when it charges). What is left
up to the limit may be used for charging - in total and, on request, on the phase
the battery is connected to.

Slowing down is immediate, speeding up waits: readings of meter and plug do not
arrive at the same moment, and a peak that has just passed may come back. So the
charging power neither swings nor does a switch click on and off around the limit.

Pure Python.
"""

from __future__ import annotations

from collections import deque
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import StrEnum
import math
from typing import Any, Final

from .const import (
    CONF_BATTERY_PHASE,
    CONF_MAX_GRID_IMPORT,
    CONF_MAX_PHASE_IMPORT,
    CONF_PHASE_POWER,
    BatteryPhase,
)

MARGIN_W: Final = 100.0  # kept free below the limit
STEP_W: Final = 100.0  # smaller increases are not worth a command
MIN_CHARGE_W: Final = 100.0  # below this the battery pauses
FASTER_AFTER = timedelta(seconds=60)  # room must be free this long before charging speeds up
RESUME_AFTER = timedelta(minutes=5)  # ... and this long before it starts again after a pause
METER_GRACE = timedelta(minutes=2)  # a reading may be missing this long
SINGLE_PHASES: Final = (BatteryPhase.L1, BatteryPhase.L2, BatteryPhase.L3)


@dataclass(slots=True, frozen=True)
class Limits:
    """What the home may draw from the grid (W); None: no limit."""

    total_w: float | None = None
    phase_w: float | None = None
    phase: BatteryPhase = BatteryPhase.UNKNOWN

    @property
    def active(self) -> bool:
        """At least one limit is set."""
        return self.total_w is not None or self.phase_w is not None

    def most_w(self) -> float:
        """Highest power the battery could ever charge with."""
        phases = 3 if self.phase is BatteryPhase.ALL else 1
        most = math.inf if self.phase_w is None else phases * self.phase_w
        return min(most, math.inf if self.total_w is None else self.total_w)


def limits_from(options: Mapping[str, Any]) -> Limits:
    """Limits of the settings; a phase limit needs the sensors of the phases."""

    def watts(key: str) -> float | None:
        value = float(options.get(key) or 0) * 1000
        return value if value > 0 else None

    return Limits(
        total_w=watts(CONF_MAX_GRID_IMPORT),
        phase_w=watts(CONF_MAX_PHASE_IMPORT) if options.get(CONF_PHASE_POWER) else None,
        phase=BatteryPhase(options.get(CONF_BATTERY_PHASE) or BatteryPhase.UNKNOWN),
    )


@dataclass(slots=True, frozen=True)
class Reading:
    """Measured powers (W): grid import positive, battery on its AC side."""

    grid: float | None
    phases: Sequence[float | None] = ()
    charging: float = 0.0
    supplying: float = 0.0  # ends as soon as the battery charges

    def without_battery(self, value: float, share: float = 1.0) -> float:
        """A grid power as it were with an idle battery."""
        return value + (self.supplying - self.charging) * share


def allowed_w(limits: Limits, reading: Reading) -> float | None:
    """Power the battery may charge with; None when a needed reading is missing."""
    allowed = math.inf
    if limits.total_w is not None:
        if reading.grid is None:
            return None
        allowed = limits.total_w - reading.without_battery(reading.grid)
    if limits.phase_w is None:
        return allowed
    values = _phases(limits, reading)
    if values is None:
        return None
    if limits.phase is BatteryPhase.ALL:
        room = min(limits.phase_w - reading.without_battery(value, 1 / 3) for value in values)
        return min(allowed, 3 * room)
    # Phase not known: the strictest of the three is on the safe side.
    return min(allowed, *(limits.phase_w - reading.without_battery(value) for value in values))


def free_w(
    limits: Limits, reading: Reading, yielding: float = 0.0
) -> tuple[float | None, tuple[float | None, ...]]:
    """Power other devices may still draw below the limit: whole home, each phase.

    ``yielding`` is what the battery charges with and gives up for them. On a phase it
    only counts if the battery is known to charge there. Negative: too much by that
    amount; None: no limit, or a reading is missing.
    """

    def free(limit: float | None, value: float | None, share: float) -> float | None:
        if limit is None or value is None:
            return None
        return limit - value + yielding * share

    return free(limits.total_w, reading.grid, 1.0), tuple(
        free(limits.phase_w, value, _share_on(limits.phase, phase))
        for phase, value in zip(SINGLE_PHASES, reading.phases, strict=False)
    )


def _share_on(battery: BatteryPhase, phase: BatteryPhase) -> float:
    """Part of the charging power that is certainly on this phase."""
    if battery is BatteryPhase.ALL:
        return 1 / 3
    return 1.0 if battery is phase else 0.0


def _phases(limits: Limits, reading: Reading) -> list[float] | None:
    """The phases the battery may load; None when one of them has no value."""
    values = list(reading.phases)
    if limits.phase in SINGLE_PHASES:
        index = SINGLE_PHASES.index(limits.phase)
        values = values[index : index + 1]
    known = [value for value in values if value is not None]
    return known if known and len(known) == len(values) else None


def exceeded(limits: Limits, reading: Reading) -> bool:
    """The home draws more than allowed right now."""
    if limits.total_w is not None and (reading.grid or 0.0) > limits.total_w:
        return True
    if limits.phase_w is None:
        return False
    return any(value > limits.phase_w for value in _phases(limits, reading) or [])


class LimitState(StrEnum):
    """What the limit does to charging that is wanted right now."""

    FREE = "free"
    SLOWED = "slowed"
    PAUSED = "paused"
    NO_VALUE = "no_value"


@dataclass(slots=True, frozen=True)
class Wanted:
    """What the plan wants, and what the battery can do."""

    power: float
    adjustable: bool  # otherwise it charges with its full power or not at all
    minimum: float = MIN_CHARGE_W

    @property
    def least(self) -> float:
        """Below this charging pauses."""
        return min(self.power, max(self.minimum, MIN_CHARGE_W)) if self.adjustable else self.power


@dataclass(slots=True)
class GridLimiter:
    """The charging power allowed right now, from one reading to the next."""

    limits: Limits
    share: float = 1.0  # several batteries: take only a part of what becomes free
    power: float | None = None  # None: not charging, 0: paused
    state: LimitState = LimitState.FREE
    _known: datetime | None = None
    _samples: deque[tuple[datetime, float]] = field(default_factory=deque)

    def reset(self) -> None:
        """Nothing is to be charged."""
        self.power = None
        self.state = LimitState.FREE
        self._samples.clear()

    def update(self, now: datetime, reading: Reading, wanted: Wanted) -> float:
        """Power to charge with now (W); 0 means pause."""
        allowed = allowed_w(self.limits, reading)
        if allowed is None:
            return self._without_reading(now)
        self._known = now
        self._note(now, allowed)
        if self.power is None:
            self.power = self._fitting((allowed - MARGIN_W) * self.share, wanted)
        elif self.power and exceeded(self.limits, reading):
            self.power = self._fitting(min(self.power, allowed - MARGIN_W), wanted)
        else:
            self._faster(now, wanted)
        self.power = min(self.power, wanted.power)
        full = self.power >= wanted.power
        self.state = LimitState.FREE if full else LimitState.SLOWED
        if not self.power:
            self.state = LimitState.PAUSED
        return self.power

    def _without_reading(self, now: datetime) -> float:
        """Go on for a moment, then pause: nobody knows how much is free."""
        if self.power and self._known is not None and now - self._known <= METER_GRACE:
            return self.power
        self.power = 0.0
        self.state = LimitState.NO_VALUE
        self._note(now, -math.inf)
        return self.power

    def _faster(self, now: datetime, wanted: Wanted) -> None:
        """Speed up or start again once the room has been free for a while."""
        paused = not self.power
        room = self._steady(now, RESUME_AFTER if paused else FASTER_AFTER) - MARGIN_W
        current = self.power or 0.0
        power = self._fitting(current + (room - current) * self.share, wanted)
        if paused or power >= wanted.power or power - current >= STEP_W:
            self.power = max(power, current)

    @staticmethod
    def _fitting(room: float, wanted: Wanted) -> float:
        """The wanted power as far as there is room, or 0."""
        return min(room, wanted.power) if room >= wanted.least else 0.0

    def _note(self, now: datetime, allowed: float) -> None:
        self._samples.append((now, allowed))
        # The last reading before the longest window still counts at its beginning.
        while len(self._samples) > 1 and self._samples[1][0] <= now - RESUME_AFTER:
            self._samples.popleft()

    def _steady(self, now: datetime, window: timedelta) -> float:
        """The least that has been free during the window."""
        begin = now - window
        least = math.inf
        for when, allowed in reversed(self._samples):
            least = min(least, allowed)
            if when <= begin:
                break
        return least

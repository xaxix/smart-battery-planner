"""Wake up a battery that dropped off the network after running empty.

Some devices (e.g. EcoFlow power stations) switch off their WLAN when the
battery is completely empty and only come back after AC power is applied.
A short pulse on the grid charging switch does exactly that - but only makes
sense when the battery was nearly empty, no values arrive any more, and the
battery is actually needed: the plan wants to charge or discharge soon, or no
state of charge is known at all (without it nothing is planned or charged).
An empty battery that is simply waiting overnight is left alone.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta

NEEDED_WITHIN = timedelta(minutes=30)
MIN_WAKE_KWH = 0.01  # planned battery energy in a slot that counts as "needed"  # wake shortly before the battery is used
WAIT = timedelta(minutes=10)  # no values for this long before the first pulse
RETRY = timedelta(minutes=30)
MAX_ATTEMPTS = 3  # per outage
EMPTY_MARGIN = 0.05  # last known SoC at most min SoC + 5 %


@dataclass(slots=True)
class WakeMonitor:
    """Decides when a wake-up pulse is due; pure logic, no I/O."""

    lost_since: datetime | None = None
    attempts: int = 0
    last_attempt: datetime | None = None
    result: str | None = None  # "woke" | "failed" after an outage with pulses

    @property
    def failed(self) -> bool:
        """All attempts of this outage used up without success."""
        return self.lost_since is not None and self.attempts >= MAX_ATTEMPTS

    def update(
        self,
        now: datetime,
        online: bool,
        last_soc: float | None,
        min_soc: float,
        needed: bool,
    ) -> bool:
        """Feed the current state; True when a pulse should be sent now."""
        if online:
            if self.attempts:
                self.result = "woke"
            self.lost_since = None
            self.attempts = 0
            return False
        if self.lost_since is None:
            self.lost_since = now
        if not needed:
            return False  # nothing planned for the battery: let it sleep
        if last_soc is not None and last_soc > min_soc + EMPTY_MARGIN:
            return False  # not empty: probably a cloud outage, a pulse would not help
        if now - self.lost_since < WAIT or self.attempts >= MAX_ATTEMPTS:
            if self.attempts >= MAX_ATTEMPTS:
                self.result = "failed"
            return False
        if self.last_attempt is not None and now - self.last_attempt < RETRY:
            return False
        self.attempts += 1
        self.last_attempt = now
        return True

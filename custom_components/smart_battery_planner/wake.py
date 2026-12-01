"""Wake up a battery that dropped off the network.

Some devices (e.g. EcoFlow power stations) switch off their WLAN when the
battery is completely empty and only come back after AC power is applied.
A short pulse on the grid charging switch does exactly that. It is only sent
when the integration has no real state of charge at all - after a restart no
value arrived yet, or not even the estimate is left - because then the plan
runs on the assumption "empty" and a real value makes it right again.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta

WAIT = timedelta(minutes=10)  # without a real value for this long before the first pulse
RETRY = timedelta(minutes=30)
MAX_ATTEMPTS = 3  # per outage


@dataclass(slots=True)
class WakeMonitor:
    """Decides when a wake-up pulse is due; pure logic, no I/O."""

    missing_since: datetime | None = None
    attempts: int = 0
    last_attempt: datetime | None = None
    result: str | None = None  # "woke" | "failed" after pulses

    @property
    def failed(self) -> bool:
        """All attempts of this outage used up without success."""
        return self.missing_since is not None and self.attempts >= MAX_ATTEMPTS

    def update(self, now: datetime, missing: bool) -> bool:
        """Feed whether a real state of charge is missing; True when a pulse is due."""
        if not missing:
            if self.attempts:
                self.result = "woke"
            self.missing_since = None
            self.attempts = 0
            return False
        if self.missing_since is None:
            self.missing_since = now
        if self.attempts >= MAX_ATTEMPTS:
            self.result = "failed"
            return False
        if now - self.missing_since < WAIT:
            return False
        if self.last_attempt is not None and now - self.last_attempt < RETRY:
            return False
        self.attempts += 1
        self.last_attempt = now
        return True

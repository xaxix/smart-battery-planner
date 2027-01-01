"""Recommendations as they were made, for the mode "Recommend only".

The balance replays them with the measured consumption and prices to tell what the
battery would have saved had it followed them. They are written down the moment they are
made: nothing that happened later can improve them.

Pure Python, no Home Assistant imports.
"""

from __future__ import annotations

from bisect import bisect_right
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Final

from .const import Action

DAY: Final = 86400
KEEP: Final = 62 * DAY  # longer than any month is computed again
OFF: Final = ""  # from here on the planner controlled the battery itself
TARGET_STEP: Final = 0.05  # the charging target moves a little with every new plan


@dataclass(slots=True, frozen=True)
class Advice:
    """What was recommended for a while."""

    hours: float
    action: Action
    target: float = 1.0  # state of charge (0..1) to charge to


@dataclass(slots=True)
class AdviceLog:
    """Recommendations from oldest to newest, one entry per change."""

    entries: list[tuple[int, str, float]] = field(default_factory=list)
    months: dict[str, dict[str, float]] = field(default_factory=dict)  # results of the balance

    def note(self, now: float, action: Action | None, target: float = 1.0) -> bool:
        """Write down a new recommendation (None: none is given any more)."""
        code = OFF if action is None else action.value
        goal = round(round(target / TARGET_STEP) * TARGET_STEP, 2)
        goal = min(1.0, goal) if action is Action.CHARGE else 1.0
        if self.entries[-1][1:] == (code, goal) if self.entries else code == OFF:
            return False
        self.entries.append((int(now), code, goal))
        # The entry before the limit still tells what was valid at the limit.
        first = bisect_right(self.entries, now - KEEP, key=lambda e: e[0]) - 1
        del self.entries[: max(0, first)]
        return True

    def spans(self, start: float, hours: float) -> list[Advice] | None:
        """What was recommended during a period; None if not all of it was covered."""
        end = start + hours * 3600
        index = bisect_right(self.entries, start, key=lambda e: e[0]) - 1
        if index < 0:
            return None
        found = []
        for position in range(index, len(self.entries)):
            begin, code, target = self.entries[position]
            if begin >= end:
                break
            if code == OFF:
                return None
            following = self.entries[position + 1 : position + 2]
            until = min(end, following[0][0]) if following else end
            found.append(Advice((until - max(start, begin)) / 3600, Action(code), target))
        return found

    def merge(self, rows: Sequence[dict[str, Any]]) -> None:
        """Keep the results per month; a computation with fewer recommendations loses."""
        for row in rows:
            fresh, kept = row.get("advice"), self.months.get(row["month"])
            if fresh and (not kept or fresh["hours"] >= kept["hours"]):
                self.months[row["month"]] = fresh
            elif kept:
                row["advice"] = kept

    def as_dict(self) -> dict[str, Any] | None:
        """State to store; None if nothing was ever recommended."""
        if not self.entries:
            return None
        return {"entries": [list(entry) for entry in self.entries], "months": self.months}

    def load(self, stored: Any) -> None:
        """Restore; anything unreadable is left out."""
        if not isinstance(stored, Mapping):
            return
        known = {OFF, *(action.value for action in Action)}
        try:
            entries = [(int(t), str(code), float(soc)) for t, code, soc in stored["entries"]]
            months = {
                str(m): {k: float(v) for k, v in r.items()} for m, r in stored["months"].items()
            }
        except (KeyError, TypeError, ValueError, AttributeError):
            return
        self.entries = [entry for entry in entries if entry[1] in known]
        self.months = months

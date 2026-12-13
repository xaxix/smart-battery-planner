"""Long absence: plan with the base load instead of the learned consumption.

Short absences (shopping, a walk) belong to everyday life - the washing machine
may run then - so only a *long* absence counts:

- a state chosen by the user, e.g. "lange Abwesenheit" of an input_select, or
- otherwise "away" for at least a minimum duration (persons, groups, the home
  zone, presence sensors, a "vacation" switch).

A long absence is assumed to last over the whole plan, or until the time of an
optional "return" helper (input_datetime or timestamp sensor).

Pure functions apart from reading states; the recorder history is used to leave
long absences out of the learned consumption.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

from homeassistant.const import STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.util import dt as dt_util

from .const import CONF_AWAY_HOURS, CONF_AWAY_STATES, CONF_PRESENCE_ENTITY

DEFAULT_AWAY_HOURS = 24.0
# Binary sensors that report presence: "off" means nobody is there.
PRESENCE_CLASSES = frozenset({"occupancy", "presence", "motion"})
UNKNOWN = frozenset({STATE_UNKNOWN, STATE_UNAVAILABLE, ""})


@dataclass(slots=True, frozen=True)
class PresenceConfig:
    """What counts as a long absence."""

    entity_id: str
    away_states: frozenset[str]  # lower case; empty: use the domain's meaning
    min_hours: float

    @property
    def state_based(self) -> bool:
        """The user named the states of a long absence (no minimum duration)."""
        return bool(self.away_states)


def presence_config(options: Mapping[str, Any]) -> PresenceConfig | None:
    """What counts as a long absence (None without a presence entity)."""
    entity_id = options.get(CONF_PRESENCE_ENTITY)
    if not entity_id:
        return None
    hours = options.get(CONF_AWAY_HOURS)
    return PresenceConfig(
        entity_id=str(entity_id),
        away_states=parse_states(options.get(CONF_AWAY_STATES)),
        min_hours=DEFAULT_AWAY_HOURS if hours in (None, "") else float(hours),
    )


def parse_states(text: Any) -> frozenset[str]:
    """'lange Abwesenheit, Urlaub' -> {'lange abwesenheit', 'urlaub'}."""
    if not text:
        return frozenset()
    items = text if isinstance(text, list) else str(text).split(",")
    return frozenset(s.strip().lower() for s in items if str(s).strip())


def is_away(state: str, entity_id: str, device_class: str | None, cfg: PresenceConfig) -> bool:
    """Whether one state means "away" (long absence states, or nobody at home)."""
    if state in UNKNOWN:
        return False  # missing data never counts as absence
    if cfg.state_based:
        return state.lower() in cfg.away_states
    domain = entity_id.split(".", 1)[0]
    if domain in ("person", "device_tracker", "group"):
        return state not in ("home", "on")
    if domain == "zone":
        return state == "0"
    if domain == "binary_sensor" and device_class in PRESENCE_CLASSES:
        return state == "off"
    if domain in ("binary_sensor", "input_boolean", "switch"):
        return state == "on"
    return False


def long_away(away: bool, since: datetime, now: datetime, cfg: PresenceConfig) -> bool:
    """A long absence: a chosen state right away, otherwise after the minimum duration."""
    if not away:
        return False
    return cfg.state_based or now - since >= timedelta(hours=cfg.min_hours)


def return_time(state: str | None, now: datetime) -> datetime | None:
    """Return time from an input_datetime ('2026-12-20 18:00:00') or a timestamp sensor."""
    if not state or state in UNKNOWN:
        return None
    when = dt_util.parse_datetime(state)
    if when is None:
        return None
    if when.tzinfo is None:
        when = when.replace(tzinfo=dt_util.get_default_time_zone())
    return when if when > now else None


def long_absences(
    states: Sequence[tuple[datetime, str]],
    entity_id: str,
    device_class: str | None,
    cfg: PresenceConfig,
    end: datetime,
) -> list[tuple[datetime, datetime]]:
    """Periods of long absence from a state history (time, state), oldest first."""
    periods: list[tuple[datetime, datetime]] = []
    for i, (start, state) in enumerate(states):
        until = states[i + 1][0] if i + 1 < len(states) else end
        if not is_away(state, entity_id, device_class, cfg):
            continue
        begin = start if cfg.state_based else start + timedelta(hours=cfg.min_hours)
        if begin < until:
            periods.append((begin, until))
    return periods


def hours_in(periods: Iterable[tuple[datetime, datetime]]) -> set[float]:
    """Start timestamps of the whole hours that overlap the periods."""
    hours: set[float] = set()
    for begin, until in periods:
        hour = begin.replace(minute=0, second=0, microsecond=0)
        while hour < until:
            hours.add(hour.timestamp())
            hour += timedelta(hours=1)
    return hours

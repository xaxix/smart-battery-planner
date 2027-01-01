"""Household appliances: learned consumption, planned and current runs.

An appliance (washing machine, dryer, dishwasher) is a config subentry with its
status entity and, where available, entities for program, energy and remaining
time. While it runs, its energy sensor and the clock are followed; afterwards
energy and duration are kept per program. The best start time and the battery
plan use these values, or the configured ones before the first run.

The integration never starts an appliance itself - how that is done differs per
manufacturer and belongs into automations. A delayed start that was set on the
appliance or in its app is recognized and counted in the battery plan.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from statistics import median
from typing import Any

from homeassistant.config_entries import ConfigEntry, ConfigSubentry
from homeassistant.const import STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import (
    CALLBACK_TYPE,
    Event,
    EventStateChangedData,
    HomeAssistant,
    State,
    callback,
)
from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.helpers.event import async_track_state_change_event
from homeassistant.util import dt as dt_util

from .appliance_profiles import (
    OFFLINE_STATES,
    PROFILES,
    RUNNING_STATES,
    ApplianceProfile,
    appliance_type,
)
from .const import (
    CONF_APPLIANCE_DEVICE,
    CONF_APPLIANCE_ENERGY,
    CONF_APPLIANCE_FOLLOW_UP,
    CONF_APPLIANCE_KWH,
    CONF_APPLIANCE_MINUTES,
    CONF_APPLIANCE_PROGRAM,
    CONF_APPLIANCE_REMAINING,
    CONF_APPLIANCE_STATUS,
    DEFAULT_APPLIANCE_KWH,
    DEFAULT_APPLIANCE_MINUTES,
    SUBENTRY_APPLIANCE,
)
from .planner import ApplianceRun
from .sources import HourlyAverage, PartSource

RUNS_KEPT = 5  # per program; the median of them is used
PROGRAMS_KEPT = 30
UNKNOWN_PROGRAM = ""  # runs without a known program
NO_PROGRAM = frozenset({"no_program", "none", STATE_UNKNOWN, STATE_UNAVAILABLE, ""})
MIN_RUN_MINUTES = 5.0  # shorter: opened, cancelled or a glitch
MAX_RUN_MINUTES = 720.0
MIN_RUN_KWH = 0.02
MAX_RUN_GAP = timedelta(minutes=10)  # not seen that long (restart), its end is still known well
MAX_RUN_KWH = 15.0
MIN_REST = timedelta(minutes=5)  # a run that takes longer than expected goes on this long
START_GRACE = timedelta(minutes=30)  # a planned run that did not start by then is dropped
FOLLOW_UP_GRACE = timedelta(hours=2)  # so long the next appliance is expected to start
DELAY_JITTER = timedelta(minutes=3)  # the reported start wanders by a minute or so
USUAL_PAUSE = timedelta(hours=24)  # so long a known run replaces the usual consumption
LOG_KEPT = 60  # finished runs shown in the history table
ENERGY_FACTORS = {"Wh": 0.001, "kWh": 1.0, "MWh": 1000.0}


def _parse(value: Any) -> datetime | None:
    return dt_util.parse_datetime(str(value)) if value else None


def _duration(state: State) -> timedelta | None:
    """Value of an entity that counts time."""
    unit = str(state.attributes.get("unit_of_measurement"))
    seconds = {"s": 1, "min": 60, "h": 3600}.get(unit)
    try:
        return timedelta(seconds=float(state.state) * seconds) if seconds else None
    except ValueError:
        return None


@dataclass(slots=True, frozen=True)
class Estimate:
    """Expected energy and duration of a run, and where the energy comes from."""

    energy_kwh: float
    minutes: float
    source: str  # learned | learned_other | configured


@dataclass(slots=True)
class CurrentRun:
    """A running program: start, program and energy measured so far."""

    start: datetime
    program: str
    energy_kwh: float = 0.0
    last_value: float | None = None
    confirmed: bool = True  # False after a restart until the appliance is seen running
    seen: datetime | None = None  # last time the appliance was seen running

    def add_reading(self, value: float) -> None:
        """Count the increase; a falling counter has been reset by the appliance."""
        if self.last_value is not None:
            self.energy_kwh += value - self.last_value if value >= self.last_value else value
        self.last_value = value

    def as_dict(self) -> dict[str, Any]:
        """Serialize."""
        return {
            "start": self.start.isoformat(),
            "program": self.program,
            "kwh": round(self.energy_kwh, 3),
            "last": self.last_value,
            "seen": self.seen.isoformat() if self.seen else None,
        }

    @classmethod
    def from_dict(cls, data: Any) -> CurrentRun | None:
        """Restore a run that was under way at the restart."""
        if not isinstance(data, dict) or (start := _parse(data.get("start"))) is None:
            return None
        return cls(
            start,
            str(data.get("program", "")),
            float(data.get("kwh", 0)),
            data.get("last"),
            confirmed=False,
            seen=_parse(data.get("seen")),
        )

    def end(self, now: datetime) -> datetime | None:
        """When the run ended that is no longer running now; None: too uncertain.

        Ended while Home Assistant was down: somewhere in that time, if it was short.
        """
        if self.confirmed:
            return now
        if self.seen is None or not timedelta(0) <= now - self.seen <= MAX_RUN_GAP:
            return None
        return self.seen + (now - self.seen) / 2


@dataclass(slots=True)
class Learned:
    """Energy (kWh, None: not measured) and minutes of the last runs per program."""

    runs: dict[str, list[tuple[float | None, float]]] = field(default_factory=dict)

    def add(self, program: str, energy_kwh: float | None, minutes: float) -> bool:
        """Keep a finished run if it is plausible."""
        if not MIN_RUN_MINUTES <= minutes <= MAX_RUN_MINUTES:
            return False
        if energy_kwh is not None and not MIN_RUN_KWH <= energy_kwh <= MAX_RUN_KWH:
            energy_kwh = None
        # Most recently used programs last, so the oldest one makes room.
        runs = self.runs.pop(program, [])
        self.runs[program] = [*runs, (energy_kwh, round(minutes, 1))][-RUNS_KEPT:]
        while len(self.runs) > PROGRAMS_KEPT:
            del self.runs[next(iter(self.runs))]
        return True

    def energy(self, program: str | None = None) -> float | None:
        """Typical energy of a program, or of all runs."""
        values = [kwh for kwh, _m in self._select(program) if kwh is not None]
        return median(values) if values else None

    def minutes(self, program: str | None = None) -> float | None:
        """Typical duration of a program, or of all runs."""
        values = [minutes for _kwh, minutes in self._select(program)]
        return median(values) if values else None

    def _select(self, program: str | None) -> list[tuple[float | None, float]]:
        if program is not None:
            return self.runs.get(program, [])
        return [run for runs in self.runs.values() for run in runs]

    def as_dict(self) -> dict[str, Any]:
        """Serialize."""
        return {program: [list(run) for run in runs] for program, runs in self.runs.items()}

    @classmethod
    def from_dict(cls, data: Any) -> Learned:
        """Restore; anything unreadable is dropped."""
        runs: dict[str, list[tuple[float | None, float]]] = {}
        for program, stored in (data if isinstance(data, dict) else {}).items():
            try:
                runs[str(program)] = [
                    (None if kwh is None else float(kwh), float(minutes)) for kwh, minutes in stored
                ]
            except (TypeError, ValueError):
                continue
        return cls(runs)


class Appliance:
    """One appliance: its entities, learned values, current and planned run."""

    def __init__(self, hass: HomeAssistant, subentry: ConfigSubentry) -> None:
        """Initialize from the config subentry."""
        self.hass = hass
        self.id = subentry.subentry_id
        self.name = subentry.title
        self.config: Mapping[str, Any] = subentry.data
        self.learned = Learned()
        self.log: list[dict[str, Any]] = []  # finished runs, oldest first
        self.current: CurrentRun | None = None
        self.planned: ApplianceRun | None = None  # reserved by the action best_start
        self.waiting = False  # a delayed start is set on the appliance
        self.reported: datetime | None = None  # its start, as the appliance tells it
        status = self.config.get(CONF_APPLIANCE_STATUS)
        registered = er.async_get(hass).async_get(status) if status else None
        self.integration = registered.platform if registered else None
        self._profile = PROFILES.get(
            self.integration or "", ApplianceProfile(status=(), running=RUNNING_STATES)
        )
        self._device_id = registered.device_id if registered else None
        self.type = self._type()
        self._start_entities = self._siblings(self._profile.start)
        self._finish_entities = self._siblings(self._profile.finish)

    def _type(self) -> str | None:
        """Washer, dryer or dishwasher: by its name here, else by its device."""
        device_id = self.config.get(CONF_APPLIANCE_DEVICE) or self._device_id
        device = dr.async_get(self.hass).async_get(device_id) if device_id else None
        known = (device.name_by_user, device.name, device.model) if device else ()
        return appliance_type((self.name, *known))

    def _siblings(self, translation_keys: tuple[str, ...]) -> list[str]:
        """Entities of the same device and integration, in the order of the translation keys."""
        if not translation_keys or self._device_id is None:
            return []
        found = {
            entry.translation_key: entry.entity_id
            for entry in er.async_entries_for_device(er.async_get(self.hass), self._device_id)
            if entry.platform == self.integration and entry.disabled_by is None
        }
        return [found[key] for key in translation_keys if key in found]

    # --- readings -----------------------------------------------------------------

    def _state(self, key: str) -> str | None:
        entity_id = self.config.get(key)
        state = self.hass.states.get(entity_id) if entity_id else None
        if state is None or state.state in (STATE_UNAVAILABLE, STATE_UNKNOWN):
            return None
        return state.state

    @property
    def entities(self) -> list[str]:
        """Entities followed for the runs."""
        keys = (CONF_APPLIANCE_STATUS, CONF_APPLIANCE_ENERGY, CONF_APPLIANCE_PROGRAM)
        selected = [self.config[key] for key in keys if self.config.get(key)]
        return [*selected, *self._start_entities, *self._finish_entities]

    @property
    def program(self) -> str | None:
        """The program selected on the appliance now."""
        value = self._state(CONF_APPLIANCE_PROGRAM)
        return None if value is None or value in NO_PROGRAM else value

    def _energy(self) -> float | None:
        entity_id = self.config.get(CONF_APPLIANCE_ENERGY)
        if (value := self._state(CONF_APPLIANCE_ENERGY)) is None or entity_id is None:
            return None
        state = self.hass.states.get(entity_id)
        unit = state.attributes.get("unit_of_measurement") if state else None
        try:
            return float(value) * ENERGY_FACTORS.get(str(unit), 1.0)
        except ValueError:
            return None

    def _remaining(self, now: datetime) -> timedelta | None:
        """Remaining time the appliance reports: a duration or the time it ends."""
        if (value := self._state(CONF_APPLIANCE_REMAINING)) is None:
            return None
        if (end := dt_util.parse_datetime(value)) is not None:
            return max(timedelta(0), dt_util.as_utc(end) - now)
        state = self.hass.states.get(self.config[CONF_APPLIANCE_REMAINING])
        return _duration(state) if state else None

    def _reported_time(self, entity_ids: list[str]) -> datetime | None:
        """The first of these entities that has a value."""
        times = (self._time_of(entity_id) for entity_id in entity_ids)
        return next((when for when in times if when is not None), None)

    def _time_of(self, entity_id: str) -> datetime | None:
        """A time, or the time left: counted from when the appliance said it."""
        state = self.hass.states.get(entity_id)
        if state is None or state.state in (STATE_UNAVAILABLE, STATE_UNKNOWN):
            return None
        if (when := dt_util.parse_datetime(state.state)) is not None:
            return dt_util.as_utc(when)
        left = _duration(state)
        return state.last_updated + left if left else None

    def _delayed_start(self) -> datetime | None:
        """When the delayed start set on the appliance begins."""
        if (start := self._reported_time(self._start_entities)) is not None:
            return start
        if (finish := self._reported_time(self._finish_entities)) is not None:
            return finish - timedelta(minutes=self.estimate().minutes)
        return None

    # --- runs ---------------------------------------------------------------------

    def observe(self, now: datetime) -> bool:
        """Follow the status; True when a run began, ended, was planned or cancelled."""
        status = self._state(CONF_APPLIANCE_STATUS)
        if status is None or status in OFFLINE_STATES:
            return False  # connection lost: neither started nor finished
        if status in self._profile.waiting:
            delay_changed = self._follow_delay(now)
        else:
            delay_changed, self.waiting, self.reported = self.waiting, False, None
            if delay_changed:
                self.planned = None  # started, or cancelled on the appliance
        return self._follow_run(status in self._profile.running, now) or delay_changed

    def _follow_delay(self, now: datetime) -> bool:
        """Read the delayed start; True when it is new or was moved."""
        changed, self.waiting = not self.waiting, True
        start = self._delayed_start()
        # In the past: left over from an earlier run.
        if start is None or start < now - DELAY_JITTER:
            return changed
        if self.reported is not None and abs(start - self.reported) < DELAY_JITTER:
            return changed
        self.reported = start
        return True

    def _follow_run(self, running: bool, now: datetime) -> bool:
        if self.current is None:
            if not running:
                return False
            self.current = CurrentRun(now, self.program or UNKNOWN_PROGRAM, seen=now)
            self.planned = None
            self._read_energy()
            return True
        if running:
            self._read_energy()
            self.current.confirmed, self.current.seen = True, now
            self.current.program = self.program or self.current.program
            return False
        if (end := self.current.end(now)) is None:
            self.current = None  # ended while Home Assistant was down for long: length unknown
            return True
        self._read_energy()
        measured = self.current.energy_kwh if self.current.last_value is not None else None
        minutes = (end - self.current.start).total_seconds() / 60
        if self.learned.add(self.current.program, measured, minutes):
            finished = {
                "start": self.current.start.isoformat(),
                "end": end.isoformat(),
                "program": self.current.program,
                "energy_kwh": None if measured is None else round(measured, 3),
            }
            self.log = [*self.log, finished][-LOG_KEPT:]
        self.current = None
        return True

    def _read_energy(self) -> None:
        if self.current is not None and (value := self._energy()) is not None:
            self.current.add_reading(value)

    def estimate(self, program: str | None = None) -> Estimate:
        """Expected energy and duration of the next run with this program."""
        program = program or self.program or UNKNOWN_PROGRAM
        energy, source = self.learned.energy(program), "learned"
        if energy is None:
            energy, source = self.learned.energy(), "learned_other"
        if energy is None:
            energy = float(self.config.get(CONF_APPLIANCE_KWH, DEFAULT_APPLIANCE_KWH))
            source = "configured"
        minutes = self.learned.minutes(program) or self.learned.minutes()
        if minutes is None:
            minutes = float(self.config.get(CONF_APPLIANCE_MINUTES, DEFAULT_APPLIANCE_MINUTES))
        return Estimate(energy, minutes, source)

    def expected_minutes(self, now: datetime, program: str | None = None) -> float:
        """Duration of the next run: reported by the waiting appliance, else learned."""
        if program is None and self.current is None:
            remaining = self._remaining(now)
            if self.waiting and dt_util.parse_datetime(self._state(CONF_APPLIANCE_REMAINING) or ""):
                remaining = None  # the end after the delay, not the duration
            if remaining is not None and remaining >= timedelta(minutes=MIN_RUN_MINUTES):
                return remaining.total_seconds() / 60
        return self.estimate(program).minutes

    def run(self, now: datetime) -> ApplianceRun | None:
        """What the battery plan has to count: the rest of the current run or the planned one."""
        if self.current is not None:
            expected = self.estimate(self.current.program)
            rest = self._remaining(now)
            if rest is None:
                rest = self.current.start + timedelta(minutes=expected.minutes) - now
            energy = max(0.0, expected.energy_kwh - self.current.energy_kwh)
            if self.current.last_value is None:  # not measured: by the time that is left
                share = rest / max(rest + (now - self.current.start), MIN_REST)
                energy = expected.energy_kwh * min(1.0, max(0.0, share))
            return ApplianceRun(now, now + max(rest, MIN_REST), energy)
        return self.upcoming(now)

    def upcoming(self, now: datetime) -> ApplianceRun | None:
        """The next run: a delayed start set on the appliance or a reserved one."""
        if self.planned is not None and self._plan_expired(now):
            self.planned = None
        if not self.waiting:
            return self.planned
        self._follow_delay(now)  # entities that were added later are not followed
        start = self.reported
        if start is None or now > start + START_GRACE:
            return self.planned
        reserved = self.planned
        if reserved is not None and self._profile.start_is_latest:
            if reserved.start <= start + DELAY_JITTER:
                return reserved  # an automation starts it before the window ends
        minutes = self.expected_minutes(now)
        energy = self.estimate().energy_kwh
        return ApplianceRun(start, start + timedelta(minutes=minutes), energy)

    def latest_start(self, now: datetime) -> datetime | None:
        """End of the time window set on the waiting appliance (Miele SmartStart)."""
        if not self.waiting or not self._profile.start_is_latest:
            return None
        self._follow_delay(now)
        return self.reported

    def is_latest(self, run: ApplianceRun | None) -> bool:
        """The start is only the end of a time window (Miele SmartStart)."""
        return run is not None and run is not self.planned and self._profile.start_is_latest

    def _plan_expired(self, now: datetime) -> bool:
        if self.planned is None:
            return False
        if self.config.get(CONF_APPLIANCE_STATUS):
            return now > self.planned.start + START_GRACE
        return now >= self.planned.end

    def overview(self, now: datetime) -> dict[str, Any]:
        """What the panel shows: current, planned and next run, learned programs."""
        run = self.run(now)
        current = self.current
        planned = run if current is None else None
        estimate = self.estimate()
        return {
            "id": self.id,
            "name": self.name,
            "integration": self.integration,
            "status_entity": self.config.get(CONF_APPLIANCE_STATUS),
            "program_entity": self.config.get(CONF_APPLIANCE_PROGRAM),
            "energy_entity": self.config.get(CONF_APPLIANCE_ENERGY),
            "current": None
            if current is None or run is None
            else {
                "start": current.start.isoformat(),
                "end": run.end.isoformat(),
                "program": current.program,
                "energy_kwh": None if current.last_value is None else current.energy_kwh,
            },
            "planned": None
            if planned is None
            else {
                "start": planned.start.isoformat(),
                "end": planned.end.isoformat(),
                "latest": self.is_latest(planned),
            },
            "next": {
                "program": self.program,
                "energy_kwh": estimate.energy_kwh,
                "minutes": estimate.minutes,
                "source": estimate.source,
            },
            "programs": [
                {
                    "program": program,
                    "runs": len(runs),
                    "energy_kwh": self.learned.energy(program),
                    "minutes": self.learned.minutes(program),
                }
                for program, runs in reversed(self.learned.runs.items())  # last used first
            ],
        }

    def timeline(self, now: datetime) -> list[dict[str, Any]]:
        """Finished, running and planned runs for the history table."""
        rows = [{**run, "state": "done"} for run in self.log]
        run = self.run(now)
        if run is not None and self.current is not None:
            measured = self.current.last_value is not None
            rows.append(
                {
                    "start": self.current.start.isoformat(),
                    "end": run.end.isoformat(),
                    "program": self.current.program,
                    "energy_kwh": round(self.current.energy_kwh, 3) if measured else None,
                    "state": "running",
                }
            )
        elif run is not None:
            rows.append(
                {
                    "start": run.start.isoformat(),
                    "end": run.end.isoformat(),
                    "program": self.program,
                    "energy_kwh": round(run.energy_kwh, 3),
                    "state": "latest" if self.is_latest(run) else "planned",
                }
            )
        shown = {
            "id": self.id,
            "name": self.name,
            "program_entity": self.config.get(CONF_APPLIANCE_PROGRAM),
        }
        return [shown | row for row in rows]

    def finished(self) -> datetime | None:
        """End of the last run."""
        return _parse(self.log[-1].get("end")) if self.log else None

    def started_since(self, when: datetime) -> bool:
        """A run began after this time."""
        last = _parse(self.log[-1].get("start")) if self.log else None
        begun = self.current.start if self.current is not None else last
        return begun is not None and begun >= when

    # --- storage ------------------------------------------------------------------

    def as_dict(self) -> dict[str, Any]:
        """Serialize; learned energy belongs to the sensor it was measured with."""
        data: dict[str, Any] = {
            "sensor": self.config.get(CONF_APPLIANCE_ENERGY),
            "learned": self.learned.as_dict(),
            "log": self.log,
        }
        if self.current is not None:
            if self._state(CONF_APPLIANCE_STATUS) in self._profile.running:
                self.current.seen = dt_util.utcnow()  # no event while it simply goes on
            data["current"] = self.current.as_dict()
        if self.waiting:
            data["waiting"] = True  # to notice a start cancelled during a restart
        if self.planned is not None:
            data["planned"] = {
                "start": self.planned.start.isoformat(),
                "end": self.planned.end.isoformat(),
                "kwh": self.planned.energy_kwh,
            }
        return data

    def restore(self, data: Any) -> None:
        """Load the stored state."""
        if not isinstance(data, dict):
            return
        if data.get("sensor") == self.config.get(CONF_APPLIANCE_ENERGY):
            self.learned = Learned.from_dict(data.get("learned"))
            self.current = CurrentRun.from_dict(data.get("current"))
        log = data.get("log")
        self.log = [r for r in log if isinstance(r, dict)] if isinstance(log, list) else []
        self.waiting = bool(data.get("waiting"))
        planned = data.get("planned") or {}
        start, end = _parse(planned.get("start")), _parse(planned.get("end"))
        if start and end:
            self.planned = ApplianceRun(start, end, float(planned.get("kwh", 0)))


@dataclass(slots=True, frozen=True)
class ExpectedRun:
    """A run that usually follows another one, e.g. the dryer after the washing machine."""

    appliance: Appliance
    after: Appliance
    run: ApplianceRun


class ApplianceManager:
    """All appliances of a config entry."""

    def __init__(
        self, hass: HomeAssistant, entry: ConfigEntry[Any], on_change: Callable[[], None]
    ) -> None:
        """``on_change`` is called when a run begins, ends, is planned or cancelled."""
        self.hass = hass
        self._on_change = on_change
        self.appliances = {
            subentry.subentry_id: Appliance(hass, subentry)
            for subentry in entry.subentries.values()
            if subentry.subentry_type == SUBENTRY_APPLIANCE
        }

    def restore(self, stored: Any) -> None:
        """Load the stored state of the appliances that still exist."""
        for key, appliance in self.appliances.items():
            appliance.restore((stored if isinstance(stored, dict) else {}).get(key))

    def as_dict(self) -> dict[str, Any]:
        """Serialize."""
        return {key: appliance.as_dict() for key, appliance in self.appliances.items()}

    @callback
    def async_start(self) -> list[CALLBACK_TYPE]:
        """Follow the appliances; returns the functions that stop it."""
        unsubs = []
        for appliance in self.appliances.values():
            appliance.observe(dt_util.utcnow())
            if appliance.entities:
                unsubs.append(
                    async_track_state_change_event(
                        self.hass, appliance.entities, self._listener(appliance)
                    )
                )
        return unsubs

    def _listener(self, appliance: Appliance) -> Callable[[Event[EventStateChangedData]], None]:
        @callback
        def changed(_event: Event[EventStateChangedData]) -> None:
            if appliance.observe(dt_util.utcnow()):
                self._on_change()

        return changed

    def runs(self, now: datetime, exclude: str | None = None) -> list[ApplianceRun]:
        """Current, planned and expected runs for the battery plan.

        ``exclude``: without this appliance and what is expected to run after it.
        """
        runs = [a.run(now) for key, a in self.appliances.items() if key != exclude]
        runs += [e.run for e in self.expected(now) if e.after.id != exclude]
        return [run for run in runs if run is not None]

    def sources(self) -> dict[str, PartSource]:
        """Energy counters, to take the runs out of the learned household load."""
        return {
            key: PartSource(entity_id, counter=True)
            for key, appliance in self.appliances.items()
            if (entity_id := appliance.config.get(CONF_APPLIANCE_ENERGY))
        }

    def usual_kwh(
        self, when: datetime, parts: Mapping[str, HourlyAverage], busy: Mapping[str, datetime]
    ) -> float:
        """Average consumption of the appliances without a known run (kWh per hour)."""
        return sum(
            parts[key].at(when) or 0.0
            for key in self.appliances
            if key in parts and (key not in busy or when >= busy[key])
        )

    def busy(self, now: datetime) -> dict[str, datetime]:
        """Appliances with a known run, and until when it stands for their consumption."""
        runs = {key: a.run(now) for key, a in self.appliances.items()}
        runs |= {e.appliance.id: e.run for e in self.expected(now)}
        return {
            key: max(now + USUAL_PAUSE, run.end) for key, run in runs.items() if run is not None
        }

    def follow_up(self, appliance: Appliance) -> Appliance | None:
        """The appliance that usually runs right after this one."""
        other = self.appliances.get(str(appliance.config.get(CONF_APPLIANCE_FOLLOW_UP)))
        return None if other is appliance else other

    def expected(self, now: datetime) -> list[ExpectedRun]:
        """Runs that usually follow a current, planned or just finished one."""
        found: dict[str, ExpectedRun] = {}
        for first in self.appliances.values():
            if (second := self.follow_up(first)) is None:
                continue
            start = _follow_up_start(first, second, now)
            if start is None or (second.id in found and found[second.id].run.start <= start):
                continue
            estimate = second.estimate()
            end = start + timedelta(minutes=estimate.minutes)
            run = ApplianceRun(start, end, estimate.energy_kwh)
            found[second.id] = ExpectedRun(second, first, run)
        return list(found.values())

    def timeline(self, now: datetime) -> list[dict[str, Any]]:
        """Rows of all appliances for the history table."""
        rows = [row for appliance in self.appliances.values() for row in appliance.timeline(now)]
        return rows + [
            {
                "id": e.appliance.id,
                "name": e.appliance.name,
                "program_entity": e.appliance.config.get(CONF_APPLIANCE_PROGRAM),
                "start": e.run.start.isoformat(),
                "end": e.run.end.isoformat(),
                "program": e.appliance.program,
                "energy_kwh": round(e.run.energy_kwh, 3),
                "state": "expected",
                "after": e.after.name,
            }
            for e in self.expected(now)
        ]

    def overview(self, now: datetime) -> list[dict[str, Any]]:
        """What the panel shows of each appliance."""
        expected = {
            e.appliance.id: {
                "start": e.run.start.isoformat(),
                "end": e.run.end.isoformat(),
                "after": e.after.name,
            }
            for e in self.expected(now)
        }
        return [
            appliance.overview(now) | {"expected": expected.get(key)}
            for key, appliance in self.appliances.items()
        ]


def _follow_up_start(first: Appliance, second: Appliance, now: datetime) -> datetime | None:
    """When the second appliance is expected to start; None: nothing to expect."""
    own = second.run(now)
    if (run := first.run(now)) is not None:
        if own is not None and second.current is None and own.start >= run.start:
            return None  # it has a start of its own
        return max(run.end, own.end) if own is not None else run.end
    done = first.finished()
    if done is None or now > done + FOLLOW_UP_GRACE or second.started_since(done):
        return None
    if own is None:
        return now
    return own.end if second.current is not None else None  # still busy with the load before

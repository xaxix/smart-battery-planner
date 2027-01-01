"""How the integrations of household appliances name their entities.

One entry per integration - this table is all it takes to have the entities of
another manufacturer recognized when an appliance is added. ``status``,
``program`` and ``remaining`` are translation keys of the entities (independent
of language and entity id), ``running`` the status values of a running program.
``waiting`` is the status of a delayed start; ``start`` or ``finish`` tell when
it begins or ends (a time, or the time left). These two are looked up on the
device of the status entity, so nobody has to select them; the first one with a
value counts.
Unknown integrations work too: the entities are then selected by hand.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
import re


@dataclass(slots=True, frozen=True)
class ApplianceProfile:
    """Entity translation keys (first match wins) and running states of an integration."""

    status: tuple[str, ...]
    program: tuple[str, ...] = ()
    energy: tuple[str, ...] = ()
    remaining: tuple[str, ...] = ()
    running: frozenset[str] = frozenset()
    waiting: frozenset[str] = frozenset()
    start: tuple[str, ...] = ()
    finish: tuple[str, ...] = ()
    start_is_latest: bool = False  # may be started earlier by an automation


PROFILES: dict[str, ApplianceProfile] = {
    "miele": ApplianceProfile(
        status=("status",),
        program=("program_id",),
        energy=("energy_consumption",),
        remaining=("remaining_time",),
        running=frozenset({"in_use", "pause", "rinse_hold"}),
        waiting=frozenset({"waiting_to_start"}),
        # The time is missing after switching off and on again, the time left is not.
        start=("start", "start_time"),
        start_is_latest=True,  # SmartStart: end of the time window
    ),
    "home_connect": ApplianceProfile(
        status=("operation_state",),
        # The selected program is known before the start, the active one is not.
        program=("selected_program",),
        remaining=("program_finish_time",),
        running=frozenset({"run", "pause", "actionrequired"}),
        waiting=frozenset({"delayedstart"}),
        start=("start_in_relative",),  # dishwashers
        finish=("finish_in_relative",),  # washing machines and dryers
    ),
}

# Status values that mean "running" for integrations without a profile.
RUNNING_STATES = frozenset({"on", "run", "running", "in_use", "active", "pause", "paused"})
# Status values of an appliance that lost its connection: nothing is known then.
OFFLINE_STATES = frozenset({"not_connected"})

# What kind of appliance it is, by words of its name or model; the first match wins.
# Only for the symbol in the energy flow card, so nobody is asked for it.
APPLIANCE_TYPES: dict[str, re.Pattern[str]] = {
    key: re.compile(words, re.IGNORECASE)
    for key, words in {
        "dishwasher": r"dish|sp(ü|ue)l|geschirr|vaatwas|afwas|lave.?vaisselle|lavavajillas|lavastoviglie|oppvask|diskmaskin",
        "washer": r"wasch.?trockner|wash(er|ing machine)?.{0,3}dry|was.?droog|lavante.?s(é|e)chante|lavasciuga",
        "dryer": r"trockner|dryer|droger|droogkast|s(è|e)che.?linge|secadora|asciugatrice|t(ø|o)rketrommel|torktumlare",
        "washing_machine": r"wasch|wash|wasmachine|lave.?linge|lavadora|lavatrice|vaskemaskin|tv(ä|a)ttmaskin",
    }.items()
}


def appliance_type(names: Iterable[str | None]) -> str | None:
    """Return "dishwasher", "dryer", "washer" or None; the first telling name counts."""
    for name in names:
        for key, words in APPLIANCE_TYPES.items():
            if name and words.search(name):
                return "washer" if key == "washing_machine" else key
    return None

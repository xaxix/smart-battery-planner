"""How the integrations of household appliances name their entities.

One entry per integration - this table is all it takes to have the entities of
another manufacturer recognized when an appliance is added. ``status``,
``program`` and ``remaining`` are translation keys of the entities (independent
of language and entity id), ``running`` the status values of a running program.
Unknown integrations work too: the entities are then selected by hand.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True, frozen=True)
class ApplianceProfile:
    """Entity translation keys (first match wins) and running states of an integration."""

    status: tuple[str, ...]
    program: tuple[str, ...] = ()
    energy: tuple[str, ...] = ()
    remaining: tuple[str, ...] = ()
    running: frozenset[str] = frozenset()


PROFILES: dict[str, ApplianceProfile] = {
    "miele": ApplianceProfile(
        status=("status",),
        program=("program_id",),
        energy=("energy_consumption",),
        remaining=("remaining_time",),
        running=frozenset({"in_use", "pause", "rinse_hold"}),
    ),
    "home_connect": ApplianceProfile(
        status=("operation_state",),
        # The selected program is known before the start, the active one is not.
        program=("selected_program",),
        remaining=("program_finish_time",),
        running=frozenset({"run", "pause", "actionrequired"}),
    ),
}

# Status values that mean "running" for integrations without a profile.
RUNNING_STATES = frozenset({"on", "run", "running", "in_use", "active", "pause", "paused"})

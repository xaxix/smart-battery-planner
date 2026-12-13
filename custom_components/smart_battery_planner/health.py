"""Watch whether the battery does what the plan wants, and whether it can be controlled.

- Plan vs. measurement: charging is planned but the plug measures no power, or the
  battery is to be held but the inverter takes power from it. A mismatch counts
  once it lasted ``MISMATCH_AFTER``.
- Device integrations that did not load (e.g. a cloud login that timed out at the
  start of Home Assistant): every entity of them is unavailable.
- Control commands that keep failing for ``FAILING_AFTER``.

Pure apart from reading the registries.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import datetime, timedelta

from homeassistant.config_entries import ConfigEntry, ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

MISMATCH_AFTER = timedelta(minutes=10)
FAILING_AFTER = timedelta(minutes=20)
DEVICE_GRACE = timedelta(minutes=5)  # a device integration may still be starting
CHARGE_MIN_W = 50.0  # below this nothing charges (standby of the plug or charger)
HOLD_MAX_W = 100.0  # battery output that is more than measuring noise
FULL_MARGIN = 0.02  # near the maximum SoC the battery may stop charging by itself
BROKEN_STATES = frozenset(
    {ConfigEntryState.SETUP_ERROR, ConfigEntryState.SETUP_RETRY, ConfigEntryState.FAILED_UNLOAD}
)


@dataclass(slots=True)
class Watchdog:
    """Since when each condition holds (without a gap)."""

    since: dict[str, datetime] = field(default_factory=dict)

    def lasting(self, key: str, active: bool, now: datetime, after: timedelta) -> bool:
        """Remember ``active``; True once it lasted ``after``."""
        if not active:
            self.since.pop(key, None)
            return False
        start = self.since.setdefault(key, now)
        return now - start >= after

    def minutes(self, key: str, now: datetime) -> int:
        """How long the condition holds already."""
        start = self.since.get(key)
        return 0 if start is None else int((now - start).total_seconds() // 60)


def charge_without_power(
    charging: bool, charge_w: float | None, soc: float | None, max_soc: float
) -> bool:
    """Charging is planned, the plug measures (almost) nothing and the battery is not full."""
    if not charging or charge_w is None:
        return False
    if soc is not None and soc >= max_soc - FULL_MARGIN:
        return False
    return charge_w < CHARGE_MIN_W


def holding_but_discharging(holding: bool, output_w: float | None, pv_w: float | None) -> bool:
    """The battery should be held, but the inverter gives out more than PV produces."""
    if not holding or output_w is None:
        return False
    return output_w - (pv_w or 0.0) > HOLD_MAX_W


def broken_device_entries(hass: HomeAssistant, entity_ids: Iterable[str]) -> list[ConfigEntry]:
    """Config entries behind the entities that failed to load (not the disabled ones)."""
    registry = er.async_get(hass)
    found: dict[str, ConfigEntry] = {}
    for entity_id in entity_ids:
        entry_id = (entity := registry.async_get(entity_id)) and entity.config_entry_id
        if not entry_id or entry_id in found:
            continue
        entry = hass.config_entries.async_get_entry(entry_id)
        if entry is not None and entry.disabled_by is None and entry.state in BROKEN_STATES:
            found[entry_id] = entry
    return list(found.values())

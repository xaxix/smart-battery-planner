"""Which PV power runs through the discharge power the planner sets.

A micro inverter behind a power station supplies at most the discharge power, PV included:
while the battery holds, the setting has to let the PV power through. A hybrid inverter
usually limits the battery only, and PV with an inverter of its own does not pass the
setting at all: there the battery would supply the PV power on top.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

from .const import (
    CONF_BATTERY_POWER,
    CONF_DISCHARGE_POWER_NUMBER,
    CONF_LAYOUT,
    CONF_PV_PATH,
    CONF_PV_PRODUCTION,
    CONF_PV_SYSTEMS,
    Layout,
    PvPath,
)
from .devices import as_list


@dataclass(frozen=True, slots=True)
class PvRoute:
    """The production sensors behind the discharge power."""

    through: tuple[str, ...]
    unsure: bool  # a system without an answer whose path is only assumed


def limits_battery_only(options: Mapping[str, Any]) -> bool:
    """A hybrid inverter: its setting limits the battery, PV reaches the house anyway.

    Settings from before 2.0 often do not name the installation; the battery power is only
    entered for hybrid inverters.
    """
    layout = options.get(CONF_LAYOUT) or Layout.OTHER
    if layout == Layout.HYBRID:
        return True
    return layout == Layout.OTHER and bool(options.get(CONF_BATTERY_POWER))


def _same_device(hass: HomeAssistant, control: str, sensors: list[str]) -> bool:
    """All sensors come from the device whose discharge power is set."""
    registry = er.async_get(hass)
    entity = registry.async_get(control)
    if not sensors or entity is None or entity.device_id is None:
        return False
    found = [registry.async_get(sensor) for sensor in sensors]
    return all(e is not None and e.device_id == entity.device_id for e in found)


def recognized(
    hass: HomeAssistant, options: Mapping[str, Any], sensors: list[str], single: bool
) -> PvPath:
    """The path of a PV system as far as the settings tell; AUTO: they do not.

    ``single``: it is the only PV system.
    """
    if limits_battery_only(options):
        return PvPath.SEPARATE
    if single and options.get(CONF_LAYOUT) == Layout.PORTABLE:
        return PvPath.THROUGH
    if _same_device(hass, str(options.get(CONF_DISCHARGE_POWER_NUMBER)), sensors):
        return PvPath.THROUGH
    return PvPath.AUTO


def pv_route(hass: HomeAssistant, options: Mapping[str, Any]) -> PvRoute:
    """The PV power the discharge power has to let through while the battery holds."""
    if not options.get(CONF_DISCHARGE_POWER_NUMBER):
        return PvRoute((), False)
    systems = options.get(CONF_PV_SYSTEMS) or [options]
    through: list[str] = []
    unsure = False
    for system in systems:
        if not (sensors := as_list(system.get(CONF_PV_PRODUCTION))):
            continue
        path = system.get(CONF_PV_PATH) or PvPath.AUTO
        if path == PvPath.AUTO:
            path = recognized(hass, options, sensors, len(systems) == 1)
            unsure |= path == PvPath.AUTO
        if path != PvPath.SEPARATE:  # unknown: let it through, as before there was a choice
            through += sensors
    return PvRoute(tuple(through), unsure)

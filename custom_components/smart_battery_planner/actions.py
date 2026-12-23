"""Action ``best_start``: the cheapest start time of an appliance."""

from __future__ import annotations

from datetime import datetime, timedelta

import voluptuous as vol

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import (
    HomeAssistant,
    ServiceCall,
    ServiceResponse,
    SupportsResponse,
    callback,
)
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv, device_registry as dr
from homeassistant.util import dt as dt_util
from homeassistant.util.json import JsonObjectType, JsonValueType

from .appliances import Appliance
from .const import CONF_APPLIANCE_DEVICE, DOMAIN
from .coordinator import SmartBatteryConfigEntry, SmartBatteryCoordinator, StartRequest
from .planner import ApplianceRun

SERVICE_BEST_START = "best_start"
ATTR_APPLIANCE = "appliance"
ATTR_CONFIG_ENTRY = "config_entry_id"
ATTR_DURATION = "duration"
ATTR_ENERGY = "energy"
ATTR_PROGRAM = "program"
ATTR_LATEST_START = "latest_start"
ATTR_LATEST_END = "latest_end"
ATTR_RESERVE = "reserve"

SCHEMA = vol.Schema(
    {
        vol.Optional(ATTR_APPLIANCE): cv.string,
        vol.Optional(ATTR_CONFIG_ENTRY): cv.string,
        vol.Optional(ATTR_DURATION): vol.All(vol.Coerce(float), vol.Range(min=1, max=1440)),
        vol.Optional(ATTR_ENERGY): vol.All(vol.Coerce(float), vol.Range(min=0, max=50)),
        vol.Optional(ATTR_PROGRAM): cv.string,
        vol.Optional(ATTR_LATEST_START): cv.datetime,
        vol.Optional(ATTR_LATEST_END): cv.datetime,
        vol.Optional(ATTR_RESERVE, default=False): cv.boolean,
    }
)


@callback
def async_register(hass: HomeAssistant) -> None:
    """Register the action (once, independent of the config entries)."""
    hass.services.async_register(
        DOMAIN,
        SERVICE_BEST_START,
        _async_best_start,
        schema=SCHEMA,
        supports_response=SupportsResponse.ONLY,
    )


def _invalid(key: str, **placeholders: str) -> ServiceValidationError:
    return ServiceValidationError(
        translation_domain=DOMAIN, translation_key=key, translation_placeholders=placeholders
    )


def _coordinator(entry: SmartBatteryConfigEntry | None) -> SmartBatteryCoordinator:
    if entry is None or entry.domain != DOMAIN:
        raise _invalid("entry_not_found")
    if entry.state is not ConfigEntryState.LOADED:
        raise _invalid("entry_not_loaded", title=entry.title)
    return entry.runtime_data


def _find(
    hass: HomeAssistant, call: ServiceCall
) -> tuple[SmartBatteryCoordinator, Appliance | None]:
    """The planner instance (and appliance) the call is about."""
    if device_id := call.data.get(ATTR_APPLIANCE):
        device = dr.async_get(hass).async_get(device_id)
        for entry in hass.config_entries.async_entries(DOMAIN):
            for subentry_id, subentry in entry.subentries.items():
                own = device is not None and (DOMAIN, subentry_id) in device.identifiers
                if own or subentry.data.get(CONF_APPLIANCE_DEVICE) == device_id:
                    coordinator = _coordinator(entry)
                    return coordinator, coordinator.appliances.appliances[subentry_id]
        raise _invalid("appliance_not_found")
    if entry_id := call.data.get(ATTR_CONFIG_ENTRY):
        return _coordinator(hass.config_entries.async_get_entry(entry_id)), None
    entries = hass.config_entries.async_entries(DOMAIN)
    if len(entries) != 1:
        raise _invalid("entry_ambiguous" if entries else "entry_not_found")
    return _coordinator(entries[0]), None


def _utc(value: datetime | None) -> datetime | None:
    """Times without a zone are local time."""
    return dt_util.as_utc(value) if value else None


def _deadline(call: ServiceCall, duration: timedelta) -> datetime | None:
    """Latest start according to the limits of the call."""
    limits = [_utc(call.data.get(ATTR_LATEST_START))]
    if (end := _utc(call.data.get(ATTR_LATEST_END))) is not None:
        limits.append(end - duration)
    return min((limit for limit in limits if limit is not None), default=None)


async def _async_best_start(call: ServiceCall) -> ServiceResponse:
    coordinator, appliance = _find(call.hass, call)
    data = call.data
    now = dt_util.utcnow()
    energy, minutes = data.get(ATTR_ENERGY), data.get(ATTR_DURATION)
    source = "given"
    if appliance is None:
        if energy is None or minutes is None:
            raise _invalid("run_unknown")
    else:
        program = data.get(ATTR_PROGRAM)
        if energy is None:
            estimate = appliance.estimate(program)
            energy, source = estimate.energy_kwh, estimate.source
        minutes = minutes or appliance.expected_minutes(now, program)
    duration = timedelta(minutes=minutes)
    deadline = _deadline(call, duration)
    if deadline is None and appliance is not None:
        deadline = appliance.latest_start(now)
    request = StartRequest(
        duration, energy, deadline, appliance, reserve=bool(data[ATTR_RESERVE] and appliance)
    )
    choice = await coordinator.async_best_start(request, now)
    until = coordinator.data.prices_until
    response: dict[str, JsonValueType] = {
        "start": _local(choice.start),
        "end": _local(choice.start + duration),
        "delay_seconds": max(0, round((choice.start - now).total_seconds())),
        "duration_minutes": round(minutes),
        "energy_kwh": round(energy, 2),
        "energy_source": source,
        "cost": round(choice.cost, 3),
        "cost_now": round(choice.cost_now, 3),
        "savings": round(max(0.0, choice.cost_now - choice.cost), 3),
        "currency": call.hass.config.currency,
        "deadline_met": deadline is None or choice.start <= deadline,
        "prices_until": _local(until) if until else None,
    }
    if appliance is not None and choice.follow_up is not None:
        response["follow_up"] = _follow_up(coordinator, appliance, choice.follow_up)
    return response


def _follow_up(
    coordinator: SmartBatteryCoordinator, appliance: Appliance, run: ApplianceRun
) -> JsonObjectType:
    """The run right after this one; its costs are included."""
    other = coordinator.appliances.follow_up(appliance)
    return {
        "name": other.name if other else None,
        "start": _local(run.start),
        "end": _local(run.end),
        "energy_kwh": round(run.energy_kwh, 2),
    }


def _local(value: datetime) -> str:
    return dt_util.as_local(value).isoformat(timespec="seconds")

"""Diagnostics support.

No secrets are stored, but some options identify the household: the Tibber home
(may be a street address, also in the names of
its price sensors), the presence and return entities (may name a person) and
the weather service of a heat pump (often named after the place).
"""

from __future__ import annotations

from dataclasses import asdict
from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.core import HomeAssistant

from .const import (
    CONF_CONSUMER_WEATHER,
    CONF_FEED_IN_ENTITY,
    CONF_GRID_SIGNAL_ENTITY,
    CONF_PRESENCE_ENTITY,
    CONF_PRICE_ENTITY,
    CONF_RETURN_ENTITY,
    CONF_TIBBER_HOME,
)
from .coordinator import SmartBatteryConfigEntry
from .devices import DEVICE_KEYS
from .flow_check import async_flows, find_mismatches, totals
from .settings import async_entry_balance

TO_REDACT = {
    CONF_TIBBER_HOME,
    CONF_FEED_IN_ENTITY,
    CONF_PRICE_ENTITY,
    CONF_GRID_SIGNAL_ENTITY,
    CONF_PRESENCE_ENTITY,
    CONF_RETURN_ENTITY,
    CONF_CONSUMER_WEATHER,
}


async def _statistics(hass: HomeAssistant, entry: SmartBatteryConfigEntry) -> dict[str, Any]:
    """Monthly balance and the energy per power sensor, to find sensors that do not fit."""
    try:
        flows = await async_flows(hass, entry.options)
        return {
            "balance": await async_entry_balance(hass, entry),
            "power_sensors": totals(flows, entry.options),
            "mismatches": [asdict(f) for f in find_mismatches(flows, entry.options)],
        }
    except Exception as err:  # noqa: BLE001 - the recorder may be unavailable
        return {"error": type(err).__name__}


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: SmartBatteryConfigEntry
) -> dict[str, Any]:
    """Return diagnostics for a config entry."""
    coordinator = entry.runtime_data
    data = coordinator.data
    plan = data.plan
    return {
        "options": async_redact_data(dict(entry.options), TO_REDACT),
        # Without the names: they may tell a place or a person.
        "devices": [
            {"type": sub.subentry_type, **async_redact_data(dict(sub.data), TO_REDACT)}
            for sub in entry.subentries.values()
            if sub.subentry_type in DEVICE_KEYS
        ],
        "mode": coordinator.mode.value,
        "status": data.status,
        "soc": data.soc,
        "price": data.price,
        "efficiency_used": data.efficiency,
        "plan": {
            "cost": plan.cost,
            "baseline_cost": plan.baseline_cost,
            "expected_savings": plan.expected_savings,
            "terminal_price": plan.terminal_price,
            "marginal_value": plan.marginal_value,
            "slots": [
                {
                    "start": s.start.isoformat(),
                    "action": s.action.value,
                    "price": round(s.price, 4),
                    "soc_end": round(s.soc_end, 3),
                    "import_kwh": round(s.grid_import_kwh, 3),
                }
                for s in plan.slots
            ],
        },
        "statistics": await _statistics(hass, entry),
        "silent_test": coordinator.silent_test.diagnostics(),
        "surplus_log": coordinator.surplus_log.diagnostics(),
        "load_profile": coordinator.profile.as_dict(),
        "tracker": coordinator.tracker.as_dict(),
        # Without the times of the finished runs: they tell when somebody was at home.
        "appliances": {
            key: {k: v for k, v in stored.items() if k != "log"}
            for key, stored in coordinator.appliances.as_dict().items()
        },
        "consumers": {
            key: async_redact_data(
                {**entry.subentries[key].data, **values} if key in entry.subentries else values,
                TO_REDACT,
            )
            for key, values in coordinator.consumers.diagnostics(coordinator.profile).items()
        },
        "controller": {
            "entities": coordinator.controller.controlled_entities,
            "last_action": coordinator.controller.last_action,
        },
    }

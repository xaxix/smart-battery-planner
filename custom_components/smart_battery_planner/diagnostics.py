"""Diagnostics support.

No secrets are stored, but some options identify the household: the Tibber home
(may be a street address) and the presence and return entities (may name a person).
"""

from __future__ import annotations

from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.core import HomeAssistant

from .const import CONF_PRESENCE_ENTITY, CONF_RETURN_ENTITY, CONF_TIBBER_HOME
from .coordinator import SmartBatteryConfigEntry

TO_REDACT = {CONF_TIBBER_HOME, CONF_PRESENCE_ENTITY, CONF_RETURN_ENTITY}


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: SmartBatteryConfigEntry
) -> dict[str, Any]:
    """Return diagnostics for a config entry."""
    coordinator = entry.runtime_data
    data = coordinator.data
    plan = data.plan
    return {
        "options": async_redact_data(dict(entry.options), TO_REDACT),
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
        "load_profile": coordinator.profile.as_dict(),
        "tracker": coordinator.tracker.as_dict(),
        "appliances": coordinator.appliances.as_dict(),
        "controller": {
            "entities": coordinator.controller.controlled_entities,
            "last_action": coordinator.controller.last_action,
        },
    }

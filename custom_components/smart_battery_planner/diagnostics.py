"""Diagnostics support (no secrets are stored by this integration)."""

from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant

from .coordinator import SmartBatteryConfigEntry


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: SmartBatteryConfigEntry
) -> dict[str, Any]:
    """Return diagnostics for a config entry."""
    coordinator = entry.runtime_data
    data = coordinator.data
    plan = data.plan
    return {
        "options": dict(entry.options),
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
        "controller": {
            "entities": coordinator.controller.controlled_entities,
            "last_action": coordinator.controller.last_action,
        },
    }

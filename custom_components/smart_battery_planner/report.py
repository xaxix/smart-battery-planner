"""Short report for a public post in the forum.

Unlike the diagnostics file it must not tell anything personal. So nothing is
copied from the options: every word below comes from a fixed list in this file,
the rest are versions, numbers and the currency. Unknown values are left out.
The text is English because the forum is.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import TYPE_CHECKING, Any, Final

from homeassistant.const import __version__ as HA_VERSION
from homeassistant.core import HomeAssistant

from .const import (
    CONF_CONSUMER_KIND,
    CONF_LAYOUT,
    CONF_PRICE_SOURCE,
    CONF_PV_FORECAST_ENTRY,
    CONF_PV_PRODUCTION,
    SUBENTRY_INVERTER,
    SUBENTRY_PV,
    ConsumerKind,
    Layout,
    Mode,
    PriceSource,
)
from .controller import BatteryController
from .devices import ALL_KEYS

if TYPE_CHECKING:
    from .coordinator import SmartBatteryConfigEntry

LAYOUTS: Final[dict[str, str]] = {
    Layout.PORTABLE: "power station or battery with micro inverter",
    Layout.HYBRID: "hybrid inverter",
    Layout.AC_BATTERY: "AC-coupled battery",
    Layout.RECOMMEND_ONLY: "recommendations only",
    Layout.OTHER: "other",
}
MODES: Final[dict[str, str]] = {
    Mode.AUTO: "automatic",
    Mode.RECOMMEND: "recommend only",
    Mode.SELF_CONSUMPTION: "self-consumption",
    Mode.FORCE_CHARGE: "charge now",
    Mode.HOLD: "hold",
    Mode.CHARGE_ONCE: "charge once",
}
PRICES: Final[dict[str, str]] = {
    PriceSource.TIBBER: "Tibber",
    PriceSource.NORDPOOL: "Nord Pool",
    PriceSource.SENSOR: "price sensor",
}
CONSUMERS: Final[dict[str, str]] = {
    ConsumerKind.HEAT_PUMP: "heat pump",
    ConsumerKind.WALLBOX: "wallbox",
    ConsumerKind.OTHER: "other large consumer",
}
# Why the battery does (not) charge from the grid.
CHARGING: Final[dict[str, str]] = {
    "charge_planned": "planned",
    "charge_spread": "not worthwhile, price difference too small",
    "charge_covered": "not necessary, energy or solar power is sufficient",
    "charge_full": "not necessary, battery is almost full",
    "charge_standby": "not worthwhile, gain too small",
    "charge_small": "could pay off, but is not planned",
    "charge_no_plan": "no plan yet",
    "charge_not_configured": "not set up",
}
WARNINGS: Final[dict[str, str]] = {
    "appliance_missing": "sensor of a household appliance does not exist",
    "charge_no_plan": "no plan yet",
    "charge_no_power": "charging planned, but hardly any power is measured",
    "charge_no_soc": "no state of charge",
    "charge_power_measured": "charging power cannot be set, device offline",
    "charge_power_unavailable": "charging power cannot be set, device offline",
    "charge_small": "charging could pay off, but is not planned",
    "charge_twice": "charging is counted twice",
    "consumer_beyond": "a large consumer does not show at the grid meter",
    "consumer_no_value": "power sensor of a large consumer has no value",
    "control_failed": "a control command keeps failing",
    "counter_stale": "charge counter is rarely updated",
    "counter_stale_out": "discharge counter is rarely updated",
    "device_not_loaded": "a device integration is not loaded",
    "discharge_twice": "discharging is counted twice",
    "eff_low": "measured efficiency is very low",
    "evcc_battery": "evcc controls the battery as well",
    "history": "history of a sensor has gaps",
    "history_no_meter": "no grid power sensor",
    "history_unavailable": "history could not be read",
    "hold_discharging": "battery supplies power although it should hold",
    "limit_no_value": "grid meter has no value, charging pauses because of the import limit",
    "load_low": "learned consumption looks too low",
    "prices_missing": "no electricity prices",
    "feed_in_missing": "no amount from the sensor for the feed-in compensation",
    "pv_mismatch": "inverter output and PV production do not fit together",
    "pv_path_unsure": "not known whether the discharge power limits a PV system",
    "pv_ready": "PV forecast is far off",
    "savings_grid_negative": "savings from grid charging are negative",
    "sensor_missing": "a sensor does not exist",
    "sensor_unavailable": "a sensor is not available",
    "soc_fallback": "state of charge comes from the second sensor",
    "soc_missing": "no state of charge",
    "soc_source": "state of charge comes from a replacement",
    "stored_mismatch": "computed energy does not fit the state of charge",
    "wake_failed": "battery could not be woken up",
}


def _count(number: int, one: str, many: str) -> str:
    return f"{number or 'no'} {one if number == 1 else many}"


def _system(entry: SmartBatteryConfigEntry) -> str:
    kinds = [sub.subentry_type for sub in entry.subentries.values()]
    parts = [LAYOUTS.get(str(entry.options.get(CONF_LAYOUT)), "")]
    parts.append(f"{entry.runtime_data.battery_params().capacity_kwh:g} kWh battery")
    parts.append(_count(kinds.count(SUBENTRY_INVERTER), "inverter", "inverters"))
    parts.append(_count(kinds.count(SUBENTRY_PV), "PV system", "PV systems"))
    return ", ".join(part for part in parts if part)


def _control(controller: BatteryController, limited: bool) -> str:
    """Which controls are set up, not what they are called."""
    parts = []
    if controller.mode_select:
        parts.append("operating mode")
    if controller.charge_switch:
        parts.append("charging switch")
    if controller.charge_number:
        parts.append("charging power")
    if controller.discharge_number:
        follows = "follows the grid meter" if controller.follows_grid else "fixed"
        parts.append(f"output power ({follows})")
    if controller.discharge_switch:
        parts.append("discharging switch")
    if limited:
        parts.append("limit for the grid import")
    return ", ".join(parts) or "none"


def _sources(entry: SmartBatteryConfigEntry) -> str:
    options = entry.options
    parts = [PRICES.get(str(options.get(CONF_PRICE_SOURCE)), "")]
    parts.append("PV forecast" if options.get(CONF_PV_FORECAST_ENTRY) else "no PV forecast")
    parts.append("PV production" if options.get(CONF_PV_PRODUCTION) else "no PV production")
    return ", ".join(part for part in parts if part)


def _consumers(entry: SmartBatteryConfigEntry) -> str:
    kinds = [str(sub.data.get(CONF_CONSUMER_KIND)) for sub in entry.subentries.values()]
    parts = [f"{kinds.count(kind)} x {text}" for kind, text in CONSUMERS.items() if kind in kinds]
    if appliances := len(entry.runtime_data.appliances.appliances):
        parts.append(_count(appliances, "household appliance", "household appliances"))
    return ", ".join(parts) or "none"


def warnings(checks: Sequence[Mapping[str, Any]]) -> list[str]:
    """Every current warning once, without the names of the sensors."""
    found: dict[str, None] = {}
    for check in checks:
        if check["level"] not in ("warn", "error") or check["id"] not in WARNINGS:
            continue
        text = WARNINGS[check["id"]]
        # Which field of the settings: its key in this integration, not the sensor in it.
        if (field := check["params"].get("field")) in ALL_KEYS:
            text += f" ({field})"
        found[text] = None
    return list(found)


def _balance(balance: Mapping[str, Any] | None, currency: str) -> str:
    """Totals of all compared months."""
    rows = [m for m in (balance or {}).get("months", []) if "cost_none" in m]
    if not rows:
        return "no comparison yet"

    def total(key: str) -> float:
        return sum(float(m.get(key) or 0.0) for m in rows)

    text = (
        f"{_count(len(rows), 'month', 'months')}, saved {total('saved_battery'):.2f} {currency}, "
        f"of which planning {total('planning_gain'):.2f} {currency}"
    )
    if hours := total("total_hours"):
        text += f", {total('hours') / hours:.0%} of the hours compared"
    return text


def build_report(
    hass: HomeAssistant,
    entry: SmartBatteryConfigEntry,
    version: str,
    checks: Sequence[Mapping[str, Any]],
    balance: Mapping[str, Any] | None,
) -> str:
    """The text, one line per topic."""
    coordinator = entry.runtime_data
    charging = next((CHARGING[c["id"]] for c in checks if c["id"] in CHARGING), "unknown")
    measured = coordinator.tracker.standby.watts
    standby = f"standby {measured:.0f} W" if measured is not None else "standby not measured yet"
    lines = [
        ("Version", f"{version}, Home Assistant {HA_VERSION}"),
        ("System", _system(entry)),
        ("Control", _control(coordinator.controller, coordinator.limiter is not None)),
        ("Mode", MODES.get(coordinator.mode, "unknown")),
        ("Data", _sources(entry)),
        ("Consumers", _consumers(entry)),
        ("Charging from the grid", charging),
        ("Efficiency", f"{coordinator.efficiency:.0%}, {standby}"),
        ("Balance", _balance(balance, hass.config.currency)),
        ("Warnings", "; ".join(warnings(checks)) or "none"),
    ]
    return "\n".join(
        ["**Smart Battery Planner, short report**", "", *(f"- {k}: {v}" for k, v in lines)]
    )

"""Settings for the sidebar panel (websocket API).

The panel shows the same fields, validation and translations as the options
flow, but arranged by topic (battery, charging, discharging, ...) instead of by
setup step. Saving a group merges it into the entry options, runs the checks of
every setup step the group touches and reloads the entry.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from datetime import datetime, timedelta
from typing import Any

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.components.websocket_api.connection import ActiveConnection
from homeassistant.components.websocket_api.decorators import (
    async_response,
    require_admin,
    websocket_command,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.data_entry_flow import section
from homeassistant.helpers import entity_registry as er, selector
from homeassistant.util import dt as dt_util

from . import balance, config_flow as cf
from .const import (
    CONF_APPLIANCE_FOLLOW_UP,
    CONF_BATTERY_AC_CHARGE_POWER,
    CONF_BATTERY_POWER,
    CONF_BATTERY_POWER_CHARGE_POSITIVE,
    CONF_CAPACITY_KWH,
    CONF_CHARGE_ENERGY,
    CONF_CHARGE_POWER_NUMBER,
    CONF_CHARGE_SWITCH,
    CONF_DISCHARGE_ENERGY,
    CONF_DISCHARGE_FIXED_W,
    CONF_DISCHARGE_MODE,
    CONF_DISCHARGE_POWER_NUMBER,
    CONF_DISCHARGE_SWITCH,
    CONF_EFFICIENCY,
    CONF_GRID_CHARGE_ENERGY,
    CONF_GRID_EXPORT_POWER,
    CONF_GRID_POWER,
    CONF_LEARNING_DAYS,
    CONF_LOAD_SHARE,
    CONF_MAX_CHARGE_W,
    CONF_MAX_DISCHARGE_W,
    CONF_MAX_SOC,
    CONF_MIN_SOC,
    CONF_MODE_SELECT,
    CONF_PV_FORECAST_ENTRY,
    CONF_PV_FORECAST_FACTOR,
    CONF_PV_HINT_KWH,
    CONF_PV_LEARN,
    CONF_PV_POWER,
    CONF_PV_PRODUCTION,
    CONF_REGULATION_INTERVAL,
    CONF_SOC_ENTITY,
    CONF_SOC_ESTIMATE,
    CONF_SOC_FALLBACK,
    CONF_USE_MEASURED_EFFICIENCY,
    CONF_WAKE_PULSE,
    CONF_WAKE_PULSE_SECONDS,
    DOMAIN,
    SUBENTRY_APPLIANCE,
    Mode,
)
from .consumers import evcc_controls_battery
from .diagnose import async_diagnose
from .timeline import Rules, mean_price, plan_blocks

SchemaFn = Callable[[HomeAssistant, ConfigEntry], Awaitable[vol.Schema | None]]
ValidateFn = Callable[[HomeAssistant, ConfigEntry, dict[str, Any]], dict[str, str]]


async def _battery(hass: HomeAssistant, entry: ConfigEntry) -> vol.Schema:
    return cf.battery_schema()


async def _prices(hass: HomeAssistant, entry: ConfigEntry) -> vol.Schema:
    return cf.prices_schema()


async def _strategy(hass: HomeAssistant, entry: ConfigEntry) -> vol.Schema:
    return cf.strategy_schema()


async def _control(hass: HomeAssistant, entry: ConfigEntry) -> vol.Schema:
    return cf.control_schema()


async def _control_select(hass: HomeAssistant, entry: ConfigEntry) -> vol.Schema | None:
    """Mode option mapping - only when a mode select is configured."""
    entity_id = entry.options.get(CONF_MODE_SELECT)
    if not entity_id:
        return None
    state = hass.states.get(entity_id)
    return cf.control_select_schema(list(state.attributes.get("options", [])) if state else [])


async def _measurement(hass: HomeAssistant, entry: ConfigEntry) -> vol.Schema:
    return await cf.measurement_schema(hass, entry.options.get("presence_entity"))


# Section name (= options flow step id, also used for translations) -> schema, validation.
SECTIONS: dict[str, tuple[SchemaFn, ValidateFn]] = {
    "battery": (_battery, lambda h, e, d: cf.validate_battery(h, d, e.entry_id)),
    "prices": (_prices, lambda h, e, d: cf.validate_prices(h, d)),
    "strategy": (_strategy, lambda h, e, d: cf.validate_strategy(h, d)),
    "control": (_control, lambda h, e, d: cf.validate_control(h, d, e.entry_id)),
    "control_select": (_control_select, lambda h, e, d: {}),
    "measurement": (
        _measurement,
        lambda h, e, d: cf.validate_measurement(h, d, {**e.options, **d}),
    ),
}


# Panel groups: field order by topic. "*" takes all remaining fields of that step.
GROUPS: dict[str, list[str]] = {
    "battery": [
        CONF_SOC_ENTITY,
        CONF_CAPACITY_KWH,
        CONF_MIN_SOC,
        CONF_MAX_SOC,
        CONF_EFFICIENCY,
        CONF_USE_MEASURED_EFFICIENCY,
        CONF_SOC_FALLBACK,
        CONF_SOC_ESTIMATE,
        CONF_CHARGE_ENERGY,
        CONF_DISCHARGE_ENERGY,
        CONF_WAKE_PULSE,
        CONF_WAKE_PULSE_SECONDS,
    ],
    "grid_charging": [
        CONF_CHARGE_SWITCH,
        CONF_CHARGE_POWER_NUMBER,
        CONF_MAX_CHARGE_W,
        CONF_BATTERY_AC_CHARGE_POWER,
        CONF_GRID_CHARGE_ENERGY,
    ],
    "discharging": [
        CONF_DISCHARGE_POWER_NUMBER,
        CONF_MAX_DISCHARGE_W,
        CONF_PV_POWER,
        CONF_BATTERY_POWER,
        CONF_BATTERY_POWER_CHARGE_POSITIVE,
        CONF_DISCHARGE_SWITCH,
        CONF_DISCHARGE_MODE,
        CONF_DISCHARGE_FIXED_W,
        CONF_REGULATION_INTERVAL,
    ],
    "device_mode": [CONF_MODE_SELECT, *cf.SELECT_OPTION_KEYS],
    "consumption": [
        CONF_GRID_POWER,
        CONF_GRID_EXPORT_POWER,
        CONF_LOAD_SHARE,
        "base_load",
        CONF_LEARNING_DAYS,
        "presence_entity",
        "away_states",
        "away_min_hours",
        "return_entity",
    ],
    "solar": [
        CONF_PV_PRODUCTION,
        CONF_PV_FORECAST_ENTRY,
        CONF_PV_FORECAST_FACTOR,
        CONF_PV_LEARN,
        CONF_PV_HINT_KWH,
    ],
    "prices": ["*prices"],
    "strategy": ["*strategy"],
}
# Fields shown openly in the panel although the options flow tucks them away.
PROMOTED = {CONF_BATTERY_AC_CHARGE_POWER}
# Strategy in the panel: one collapsible block per rule, options inside their block.
STRATEGY_BLOCKS = {
    "always_charge_price": "block_always_charge",
    "negative_price_charge": "block_negative_prices",
    "cheap_fill": "block_cheap_fill",
    "cheap_fill_hours": "block_cheap_fill",
    "cheap_fill_percent": "block_cheap_fill",
    "load_margin": "block_load_margin",
    "full_charge_days": "block_full_charge",
    "grid_friendly": "block_grid_friendly",
    "grid_signal": "block_grid_friendly",
    "grid_signal_entity": "block_grid_friendly",
    "grid_signal_high_means": "block_grid_friendly",
    "grid_friendly_reserve": "block_grid_friendly",
}
GROUP_SECTIONS = {
    **{k: v for k, v in cf.FIELD_SECTIONS.items() if k not in PROMOTED},
    **STRATEGY_BLOCKS,
}
SECTION_NAMES = frozenset(GROUP_SECTIONS.values())

Field = tuple[str, Any, Any]  # source step, marker, validator


async def source_fields(hass: HomeAssistant, entry: ConfigEntry) -> dict[str, Field]:
    """Every option field with the setup step it comes from."""
    fields: dict[str, Field] = {}
    for step, (schema_fn, _validate) in SECTIONS.items():
        if (schema := await schema_fn(hass, entry)) is None:
            continue
        for marker, validator in schema.schema.items():
            fields[str(marker)] = (step, marker, validator)
    return fields


def group_fields(name: str, fields: dict[str, Field]) -> list[str]:
    """Field keys of a group that exist for this entry, in display order."""
    keys: list[str] = []
    for key in GROUPS[name]:
        if key.startswith("*"):
            keys += [k for k, (step, _m, _v) in fields.items() if step == key[1:]]
        elif key in fields:
            keys.append(key)
    return keys


def group_schema(keys: list[str], fields: dict[str, Field]) -> vol.Schema:
    """Flat schema of a group."""
    return vol.Schema({fields[k][1]: fields[k][2] for k in keys})


def label_paths(keys: list[str], fields: dict[str, Field]) -> dict[str, str]:
    """Translation path of every field (where the options flow keeps its texts)."""
    paths = {}
    for key in keys:
        base = f"options.step.{fields[key][0]}"
        paths[key] = f"{base}.sections.{sec}" if (sec := cf.FIELD_SECTIONS.get(key)) else base
    return paths


def section_titles(keys: list[str], fields: dict[str, Field]) -> dict[str, str]:
    """Translation key of the collapsible sections used in a group."""
    titles: dict[str, str] = {}
    for key in keys:
        if (sec := GROUP_SECTIONS.get(key)) and not sec.startswith("block_"):
            titles.setdefault(sec, f"options.step.{fields[key][0]}.sections.{sec}.name")
    return titles


def validate_group(
    hass: HomeAssistant,
    entry: ConfigEntry,
    keys: list[str],
    fields: dict[str, Field],
    options: dict[str, Any],
) -> dict[str, str]:
    """Run the checks of every setup step the group touches on the new options."""
    errors: dict[str, str] = {}
    for step in dict.fromkeys(fields[k][0] for k in keys):
        step_schema = vol.Schema({m: v for s, m, v in fields.values() if s == step})
        data = cf.schema_defaults(step_schema) | {
            k: options[k] for k in map(str, step_schema.schema) if k in options
        }
        for field, code in SECTIONS[step][1](hass, entry, data).items():
            errors[field if field in keys else "base"] = code
    return errors


def serialize(schema: vol.Schema) -> list[dict[str, Any]]:
    """Form schema for the frontend (ha-form), like Home Assistant serializes flow forms.

    Self-contained on purpose: only selectors and sections are used in the options.
    """
    fields: list[dict[str, Any]] = []
    for marker, validator in schema.schema.items():
        field: dict[str, Any] = {"name": str(marker), "required": isinstance(marker, vol.Required)}
        if marker.default is not vol.UNDEFINED:
            field["default"] = marker.default()
        if marker.description:
            field["description"] = marker.description
        if isinstance(validator, section):
            field["type"] = "expandable"
            field["schema"] = serialize(validator.schema)
            field["expanded"] = not validator.options.get("collapsed", False)
        elif isinstance(validator, selector.Selector):
            field.update(validator.serialize())
        else:
            field["type"] = "string"
        fields.append(field)
    return fields


def form_data(
    schema: vol.Schema, options: dict[str, Any], sections: dict[str, str] | None = None
) -> dict[str, Any]:
    """Current values (defaults for unset ones), nested like the sectioned form."""
    sections = cf.FIELD_SECTIONS if sections is None else sections
    keys = {str(marker) for marker in schema.schema}
    flat = cf.schema_defaults(schema) | {k: v for k, v in options.items() if k in keys}
    data: dict[str, Any] = {}
    for key, value in flat.items():
        if section := sections.get(key):
            data.setdefault(section, {})[key] = value
        else:
            data[key] = value
    return data


def merged_options(
    schema: vol.Schema, options: dict[str, Any], values: dict[str, Any]
) -> dict[str, Any]:
    """New options: given values replace the section; cleared optional fields are removed."""
    new = dict(options)
    for marker in schema.schema:
        key = str(marker)
        value = values.get(key)
        if value not in (None, "", []):
            new[key] = value
        elif isinstance(marker, vol.Optional):
            new.pop(key, None)
    if not new.get(CONF_MODE_SELECT):
        for key in cf.SELECT_OPTION_KEYS:
            new.pop(key, None)
    return new


def _entry(hass: HomeAssistant, entry_id: str) -> ConfigEntry | None:
    entry = hass.config_entries.async_get_entry(entry_id)
    return entry if entry is not None and entry.domain == DOMAIN else None


def _entity_id(hass: HomeAssistant, entry: ConfigEntry, platform: str, key: str) -> str | None:
    return er.async_get(hass).async_get_entity_id(platform, DOMAIN, f"{entry.entry_id}_{key}")


@callback
def async_register(hass: HomeAssistant) -> None:
    """Register the websocket commands of the panel (once)."""
    websocket_api.async_register_command(hass, ws_entries)
    websocket_api.async_register_command(hass, ws_settings)
    websocket_api.async_register_command(hass, ws_save)
    websocket_api.async_register_command(hass, ws_diagnose)
    websocket_api.async_register_command(hass, ws_timeline)
    websocket_api.async_register_command(hass, ws_reset)
    websocket_api.async_register_command(hass, ws_balance)
    websocket_api.async_register_command(hass, ws_appliances)
    websocket_api.async_register_command(hass, ws_follow_up)


@websocket_command({vol.Required("type"): f"{DOMAIN}/entries"})
@require_admin
@callback
def ws_entries(hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]) -> None:
    """All instances with the entities the panel shows."""
    entries = [
        {
            "entry_id": entry.entry_id,
            "title": entry.title,
            "action": _entity_id(hass, entry, "sensor", "action"),
            "mode": _entity_id(hass, entry, "select", "mode"),
            "soc": _entity_id(hass, entry, "sensor", "soc"),
            "savings_today": _entity_id(hass, entry, "sensor", "savings_today"),
            "savings_total": _entity_id(hass, entry, "sensor", "savings_total"),
            "efficiency": _entity_id(hass, entry, "sensor", "measured_efficiency"),
            "current_price": _entity_id(hass, entry, "sensor", "current_price"),
            "stored_cost": _entity_id(hass, entry, "sensor", "stored_energy_cost"),
            "charged_grid": _entity_id(hass, entry, "sensor", "charged_grid"),
            "charged_pv": _entity_id(hass, entry, "sensor", "charged_pv"),
            "discharged": _entity_id(hass, entry, "sensor", "discharged"),
            "pv_accuracy": _entity_id(hass, entry, "sensor", "pv_forecast_accuracy"),
        }
        for entry in hass.config_entries.async_entries(DOMAIN)
    ]
    connection.send_result(msg["id"], {"entries": entries})


@websocket_command({vol.Required("type"): f"{DOMAIN}/settings", vol.Required("entry_id"): str})
@require_admin
@async_response
async def ws_settings(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> None:
    """Form schema, current values and translation paths of every group."""
    if (entry := _entry(hass, msg["entry_id"])) is None:
        connection.send_error(msg["id"], "not_found", "Entry not found")
        return
    fields = await source_fields(hass, entry)
    groups = []
    for name in GROUPS:
        if not (keys := group_fields(name, fields)):
            continue
        schema = group_schema(keys, fields)
        groups.append(
            {
                "name": name,
                "schema": serialize(cf.sectioned(schema, GROUP_SECTIONS)),
                "data": form_data(
                    schema, cf.normalize_away_states(dict(entry.options)), GROUP_SECTIONS
                ),
                "labels": label_paths(keys, fields),
                "section_titles": section_titles(keys, fields),
            }
        )
    connection.send_result(msg["id"], {"sections": groups})


@websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/save",
        vol.Required("entry_id"): str,
        vol.Required("section"): vol.In(list(GROUPS)),
        vol.Required("data"): dict,
    }
)
@require_admin
@async_response
async def ws_save(hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]) -> None:
    """Validate and store one group; the entry reloads with the new settings."""
    if (entry := _entry(hass, msg["entry_id"])) is None:
        connection.send_error(msg["id"], "not_found", "Entry not found")
        return
    fields = await source_fields(hass, entry)
    if not (keys := group_fields(msg["section"], fields)):
        connection.send_error(msg["id"], "not_available", "Section not available")
        return
    schema = group_schema(keys, fields)
    try:
        values = cf.flatten(cf.sectioned(schema, GROUP_SECTIONS)(msg["data"]), SECTION_NAMES)
    except vol.Invalid as err:
        field = str(err.path[-1]) if err.path else "base"
        connection.send_result(msg["id"], {"errors": {field: "invalid"}})
        return
    options = merged_options(schema, dict(entry.options), values)
    if errors := validate_group(hass, entry, keys, fields, options):
        connection.send_result(msg["id"], {"errors": errors})
        return
    new_soc = options.get(CONF_SOC_ENTITY)
    hass.config_entries.async_update_entry(
        entry,
        options=options,
        unique_id=new_soc if new_soc and new_soc != entry.unique_id else entry.unique_id,
    )
    hass.config_entries.async_schedule_reload(entry.entry_id)
    connection.send_result(msg["id"], {"errors": {}})


@websocket_command({vol.Required("type"): f"{DOMAIN}/diagnose", vol.Required("entry_id"): str})
@require_admin
@async_response
async def ws_diagnose(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> None:
    """Setup checks and the explanation of the current plan."""
    entry = _entry(hass, msg["entry_id"])
    coordinator = getattr(entry, "runtime_data", None) if entry is not None else None
    if entry is None or coordinator is None:
        connection.send_error(msg["id"], "not_found", "Entry not loaded")
        return
    fields = await source_fields(hass, entry)
    checks = await async_diagnose(hass, coordinator, fields)
    labels = label_paths(list(fields), fields)
    connection.send_result(msg["id"], {"checks": checks, "labels": labels})


def plan_rules(options: dict[str, Any], charge_once: bool) -> Rules:
    """Strategy settings the reasons refer to."""
    threshold = options.get("always_charge_price")
    return Rules(
        always_charge_price=None if threshold in (None, "") else float(threshold) / 100,
        negative_price_charge=bool(options.get("negative_price_charge", True)),
        charge_once=charge_once,
    )


@websocket_command({vol.Required("type"): f"{DOMAIN}/timeline", vol.Required("entry_id"): str})
@require_admin
@callback
def ws_timeline(hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]) -> None:
    """Planned blocks with reasons, and the wake-up attempts."""
    entry = _entry(hass, msg["entry_id"])
    coordinator = getattr(entry, "runtime_data", None) if entry is not None else None
    if coordinator is None:
        connection.send_error(msg["id"], "not_found", "Entry not loaded")
        return
    slots = coordinator.data.plan.slots if coordinator.data else []
    rules = plan_rules(coordinator.options, coordinator.mode is Mode.CHARGE_ONCE)
    planned = plan_blocks(slots, coordinator.battery_params(), coordinator.tracker, rules)
    appliances = coordinator.appliances.timeline(dt_util.utcnow())
    appliances += coordinator.consumers.timeline()
    for row in appliances:
        if row["state"] in ("planned", "latest", "expected"):  # past prices come from the history
            start, end = (datetime.fromisoformat(row[key]) for key in ("start", "end"))
            row["price"] = mean_price(slots, start, end)
    connection.send_result(
        msg["id"],
        {"planned": planned, "wakes": coordinator.wake_log, "appliances": appliances},
    )


@websocket_command({vol.Required("type"): f"{DOMAIN}/appliances", vol.Required("entry_id"): str})
@require_admin
@callback
def ws_appliances(hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]) -> None:
    """Household appliances with their runs, and the large consumers."""
    entry = _entry(hass, msg["entry_id"])
    coordinator = getattr(entry, "runtime_data", None) if entry is not None else None
    if entry is None or coordinator is None:
        connection.send_error(msg["id"], "not_found", "Entry not loaded")
        return
    registry = er.async_get(hass)
    rows = [
        row
        | {
            "planned_start_entity": registry.async_get_entity_id(
                "sensor", DOMAIN, f"{row['id']}_planned_start"
            ),
            "follow_up": entry.subentries[row["id"]].data.get(CONF_APPLIANCE_FOLLOW_UP),
        }
        for row in coordinator.appliances.overview(dt_util.utcnow())
        if row["id"] in entry.subentries  # removed, the reload is under way
    ]
    consumers = [
        row
        for row in coordinator.consumers.overview(dt_util.utcnow(), coordinator.profile)
        if row["id"] in entry.subentries
    ]
    evcc = evcc_controls_battery(hass) if coordinator.consumers.wallboxes else []
    connection.send_result(
        msg["id"], {"appliances": rows, "consumers": consumers, "evcc_battery": evcc}
    )


@websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/follow_up",
        vol.Required("entry_id"): str,
        vol.Required("appliance"): str,
        vol.Required("follow_up"): vol.Any(str, None),
    }
)
@require_admin
@callback
def ws_follow_up(hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]) -> None:
    """Choose the appliance that usually runs next; the entry reloads by itself."""
    entry = _entry(hass, msg["entry_id"])
    appliances = {
        key: subentry
        for key, subentry in (entry.subentries if entry is not None else {}).items()
        if subentry.subentry_type == SUBENTRY_APPLIANCE
    }
    chosen, follow_up = msg["appliance"], msg["follow_up"]
    if entry is None or chosen not in appliances:
        connection.send_error(msg["id"], "not_found", "Appliance not found")
        return
    if follow_up is not None and (follow_up == chosen or follow_up not in appliances):
        connection.send_error(msg["id"], "invalid", "Not another appliance of this entry")
        return
    data = {k: v for k, v in appliances[chosen].data.items() if k != CONF_APPLIANCE_FOLLOW_UP}
    if follow_up is not None:
        data[CONF_APPLIANCE_FOLLOW_UP] = follow_up
    hass.config_entries.async_update_subentry(entry, appliances[chosen], data=data)
    connection.send_result(msg["id"])


RESETS = {
    "savings": "async_reset_savings",
    "efficiency": "async_reset_efficiency",
    "pv_learning": "async_reset_pv_learning",
    "balance": "async_reset_balance",
}


@websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/reset",
        vol.Required("entry_id"): str,
        vol.Required("what"): vol.In(list(RESETS)),
    }
)
@require_admin
@async_response
async def ws_reset(hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]) -> None:
    """Start savings, efficiency measurement or PV comparison from scratch."""
    entry = _entry(hass, msg["entry_id"])
    coordinator = getattr(entry, "runtime_data", None) if entry is not None else None
    if coordinator is None:
        connection.send_error(msg["id"], "not_found", "Entry not loaded")
        return
    await getattr(coordinator, RESETS[msg["what"]])()
    connection.send_result(msg["id"], {"reset": msg["what"]})


BALANCE_MAX_AGE = timedelta(minutes=15)


@websocket_command({vol.Required("type"): f"{DOMAIN}/balance", vol.Required("entry_id"): str})
@require_admin
@async_response
async def ws_balance(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> None:
    """Monthly balance from the long-term statistics (cached for a few minutes)."""
    entry = _entry(hass, msg["entry_id"])
    if entry is None or getattr(entry, "runtime_data", None) is None:
        connection.send_error(msg["id"], "not_found", "Entry not loaded")
        return
    try:
        result = await async_entry_balance(hass, entry)
    except Exception as err:  # noqa: BLE001 - the recorder may be unavailable
        connection.send_error(msg["id"], "unavailable", str(err))
        return
    if result is None:
        connection.send_error(msg["id"], "not_found", "Entry not loaded")
        return
    connection.send_result(msg["id"], result)


async def async_entry_balance(hass: HomeAssistant, entry: ConfigEntry) -> dict[str, Any] | None:
    """Balance of a loaded entry; None without its price sensor."""
    coordinator = entry.runtime_data
    if not (price := _entity_id(hass, entry, "sensor", "current_price")):
        return None
    cached = coordinator.balance_cache
    if cached is not None and dt_util.utcnow() - cached[0] < BALANCE_MAX_AGE:
        cached_result: dict[str, Any] = cached[1]
        return cached_result
    src = balance.sources(
        coordinator.options,
        price,
        _entity_id(hass, entry, "sensor", "soc"),
        coordinator.load_share,
    )
    sums = {
        key: entity_id
        for key in balance.SUM_KEYS
        if (entity_id := _entity_id(hass, entry, "sensor", key))
    }
    result, months = await balance.async_balance(
        hass, coordinator.battery_params(), src, sums, coordinator.balance_months
    )
    coordinator.store_balance_months(months)
    coordinator.balance_cache = (dt_util.utcnow(), result)
    return result

"""Settings for the sidebar panel (websocket API).

The panel shows the same fields, checks and translations as the options flow, and
every device of the energy system with the form of its dialog. Saving a group merges
it into the entry options; saving a device changes its subentry. The entry reloads.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.components.websocket_api.connection import ActiveConnection
from homeassistant.components.websocket_api.decorators import (
    async_response,
    require_admin,
    websocket_command,
)
from homeassistant.config_entries import ConfigEntry, ConfigSubentry
from homeassistant.const import CONF_NAME
from homeassistant.core import HomeAssistant, callback
from homeassistant.data_entry_flow import section
from homeassistant.helpers import entity_registry as er, selector
from homeassistant.loader import async_get_integration
from homeassistant.util import dt as dt_util

from . import balance, schemas as cf, system_form
from .const import (
    CONF_APPLIANCE_FOLLOW_UP,
    CONF_FEED_IN_SOURCE,
    CONF_PRESENCE_ENTITY,
    CONF_PRICE_SOURCE,
    DOMAIN,
    SUBENTRY_APPLIANCE,
    FeedInSource,
    Mode,
    PriceSource,
)
from .consumers import evcc_controls_battery
from .designs import DESIGNS_DIR, OWN_DIR, read_designs
from .devices import DEVICE_KEYS, of_type
from .diagnose import async_diagnose
from .feed_in import uses_sensor
from .report import build_report
from .timeline import Rules, holding_basis, mean_price, plan_blocks

SchemaFn = Callable[[HomeAssistant, dict[str, Any]], vol.Schema]
ValidateFn = Callable[[HomeAssistant, dict[str, Any]], dict[str, str]]


# Section name (= options flow step id, also used for translations) -> schema, validation.
FEED_IN_SHAPE = "+feed_in"  # the compensation comes from a sensor
SECTIONS: dict[str, tuple[SchemaFn, ValidateFn]] = {
    "consumption": (
        lambda h, o: cf.consumption_schema(h, o.get(CONF_PRESENCE_ENTITY)),
        lambda h, d: {},
    ),
    "prices": (cf.prices_schema, cf.validate_prices),
    "strategy": (lambda h, o: cf.strategy_schema(), cf.validate_strategy),
}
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
GROUP_SECTIONS = {**cf.FIELD_SECTIONS, **STRATEGY_BLOCKS}
SECTION_NAMES = frozenset(GROUP_SECTIONS.values())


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
    websocket_api.async_register_command(hass, ws_save_device)
    websocket_api.async_register_command(hass, ws_diagnose)
    websocket_api.async_register_command(hass, ws_report)
    websocket_api.async_register_command(hass, ws_timeline)
    websocket_api.async_register_command(hass, ws_reset)
    websocket_api.async_register_command(hass, ws_balance)
    websocket_api.async_register_command(hass, ws_appliances)
    websocket_api.async_register_command(hass, ws_follow_up)
    websocket_api.async_register_command(hass, ws_designs)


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


def _labels(base: str, keys: Iterable[str], sections: dict[str, str]) -> dict[str, str]:
    return {k: f"{base}.sections.{sections[k]}" if k in sections else base for k in keys}


def _form(
    name: str, base: str, schema: vol.Schema, values: dict[str, Any], sections: dict[str, str]
) -> dict[str, Any]:
    """Form of the panel; ``base``: translation path of the step with the texts."""
    keys = [str(marker) for marker in schema.schema]
    own = base.startswith("config_subentries")
    return {
        "name": name,
        "schema": serialize(cf.sectioned(schema, sections)),
        "data": form_data(schema, values, sections),
        "labels": _labels(base, keys, sections if own else cf.FIELD_SECTIONS),
        "section_titles": {
            sections[k]: f"{base}.sections.{sections[k]}.name"
            for k in keys
            if k in sections and not sections[k].startswith("block_")
        },
    }


def _prices_shape(options: dict[str, Any]) -> str:
    """Sources the fields of the prices depend on."""
    price = options.get(CONF_PRICE_SOURCE, PriceSource.TIBBER)
    return f"{price}{FEED_IN_SHAPE}" if _feed_in_sensor(options) else str(price)


def _feed_in_sensor(options: dict[str, Any]) -> bool:
    return options.get(CONF_FEED_IN_SOURCE) == FeedInSource.SENSOR


def _group_form(hass: HomeAssistant, name: str, options: dict[str, Any]) -> dict[str, Any]:
    """Form of a group of settings; the prices depend on their source (``shape``)."""
    schema = SECTIONS[name][0](hass, options)
    form = _form(name, f"options.step.{name}", schema, options, GROUP_SECTIONS)
    if name == "prices":
        form["shape"] = _prices_shape(options)
    return form


def field_labels(hass: HomeAssistant, entry: ConfigEntry) -> dict[str, str]:
    """Translation path of every setting, at the device or in the options."""
    labels: dict[str, str] = {}
    for kind, keys in DEVICE_KEYS.items():
        labels |= _labels(f"config_subentries.{kind}.step.reconfigure", keys, system_form.SECTIONS)
    for name, (schema_fn, _validate) in SECTIONS.items():
        keys = tuple(str(marker) for marker in schema_fn(hass, dict(entry.options)).schema)
        labels |= _labels(f"options.step.{name}", keys, cf.FIELD_SECTIONS)
    return labels


async def _device_form(
    hass: HomeAssistant, entry: ConfigEntry, sub: ConfigSubentry, values: dict[str, Any]
) -> dict[str, Any]:
    """Form of a battery, inverter, PV system or meter."""
    kind = sub.subentry_type
    schema = await system_form.form_schema(
        hass, entry, kind, values, system_form.is_further(entry, kind, sub.subentry_id)
    )
    base = f"config_subentries.{kind}.step.reconfigure"
    sections = system_form.sections(hass, entry, kind, values, sub.subentry_id)
    return _form(sub.subentry_id, base, schema, values, sections) | {
        "kind": kind,
        "title": sub.title,
        "shape": system_form.shape(kind, values),
    }


@websocket_command({vol.Required("type"): f"{DOMAIN}/settings", vol.Required("entry_id"): str})
@require_admin
@async_response
async def ws_settings(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> None:
    """Form schema, current values and translation paths of every group and device."""
    if (entry := _entry(hass, msg["entry_id"])) is None:
        connection.send_error(msg["id"], "not_found", "Entry not found")
        return
    options = cf.normalize_away_states(dict(entry.options))
    groups = [_group_form(hass, name, options) for name in SECTIONS]
    devices = [
        await _device_form(hass, entry, sub, system_form.stored_values(sub))
        for kind in system_form.SYSTEM_TYPES
        for sub in of_type(entry, kind)
    ]
    connection.send_result(msg["id"], {"sections": groups, "devices": devices})


def _parse(schema: vol.Schema, sections: dict[str, str], data: dict[str, Any]) -> dict[str, Any]:
    """Values of a submitted form; raises ``vol.Invalid``."""
    return cf.flatten(cf.sectioned(schema, sections)(data), SECTION_NAMES)


def _invalid(err: vol.Invalid) -> dict[str, dict[str, str]]:
    return {"errors": {str(err.path[-1]) if err.path else "base": "invalid"}}


@websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/save",
        vol.Required("entry_id"): str,
        vol.Required("section"): vol.In(list(SECTIONS)),
        vol.Optional("shape"): vol.In(
            [f"{source.value}{end}" for source in PriceSource for end in ("", FEED_IN_SHAPE)]
        ),
        vol.Required("data"): dict,
    }
)
@require_admin
@callback
def ws_save(hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]) -> None:
    """Validate and store one group; the entry reloads with the new settings.

    Another price source needs other fields: the reply then holds the new form, and
    ``saved`` tells whether the settings were stored already.
    """
    if (entry := _entry(hass, msg["entry_id"])) is None:
        connection.send_error(msg["id"], "not_found", "Entry not found")
        return
    schema_fn, validate = SECTIONS[msg["section"]]
    shown = dict(entry.options)
    if "shape" in msg:
        shown[CONF_PRICE_SOURCE] = msg["shape"].removesuffix(FEED_IN_SHAPE)
        sensor = msg["shape"].endswith(FEED_IN_SHAPE)
        shown[CONF_FEED_IN_SOURCE] = FeedInSource.SENSOR if sensor else FeedInSource.FIXED
    schema = schema_fn(hass, shown)
    try:
        values = _parse(schema, GROUP_SECTIONS, msg["data"])
    except vol.Invalid as err:
        connection.send_result(msg["id"], _invalid(err))
        return
    options = cf.merged_options(schema, shown, values)
    result: dict[str, Any] = {"errors": {}}
    if msg["section"] == "prices":
        result["form"] = _group_form(hass, "prices", options)
        result["saved"] = not cf.prices_changed(shown, options)
        if not result["saved"] and "price_source" not in validate(hass, options):
            connection.send_result(msg["id"], result)
            return
    if errors := validate(hass, cf.schema_defaults(schema) | options):
        connection.send_result(msg["id"], {"errors": errors})
        return
    hass.config_entries.async_update_entry(entry, options=options)
    hass.config_entries.async_schedule_reload(entry.entry_id)
    connection.send_result(msg["id"], result)


@websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/save_device",
        vol.Required("entry_id"): str,
        vol.Required("device"): str,
        vol.Required("shape"): str,
        vol.Required("data"): dict,
    }
)
@require_admin
@async_response
async def ws_save_device(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> None:
    """Validate and store one device; the entry reloads by itself.

    Answers that need other fields are not saved yet: the reply holds the new form.
    """
    entry = _entry(hass, msg["entry_id"])
    sub = entry.subentries.get(msg["device"]) if entry is not None else None
    if entry is None or sub is None or sub.subentry_type not in system_form.SYSTEM_TYPES:
        connection.send_error(msg["id"], "not_found", "Device not found")
        return
    kind = sub.subentry_type
    further = system_form.is_further(entry, kind, sub.subentry_id)
    # The form as it was shown: its shape may already differ from the stored device.
    shown = system_form.with_shape(kind, dict(sub.data), msg["shape"])
    schema = await system_form.form_schema(hass, entry, kind, shown, further)
    sections = system_form.sections(hass, entry, kind, shown, sub.subentry_id)
    try:
        values = _parse(schema, sections, msg["data"])
    except vol.Invalid as err:
        connection.send_result(msg["id"], _invalid(err))
        return
    data = cf.merged_options(schema, shown, values)
    if system_form.shape(kind, data) != msg["shape"]:
        data = system_form.suggest_modes(hass, data)
        connection.send_result(
            msg["id"], {"errors": {}, "form": await _device_form(hass, entry, sub, data)}
        )
        return
    title = data[CONF_NAME]
    data = system_form.clean(kind, data, further)
    if errors := system_form.validate(hass, entry, kind, data, sub.subentry_id):
        connection.send_result(msg["id"], {"errors": errors})
        return
    hass.config_entries.async_update_subentry(entry, sub, title=title, data=data)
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
    labels = field_labels(hass, entry)
    checks = await async_diagnose(hass, coordinator, labels)
    # The running version; the panel compares it with the files the browser has loaded.
    version = (await async_get_integration(hass, DOMAIN)).version
    connection.send_result(
        msg["id"], {"checks": checks, "labels": labels, "version": str(version or "")}
    )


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
    params = coordinator.battery_params()
    planned = plan_blocks(slots, params, coordinator.tracker, rules)
    watts = coordinator.tracker.standby.watts
    appliances = coordinator.appliances.timeline(dt_util.utcnow())
    appliances += coordinator.consumers.timeline()
    for row in appliances:
        if row["state"] in ("planned", "latest", "expected"):  # past prices come from the history
            start, end = (datetime.fromisoformat(row[key]) for key in ("start", "end"))
            row["price"] = mean_price(slots, start, end)
    connection.send_result(
        msg["id"],
        {
            "planned": planned,
            "wakes": coordinator.wake_log,
            "appliances": appliances,
            "standby_measured": watts is not None,
            "holding": holding_basis(slots, params, watts),
        },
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


@websocket_command({vol.Required("type"): f"{DOMAIN}/report", vol.Required("entry_id"): str})
@require_admin
@async_response
async def ws_report(hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]) -> None:
    """Short text about the system for a public post, without any names."""
    entry = _entry(hass, msg["entry_id"])
    coordinator = getattr(entry, "runtime_data", None) if entry is not None else None
    if entry is None or coordinator is None:
        connection.send_error(msg["id"], "not_found", "Entry not loaded")
        return
    checks = await async_diagnose(hass, coordinator, field_labels(hass, entry))
    try:
        months = await async_entry_balance(hass, entry)
    except Exception:  # noqa: BLE001 - the recorder may be unavailable
        months = None
    version = str((await async_get_integration(hass, DOMAIN)).version or "")
    connection.send_result(msg["id"], {"text": build_report(hass, entry, version, checks, months)})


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
    if uses_sensor(coordinator.options):
        src.feed_in = _entity_id(hass, entry, "sensor", "current_feed_in")
    sums = {
        key: entity_id
        for key in balance.SUM_KEYS
        if (entity_id := _entity_id(hass, entry, "sensor", key))
    }
    result, months = await balance.async_balance(
        hass,
        coordinator.battery_params(),
        src,
        sums,
        coordinator.balance_months,
        coordinator.tracker.standby.watts,
        coordinator.advice,
    )
    result["recommending"] = coordinator.mode is Mode.RECOMMEND
    coordinator.store_balance_months(months)
    coordinator.balance_cache = (dt_util.utcnow(), result)
    return result


@websocket_command({vol.Required("type"): f"{DOMAIN}/designs"})
@async_response
async def ws_designs(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> None:
    """Designs of the energy flow card; also for users who are not administrators."""
    own = Path(hass.config.path(*OWN_DIR))
    result = await hass.async_add_executor_job(read_designs, DESIGNS_DIR, own)
    connection.send_result(msg["id"], result)

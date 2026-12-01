"""Settings for the sidebar panel (websocket API).

The panel shows the same sections, fields, validation and translations as the
options flow; it only arranges them on one page. Saving a section merges it
into the entry options and reloads the entry, like the options flow does.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import Any

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.data_entry_flow import section
from homeassistant.helpers import entity_registry as er, selector

from . import config_flow as cf
from .const import CONF_MODE_SELECT, CONF_SOC_ENTITY, DOMAIN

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
    return await cf.measurement_schema(hass)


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


def form_data(schema: vol.Schema, options: dict[str, Any]) -> dict[str, Any]:
    """Current values (defaults for unset ones), nested like the sectioned form."""
    keys = {str(marker) for marker in schema.schema}
    flat = cf.schema_defaults(schema) | {k: v for k, v in options.items() if k in keys}
    data: dict[str, Any] = {}
    for key, value in flat.items():
        if section := cf.FIELD_SECTIONS.get(key):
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


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/entries"})
@websocket_api.require_admin
@callback
def ws_entries(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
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
        }
        for entry in hass.config_entries.async_entries(DOMAIN)
    ]
    connection.send_result(msg["id"], {"entries": entries})


@websocket_api.websocket_command(
    {vol.Required("type"): f"{DOMAIN}/settings", vol.Required("entry_id"): str}
)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_settings(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Form schema and current values of every section."""
    if (entry := _entry(hass, msg["entry_id"])) is None:
        connection.send_error(msg["id"], "not_found", "Entry not found")
        return
    sections = []
    for name, (schema_fn, _validate) in SECTIONS.items():
        if (schema := await schema_fn(hass, entry)) is None:
            continue
        sections.append(
            {
                "name": name,
                "schema": serialize(cf.sectioned(schema)),
                "data": form_data(schema, dict(entry.options)),
            }
        )
    connection.send_result(msg["id"], {"sections": sections})


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/save",
        vol.Required("entry_id"): str,
        vol.Required("section"): vol.In(list(SECTIONS)),
        vol.Required("data"): dict,
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_save(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Validate and store one section; the entry reloads with the new settings."""
    if (entry := _entry(hass, msg["entry_id"])) is None:
        connection.send_error(msg["id"], "not_found", "Entry not found")
        return
    schema_fn, validate = SECTIONS[msg["section"]]
    if (schema := await schema_fn(hass, entry)) is None:
        connection.send_error(msg["id"], "not_available", "Section not available")
        return
    try:
        values = cf.sectioned(schema)(msg["data"])
        values = cf.flatten(values)
    except vol.Invalid as err:
        field = str(err.path[-1]) if err.path else "base"
        connection.send_result(msg["id"], {"errors": {field: "invalid"}})
        return
    if errors := validate(hass, entry, values):
        connection.send_result(msg["id"], {"errors": errors})
        return
    options = merged_options(schema, dict(entry.options), values)
    new_soc = options.get(CONF_SOC_ENTITY)
    hass.config_entries.async_update_entry(
        entry,
        options=options,
        unique_id=new_soc if new_soc and new_soc != entry.unique_id else entry.unique_id,
    )
    hass.config_entries.async_schedule_reload(entry.entry_id)
    connection.send_result(msg["id"], {"errors": {}})

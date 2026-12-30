"""Form of a battery, inverter, PV system or grid meter - for the dialog and the panel.

Only the fields that fit are shown: a further inverter only adds its output, a battery
charged by the inverter has no switch of its own, and the options of a mode select can
be assigned once it is chosen. The answers that decide about this are the ``shape``.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry, ConfigSubentry
from homeassistant.const import CONF_NAME
from homeassistant.core import HomeAssistant
from homeassistant.helpers.selector import (
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TextSelector,
)

from . import schemas
from .const import (
    CONF_BATTERY_AC_CHARGE_POWER,
    CONF_BATTERY_CHARGING,
    CONF_BATTERY_POWER,
    CONF_CHARGE_ENERGY,
    CONF_DISCHARGE_ENERGY,
    CONF_DISCHARGE_FIXED_W,
    CONF_DISCHARGE_MODE,
    CONF_DISCHARGE_POWER_NUMBER,
    CONF_DISCHARGE_SWITCH,
    CONF_GRID_EXPORT_POWER,
    CONF_GRID_POWER,
    CONF_INVERTER_CONTROL,
    CONF_MAX_PHASE_IMPORT,
    CONF_MODE_SELECT,
    CONF_PHASE_POWER,
    CONF_PV_FORECAST_ENTRY,
    CONF_PV_PATH,
    CONF_PV_POWER,
    CONF_PV_PRODUCTION,
    CONF_PV_SYSTEMS,
    CONF_REGULATION_INTERVAL,
    CONF_WAKE_PULSE_SECONDS,
    SUBENTRY_BATTERY,
    SUBENTRY_INVERTER,
    SUBENTRY_METER,
    SUBENTRY_PV,
    BatteryCharging,
    InverterControl,
    PvPath,
)
from .devices import ALL_KEYS, DEVICE_KEYS, FURTHER_KEYS, OWN_CHARGING, as_list, flatten, of_type
from .pv_path import recognized

# Fields in the collapsed section, as in the settings - apart from sensors that belong
# to every plug (open) and counters that are only needed for the balance (collapsed).
_OPEN = {CONF_BATTERY_AC_CHARGE_POWER, CONF_GRID_EXPORT_POWER}
SECTIONS: dict[str, str] = {
    **{k: v for k, v in schemas.FIELD_SECTIONS.items() if k in ALL_KEYS and k not in _OPEN},
    CONF_CHARGE_ENERGY: schemas.ADVANCED,
    CONF_DISCHARGE_ENERGY: schemas.ADVANCED,
}
SYSTEM_TYPES = (SUBENTRY_BATTERY, SUBENTRY_INVERTER, SUBENTRY_PV, SUBENTRY_METER)
SINGLE_TYPES = (SUBENTRY_BATTERY, SUBENTRY_METER)
# The question that decides which fields a type has.
QUESTIONS: dict[str, tuple[str, type[BatteryCharging | InverterControl]]] = {
    SUBENTRY_BATTERY: (CONF_BATTERY_CHARGING, BatteryCharging),
    SUBENTRY_INVERTER: (CONF_INVERTER_CONTROL, InverterControl),
}
_POWER_FIELDS = tuple(
    key
    for key in DEVICE_KEYS[SUBENTRY_INVERTER]
    if key != CONF_MODE_SELECT and key not in schemas.SELECT_OPTION_KEYS
)
_CONTROL_ONLY = frozenset(
    {
        CONF_DISCHARGE_POWER_NUMBER,
        CONF_DISCHARGE_SWITCH,
        CONF_DISCHARGE_MODE,
        CONF_DISCHARGE_FIXED_W,
        CONF_REGULATION_INTERVAL,
    }
)
_REQUIRED = {CONF_GRID_POWER, CONF_MODE_SELECT}


# Fields that take several values; version 0.1 stored a single one.
_LISTS = (
    CONF_CHARGE_ENERGY,
    CONF_DISCHARGE_ENERGY,
    CONF_PV_POWER,
    CONF_BATTERY_AC_CHARGE_POWER,
    CONF_PV_PRODUCTION,
    CONF_PV_FORECAST_ENTRY,
    CONF_BATTERY_POWER,
)


def stored_values(sub: ConfigSubentry) -> dict[str, Any]:
    """Name and data of a device as the form needs them."""
    data = {**sub.data, CONF_NAME: sub.title}
    return data | {key: as_list(data[key]) for key in _LISTS if key in data}


def is_further(entry: ConfigEntry, kind: str, own_id: str | None) -> bool:
    """Not the leading device of its type: it only adds its power."""
    known = of_type(entry, kind)
    return bool(known) and known[0].subentry_id != own_id


def question(kind: str) -> dict[vol.Marker, SelectSelector]:
    """The field with the question of this type (none for PV system and meter)."""
    if kind not in QUESTIONS:
        return {}
    key, answers = QUESTIONS[kind]
    selector = SelectSelector(
        SelectSelectorConfig(
            options=[answer.value for answer in answers],
            translation_key=key,
            mode=SelectSelectorMode.LIST,
        )
    )
    return {vol.Required(key, default=next(iter(answers)).value): selector}


def field_keys(kind: str, data: Mapping[str, Any], further: bool) -> list[str]:
    """The option keys that fit this device."""
    if further:
        return list(FURTHER_KEYS[kind])
    keys = list(DEVICE_KEYS[kind])
    if kind == SUBENTRY_BATTERY:
        if data.get(CONF_BATTERY_CHARGING) == BatteryCharging.INVERTER:
            hidden = {*OWN_CHARGING, CONF_WAKE_PULSE_SECONDS}
            keys = [key for key in keys if key not in hidden]
    elif kind == SUBENTRY_INVERTER:
        control = data.get(CONF_INVERTER_CONTROL, InverterControl.POWER)
        if control != InverterControl.MODE:
            keys = list(_POWER_FIELDS)
        elif not data.get(CONF_MODE_SELECT):
            keys = [key for key in keys if key not in schemas.SELECT_OPTION_KEYS]
        if control == InverterControl.NONE:
            keys = [key for key in keys if key not in _CONTROL_ONLY]
    return keys


def shape(kind: str, data: Mapping[str, Any]) -> str:
    """The answers the choice of fields depends on; another shape needs another form."""
    if kind not in QUESTIONS:
        return ""
    answer = str(data.get(QUESTIONS[kind][0]) or "")
    mode = kind == SUBENTRY_INVERTER and answer == InverterControl.MODE
    return f"{answer}|{data.get(CONF_MODE_SELECT) or ''}" if mode else answer


def with_shape(kind: str, data: dict[str, Any], value: str) -> dict[str, Any]:
    """The data with the answers of a form that is shown but not saved yet."""
    if kind not in QUESTIONS:
        return data
    answer, _, mode = value.partition("|")
    data[QUESTIONS[kind][0]] = answer
    if kind == SUBENTRY_INVERTER:
        data.pop(CONF_MODE_SELECT, None)
        if mode:
            data[CONF_MODE_SELECT] = mode
    return data


def sections(
    hass: HomeAssistant,
    entry: ConfigEntry,
    kind: str,
    data: Mapping[str, Any],
    own_id: str | None = None,
) -> dict[str, str]:
    """The collapsed fields: the path of a PV system is open if it is not recognized."""
    if kind != SUBENTRY_PV:
        return SECTIONS
    sensors = as_list(data.get(CONF_PV_PRODUCTION))
    others = [sub for sub in of_type(entry, kind) if sub.subentry_id != own_id]
    if recognized(hass, entry.options, sensors, not others) != PvPath.AUTO:
        return SECTIONS
    return {key: name for key, name in SECTIONS.items() if key != CONF_PV_PATH}


async def form_schema(
    hass: HomeAssistant,
    entry: ConfigEntry,
    kind: str,
    data: Mapping[str, Any],
    further: bool,
) -> vol.Schema:
    """Flat schema: name, question, then the fields that fit."""
    state = hass.states.get(data.get(CONF_MODE_SELECT) or "")
    modes = list(state.attributes.get("options", [])) if state else []
    known: dict[str, tuple[Any, Any]] = {
        str(marker): (marker, validator)
        for schema in (
            schemas.battery_schema(),
            schemas.control_schema(),
            schemas.control_select_schema(modes),
            await schemas.system_schema(hass),
            schemas.grid_limit_schema(),
            schemas.pv_path_schema(),
        )
        for marker, validator in schema.schema.items()
    }
    fields: dict[Any, Any] = {vol.Required(CONF_NAME): TextSelector()}
    if not further:
        fields |= question(kind)
    for key in field_keys(kind, data, further):
        if key not in known:
            continue  # no forecast integration installed
        if key == CONF_PV_PATH and not entry.options.get(CONF_DISCHARGE_POWER_NUMBER):
            continue  # nothing to be limited by
        marker, validator = known[key]
        if key in _REQUIRED or (further and key == CONF_PV_POWER):
            marker = vol.Required(key)
        fields[marker] = validator
    return vol.Schema(fields)


def take(schema: vol.Schema, data: dict[str, Any], user_input: Mapping[str, Any]) -> dict[str, Any]:
    """The data with the values of a submitted form; a section that was not sent is kept."""
    values = schemas.flatten(dict(user_input))
    if schemas.ADVANCED not in user_input:
        values = {k: v for k, v in data.items() if SECTIONS.get(k)} | values
    return schemas.merged_options(schema, data, values)


def clean(kind: str, data: Mapping[str, Any], further: bool) -> dict[str, Any]:
    """What is stored: without the fields that do not fit (any more)."""
    keys = {*field_keys(kind, data, further)}
    if kind in QUESTIONS and not further:
        keys.add(QUESTIONS[kind][0])
    return {key: value for key, value in data.items() if key in keys}


def suggest_modes(hass: HomeAssistant, data: dict[str, Any]) -> dict[str, Any]:
    """Suggest an assignment for a newly chosen mode select."""
    state = hass.states.get(data.get(CONF_MODE_SELECT) or "")
    modes = list(state.attributes.get("options", [])) if state else []
    kept = {k: v for k, v in data.items() if k not in schemas.SELECT_OPTION_KEYS or v in modes}
    if any(key in kept for key in schemas.SELECT_OPTION_KEYS):
        return kept
    return kept | schemas.suggest_select_mapping(modes, bool(data.get(CONF_DISCHARGE_POWER_NUMBER)))


def _candidate(
    entry: ConfigEntry, kind: str, data: Mapping[str, Any], own_id: str | None
) -> dict[str, Any]:
    """The options as they would be with this device."""
    parts = [
        (sub.subentry_type, data if sub.subentry_id == own_id else sub.data)
        for sub in entry.subentries.values()
    ]
    if own_id is None:
        parts.append((kind, data))
    others = {k: v for k, v in entry.options.items() if k not in ALL_KEYS and k != CONF_PV_SYSTEMS}
    return others | flatten(parts)


def _incomplete(kind: str, data: Mapping[str, Any]) -> dict[str, str]:
    """Something without which the device makes no sense."""
    if kind == SUBENTRY_PV and not (
        data.get(CONF_PV_PRODUCTION) or data.get(CONF_PV_FORECAST_ENTRY)
    ):
        return {"base": "pv_incomplete"}
    if kind != SUBENTRY_INVERTER:
        return {}
    control = data.get(CONF_INVERTER_CONTROL)
    if control == InverterControl.POWER and not (
        data.get(CONF_DISCHARGE_POWER_NUMBER) or data.get(CONF_DISCHARGE_SWITCH)
    ):
        return {"base": "control_required"}
    if control == InverterControl.MODE and not any(
        data.get(key) for key in schemas.SELECT_OPTION_KEYS
    ):
        return {"base": "select_mapping_required"}
    return {}


def _grid_limit(hass: HomeAssistant, data: Mapping[str, Any]) -> dict[str, str]:
    """A limit per phase needs a power sensor for each of the three phases."""
    sensors = data.get(CONF_PHASE_POWER) or []
    if err := schemas.check_unit(hass, sensors, schemas.POWER_UNITS, "unit_power"):
        return {CONF_PHASE_POWER: err}
    if (sensors or data.get(CONF_MAX_PHASE_IMPORT)) and len(set(sensors)) != 3:
        return {CONF_PHASE_POWER: "three_phases"}
    if sensors and not data.get(CONF_MAX_PHASE_IMPORT):
        return {CONF_MAX_PHASE_IMPORT: "phase_limit_missing"}
    return {}


def validate(
    hass: HomeAssistant,
    entry: ConfigEntry,
    kind: str,
    data: Mapping[str, Any],
    own_id: str | None = None,
) -> dict[str, str]:
    """The checks of the settings, limited to the fields of this device."""
    if errors := _incomplete(kind, data):
        return errors
    options = _candidate(entry, kind, data, own_id)
    found: dict[str, str] = {}
    if kind == SUBENTRY_BATTERY:
        defaults = schemas.schema_defaults(schemas.battery_schema())
        found |= schemas.validate_battery(hass, defaults | options, entry.entry_id)
    if kind in (SUBENTRY_BATTERY, SUBENTRY_INVERTER):
        found |= schemas.validate_control(hass, options, entry.entry_id)
    found |= schemas.validate_measurement(hass, options, options)
    found |= _grid_limit(hass, options)
    own = {*DEVICE_KEYS[kind]}
    if kind in (SUBENTRY_INVERTER, SUBENTRY_PV):
        own.add("base")  # grid friendly operation needs both
    return {key: code for key, code in found.items() if key in own}


def visible_errors(errors: Mapping[str, str]) -> dict[str, str]:
    """An error of a collapsed field is shown above the form."""
    return {"base" if key in SECTIONS else key: code for key, code in errors.items()}

"""The energy system as devices: battery, inverter, PV system and grid meter.

Every device is a config subentry. Planning, control and balance keep reading the
flat options of the config entry; ``sync`` keeps both sides equal. That needs no
separate migration: options without devices (the first setup, or an installation
from before version 2) create the devices, and an older version still finds
complete options.

``entry.data`` remembers both sides as they were after the last sync, which tells
the side that has been changed since.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
import logging
from types import MappingProxyType
from typing import Any, Final

from homeassistant.config_entries import ConfigEntry, ConfigSubentry
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr, entity_registry as er

from .const import (
    CONF_BATTERY_AC_CHARGE_POWER,
    CONF_BATTERY_CHARGING,
    CONF_BATTERY_PHASE,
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
    CONF_INVERTER_CONTROL,
    CONF_LAYOUT,
    CONF_MAX_CHARGE_W,
    CONF_MAX_DISCHARGE_W,
    CONF_MAX_GRID_IMPORT,
    CONF_MAX_PHASE_IMPORT,
    CONF_MAX_SOC,
    CONF_MIN_SOC,
    CONF_MODE_SELECT,
    CONF_PHASE_POWER,
    CONF_PV_FORECAST_ENTRY,
    CONF_PV_FORECAST_FACTOR,
    CONF_PV_HINT_KWH,
    CONF_PV_LEARN,
    CONF_PV_PATH,
    CONF_PV_POWER,
    CONF_PV_PRODUCTION,
    CONF_PV_SYSTEMS,
    CONF_REGULATION_INTERVAL,
    CONF_SELECT_CHARGE,
    CONF_SELECT_DISCHARGE,
    CONF_SELECT_FEED_IN,
    CONF_SELECT_HOLD,
    CONF_SOC_ENTITY,
    CONF_SOC_ESTIMATE,
    CONF_SOC_FALLBACK,
    CONF_USE_MEASURED_EFFICIENCY,
    CONF_WAKE_PULSE,
    CONF_WAKE_PULSE_SECONDS,
    DEFAULT_PV_FORECAST_FACTOR,
    SUBENTRY_BATTERY,
    SUBENTRY_INVERTER,
    SUBENTRY_METER,
    SUBENTRY_PV,
    BatteryCharging,
    InverterControl,
    Layout,
    PvPath,
)

_LOGGER = logging.getLogger(__name__)

# Option keys per device type. Every key belongs to exactly one type.
DEVICE_KEYS: Final[dict[str, tuple[str, ...]]] = {
    SUBENTRY_BATTERY: (
        CONF_SOC_ENTITY,
        CONF_CAPACITY_KWH,
        CONF_MAX_CHARGE_W,
        CONF_CHARGE_SWITCH,
        CONF_CHARGE_POWER_NUMBER,
        CONF_BATTERY_AC_CHARGE_POWER,
        CONF_MIN_SOC,
        CONF_MAX_SOC,
        CONF_EFFICIENCY,
        CONF_USE_MEASURED_EFFICIENCY,
        CONF_SOC_FALLBACK,
        CONF_SOC_ESTIMATE,
        CONF_WAKE_PULSE,
        CONF_WAKE_PULSE_SECONDS,
        CONF_CHARGE_ENERGY,
        CONF_DISCHARGE_ENERGY,
        CONF_GRID_CHARGE_ENERGY,
    ),
    SUBENTRY_INVERTER: (
        CONF_MAX_DISCHARGE_W,
        CONF_PV_POWER,
        CONF_DISCHARGE_POWER_NUMBER,
        CONF_MODE_SELECT,
        CONF_SELECT_CHARGE,
        CONF_SELECT_HOLD,
        CONF_SELECT_DISCHARGE,
        CONF_SELECT_FEED_IN,
        CONF_BATTERY_POWER,
        CONF_BATTERY_POWER_CHARGE_POSITIVE,
        CONF_DISCHARGE_SWITCH,
        CONF_DISCHARGE_MODE,
        CONF_DISCHARGE_FIXED_W,
        CONF_REGULATION_INTERVAL,
    ),
    SUBENTRY_PV: (
        CONF_PV_PRODUCTION,
        CONF_PV_PATH,
        CONF_PV_FORECAST_ENTRY,
        CONF_PV_FORECAST_FACTOR,
        CONF_PV_LEARN,
        CONF_PV_HINT_KWH,
    ),
    SUBENTRY_METER: (
        CONF_GRID_POWER,
        CONF_GRID_EXPORT_POWER,
        CONF_MAX_GRID_IMPORT,
        CONF_PHASE_POWER,
        CONF_MAX_PHASE_IMPORT,
        CONF_BATTERY_PHASE,
    ),
}
ALL_KEYS: Final = frozenset(key for keys in DEVICE_KEYS.values() for key in keys)
# What a further device of a type adds; everything else is taken from the first one.
FURTHER_KEYS: Final[dict[str, tuple[str, ...]]] = {
    SUBENTRY_INVERTER: (CONF_PV_POWER,),
    SUBENTRY_PV: (
        CONF_PV_PRODUCTION,
        CONF_PV_PATH,
        CONF_PV_FORECAST_ENTRY,
        CONF_PV_FORECAST_FACTOR,
    ),
}
# Lists that are joined over all devices of the type.
JOINED_KEYS: Final = frozenset({CONF_PV_POWER, CONF_PV_PRODUCTION, CONF_PV_FORECAST_ENTRY})
# A device exists when one of these is set; the first entity also gives it its name.
ANCHORS: Final[dict[str, tuple[str, ...]]] = {
    SUBENTRY_BATTERY: (CONF_SOC_ENTITY,),
    SUBENTRY_INVERTER: (
        CONF_DISCHARGE_POWER_NUMBER,
        CONF_MODE_SELECT,
        CONF_PV_POWER,
        CONF_BATTERY_POWER,
        CONF_DISCHARGE_SWITCH,
        CONF_MAX_DISCHARGE_W,
    ),
    SUBENTRY_PV: (CONF_PV_PRODUCTION, CONF_PV_FORECAST_ENTRY),
    SUBENTRY_METER: (CONF_GRID_POWER,),
}
# Without these the planner cannot work.
REQUIRED: Final[dict[str, tuple[str, ...]]] = {
    SUBENTRY_BATTERY: (CONF_SOC_ENTITY, CONF_CAPACITY_KWH),
    SUBENTRY_INVERTER: (CONF_MAX_DISCHARGE_W,),
}
# Fields of a battery that is charged through its own switch or power setting.
OWN_CHARGING: Final = (
    CONF_CHARGE_SWITCH,
    CONF_CHARGE_POWER_NUMBER,
    CONF_BATTERY_AC_CHARGE_POWER,
    CONF_WAKE_PULSE,
)
NAMES: Final[dict[str, tuple[str, str]]] = {
    SUBENTRY_BATTERY: ("Batterie", "Battery"),
    SUBENTRY_INVERTER: ("Wechselrichter", "Inverter"),
    SUBENTRY_PV: ("PV-Anlage", "PV system"),
    SUBENTRY_METER: ("Stromzähler", "Grid meter"),
}
DATA_SYNCED: Final = "synced"  # entry.data: both sides after the last sync


def as_list(value: Any) -> list[Any]:
    """Options from version 0.1 hold a single entity where a list is expected."""
    if value in (None, ""):
        return []
    return list(value) if isinstance(value, list | tuple) else [value]


def of_type(entry: ConfigEntry, kind: str) -> list[ConfigSubentry]:
    """Devices of a type, the leading one first."""
    return [sub for sub in entry.subentries.values() if sub.subentry_type == kind]


def _charged_by_inverter(options: Mapping[str, Any]) -> bool:
    """A hybrid inverter; settings from before 2.0 often do not name the installation."""
    layout = options.get(CONF_LAYOUT)
    if layout == Layout.HYBRID:
        return True
    return layout != Layout.PORTABLE and bool(
        options.get(CONF_BATTERY_POWER) or options.get(CONF_MODE_SELECT)
    )


def control_kind(
    kind: str, data: Mapping[str, Any], options: Mapping[str, Any] | None = None
) -> dict[str, str]:
    """How a device is charged or controlled, derived from its fields and all options."""
    if kind == SUBENTRY_BATTERY:
        own = any(data.get(key) for key in OWN_CHARGING) or not _charged_by_inverter(options or {})
        return {CONF_BATTERY_CHARGING: (BatteryCharging.OWN if own else BatteryCharging.INVERTER)}
    if kind == SUBENTRY_INVERTER:
        control = InverterControl.NONE
        if data.get(CONF_MODE_SELECT):
            control = InverterControl.MODE
        elif data.get(CONF_DISCHARGE_POWER_NUMBER) or data.get(CONF_DISCHARGE_SWITCH):
            control = InverterControl.POWER
        return {CONF_INVERTER_CONTROL: control}
    return {}


def flatten(devices: Iterable[tuple[str, Mapping[str, Any]]]) -> dict[str, Any]:
    """The flat options a list of (type, data) stands for."""
    grouped: dict[str, list[Mapping[str, Any]]] = {}
    for kind, data in devices:
        if kind in DEVICE_KEYS:
            grouped.setdefault(kind, []).append(data)
    flat: dict[str, Any] = {}
    for kind, group in grouped.items():
        flat |= {key: group[0][key] for key in DEVICE_KEYS[kind] if key in group[0]}
        if len(group) == 1:
            continue
        for key in JOINED_KEYS.intersection(DEVICE_KEYS[kind]):
            if joined := list(dict.fromkeys(v for data in group for v in as_list(data.get(key)))):
                flat[key] = joined
    if len(systems := grouped.get(SUBENTRY_PV, [])) > 1:
        # Every PV system has its own factor and path, which the flat options cannot express.
        flat[CONF_PV_SYSTEMS] = [
            {
                CONF_PV_PRODUCTION: as_list(data.get(CONF_PV_PRODUCTION)),
                CONF_PV_PATH: data.get(CONF_PV_PATH, PvPath.AUTO.value),
                CONF_PV_FORECAST_ENTRY: as_list(data.get(CONF_PV_FORECAST_ENTRY)),
                CONF_PV_FORECAST_FACTOR: data.get(
                    CONF_PV_FORECAST_FACTOR, DEFAULT_PV_FORECAST_FACTOR
                ),
            }
            for data in systems
        ]
    return flat


def entry_flat(entry: ConfigEntry) -> dict[str, Any]:
    """The flat options of the devices of an entry."""
    return flatten((sub.subentry_type, sub.data) for sub in entry.subentries.values())


def device_part(options: Mapping[str, Any]) -> dict[str, Any]:
    """The options that belong to devices."""
    return {key: value for key, value in options.items() if key in ALL_KEYS}


def missing_devices(options: Mapping[str, Any]) -> list[str]:
    """Device types the planner cannot work without."""
    return [
        kind
        for kind, keys in REQUIRED.items()
        if any(options.get(key) in (None, "") for key in keys)
    ]


def _first_data(
    kind: str, options: Mapping[str, Any], devices: list[ConfigSubentry]
) -> dict[str, Any]:
    """Data of the leading device so that all devices of the type result in ``options``."""
    data = {key: options[key] for key in DEVICE_KEYS[kind] if key in options}
    if len(devices) > 1:
        for key in JOINED_KEYS.intersection(data):
            others = {v for sub in devices[1:] for v in as_list(sub.data.get(key))}
            data[key] = [v for v in as_list(data[key]) if v not in others]
            if not data[key]:
                del data[key]
    return data


def _further_data(sub: ConfigSubentry, options: Mapping[str, Any]) -> dict[str, Any]:
    """A further device keeps what the options still contain."""
    data = dict(sub.data)
    for key in JOINED_KEYS.intersection(data):
        allowed = as_list(options.get(key))
        data[key] = [v for v in as_list(data[key]) if v in allowed]
    return data


def default_name(hass: HomeAssistant, kind: str) -> str:
    """Name of the type in the server language."""
    german = str(hass.config.language or "en").lower().startswith("de")
    return NAMES[kind][0 if german else 1]


def new_name(hass: HomeAssistant, entry: ConfigEntry, kind: str) -> str:
    """Name for a further device without a known one: numbered if the type is taken."""
    base = default_name(hass, kind)
    taken = {sub.title for sub in of_type(entry, kind)}
    if base not in taken:
        return base
    number = 2
    while f"{base} {number}" in taken:
        number += 1
    return f"{base} {number}"


def _name(hass: HomeAssistant, kind: str, data: Mapping[str, Any]) -> str:
    """Name of the device behind the first entity, otherwise the type."""
    entities = er.async_get(hass)
    for key in ANCHORS[kind]:
        for value in as_list(data.get(key)):
            entity = entities.async_get(value) if isinstance(value, str) else None
            if entity is None or entity.device_id is None:
                continue
            device = dr.async_get(hass).async_get(entity.device_id)
            if device is not None and (name := device.name_by_user or device.name):
                return name
    return default_name(hass, kind)


def _planned_devices(
    hass: HomeAssistant, entry: ConfigEntry, options: Mapping[str, Any]
) -> dict[str, tuple[str, str, dict[str, Any]]]:
    """The devices ``options`` stand for as id (new ones: the type) -> (type, title, data)."""
    result: dict[str, tuple[str, str, dict[str, Any]]] = {}
    for kind, anchors in ANCHORS.items():
        devices = of_type(entry, kind)
        if any(options.get(key) for key in anchors):
            data = _first_data(kind, options, devices)
            data |= control_kind(kind, data, options)
            if devices:
                result[devices[0].subentry_id] = (kind, devices[0].title, data)
            else:
                result[kind] = (kind, _name(hass, kind, data), data)
        for sub in devices[1:]:
            result[sub.subentry_id] = (kind, sub.title, _further_data(sub, options))
    # A hybrid inverter also provides the values of battery, PV and meter: only it gets its name.
    inverters = {title for kind, title, _data in result.values() if kind == SUBENTRY_INVERTER}
    for key, (kind, title, data) in result.items():
        if key == kind and kind != SUBENTRY_INVERTER and title in inverters:
            result[key] = (kind, default_name(hass, kind), data)
    return result


def _same(key: str, before: Any, after: Any) -> bool:
    """Same setting; the order of a joined list does not matter."""
    if key in JOINED_KEYS:
        return set(as_list(before)) == set(as_list(after))
    return bool(before == after)


def _apply_options(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Create or change the devices so that they match the options."""
    planned = _planned_devices(hass, entry, entry.options)
    flat = flatten((kind, data) for kind, _title, data in planned.values())
    if not all(_same(key, entry.options.get(key), v) for key, v in device_part(flat).items()):
        return False
    manager = hass.config_entries
    for sub in list(entry.subentries.values()):
        if sub.subentry_type in DEVICE_KEYS and sub.subentry_id not in planned:
            manager.async_remove_subentry(entry, sub.subentry_id)
    for key, (kind, title, data) in planned.items():
        if (known := entry.subentries.get(key)) is not None:
            manager.async_update_subentry(entry, known, data=data)
            continue
        manager.async_add_subentry(
            entry,
            ConfigSubentry(
                data=MappingProxyType(data), subentry_type=kind, title=title, unique_id=None
            ),
        )
    return True


def _only_removed(before: Mapping[str, Any], now: Mapping[str, Any]) -> bool:
    """Nothing new and nothing changed since the last sync, there is only less."""
    return all(
        set(as_list(value)) <= set(as_list(before.get(key)))
        if key in JOINED_KEYS
        else value == before.get(key)
        for key, value in now.items()
        if key != CONF_PV_SYSTEMS
    )


def sync(hass: HomeAssistant, entry: ConfigEntry, first: bool = False) -> bool:
    """Bring devices and options to the same state; False if that is not possible.

    Options that changed since the last time win: they come from the settings, the
    first setup or an older version. Otherwise the devices are the newer ones.

    ``first``: the first time since Home Assistant started. Devices that are missing then
    were removed under an older version, which lists them without using them: this version
    notices a removal at once. They are created again from the options.
    """
    synced = entry.data.get(DATA_SYNCED) or {}
    options = dict(entry.options)
    before, now = synced.get("devices") or {}, entry_flat(entry)
    removed_before = first and before != now and _only_removed(before, now)
    if removed_before or synced.get("options") != device_part(options):
        if not _apply_options(hass, entry):
            _LOGGER.error("%s: the options do not fit into devices", entry.title)
            return False
    elif before != now:
        options = {k: v for k, v in options.items() if k not in ALL_KEYS}
    flat = entry_flat(entry)
    options.pop(CONF_PV_SYSTEMS, None)
    options |= flat
    soc = options.get(CONF_SOC_ENTITY)
    hass.config_entries.async_update_entry(
        entry,
        options=options,
        data={**entry.data, DATA_SYNCED: {"options": device_part(options), "devices": flat}},
        unique_id=soc or entry.unique_id,
    )
    return True

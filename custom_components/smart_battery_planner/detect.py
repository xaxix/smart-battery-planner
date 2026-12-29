"""Auto-detection of suitable entities for the setup wizard.

Brand neutral: candidates are found by domain, device class and unit, then
ranked by keywords in entity id / name. Known integrations (EcoFlow, Zendure,
Anker SOLIX, Tibber, Shelly, ...) only add extra keywords or a bonus - any
other brand with sensible entity names is detected the same way. Results are
only *suggestions*: the user confirms every field in the wizard.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.loader import async_get_integration

from .const import (
    CONF_BATTERY_AC_CHARGE_POWER,
    CONF_CHARGE_ENERGY,
    CONF_CHARGE_POWER_NUMBER,
    CONF_CHARGE_SWITCH,
    CONF_DISCHARGE_ENERGY,
    CONF_DISCHARGE_MODE,
    CONF_DISCHARGE_POWER_NUMBER,
    CONF_DISCHARGE_SWITCH,
    CONF_GRID_CHARGE_ENERGY,
    CONF_GRID_EXPORT_POWER,
    CONF_GRID_POWER,
    CONF_MAX_CHARGE_W,
    CONF_MAX_DISCHARGE_W,
    CONF_MODE_SELECT,
    CONF_PRICE_ENTITY,
    CONF_PRICE_SOURCE,
    CONF_PV_FORECAST_ENTRY,
    CONF_PV_POWER,
    CONF_PV_PRODUCTION,
    CONF_SOC_ENTITY,
    CONF_SOC_FALLBACK,
    DischargeMode,
    Layout,
    PriceSource,
)
from .sources import async_solar_forecast_domains

# Integrations that typically provide home batteries / hybrid inverters.
BATTERY_PLATFORMS = frozenset(
    {
        "ecoflow_cloud",
        "ecoflow",
        "zendure_ha",
        "zendure",
        "anker_solix",
        "huawei_solar",
        "solaredge",
        "sma",
        "fronius",
        "victron",
        "goodwe",
        "solax",
        "foxess",
        "sungrow",
        "growatt_server",
        "e3dc_rscp",
        "sonnenbatterie",
        "sonnen",
        "hoymiles_wifi",
        "opendtu",
        "marstek",
        "solarman",
    }
)
METER_PLATFORMS = frozenset({"shelly", "tibber", "homewizard", "powerfox", "discovergy", "iometer"})
IGNORED_PLATFORMS = frozenset({"mobile_app", "smart_battery_planner", "template_battery"})
MIN_SCORE = 3


@dataclass(frozen=True, slots=True)
class Rule:
    """How to recognise the entity for one config field."""

    domains: tuple[str, ...]
    device_classes: tuple[str, ...] = ()
    keywords: dict[str, int] = field(default_factory=dict)
    negative: tuple[str, ...] = ()
    platform_bonus: dict[str, int] = field(default_factory=dict)


_BATTERY_BONUS = dict.fromkeys(BATTERY_PLATFORMS, 2)

RULES: dict[str, Rule] = {
    CONF_SOC_ENTITY: Rule(
        domains=("sensor",),
        device_classes=("battery",),
        keywords={
            "main battery level": 4,
            "battery level": 2,
            "battery charge": 2,
            "state of charge": 3,
            "soc": 2,
            "ladestand": 3,
            "electric level": 2,
        },
        negative=("phone", "iphone", "ipad", "tablet", "watch", "remote", "slave", "extra battery"),
        platform_bonus={k: 3 for k in BATTERY_PLATFORMS},
    ),
    CONF_CHARGE_POWER_NUMBER: Rule(
        domains=("number", "input_number"),
        keywords={
            "ac charging power": 5,
            "charging power": 3,
            "charge power": 3,
            "grid charge": 3,
            "ladeleistung": 3,
            "input limit": 2,
        },
        negative=("discharge", "entlade", "solar", "pv"),
        platform_bonus=_BATTERY_BONUS,
    ),
    CONF_CHARGE_SWITCH: Rule(
        domains=("switch", "input_boolean"),
        keywords={
            "ac charging": 4,
            "grid charging": 4,
            "charge from grid": 4,
            "netzladen": 4,
            "ac charge": 3,
        },
        negative=("discharge", "ac enabled", "output", "usb", "dc "),
        platform_bonus=_BATTERY_BONUS,
    ),
    CONF_DISCHARGE_POWER_NUMBER: Rule(
        domains=("number", "input_number"),
        keywords={
            "custom load power": 5,
            "permanent watts": 4,
            "discharge power": 4,
            "output limit": 3,
            "output power": 3,
            "feed in": 3,
            "einspeis": 3,
            "load power": 2,
            "entladeleistung": 4,
        },
        negative=("charging", "ac charge"),
        platform_bonus=_BATTERY_BONUS,
    ),
    CONF_PV_POWER: Rule(
        domains=("sensor",),
        device_classes=("power",),
        keywords={
            "inverter output watts": 5,
            "inverter output": 4,
            "inv output": 4,
            "ac output power": 3,
            "output power": 2,
            "wechselrichter": 3,
        },
        negative=(
            "potential",
            "current",
            "temperature",
            "limit",
            "solar 1",
            "solar 2",
            "usb",
            "type-c",
        ),
        platform_bonus=_BATTERY_BONUS,
    ),
    CONF_MODE_SELECT: Rule(
        domains=("select", "input_select"),
        keywords={
            "power supply mode": 5,
            "supply priority": 5,
            "power supply priority": 5,
            "work mode": 3,
            "operating mode": 3,
            "energy mode": 3,
            "betriebsmodus": 3,
            "battery mode": 3,
            "ems mode": 3,
        },
        negative=("fan", "light", "display", "beep", "unit", "language"),
        platform_bonus=_BATTERY_BONUS,
    ),
    CONF_PV_PRODUCTION: Rule(
        domains=("sensor",),
        device_classes=("power",),
        keywords={
            "solar 1 watts": 4,
            "solar 2 watts": 4,
            "solar in power": 4,
            "pv1 input": 4,
            "pv2 input": 4,
            "pv input power": 4,
            "pv power": 3,
            "solar power": 3,
            "pv leistung": 3,
            "pv erzeugung": 3,
        },
        negative=("forecast", "estimate", "prognose", "inverter output", "limit", "max", "today"),
        platform_bonus=_BATTERY_BONUS,
    ),
    CONF_GRID_POWER: Rule(
        domains=("sensor",),
        device_classes=("power",),
        keywords={
            "grid power": 4,
            "netzleistung": 4,
            "total active power": 4,
            "total power": 3,
            "smart meter": 2,
            "net power": 3,
            "3em": 2,
            "em3": 2,
            "hauptzahler": 3,
            "zahler": 2,
            "meter": 1,
        },
        negative=(
            "production",
            "solar",
            "pv",
            "battery",
            "inverter",
            "output",
            "input",
            "charging",
            "channel",
            "phase",
            " l1",
            " l2",
            " l3",
            "max",
            "min",
            "average",
        ),
        platform_bonus=dict.fromkeys(METER_PLATFORMS, 2),
    ),
    CONF_GRID_EXPORT_POWER: Rule(
        domains=("sensor",),
        device_classes=("power",),
        keywords={
            "power production": 4,
            "grid export": 4,
            "export power": 4,
            "einspeiseleistung": 4,
            "returned": 2,
        },
        negative=("solar", "pv", "max", "min", "average", "inverter", "phase", " l1", " l2", " l3"),
        platform_bonus=dict.fromkeys(METER_PLATFORMS, 2),
    ),
    CONF_GRID_CHARGE_ENERGY: Rule(
        domains=("sensor",),
        device_classes=("energy",),
        keywords={"charge energy from ac": 5, "grid charge energy": 5, "ac charge energy": 4},
        negative=("discharge",),
        platform_bonus=_BATTERY_BONUS,
    ),
    CONF_CHARGE_ENERGY: Rule(
        domains=("sensor",),
        device_classes=("energy",),
        keywords={
            "battery charge energy": 4,
            "battery charge": 3,
            "charge energy": 3,
            "charged energy": 3,
            "battery in": 2,
            "energy in": 1,
            "geladen": 3,
        },
        negative=("discharge", "entlad", "solar", "from pv", "today", "daily", "month", "year"),
        platform_bonus=_BATTERY_BONUS,
    ),
    CONF_DISCHARGE_ENERGY: Rule(
        domains=("sensor",),
        device_classes=("energy",),
        keywords={
            "battery discharge energy": 4,
            "battery discharge": 3,
            "discharge energy": 3,
            "discharged energy": 3,
            "battery out": 2,
            "entladen": 3,
        },
        negative=("today", "daily", "month", "year"),
        platform_bonus=_BATTERY_BONUS,
    ),
}

# Energy counters may consist of several sensors of one device (e.g. "from AC" +
# "from DC"); they are summed.
MULTI_FIELDS = frozenset({CONF_CHARGE_ENERGY, CONF_DISCHARGE_ENERGY, CONF_PV_PRODUCTION})

# Other things count charged energy too (e-bikes, cars, power stations): a counter must
# belong to the battery or at least say so.
BATTERY_COUNTERS = frozenset({CONF_CHARGE_ENERGY, CONF_DISCHARGE_ENERGY})
BATTERY_WORDS = ("batter", "akku", "speicher", "storage")

# Fields are assigned in this order; an entity is used for one field only.
FIELD_ORDER = (
    CONF_SOC_ENTITY,
    CONF_CHARGE_ENERGY,
    CONF_DISCHARGE_ENERGY,
    CONF_GRID_CHARGE_ENERGY,
    CONF_CHARGE_POWER_NUMBER,
    CONF_CHARGE_SWITCH,
    CONF_DISCHARGE_POWER_NUMBER,
    CONF_MODE_SELECT,
    CONF_PV_POWER,
    CONF_PV_PRODUCTION,
    CONF_GRID_EXPORT_POWER,
    CONF_GRID_POWER,
)


# Fields that come from the battery / inverter integrations resp. the grid meter.
BATTERY_FIELDS = frozenset(
    {
        CONF_SOC_ENTITY,
        CONF_CHARGE_ENERGY,
        CONF_DISCHARGE_ENERGY,
        CONF_GRID_CHARGE_ENERGY,
        CONF_CHARGE_POWER_NUMBER,
        CONF_CHARGE_SWITCH,
        CONF_DISCHARGE_POWER_NUMBER,
        CONF_MODE_SELECT,
        CONF_PV_POWER,
        CONF_PV_PRODUCTION,
    }
)
METER_FIELDS = frozenset({CONF_GRID_POWER, CONF_GRID_EXPORT_POWER})
CONTROL_FIELDS = (
    CONF_CHARGE_SWITCH,
    CONF_CHARGE_POWER_NUMBER,
    CONF_DISCHARGE_SWITCH,
    CONF_DISCHARGE_POWER_NUMBER,
    CONF_MODE_SELECT,
)


@dataclass(frozen=True, slots=True)
class Installation:
    """Answers of the setup assistant: what the installation consists of."""

    layout: str = Layout.OTHER
    battery: str | None = None  # integration (domain) of the battery
    inverter: str | None = None  # integration of the inverter, if separate
    meter: str | None = None  # integration of the grid meter
    battery_plug: str | None = None  # device id of a smart plug in front of the battery
    inverter_plug: str | None = None  # device id of a smart plug at the inverter

    def allows(self, key: str, platform: str) -> bool:
        """Whether an entity of ``platform`` may be suggested for ``key``."""
        if key in METER_FIELDS and self.meter:
            return platform == self.meter
        devices = {d for d in (self.battery, self.inverter) if d}
        if key in BATTERY_FIELDS and devices:
            return platform in devices
        return True


@dataclass(slots=True)
class Detection:
    """Suggested configuration values and what they were found in."""

    suggestions: dict[str, Any] = field(default_factory=dict)
    integrations: list[str] = field(default_factory=list)

    def summary(self, nothing: str) -> str:
        """Human readable list of detected integrations."""
        return ", ".join(self.integrations) if self.integrations else nothing


@dataclass(frozen=True, slots=True)
class _Candidate:
    entity_id: str
    platform: str
    text: str
    device_class: str | None
    device_id: str | None = None


def _normalize(text: str) -> str:
    text = text.lower().replace("_", " ").replace(".", " ")
    for src, dst in (("ä", "a"), ("ö", "o"), ("ü", "u"), ("ß", "ss")):
        text = text.replace(src, dst)
    return f" {' '.join(text.split())} "


def _candidates(hass: HomeAssistant) -> list[_Candidate]:
    registry = er.async_get(hass)
    result: list[_Candidate] = []
    seen: set[str] = set()
    for entry in registry.entities.values():
        seen.add(entry.entity_id)  # an ignored one must not come back through its state below
        if entry.disabled or entry.platform in IGNORED_PLATFORMS:
            continue
        state = hass.states.get(entry.entity_id)
        device_class = (
            entry.device_class
            or entry.original_device_class
            or (state.attributes.get("device_class") if state else None)
        )
        names = " ".join(filter(None, (entry.entity_id, entry.original_name, entry.name)))
        result.append(
            _Candidate(
                entry.entity_id, entry.platform, _normalize(names), device_class, entry.device_id
            )
        )
    # Entities without unique id (e.g. YAML template sensors) only exist as states.
    for state in hass.states.async_all():
        if state.entity_id in seen:
            continue
        names = f"{state.entity_id} {state.attributes.get('friendly_name', '')}"
        result.append(
            _Candidate(state.entity_id, "", _normalize(names), state.attributes.get("device_class"))
        )
    return result


def _score(rule: Rule, cand: _Candidate) -> int:
    if cand.entity_id.split(".", 1)[0] not in rule.domains:
        return 0
    if rule.device_classes and cand.device_class not in rule.device_classes:
        return 0
    if any(_normalize(neg).strip() in cand.text for neg in rule.negative):
        return 0
    keyword_score = sum(
        weight
        for word, weight in rule.keywords.items()
        if (word in cand.text if len(word) > 4 else f" {word} " in cand.text)
    )
    if keyword_score == 0 and not rule.device_classes:
        return 0
    return keyword_score + rule.platform_bonus.get(cand.platform, 0)


def _tibber_power(cands: list[_Candidate]) -> tuple[str | None, str | None]:
    """Tibber Pulse: 'power' (import) and 'power production' (export)."""
    imp = exp = None
    for cand in cands:
        if cand.platform != "tibber" or cand.device_class != "power":
            continue
        if " production" in cand.text:
            exp = exp or cand.entity_id
        elif cand.text.rstrip().endswith(" power"):
            imp = imp or cand.entity_id
    return imp, exp


def _number_max(hass: HomeAssistant, entity_id: str | None) -> float | None:
    if not entity_id or (state := hass.states.get(entity_id)) is None:
        return None
    if (raw := state.attributes.get("max")) is None:
        return None
    try:
        value = float(raw)
    except (TypeError, ValueError):
        return None
    unit = state.attributes.get("unit_of_measurement")
    if unit == "kW":
        value *= 1000
    return value if 0 < value <= 100000 else None


async def async_detect(
    hass: HomeAssistant,
    exclude: set[str] | None = None,
    installation: Installation | None = None,
) -> Detection:
    """Suggest values for the setup wizard.

    ``exclude`` holds entities that already belong to another battery instance.
    ``installation`` (answers of the assistant) narrows the candidates.
    """
    inst = installation or Installation()
    detection = Detection()
    platforms: set[str] = set()
    cands = [c for c in _candidates(hass) if c.entity_id not in (exclude or set())]
    used = _assign_plugs(cands, inst, detection.suggestions, platforms)
    _assign_entities(cands, detection.suggestions, platforms, inst, used)
    _apply_layout(cands, inst, detection.suggestions)
    _derive_limits(hass, detection.suggestions)
    _detect_price_source(hass, detection.suggestions, platforms)
    await _detect_forecast(hass, detection.suggestions, platforms)
    detection.integrations = sorted(
        [await async_integration_name(hass, p) for p in platforms if p], key=str.lower
    )
    return detection


async def async_detect_device(
    hass: HomeAssistant,
    keys: Iterable[str],
    device_id: str | None,
    exclude: set[str],
    only_device: bool = False,
) -> dict[str, Any]:
    """Suggest the fields ``keys`` of one device of the energy system.

    Entities of the chosen device come first; the rest of the installation fills the
    gaps unless ``only_device`` (a further inverter or PV system).
    """
    everything = [c for c in _candidates(hass) if c.entity_id not in exclude]
    wanted = set(keys)
    pools = [[c for c in everything if c.device_id == device_id]] if device_id else []
    if not only_device:
        pools.append(everything)
    suggestions: dict[str, Any] = {}
    for cands in pools:
        _fill_gaps(cands, wanted, suggestions, device_id)
    _derive_limits(hass, suggestions)
    if CONF_PV_FORECAST_ENTRY in wanted and (free := await _free_forecast(hass, exclude)):
        suggestions[CONF_PV_FORECAST_ENTRY] = [free]
    return {key: value for key, value in suggestions.items() if key in wanted}


def _fill_gaps(
    cands: list[_Candidate],
    wanted: set[str],
    suggestions: dict[str, Any],
    device_id: str | None,
) -> None:
    """Add suggestions for the wanted fields that have none yet."""
    used = {
        entity
        for value in suggestions.values()
        for entity in (value if isinstance(value, list) else [value])
    }
    found: dict[str, Any] = {}
    _assign_entities(cands, found, set(), Installation(), used, device_id)
    for key in wanted - suggestions.keys():
        if key in found:
            suggestions[key] = found[key]


async def _free_forecast(hass: HomeAssistant, exclude: set[str]) -> str | None:
    """The first PV forecast that no other PV system uses."""
    for domain in await async_solar_forecast_domains(hass):
        for entry in hass.config_entries.async_entries(domain):
            if entry.entry_id not in exclude:
                return entry.entry_id
    return None


def _pool(
    key: str, cands: list[_Candidate], used: set[str], inst: Installation
) -> list[_Candidate]:
    """Candidates for one field: unused (the grid charge counter may be shared) and allowed."""
    return [
        c
        for c in cands
        if (key == CONF_GRID_CHARGE_ENERGY or c.entity_id not in used)
        and inst.allows(key, c.platform)
    ]


def _battery_counters(cands: list[_Candidate], device_id: str | None) -> list[_Candidate]:
    """Entities of the battery's device, of battery integrations or named after a battery.

    Without a device (helpers, YAML sensors) nothing speaks against them.
    """
    return [
        c
        for c in cands
        if c.device_id in (None, device_id)
        or c.platform in BATTERY_PLATFORMS
        or any(word in c.text for word in BATTERY_WORDS)
    ]


def _pick(
    key: str,
    cands: list[_Candidate],
    used: set[str],
    fixed: dict[str, str | None],
    inst: Installation,
) -> tuple[_Candidate, list[str]] | None:
    """Best candidate for a field and the entity ids to suggest (several for sums)."""
    if (entity_id := fixed.get(key)) and entity_id not in used:
        best = next(c for c in cands if c.entity_id == entity_id)
        return best, [best.entity_id]
    # The grid charge counter is usually also part of the charge sum.
    pool = _pool(key, cands, used, inst)
    scored = sorted(
        ((score, c) for c in pool if (score := _score(RULES[key], c)) >= MIN_SCORE),
        key=lambda item: -item[0],
    )
    if not scored:
        return None
    best = scored[0][1]
    if key in MULTI_FIELDS and best.device_id is not None:
        group = [c.entity_id for _, c in scored if c.device_id == best.device_id]
        return best, group
    return best, [best.entity_id]


def _assign_entities(
    cands: list[_Candidate],
    suggestions: dict[str, Any],
    platforms: set[str],
    inst: Installation,
    used: set[str],
    device_id: str | None = None,
) -> None:
    """Assign entities field by field; an entity is used for one field only.

    ``device_id``: the device the user chose, else the one with the state of charge counts.
    """
    tibber_import, tibber_export = _tibber_power(cands)
    fixed = {CONF_GRID_POWER: tibber_import, CONF_GRID_EXPORT_POWER: tibber_export}
    fixed = {k: v for k, v in fixed.items() if v and inst.allows(k, "tibber")}
    for key in FIELD_ORDER:
        if key in suggestions:
            continue
        pool = cands
        if key in BATTERY_COUNTERS:
            soc = suggestions.get(CONF_SOC_ENTITY)
            own = device_id or next((c.device_id for c in cands if c.entity_id == soc), None)
            pool = _battery_counters(cands, own)
        if (picked := _pick(key, pool, used, fixed, inst)) is None:
            continue
        best, entity_ids = picked
        suggestions[key] = entity_ids if key in MULTI_FIELDS else entity_ids[0]
        used.update(entity_ids)
        if best.platform:
            platforms.add(best.platform)
    # The inverter output field takes a list (several inverters may feed the house).
    if isinstance(suggestions.get(CONF_PV_POWER), str):
        suggestions[CONF_PV_POWER] = [suggestions[CONF_PV_POWER]]
    # Export sensor only makes sense together with a grid sensor.
    if CONF_GRID_POWER not in suggestions:
        suggestions.pop(CONF_GRID_EXPORT_POWER, None)


def _derive_limits(hass: HomeAssistant, suggestions: dict[str, Any]) -> None:
    """Maximum charge/discharge power from the limits of the detected power numbers."""
    for number_key, limit_key in (
        (CONF_CHARGE_POWER_NUMBER, CONF_MAX_CHARGE_W),
        (CONF_DISCHARGE_POWER_NUMBER, CONF_MAX_DISCHARGE_W),
    ):
        if (value := _number_max(hass, suggestions.get(number_key))) is not None:
            suggestions[limit_key] = value


def _detect_price_source(
    hass: HomeAssistant, suggestions: dict[str, Any], platforms: set[str]
) -> None:
    for domain, source in (("tibber", PriceSource.TIBBER), ("nordpool", PriceSource.NORDPOOL)):
        if hass.config_entries.async_entries(domain):
            suggestions[CONF_PRICE_SOURCE] = source.value
            platforms.add(domain)
            return
    if price_entity := _price_sensor(hass):
        suggestions[CONF_PRICE_SOURCE] = PriceSource.SENSOR.value
        suggestions[CONF_PRICE_ENTITY] = price_entity
        if (entry := er.async_get(hass).async_get(price_entity)) is not None:
            platforms.add(entry.platform)


async def _detect_forecast(
    hass: HomeAssistant, suggestions: dict[str, Any], platforms: set[str]
) -> None:
    for domain in await async_solar_forecast_domains(hass):
        if entries := hass.config_entries.async_entries(domain):
            suggestions[CONF_PV_FORECAST_ENTRY] = [entries[0].entry_id]
            platforms.add(domain)
            return


def _price_sensor(hass: HomeAssistant) -> str | None:
    """A sensor exposing a price forecast list (Nord Pool HACS, EPEX Spot, ENTSO-E, ...)."""
    for state in hass.states.async_all("sensor"):
        attrs = state.attributes
        unit = str(attrs.get("unit_of_measurement", ""))
        if "/kwh" not in unit.lower() and "/mwh" not in unit.lower():
            continue
        for key in ("raw_today", "data", "prices", "prices_today"):
            value = attrs.get(key)
            if isinstance(value, list) and value and isinstance(value[0], dict):
                return state.entity_id
    return None


async def async_integration_name(hass: HomeAssistant, domain: str) -> str:
    """Display name of an integration (raw domain if unknown)."""
    try:
        return (await async_get_integration(hass, domain)).name
    except Exception:  # noqa: BLE001 - unknown/custom domain, show raw name
        return domain


def _plug_entities(cands: list[_Candidate], device_id: str) -> dict[str, str]:
    """Switch, power and energy entity of a smart plug device."""
    found: dict[str, str] = {}
    for cand in cands:
        if cand.device_id != device_id:
            continue
        domain = cand.entity_id.split(".", 1)[0]
        if domain == "switch":
            found.setdefault("switch", cand.entity_id)
        elif cand.device_class in ("power", "energy") and " returned" not in cand.text:
            found.setdefault(cand.device_class, cand.entity_id)
    return found


def _assign_plugs(
    cands: list[_Candidate], inst: Installation, suggestions: dict[str, Any], platforms: set[str]
) -> set[str]:
    """Fields that come directly from the smart plugs named in the assistant."""
    used: set[str] = set()
    targets = (
        (
            inst.battery_plug,
            {
                "switch": CONF_CHARGE_SWITCH,
                "power": CONF_BATTERY_AC_CHARGE_POWER,
                "energy": CONF_GRID_CHARGE_ENERGY,
            },
        ),
        (inst.inverter_plug, {"power": CONF_PV_POWER}),
    )
    for device_id, fields in targets:
        if not device_id:
            continue
        entities = _plug_entities(cands, device_id)
        for kind, key in fields.items():
            if entity_id := entities.get(kind):
                listed = key in (CONF_BATTERY_AC_CHARGE_POWER, CONF_PV_POWER)
                suggestions[key] = [entity_id] if listed else entity_id
                used.add(entity_id)
        platforms.update(c.platform for c in cands if c.device_id == device_id and c.platform)
    return used


def _apply_layout(cands: list[_Candidate], inst: Installation, suggestions: dict[str, Any]) -> None:
    """Defaults that follow from the kind of installation."""
    if inst.layout == Layout.RECOMMEND_ONLY:
        for key in CONTROL_FIELDS:
            suggestions.pop(key, None)
        return
    if inst.layout == Layout.PORTABLE and suggestions.get(CONF_DISCHARGE_POWER_NUMBER):
        # Micro inverters are usually regulated to the grid meter (zero export).
        suggestions.setdefault(CONF_DISCHARGE_MODE, DischargeMode.FOLLOW_GRID.value)
    if inst.layout == Layout.PORTABLE:
        if fallback := _second_soc(cands, inst, suggestions.get(CONF_SOC_ENTITY)):
            suggestions.setdefault(CONF_SOC_FALLBACK, fallback)


def _second_soc(cands: list[_Candidate], inst: Installation, primary: str | None) -> str | None:
    """State of charge as seen by another device (e.g. the micro inverter)."""
    first = next((c for c in cands if c.entity_id == primary), None)
    if first is None:
        return None
    scored = sorted(
        (
            (score, c)
            for c in cands
            if c.device_id != first.device_id
            and inst.allows(CONF_SOC_ENTITY, c.platform)
            and (score := _score(RULES[CONF_SOC_ENTITY], c)) >= MIN_SCORE
        ),
        key=lambda item: -item[0],
    )
    return scored[0][1].entity_id if scored else None

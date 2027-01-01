"""Forms and checks of all settings, shared by setup, options, devices and panel."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import voluptuous as vol

from homeassistant.const import (
    PERCENTAGE,
    STATE_UNAVAILABLE,
    STATE_UNKNOWN,
    UnitOfEnergy,
    UnitOfPower,
    UnitOfTime,
)
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import section
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.selector import (
    BooleanSelector,
    ConfigEntrySelector,
    ConfigEntrySelectorConfig,
    DeviceSelector,
    DeviceSelectorConfig,
    EntityFilterSelectorConfig,
    EntitySelector,
    EntitySelectorConfig,
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TextSelector,
)

from .const import (
    CONF_ALWAYS_CHARGE_PRICE,
    CONF_AWAY_HOURS,
    CONF_AWAY_STATES,
    CONF_BASE_LOAD_W,
    CONF_BATTERY_AC_CHARGE_POWER,
    CONF_BATTERY_PHASE,
    CONF_BATTERY_PLUG,
    CONF_BATTERY_POWER,
    CONF_BATTERY_POWER_CHARGE_POSITIVE,
    CONF_CAPACITY_KWH,
    CONF_CHARGE_ENERGY,
    CONF_CHARGE_POWER_NUMBER,
    CONF_CHARGE_SWITCH,
    CONF_CHEAP_FILL,
    CONF_CHEAP_FILL_HOURS,
    CONF_CHEAP_FILL_PERCENT,
    CONF_CYCLE_COST,
    CONF_DISCHARGE_ENERGY,
    CONF_DISCHARGE_FIXED_W,
    CONF_DISCHARGE_MODE,
    CONF_DISCHARGE_POWER_NUMBER,
    CONF_DISCHARGE_SWITCH,
    CONF_EFFICIENCY,
    CONF_FEED_IN_ENTITY,
    CONF_FEED_IN_PRICE,
    CONF_FEED_IN_SOURCE,
    CONF_FULL_CHARGE_DAYS,
    CONF_GRID_CHARGE_ENERGY,
    CONF_GRID_EXPORT_POWER,
    CONF_GRID_FRIENDLY,
    CONF_GRID_FRIENDLY_RESERVE,
    CONF_GRID_POWER,
    CONF_GRID_SIGNAL,
    CONF_GRID_SIGNAL_ENTITY,
    CONF_GRID_SIGNAL_HIGH_MEANS,
    CONF_INSTALL_BATTERY,
    CONF_INSTALL_INVERTER,
    CONF_INSTALL_METER,
    CONF_INVERTER_PLUG,
    CONF_LAYOUT,
    CONF_LEARNING_DAYS,
    CONF_LOAD_MARGIN,
    CONF_LOAD_SHARE,
    CONF_MAX_CHARGE_W,
    CONF_MAX_DISCHARGE_W,
    CONF_MAX_GRID_IMPORT,
    CONF_MAX_PHASE_IMPORT,
    CONF_MAX_SOC,
    CONF_MIN_SOC,
    CONF_MODE_SELECT,
    CONF_NEGATIVE_PRICE_CHARGE,
    CONF_NORDPOOL_ENTRY,
    CONF_PHASE_POWER,
    CONF_PRESENCE_ENTITY,
    CONF_PRICE_ENTITY,
    CONF_PRICE_MARKUP,
    CONF_PRICE_SOURCE,
    CONF_PRICE_VAT,
    CONF_PV_FORECAST_ENTRY,
    CONF_PV_FORECAST_FACTOR,
    CONF_PV_HINT_KWH,
    CONF_PV_LEARN,
    CONF_PV_PATH,
    CONF_PV_POWER,
    CONF_PV_PRODUCTION,
    CONF_REGULATION_INTERVAL,
    CONF_RETURN_ENTITY,
    CONF_SELECT_CHARGE,
    CONF_SELECT_DISCHARGE,
    CONF_SELECT_FEED_IN,
    CONF_SELECT_HOLD,
    CONF_SOC_ENTITY,
    CONF_SOC_ESTIMATE,
    CONF_SOC_FALLBACK,
    CONF_TIBBER_HOME,
    CONF_USE_MEASURED_EFFICIENCY,
    CONF_WAKE_PULSE,
    CONF_WAKE_PULSE_SECONDS,
    DEFAULT_BASE_LOAD_W,
    DEFAULT_CHEAP_FILL_HOURS,
    DEFAULT_CHEAP_FILL_PERCENT,
    DEFAULT_CYCLE_COST,
    DEFAULT_DISCHARGE_FIXED_W,
    DEFAULT_EFFICIENCY,
    DEFAULT_FEED_IN_PRICE,
    DEFAULT_FULL_CHARGE_DAYS,
    DEFAULT_GRID_FRIENDLY_RESERVE,
    DEFAULT_LEARNING_DAYS,
    DEFAULT_LOAD_MARGIN,
    DEFAULT_LOAD_SHARE,
    DEFAULT_MAX_SOC,
    DEFAULT_MIN_SOC,
    DEFAULT_PRICE_MARKUP,
    DEFAULT_PRICE_VAT,
    DEFAULT_PV_FORECAST_FACTOR,
    DEFAULT_PV_HINT_KWH,
    DEFAULT_REGULATION_INTERVAL,
    DEFAULT_WAKE_PULSE_SECONDS,
    DOMAIN,
    BatteryPhase,
    CheapFill,
    DischargeMode,
    FeedInSource,
    GridSignal,
    Layout,
    PriceSource,
    PvPath,
    SignalMeaning,
)
from .detect import IGNORED_PLATFORMS, Installation, async_integration_name
from .presence import DEFAULT_AWAY_HOURS
from .sources import async_solar_forecast_domains

SELECT_OPTION_KEYS = (
    CONF_SELECT_CHARGE,
    CONF_SELECT_HOLD,
    CONF_SELECT_DISCHARGE,
    CONF_SELECT_FEED_IN,
)

# Keywords to suggest which option of a mode select fits which action.
_FORCE_HINTS = (
    "force charge",
    "forced charge",
    "grid charg",
    "charge from grid",
    "eco charge",
    "zwangslad",
    "netzlad",
)
_STORE_HINTS = ("storage", "speicher", "backup", "reserve")
_HOLD_HINTS = ("hold", "halten", "standby", "stand-by", "idle", "pause", "freeze")
_DISCHARGE_HINTS = ("supply", "self", "eigen", "discharge", "entlad", "load first", "auto")
_FEED_IN_HINTS = ("feed", "export", "einspeis", "grid first", "supply")

# Optional entity fields: they are stored only when set, so they can be cleared.
OPTIONAL_ENTITY_KEYS = (
    CONF_PRICE_ENTITY,
    CONF_NORDPOOL_ENTRY,
    CONF_TIBBER_HOME,
    CONF_CHARGE_SWITCH,
    CONF_CHARGE_POWER_NUMBER,
    CONF_DISCHARGE_SWITCH,
    CONF_DISCHARGE_POWER_NUMBER,
    CONF_GRID_POWER,
    CONF_GRID_EXPORT_POWER,
    CONF_PV_POWER,
    CONF_BATTERY_AC_CHARGE_POWER,
    CONF_BATTERY_POWER,
    CONF_CHARGE_ENERGY,
    CONF_DISCHARGE_ENERGY,
    CONF_GRID_CHARGE_ENERGY,
    CONF_PV_FORECAST_ENTRY,
    CONF_PV_PRODUCTION,
    CONF_ALWAYS_CHARGE_PRICE,
    CONF_MAX_GRID_IMPORT,
    CONF_PHASE_POWER,
    CONF_MAX_PHASE_IMPORT,
    CONF_GRID_SIGNAL_ENTITY,
    CONF_MODE_SELECT,
    *SELECT_OPTION_KEYS,
    CONF_SOC_FALLBACK,
)


# Fields shown in collapsed sections; everything else is always visible.
ADVANCED = "advanced"
GRID_FRIENDLY_SECTION = "grid_friendly_options"
CHEAP_FILL_SECTION = "cheap_fill_options"
SECTION_KEYS = (ADVANCED, CHEAP_FILL_SECTION, GRID_FRIENDLY_SECTION)
FIELD_SECTIONS: dict[str, str] = {
    # battery
    CONF_MIN_SOC: ADVANCED,
    CONF_MAX_SOC: ADVANCED,
    CONF_EFFICIENCY: ADVANCED,
    CONF_USE_MEASURED_EFFICIENCY: ADVANCED,
    CONF_SOC_FALLBACK: ADVANCED,
    CONF_SOC_ESTIMATE: ADVANCED,
    # assistant: only needed if the detection picks the wrong entities
    CONF_INSTALL_BATTERY: ADVANCED,
    CONF_INSTALL_INVERTER: ADVANCED,
    CONF_INSTALL_METER: ADVANCED,
    CONF_BATTERY_PLUG: ADVANCED,
    CONF_INVERTER_PLUG: ADVANCED,
    # prices
    CONF_TIBBER_HOME: ADVANCED,
    CONF_PRICE_MARKUP: ADVANCED,
    CONF_PRICE_VAT: ADVANCED,
    # control
    CONF_DISCHARGE_SWITCH: ADVANCED,
    CONF_DISCHARGE_MODE: ADVANCED,
    CONF_DISCHARGE_FIXED_W: ADVANCED,
    CONF_REGULATION_INTERVAL: ADVANCED,
    CONF_WAKE_PULSE: ADVANCED,
    CONF_WAKE_PULSE_SECONDS: ADVANCED,
    # measurement
    CONF_GRID_EXPORT_POWER: ADVANCED,
    CONF_MAX_GRID_IMPORT: ADVANCED,
    CONF_PHASE_POWER: ADVANCED,
    CONF_MAX_PHASE_IMPORT: ADVANCED,
    CONF_BATTERY_PHASE: ADVANCED,
    CONF_BATTERY_AC_CHARGE_POWER: ADVANCED,
    CONF_BATTERY_POWER: ADVANCED,
    CONF_BATTERY_POWER_CHARGE_POSITIVE: ADVANCED,
    CONF_GRID_CHARGE_ENERGY: ADVANCED,
    CONF_PV_PATH: ADVANCED,
    CONF_PV_FORECAST_FACTOR: ADVANCED,
    CONF_PV_LEARN: ADVANCED,
    CONF_PV_HINT_KWH: ADVANCED,
    CONF_BASE_LOAD_W: ADVANCED,
    CONF_LEARNING_DAYS: ADVANCED,
    CONF_LOAD_SHARE: ADVANCED,
    CONF_AWAY_STATES: ADVANCED,
    CONF_AWAY_HOURS: ADVANCED,
    CONF_RETURN_ENTITY: ADVANCED,
    # strategy
    CONF_CYCLE_COST: ADVANCED,
    CONF_CHEAP_FILL_HOURS: CHEAP_FILL_SECTION,
    CONF_CHEAP_FILL_PERCENT: CHEAP_FILL_SECTION,
    CONF_GRID_SIGNAL: GRID_FRIENDLY_SECTION,
    CONF_GRID_SIGNAL_ENTITY: GRID_FRIENDLY_SECTION,
    CONF_GRID_SIGNAL_HIGH_MEANS: GRID_FRIENDLY_SECTION,
    CONF_GRID_FRIENDLY_RESERVE: GRID_FRIENDLY_SECTION,
}


def sectioned(
    schema: vol.Schema, sections: dict[str, str] | None = None, collapsed: bool = True
) -> vol.Schema:
    """Move fields of a flat schema into collapsible sections.

    A section is shown where its first field was, so options stay next to the
    setting they belong to; "Advanced" always comes last.
    """
    sections = FIELD_SECTIONS if sections is None else sections
    groups: dict[str, dict[Any, Any]] = {}
    order: list[Any] = []  # field markers and section names in display order
    for marker, validator in schema.schema.items():
        if name := sections.get(str(marker)):
            if name not in groups and name != ADVANCED:
                order.append(name)
            groups.setdefault(name, {})[marker] = validator
        else:
            order.append(marker)
    if ADVANCED in groups:
        order.append(ADVANCED)
    result: dict[Any, Any] = {}
    for item in order:
        if isinstance(item, str):
            # No default on the section marker: the frontend would use it as the
            # section's initial data and ignore the suggested values inside.
            result[vol.Optional(item)] = section(vol.Schema(groups[item]), {"collapsed": collapsed})
        else:
            result[item] = schema.schema[item]
    return vol.Schema(result)


def schema_defaults(schema: vol.Schema) -> dict[str, Any]:
    """Schema defaults, shown for settings an older version did not store yet."""
    return {
        str(marker): marker.default()
        for marker in schema.schema
        if isinstance(marker, vol.Optional | vol.Required) and callable(marker.default)
    }


def flatten(user_input: dict[str, Any], names: Any = SECTION_KEYS) -> dict[str, Any]:
    """Section values back to a flat mapping (as stored in the options)."""
    flat: dict[str, Any] = {}
    for key, value in user_input.items():
        if key in names and isinstance(value, dict):
            flat.update(value)
        else:
            flat[key] = value
    return flat


def _number(minimum: float, maximum: float, step: float, unit: str | None = None) -> NumberSelector:
    config = NumberSelectorConfig(min=minimum, max=maximum, step=step, mode=NumberSelectorMode.BOX)
    if unit:
        config["unit_of_measurement"] = unit
    return NumberSelector(config)


def _entity(domains: list[str], device_class: str | list[str] | None = None) -> EntitySelector:
    config = EntitySelectorConfig(domain=domains)
    if device_class:
        config["device_class"] = device_class
    return EntitySelector(config)


POWER_SENSOR = _entity(["sensor"], "power")
PRESENCE_ENTITY = _entity(
    [
        "input_select", "select", "sensor", "binary_sensor", "input_boolean", "switch",
        "person", "group", "zone", "device_tracker",
    ]
)  # fmt: skip
POWER_SENSORS = EntitySelector(
    EntitySelectorConfig(domain=["sensor"], device_class="power", multiple=True)
)
ENERGY_SENSOR = _entity(["sensor"], "energy")
ENERGY_SENSORS = EntitySelector(
    EntitySelectorConfig(domain=["sensor"], device_class="energy", multiple=True)
)


INSTALLATION_KEYS = (
    CONF_LAYOUT,
    CONF_INSTALL_BATTERY,
    CONF_INSTALL_INVERTER,
    CONF_INSTALL_METER,
    CONF_BATTERY_PLUG,
    CONF_BATTERY_POWER,
    CONF_BATTERY_POWER_CHARGE_POSITIVE,
    CONF_INVERTER_PLUG,
)


async def _integration_options(hass: HomeAssistant) -> list[SelectOptionDict]:
    """Integrations that provide entities in this installation (for the assistant)."""
    domains = {
        entry.platform
        for entry in er.async_get(hass).entities.values()
        if not entry.disabled and entry.platform not in IGNORED_PLATFORMS
    }
    options = [
        SelectOptionDict(value=domain, label=await async_integration_name(hass, domain))
        for domain in domains
    ]
    return sorted(options, key=lambda option: option["label"].lower())


async def installation_schema(hass: HomeAssistant) -> vol.Schema:
    """Setup assistant: kind of installation, integrations and smart plugs."""
    integrations = SelectSelector(
        SelectSelectorConfig(
            options=await _integration_options(hass), mode=SelectSelectorMode.DROPDOWN
        )
    )
    return vol.Schema(
        {
            vol.Required(CONF_LAYOUT, default=Layout.OTHER): SelectSelector(
                SelectSelectorConfig(
                    options=[layout.value for layout in Layout],
                    translation_key="layout",
                    mode=SelectSelectorMode.LIST,
                )
            ),
            vol.Optional(CONF_INSTALL_BATTERY): integrations,
            vol.Optional(CONF_INSTALL_INVERTER): integrations,
            vol.Optional(CONF_INSTALL_METER): integrations,
            vol.Optional(CONF_BATTERY_PLUG): DeviceSelector(
                DeviceSelectorConfig(entity=[EntityFilterSelectorConfig(domain="switch")])
            ),
            vol.Optional(CONF_INVERTER_PLUG): DeviceSelector(
                DeviceSelectorConfig(
                    entity=[EntityFilterSelectorConfig(domain="sensor", device_class="power")]
                )
            ),
        }
    )


def installation_from(data: dict[str, Any]) -> Installation:
    """Assistant answers (as stored in the options) for the detection."""
    return Installation(
        layout=data.get(CONF_LAYOUT, Layout.OTHER),
        battery=data.get(CONF_INSTALL_BATTERY) or None,
        inverter=data.get(CONF_INSTALL_INVERTER) or None,
        meter=data.get(CONF_INSTALL_METER) or None,
        battery_plug=data.get(CONF_BATTERY_PLUG) or None,
        inverter_plug=data.get(CONF_INVERTER_PLUG) or None,
    )


def battery_schema() -> vol.Schema:
    """Battery step."""
    return vol.Schema(
        {
            vol.Required(CONF_SOC_ENTITY): _entity(["sensor", "input_number", "number"]),
            vol.Required(CONF_CAPACITY_KWH): _number(0.1, 1000, 0.01, "kWh"),
            vol.Required(CONF_MIN_SOC, default=DEFAULT_MIN_SOC): _number(0, 90, 1, PERCENTAGE),
            vol.Required(CONF_MAX_SOC, default=DEFAULT_MAX_SOC): _number(10, 100, 1, PERCENTAGE),
            vol.Required(CONF_MAX_CHARGE_W): _number(0, 100000, 10, UnitOfPower.WATT),
            vol.Required(CONF_MAX_DISCHARGE_W): _number(0, 100000, 10, UnitOfPower.WATT),
            vol.Required(CONF_EFFICIENCY, default=DEFAULT_EFFICIENCY): _number(
                50, 100, 1, PERCENTAGE
            ),
            vol.Required(CONF_USE_MEASURED_EFFICIENCY, default=True): BooleanSelector(),
            vol.Optional(CONF_SOC_FALLBACK): _entity(["sensor", "input_number", "number"]),
            vol.Required(CONF_SOC_ESTIMATE, default=True): BooleanSelector(),
        }
    )


def prices_schema(hass: HomeAssistant, data: Mapping[str, Any]) -> vol.Schema:
    """Price source and the fields that belong to it."""
    source = data.get(CONF_PRICE_SOURCE, PriceSource.TIBBER)
    fields: dict[Any, Any] = {
        vol.Required(CONF_PRICE_SOURCE, default=PriceSource.TIBBER): SelectSelector(
            SelectSelectorConfig(
                options=[s.value for s in PriceSource],
                translation_key="price_source",
                mode=SelectSelectorMode.LIST,
            )
        )
    }
    if source == PriceSource.TIBBER:
        fields[vol.Optional(CONF_TIBBER_HOME)] = TextSelector()
    elif source == PriceSource.SENSOR:
        fields[vol.Optional(CONF_PRICE_ENTITY)] = _entity(["sensor"])
    elif data.get(CONF_NORDPOOL_ENTRY) or len(hass.config_entries.async_entries("nordpool")) > 1:
        fields[vol.Optional(CONF_NORDPOOL_ENTRY)] = ConfigEntrySelector(
            ConfigEntrySelectorConfig(integration="nordpool")
        )
    # Tibber prices are complete; an amount that is set nevertheless stays visible.
    if source != PriceSource.TIBBER or data.get(CONF_PRICE_MARKUP) or data.get(CONF_PRICE_VAT):
        fields[vol.Required(CONF_PRICE_MARKUP, default=DEFAULT_PRICE_MARKUP)] = _number(
            -100, 200, 0.01, "ct/kWh"
        )
        fields[vol.Required(CONF_PRICE_VAT, default=DEFAULT_PRICE_VAT)] = _number(
            0, 50, 0.1, PERCENTAGE
        )
    fields[vol.Required(CONF_FEED_IN_SOURCE, default=FeedInSource.FIXED)] = SelectSelector(
        SelectSelectorConfig(
            options=[s.value for s in FeedInSource],
            translation_key="feed_in_source",
            mode=SelectSelectorMode.LIST,
        )
    )
    if data.get(CONF_FEED_IN_SOURCE) == FeedInSource.SENSOR:
        fields[vol.Optional(CONF_FEED_IN_ENTITY)] = _entity(["sensor"])
    else:
        fields[vol.Required(CONF_FEED_IN_PRICE, default=DEFAULT_FEED_IN_PRICE)] = _number(
            0, 100, 0.01, "ct/kWh"
        )
    return vol.Schema(fields)


def prices_changed(before: Mapping[str, Any], after: Mapping[str, Any]) -> bool:
    """Another source of prices or compensation with fields that have not been shown yet."""
    if after.get(CONF_FEED_IN_SOURCE, FeedInSource.FIXED) != before.get(
        CONF_FEED_IN_SOURCE, FeedInSource.FIXED
    ):
        return True
    source = after.get(CONF_PRICE_SOURCE)
    return source != before.get(CONF_PRICE_SOURCE, PriceSource.TIBBER) and (
        source != PriceSource.TIBBER
    )


def control_select_schema(options: list[str]) -> vol.Schema:
    """Map each planned action to an option of the mode select."""
    selector = SelectSelector(
        SelectSelectorConfig(options=list(options), mode=SelectSelectorMode.DROPDOWN)
    )
    return vol.Schema({vol.Optional(key): selector for key in SELECT_OPTION_KEYS})


def _matching_option(options: list[str], *hints: tuple[str, ...]) -> str | None:
    """First option with one of the keywords; an earlier group of keywords wins."""
    return next(
        (
            option
            for group in hints
            for option in options
            if any(hint in option.lower().replace("_", " ") for hint in group)
        ),
        None,
    )


def suggest_select_mapping(options: list[str], has_power_setpoint: bool) -> dict[str, str]:
    """Guess which option belongs to which action from the option names.

    With a controllable discharge power the setpoint already holds the battery
    (0 W, or at most the PV power so PV still supplies the house); holding then
    uses the same option as discharging. Without it, holding uses an option that
    holds or stores - never one that forces charging from the grid.
    """
    discharge = _matching_option(options, _DISCHARGE_HINTS)
    suggestion = {
        CONF_SELECT_CHARGE: _matching_option(options, _FORCE_HINTS, _STORE_HINTS),
        CONF_SELECT_HOLD: discharge
        if has_power_setpoint
        else _matching_option(options, _HOLD_HINTS, _STORE_HINTS),
        CONF_SELECT_DISCHARGE: discharge,
        CONF_SELECT_FEED_IN: _matching_option(options, _FEED_IN_HINTS),
    }
    return {key: option for key, option in suggestion.items() if option}


def strategy_schema() -> vol.Schema:
    """Strategy step: thresholds and grid friendly PV charging."""
    return vol.Schema(
        {
            vol.Required(CONF_CYCLE_COST, default=DEFAULT_CYCLE_COST): _number(
                0, 50, 0.1, "ct/kWh"
            ),
            vol.Optional(CONF_ALWAYS_CHARGE_PRICE): _number(-100, 100, 0.1, "ct/kWh"),
            vol.Required(CONF_NEGATIVE_PRICE_CHARGE, default=True): BooleanSelector(),
            vol.Required(CONF_CHEAP_FILL, default=CheapFill.OFF): SelectSelector(
                SelectSelectorConfig(
                    options=[m.value for m in CheapFill],
                    translation_key="cheap_fill",
                    mode=SelectSelectorMode.LIST,
                )
            ),
            vol.Required(CONF_CHEAP_FILL_HOURS, default=DEFAULT_CHEAP_FILL_HOURS): _number(
                0.25, 12, 0.25, UnitOfTime.HOURS
            ),
            vol.Required(CONF_CHEAP_FILL_PERCENT, default=DEFAULT_CHEAP_FILL_PERCENT): _number(
                1, 90, 1, PERCENTAGE
            ),
            vol.Required(CONF_LOAD_MARGIN, default=DEFAULT_LOAD_MARGIN): _number(
                0, 100, 1, PERCENTAGE
            ),
            vol.Required(CONF_FULL_CHARGE_DAYS, default=DEFAULT_FULL_CHARGE_DAYS): _number(
                0, 90, 1, UnitOfTime.DAYS
            ),
            vol.Required(CONF_GRID_FRIENDLY, default=False): BooleanSelector(),
            vol.Required(CONF_GRID_SIGNAL, default=GridSignal.PRICE): SelectSelector(
                SelectSelectorConfig(
                    options=[g.value for g in GridSignal],
                    translation_key="grid_signal",
                    mode=SelectSelectorMode.LIST,
                )
            ),
            vol.Optional(CONF_GRID_SIGNAL_ENTITY): _entity(["sensor"]),
            vol.Required(
                CONF_GRID_SIGNAL_HIGH_MEANS, default=SignalMeaning.SURPLUS
            ): SelectSelector(
                SelectSelectorConfig(
                    options=[m.value for m in SignalMeaning],
                    translation_key="grid_signal_high_means",
                    mode=SelectSelectorMode.DROPDOWN,
                )
            ),
            vol.Required(
                CONF_GRID_FRIENDLY_RESERVE, default=DEFAULT_GRID_FRIENDLY_RESERVE
            ): _number(0, 200, 5, PERCENTAGE),
        }
    )


def control_schema() -> vol.Schema:
    """Control step."""
    switch = _entity(["switch", "input_boolean"])
    number = _entity(["number", "input_number"])
    return vol.Schema(
        {
            vol.Optional(CONF_CHARGE_SWITCH): switch,
            vol.Optional(CONF_CHARGE_POWER_NUMBER): number,
            vol.Optional(CONF_DISCHARGE_SWITCH): switch,
            vol.Optional(CONF_MODE_SELECT): _entity(["select", "input_select"]),
            vol.Optional(CONF_DISCHARGE_POWER_NUMBER): number,
            vol.Required(CONF_DISCHARGE_MODE, default=DischargeMode.FIXED): SelectSelector(
                SelectSelectorConfig(
                    options=[m.value for m in DischargeMode],
                    translation_key="discharge_mode",
                    mode=SelectSelectorMode.LIST,
                )
            ),
            vol.Required(CONF_DISCHARGE_FIXED_W, default=DEFAULT_DISCHARGE_FIXED_W): _number(
                0, 100000, 10, UnitOfPower.WATT
            ),
            vol.Required(CONF_REGULATION_INTERVAL, default=DEFAULT_REGULATION_INTERVAL): _number(
                5, 600, 1, "s"
            ),
            vol.Required(CONF_WAKE_PULSE, default=False): BooleanSelector(),
            vol.Required(CONF_WAKE_PULSE_SECONDS, default=DEFAULT_WAKE_PULSE_SECONDS): _number(
                5, 120, 1, "s"
            ),
        }
    )


def away_states_selector(hass: HomeAssistant, presence_entity: str | None) -> SelectSelector:
    """The states of the presence entity to choose from (own values can be typed too)."""
    state = hass.states.get(presence_entity) if presence_entity else None
    options = [str(o) for o in state.attributes.get("options", [])] if state else []
    return SelectSelector(
        SelectSelectorConfig(
            options=options, multiple=True, custom_value=True, mode=SelectSelectorMode.DROPDOWN
        )
    )


def normalize_away_states(options: dict[str, Any]) -> dict[str, Any]:
    """Older entries stored the states as text ("a, b"); the form needs a list."""
    value = options.get(CONF_AWAY_STATES)
    if isinstance(value, str):
        options = {**options, CONF_AWAY_STATES: [s.strip() for s in value.split(",") if s.strip()]}
    return options


def _forecast_options(hass: HomeAssistant, domains: list[str]) -> list[SelectOptionDict]:
    """Config entries that provide a PV forecast."""
    return [
        SelectOptionDict(value=entry.entry_id, label=f"{entry.title} ({entry.domain})")
        for domain in domains
        for entry in hass.config_entries.async_entries(domain)
    ]


async def system_schema(hass: HomeAssistant) -> vol.Schema:
    """Sensors of meter, inverter, battery and PV system."""
    schema: dict[Any, Any] = {
        vol.Optional(CONF_GRID_POWER): POWER_SENSOR,
        vol.Optional(CONF_GRID_EXPORT_POWER): POWER_SENSOR,
        vol.Optional(CONF_PV_POWER): POWER_SENSORS,
        vol.Optional(CONF_PV_PRODUCTION): POWER_SENSORS,
        vol.Optional(CONF_BATTERY_AC_CHARGE_POWER): POWER_SENSORS,
        vol.Optional(CONF_BATTERY_POWER): POWER_SENSORS,
        vol.Required(CONF_BATTERY_POWER_CHARGE_POSITIVE, default=False): BooleanSelector(),
        vol.Optional(CONF_CHARGE_ENERGY): ENERGY_SENSORS,
        vol.Optional(CONF_DISCHARGE_ENERGY): ENERGY_SENSORS,
        vol.Optional(CONF_GRID_CHARGE_ENERGY): ENERGY_SENSOR,
    }
    if options := _forecast_options(hass, list(await async_solar_forecast_domains(hass))):
        schema[vol.Optional(CONF_PV_FORECAST_ENTRY)] = SelectSelector(
            SelectSelectorConfig(options=options, mode=SelectSelectorMode.DROPDOWN, multiple=True)
        )
    schema |= {
        vol.Required(CONF_PV_FORECAST_FACTOR, default=DEFAULT_PV_FORECAST_FACTOR): _number(
            0, 5, 0.01
        ),
        vol.Required(CONF_PV_LEARN, default=True): BooleanSelector(),
        vol.Required(CONF_PV_HINT_KWH, default=DEFAULT_PV_HINT_KWH): _number(
            0, 50, 0.1, UnitOfEnergy.KILO_WATT_HOUR
        ),
    }
    return vol.Schema(schema)


def pv_path_schema() -> vol.Schema:
    """Whether the discharge power limits the power of a PV system."""
    return vol.Schema(
        {
            vol.Required(CONF_PV_PATH, default=PvPath.AUTO): SelectSelector(
                SelectSelectorConfig(
                    options=[path.value for path in PvPath],
                    translation_key=CONF_PV_PATH,
                    mode=SelectSelectorMode.LIST,
                )
            )
        }
    )


def grid_limit_schema() -> vol.Schema:
    """Optional limits of what the home draws from the grid."""
    limit = _number(0, 100, 0.1, UnitOfPower.KILO_WATT)
    return vol.Schema(
        {
            vol.Optional(CONF_MAX_GRID_IMPORT): limit,
            vol.Optional(CONF_PHASE_POWER): POWER_SENSORS,
            vol.Optional(CONF_MAX_PHASE_IMPORT): limit,
            vol.Required(CONF_BATTERY_PHASE, default=BatteryPhase.UNKNOWN): SelectSelector(
                SelectSelectorConfig(
                    options=[phase.value for phase in BatteryPhase],
                    translation_key=CONF_BATTERY_PHASE,
                    mode=SelectSelectorMode.DROPDOWN,
                )
            ),
        }
    )


def consumption_schema(hass: HomeAssistant, presence_entity: str | None = None) -> vol.Schema:
    """Consumption of the house (``presence_entity``: offer its states)."""
    return vol.Schema(
        {
            vol.Optional(CONF_PRESENCE_ENTITY): PRESENCE_ENTITY,
            vol.Required(CONF_BASE_LOAD_W, default=DEFAULT_BASE_LOAD_W): _number(
                0, 20000, 10, UnitOfPower.WATT
            ),
            vol.Required(CONF_LEARNING_DAYS, default=DEFAULT_LEARNING_DAYS): _number(3, 90, 1, "d"),
            vol.Required(CONF_LOAD_SHARE, default=DEFAULT_LOAD_SHARE): _number(
                1, 100, 1, PERCENTAGE
            ),
            vol.Optional(CONF_AWAY_STATES): away_states_selector(hass, presence_entity),
            vol.Required(CONF_AWAY_HOURS, default=DEFAULT_AWAY_HOURS): _number(
                0, 336, 1, UnitOfTime.HOURS
            ),
            vol.Optional(CONF_RETURN_ENTITY): _entity(["input_datetime", "sensor"]),
        }
    )


# Setup: the entities most installations have are visible, all others are collapsed.
SETUP_SECTIONS: dict[str, str] = {
    **FIELD_SECTIONS,
    CONF_CHARGE_POWER_NUMBER: ADVANCED,
    CONF_CHARGE_ENERGY: ADVANCED,
    CONF_DISCHARGE_ENERGY: ADVANCED,
}
# Fields of a battery with a charger of its own.
_CHARGER_KEYS = (
    CONF_CHARGE_SWITCH,
    CONF_CHARGE_POWER_NUMBER,
    CONF_BATTERY_AC_CHARGE_POWER,
    CONF_GRID_CHARGE_ENERGY,
)


async def setup_schema(hass: HomeAssistant, data: Mapping[str, Any]) -> vol.Schema:
    """Second half of the first setup: sensors and control that fit the kind of battery."""
    layout = data.get(CONF_LAYOUT, Layout.OTHER)
    control = control_schema().schema
    hidden: set[str] = set()
    if layout == Layout.RECOMMEND_ONLY:
        hidden = {str(marker) for marker in control}
    elif layout == Layout.HYBRID:
        # The inverter charges the battery; what was found nevertheless stays visible.
        hidden = {key for key in _CHARGER_KEYS if not data.get(key)}
        if CONF_CHARGE_SWITCH in hidden:
            hidden |= {CONF_WAKE_PULSE, CONF_WAKE_PULSE_SECONDS}
    fields = (await system_schema(hass)).schema | control
    return vol.Schema({k: v for k, v in fields.items() if str(k) not in hidden})


def validate_battery(
    hass: HomeAssistant, data: dict[str, Any], own_entry_id: str | None = None
) -> dict[str, str]:
    """Validate the battery step.

    A temporarily unavailable state of charge (e.g. cloud device offline) is
    accepted - it must not block changing the configuration.
    """
    errors: dict[str, str] = {}
    state = hass.states.get(data[CONF_SOC_ENTITY])
    if state is None:
        errors[CONF_SOC_ENTITY] = "entity_not_found"
    elif data[CONF_SOC_ENTITY] in entities_of_other_entries(hass, (CONF_SOC_ENTITY,), own_entry_id):
        errors[CONF_SOC_ENTITY] = "entity_in_use"
    else:
        if state.state not in (STATE_UNAVAILABLE, STATE_UNKNOWN):
            try:
                float(state.state)
            except ValueError:
                errors[CONF_SOC_ENTITY] = "not_numeric"
        if (err := check_unit(hass, data[CONF_SOC_ENTITY], PERCENT_UNITS, "unit_percent")) and (
            CONF_SOC_ENTITY not in errors
        ):
            errors[CONF_SOC_ENTITY] = err
    if err := check_unit(hass, data.get(CONF_SOC_FALLBACK), PERCENT_UNITS, "unit_percent"):
        errors[CONF_SOC_FALLBACK] = err
    if data[CONF_MIN_SOC] >= data[CONF_MAX_SOC]:
        errors[CONF_MAX_SOC] = "soc_range"
    return errors


# Accepted units. Entities without a unit (e.g. helpers) are accepted.
PERCENT_UNITS = frozenset({"%"})
POWER_UNITS = frozenset({"W", "kW"})
ENERGY_UNITS = frozenset({"Wh", "kWh", "MWh"})
WATT_UNITS = frozenset({"W"})


def check_unit(
    hass: HomeAssistant, entity_ids: str | list[str] | None, allowed: frozenset[str], error: str
) -> str | None:
    """Return the error key if an entity reports a unit that is not allowed."""
    if not entity_ids:
        return None
    for entity_id in [entity_ids] if isinstance(entity_ids, str) else entity_ids:
        state = hass.states.get(entity_id)
        if state is None:
            continue  # may be unavailable during setup
        unit = state.attributes.get("unit_of_measurement")
        if unit and unit not in allowed:
            return error
    return None


CONTROL_KEYS = (
    CONF_CHARGE_SWITCH,
    CONF_CHARGE_POWER_NUMBER,
    CONF_DISCHARGE_SWITCH,
    CONF_DISCHARGE_POWER_NUMBER,
    CONF_MODE_SELECT,
)
# Entities that belong to exactly one battery (never shared between instances).
EXCLUSIVE_KEYS = (
    CONF_SOC_ENTITY,
    *CONTROL_KEYS,
    CONF_CHARGE_ENERGY,
    CONF_DISCHARGE_ENERGY,
    CONF_GRID_CHARGE_ENERGY,
    CONF_PV_PRODUCTION,
)


def entities_of_other_entries(
    hass: HomeAssistant, keys: tuple[str, ...], own_entry_id: str | None
) -> set[str]:
    """Entities used by other Smart Battery Planner instances for the given keys."""
    used: set[str] = set()
    for entry in hass.config_entries.async_entries(DOMAIN):
        if entry.entry_id == own_entry_id:
            continue
        for key in keys:
            value = entry.options.get(key)
            if isinstance(value, str):
                used.add(value)
            elif isinstance(value, list):
                used.update(value)
    return used


def validate_control(
    hass: HomeAssistant, data: dict[str, Any], own_entry_id: str | None = None
) -> dict[str, str]:
    """Power numbers must be in W; a control entity may only belong to one instance."""
    errors: dict[str, str] = {}
    in_use = entities_of_other_entries(hass, CONTROL_KEYS, own_entry_id)
    for key in CONTROL_KEYS:
        if data.get(key) and data[key] in in_use:
            errors[key] = "entity_in_use"
    for key in (CONF_CHARGE_POWER_NUMBER, CONF_DISCHARGE_POWER_NUMBER):
        if key not in errors and (err := check_unit(hass, data.get(key), WATT_UNITS, "unit_watt")):
            errors[key] = err
    if data.get(CONF_WAKE_PULSE) and not data.get(CONF_CHARGE_SWITCH):
        errors[CONF_WAKE_PULSE] = "wake_needs_switch"
    return errors


def validate_strategy(hass: HomeAssistant, data: dict[str, Any]) -> dict[str, str]:
    """A custom grid signal needs a sensor."""
    if (
        data.get(CONF_GRID_FRIENDLY)
        and data.get(CONF_GRID_SIGNAL) == GridSignal.SENSOR
        and not data.get(CONF_GRID_SIGNAL_ENTITY)
    ):
        return {CONF_GRID_SIGNAL_ENTITY: "signal_entity_required"}
    return {}


def validate_measurement(
    hass: HomeAssistant, data: dict[str, Any], config: dict[str, Any] | None = None
) -> dict[str, str]:
    """Validate the measurement step units (and grid friendly requirements)."""
    errors: dict[str, str] = {}
    config = config or {}
    if config.get(CONF_GRID_FRIENDLY):
        if not data.get(CONF_PV_PRODUCTION):
            errors[CONF_PV_PRODUCTION] = "required_for_grid_friendly"
        if not config.get(CONF_DISCHARGE_POWER_NUMBER):
            errors["base"] = "grid_friendly_needs_discharge_number"
        elif not data.get(CONF_PV_FORECAST_ENTRY):
            errors["base"] = "grid_friendly_needs_forecast"
    for key in (
        CONF_GRID_POWER,
        CONF_GRID_EXPORT_POWER,
        CONF_PV_POWER,
        CONF_BATTERY_AC_CHARGE_POWER,
        CONF_BATTERY_POWER,
        CONF_PV_PRODUCTION,
    ):
        if err := check_unit(hass, data.get(key), POWER_UNITS, "unit_power"):
            errors[key] = err
    for key in (CONF_CHARGE_ENERGY, CONF_DISCHARGE_ENERGY, CONF_GRID_CHARGE_ENERGY):
        if err := check_unit(hass, data.get(key), ENERGY_UNITS, "unit_energy"):
            errors[key] = err
    return errors


def validate_prices(hass: HomeAssistant, data: dict[str, Any]) -> dict[str, str]:
    """Validate the price step."""
    source = data[CONF_PRICE_SOURCE]
    if source == PriceSource.TIBBER and not hass.config_entries.async_entries("tibber"):
        return {CONF_PRICE_SOURCE: "tibber_missing"}
    if source == PriceSource.NORDPOOL and not hass.config_entries.async_entries("nordpool"):
        return {CONF_PRICE_SOURCE: "nordpool_missing"}
    errors: dict[str, str] = {}
    if source == PriceSource.SENSOR:
        errors |= _price_sensor(hass, data, CONF_PRICE_ENTITY)
    if data.get(CONF_FEED_IN_SOURCE) == FeedInSource.SENSOR:
        errors |= _price_sensor(hass, data, CONF_FEED_IN_ENTITY)
    return errors


def _price_sensor(hass: HomeAssistant, data: Mapping[str, Any], key: str) -> dict[str, str]:
    """A sensor is chosen and shows a price per kWh or MWh."""
    if not (entity_id := data.get(key)):
        missing = "feed_in_entity_required" if key == CONF_FEED_IN_ENTITY else key + "_required"
        return {key: missing}
    state = hass.states.get(entity_id)
    unit = str(state.attributes.get("unit_of_measurement", "")).lower() if state else ""
    if unit and "/kwh" not in unit and "/mwh" not in unit:
        return {key: "unit_price"}
    return {}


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
        for key in SELECT_OPTION_KEYS:
            new.pop(key, None)
    return new

"""Constants for Smart Battery Planner."""

from __future__ import annotations

from datetime import timedelta
from enum import StrEnum
from typing import Final

DOMAIN: Final = "smart_battery_planner"

# --- Battery -----------------------------------------------------------------
CONF_SOC_ENTITY: Final = "soc_entity"
CONF_CAPACITY_KWH: Final = "capacity_kwh"
CONF_MIN_SOC: Final = "min_soc"
CONF_MAX_SOC: Final = "max_soc"
CONF_MAX_CHARGE_W: Final = "max_charge_power"
CONF_MAX_DISCHARGE_W: Final = "max_discharge_power"
CONF_EFFICIENCY: Final = "round_trip_efficiency"
CONF_USE_MEASURED_EFFICIENCY: Final = "use_measured_efficiency"
CONF_SOC_FALLBACK: Final = "soc_fallback_entity"
CONF_SOC_ESTIMATE: Final = "soc_estimate"
CONF_CYCLE_COST: Final = "cycle_cost"

# --- Prices ------------------------------------------------------------------
CONF_PRICE_SOURCE: Final = "price_source"
CONF_PRICE_ENTITY: Final = "price_entity"
CONF_NORDPOOL_ENTRY: Final = "nordpool_entry"
CONF_TIBBER_HOME: Final = "tibber_home"
CONF_PRICE_MARKUP: Final = "price_markup"
CONF_PRICE_VAT: Final = "price_vat"
CONF_FEED_IN_PRICE: Final = "feed_in_price"
CONF_FEED_IN_SOURCE: Final = "feed_in_source"
CONF_FEED_IN_ENTITY: Final = "feed_in_entity"


class FeedInSource(StrEnum):
    """Where the feed-in compensation comes from."""

    FIXED = "fixed"
    SENSOR = "sensor"


class PriceSource(StrEnum):
    """Supported price sources."""

    TIBBER = "tibber"
    NORDPOOL = "nordpool"
    SENSOR = "sensor"


# --- Strategy ----------------------------------------------------------------
CONF_ALWAYS_CHARGE_PRICE: Final = "always_charge_price"
CONF_NEGATIVE_PRICE_CHARGE: Final = "negative_price_charge"
CONF_GRID_FRIENDLY: Final = "grid_friendly"
CONF_GRID_FRIENDLY_RESERVE: Final = "grid_friendly_reserve"
# Setup assistant (stored so it can be run again with the same answers)
CONF_LAYOUT: Final = "layout"
CONF_INSTALL_BATTERY: Final = "installation_battery"
CONF_INSTALL_INVERTER: Final = "installation_inverter"
CONF_INSTALL_METER: Final = "installation_meter"
CONF_BATTERY_PLUG: Final = "battery_plug_device"
CONF_INVERTER_PLUG: Final = "inverter_plug_device"
CONF_PV_LEARN: Final = "pv_forecast_learning"  # compare forecast with production, correct it
CONF_LOAD_MARGIN: Final = "load_margin"  # % added to the consumption forecast for planning
DEFAULT_LOAD_MARGIN: Final = 0
CONF_PRESENCE_ENTITY: Final = "presence_entity"  # long absence: plan with the base load
CONF_AWAY_STATES: Final = "away_states"  # states of a long absence, comma separated
CONF_AWAY_HOURS: Final = "away_min_hours"  # otherwise: away for at least this long
CONF_RETURN_ENTITY: Final = "return_entity"  # optional input_datetime: back from the long absence
CONF_FULL_CHARGE_DAYS: Final = "full_charge_days"  # full charge every N days (calibration), 0 = off
DEFAULT_FULL_CHARGE_DAYS: Final = 0
CONF_CHEAP_FILL: Final = "cheap_fill"
CONF_CHEAP_FILL_HOURS: Final = "cheap_fill_hours"
DEFAULT_CHEAP_FILL_HOURS: Final = 3
CONF_CHEAP_FILL_PERCENT: Final = "cheap_fill_percent"
DEFAULT_CHEAP_FILL_PERCENT: Final = 20
DEFAULT_GRID_FRIENDLY_RESERVE: Final = 30  # % extra PV energy required
CONF_GRID_SIGNAL: Final = "grid_signal"
CONF_GRID_SIGNAL_ENTITY: Final = "grid_signal_entity"
CONF_GRID_SIGNAL_HIGH_MEANS: Final = "grid_signal_high_means"


class Layout(StrEnum):
    """How the battery is connected to the house (answer of the setup assistant)."""

    PORTABLE = "portable"  # power station / battery with a micro inverter (balcony solar)
    HYBRID = "hybrid"  # hybrid inverter with battery
    AC_BATTERY = "ac_battery"  # AC coupled battery with its own inverter
    RECOMMEND_ONLY = "recommend_only"  # no control, recommendations only
    OTHER = "other"


class CheapFill(StrEnum):
    """When to fill the battery completely although the plan needs less."""

    OFF = "off"
    WHEN_CHARGING = "when_charging"  # every grid charging block ends with a full battery
    CHEAPEST_HOURS = "cheapest_hours"  # the x cheapest hours of each day
    BELOW_AVERAGE = "below_average"  # x % below the average of the next 24 hours


class GridSignal(StrEnum):
    """What decides when feeding in PV helps the grid most."""

    PRICE = "price"  # day-ahead price: high = scarcity, feeding in helps
    PV_PEAK = "pv_peak"  # own PV surplus: absorb the midday peak locally
    SENSOR = "sensor"  # any sensor with a forecast in its attributes


class SignalMeaning(StrEnum):
    """Interpretation of a custom grid signal sensor."""

    SURPLUS = "surplus"  # high value = much (green) power in the grid
    SHORTAGE = "shortage"  # high value = grid needs power


# --- Control -----------------------------------------------------------------
CONF_CHARGE_SWITCH: Final = "charge_switch"
CONF_CHARGE_POWER_NUMBER: Final = "charge_power_number"
CONF_DISCHARGE_SWITCH: Final = "discharge_switch"
CONF_DISCHARGE_POWER_NUMBER: Final = "discharge_power_number"
CONF_DISCHARGE_MODE: Final = "discharge_mode"
CONF_DISCHARGE_FIXED_W: Final = "discharge_fixed_power"
CONF_REGULATION_INTERVAL: Final = "regulation_interval"
CONF_WAKE_PULSE: Final = "wake_pulse"
CONF_WAKE_PULSE_SECONDS: Final = "wake_pulse_seconds"
CONF_MODE_SELECT: Final = "mode_select"
CONF_SELECT_CHARGE: Final = "select_option_charge"
CONF_SELECT_HOLD: Final = "select_option_hold"
CONF_SELECT_DISCHARGE: Final = "select_option_discharge"
CONF_SELECT_FEED_IN: Final = "select_option_feed_in"


class DischargeMode(StrEnum):
    """How the discharge power is set while discharging is allowed."""

    FIXED = "fixed"
    FOLLOW_GRID = "follow_grid"


# --- Measurement ---------------------------------------------------------------
CONF_GRID_POWER: Final = "grid_power_entity"
CONF_GRID_EXPORT_POWER: Final = "grid_export_power_entity"
# Optional limits of what the home draws from the grid; only battery charging is slowed down.
CONF_MAX_GRID_IMPORT: Final = "max_grid_import"  # kW, whole home
CONF_PHASE_POWER: Final = "phase_power_entities"  # L1, L2, L3
CONF_MAX_PHASE_IMPORT: Final = "max_phase_import"  # kW, each phase
CONF_BATTERY_PHASE: Final = "battery_phase"
CONF_PV_POWER: Final = "pv_power_entity"
CONF_BATTERY_AC_CHARGE_POWER: Final = "battery_ac_charge_power_entity"
# Signed battery power of hybrid systems (battery not in the inverter output).
CONF_BATTERY_POWER: Final = "battery_power_entity"
CONF_BATTERY_POWER_CHARGE_POSITIVE: Final = "battery_power_charge_positive"
CONF_CHARGE_ENERGY: Final = "charge_energy_entity"
CONF_DISCHARGE_ENERGY: Final = "discharge_energy_entity"
CONF_GRID_CHARGE_ENERGY: Final = "grid_charge_energy_entity"
CONF_PV_FORECAST_ENTRY: Final = "pv_forecast_entry"
CONF_PV_FORECAST_FACTOR: Final = "pv_forecast_factor"
CONF_PV_PATH: Final = "pv_through_discharge_power"  # does the discharge power limit this PV?
CONF_PV_HINT_KWH: Final = "pv_forecast_hint_kwh"  # repair hint from this difference per day
CONF_PV_PRODUCTION: Final = "pv_production_entity"
CONF_BASE_LOAD_W: Final = "base_load"
CONF_LEARNING_DAYS: Final = "learning_days"
CONF_LOAD_SHARE: Final = "load_share"  # % of household load this battery covers

# --- Defaults ------------------------------------------------------------------
DEFAULT_NAME: Final = "Smart Battery Planner"
DEFAULT_MIN_SOC: Final = 10
DEFAULT_MAX_SOC: Final = 100
DEFAULT_EFFICIENCY: Final = 85
DEFAULT_CYCLE_COST: Final = 1.0  # ct/kWh discharged (wear + safety margin)
DEFAULT_PRICE_MARKUP: Final = 0.0
DEFAULT_PRICE_VAT: Final = 0.0
DEFAULT_FEED_IN_PRICE: Final = 0.0
DEFAULT_DISCHARGE_FIXED_W: Final = 200
DEFAULT_REGULATION_INTERVAL: Final = 30
DEFAULT_WAKE_PULSE_SECONDS: Final = 20
DEFAULT_PV_FORECAST_FACTOR: Final = 1.0
DEFAULT_PV_HINT_KWH: Final = 0.3  # less is common for a small system in winter
DEFAULT_BASE_LOAD_W: Final = 300
DEFAULT_LEARNING_DAYS: Final = 28
DEFAULT_LOAD_SHARE: Final = 100

# Household appliances (config subentries)
SUBENTRY_APPLIANCE: Final = "appliance"
CONF_APPLIANCE_DEVICE: Final = "appliance_device"
CONF_APPLIANCE_STATUS: Final = "status_entity"
CONF_APPLIANCE_PROGRAM: Final = "program_entity"
CONF_APPLIANCE_ENERGY: Final = "energy_entity"
CONF_APPLIANCE_REMAINING: Final = "remaining_entity"
APPLIANCE_ENTITIES: Final = (
    CONF_APPLIANCE_STATUS,
    CONF_APPLIANCE_PROGRAM,
    CONF_APPLIANCE_ENERGY,
    CONF_APPLIANCE_REMAINING,
)
CONF_APPLIANCE_KWH: Final = "run_energy"
CONF_APPLIANCE_MINUTES: Final = "run_minutes"
CONF_APPLIANCE_FOLLOW_UP: Final = "follow_up"  # subentry id of the appliance that runs next
DEFAULT_APPLIANCE_KWH: Final = 1.0
DEFAULT_APPLIANCE_MINUTES: Final = 120

# The energy system itself (config subentries, see devices.py)
SUBENTRY_BATTERY: Final = "battery"
SUBENTRY_INVERTER: Final = "inverter"
SUBENTRY_PV: Final = "pv"
SUBENTRY_METER: Final = "meter"
CONF_SYSTEM_DEVICE: Final = "system_device"  # question when adding: where to look for entities
CONF_BATTERY_CHARGING: Final = "battery_charging"
CONF_INVERTER_CONTROL: Final = "inverter_control"
CONF_PV_SYSTEMS: Final = "pv_systems"  # derived: what differs between several PV systems


class BatteryCharging(StrEnum):
    """What charges the battery from the grid."""

    OWN = "own"  # its own switch or power setting, e.g. a power station at a smart plug
    INVERTER = "inverter"  # the (hybrid) inverter


class BatteryPhase(StrEnum):
    """The phase the battery charges from."""

    UNKNOWN = "unknown"
    L1 = "l1"
    L2 = "l2"
    L3 = "l3"
    ALL = "all"  # balanced on three phases


class PvPath(StrEnum):
    """Whether the power of a PV system runs through the discharge power the planner sets."""

    AUTO = "auto"
    THROUGH = "through"
    SEPARATE = "separate"


class InverterControl(StrEnum):
    """How the planner controls the inverter."""

    POWER = "power"
    MODE = "mode"
    NONE = "none"


# Large consumers (config subentries): forecast separately, never controlled
SUBENTRY_CONSUMER: Final = "consumer"
CONF_CONSUMER_KIND: Final = "consumer_kind"
CONF_CONSUMER_DEVICE: Final = "consumer_device"
CONF_CONSUMER_POWER: Final = "consumer_power_entity"
CONF_CONSUMER_WEATHER: Final = "consumer_weather_entity"
CONF_CONSUMER_OUTDOOR: Final = "consumer_outdoor_entity"
CONF_CONSUMER_PLAN_START: Final = "plan_start_entity"
CONF_CONSUMER_PLAN_END: Final = "plan_end_entity"
CONF_CONSUMER_REMAINING: Final = "charge_remaining_entity"
CONF_CONSUMER_PROTECT: Final = "protect_battery"

UPDATE_INTERVAL: Final = timedelta(minutes=5)
PRICE_REFRESH_INTERVAL: Final = timedelta(hours=1)
PRICE_RETRY_INTERVAL: Final = timedelta(minutes=15)
PROFILE_REFRESH_INTERVAL: Final = timedelta(hours=24)
PV_FORECAST_REFRESH_INTERVAL: Final = timedelta(minutes=30)
PV_FORECAST_KEEP: Final = timedelta(hours=6)  # a complete forecast while a part has no data
# A briefly unavailable state of charge (cloud devices, restart) is bridged
# with the last valid value for this long; grid charging waits for a real one.
SOC_STALE_MAX: Final = timedelta(minutes=30)
# How long the state of charge is carried forward from an energy balance.
SOC_ESTIMATE_MAX: Final = timedelta(hours=12)
# A reading not reported for this long is treated as outdated when a newer
# source exists or the energy balance shows the battery has clearly changed.
SOC_SENSOR_STALE: Final = timedelta(minutes=30)
SOC_STALE_DEVIATION: Final = 0.02

STORAGE_VERSION: Final = 1
STORAGE_SAVE_DELAY: Final = 120  # seconds - keep flash writes low


class ConsumerKind(StrEnum):
    """What a large consumer is; decides how its consumption is forecast."""

    HEAT_PUMP = "heat_pump"
    WALLBOX = "wallbox"
    OTHER = "other"


class Mode(StrEnum):
    """Operating mode selectable by the user."""

    AUTO = "auto"
    RECOMMEND = "recommend_only"
    SELF_CONSUMPTION = "self_consumption"
    FORCE_CHARGE = "force_charge"
    HOLD = "hold"
    CHARGE_ONCE = "charge_once"  # fill up once in the cheapest window, then back to auto


class Action(StrEnum):
    """Planned battery action for a time slot."""

    CHARGE = "charge"
    HOLD = "hold"
    DISCHARGE = "discharge"
    FEED_IN = "feed_in"  # grid friendly: pass PV through, charge the battery later

"""Sensors: plan, prices, savings and efficiency."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from homeassistant.components.sensor import (
    DOMAIN as SENSOR_DOMAIN,
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import PERCENTAGE, EntityCategory, UnitOfEnergy, UnitOfPower
from homeassistant.core import Event, EventStateChangedData, HomeAssistant, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.event import async_track_state_change_event
from homeassistant.util import dt as dt_util

from .const import (
    CONF_BATTERY_AC_CHARGE_POWER,
    CONF_BATTERY_POWER,
    CONF_BATTERY_POWER_CHARGE_POSITIVE,
    CONF_CONSUMER_POWER,
    CONF_FEED_IN_PRICE,
    CONF_GRID_EXPORT_POWER,
    CONF_GRID_POWER,
    CONF_MIN_SOC,
    CONF_PV_POWER,
    CONF_PV_PRODUCTION,
    CONF_SOC_ENTITY,
    DEFAULT_FEED_IN_PRICE,
    DEFAULT_MIN_SOC,
    DOMAIN,
    SUBENTRY_APPLIANCE,
    SUBENTRY_INVERTER,
    SUBENTRY_PV,
    Action,
)
from .coordinator import SmartBatteryConfigEntry, SmartBatteryCoordinator
from .devices import of_type
from .entity import ApplianceEntity, SmartBatteryEntity
from .feed_in import uses_sensor
from .planner import ApplianceRun, PlannedSlot
from .pv_learning import MIN_DAYS
from .tracker import SAMPLES_NEEDED, SAMPLES_WINDOW, project_stored_cost, usable_cost

PARALLEL_UPDATES = 0
FREE_POWER: dict[str, int | None] = {
    "free_power": None,
    "free_power_l1": 0,
    "free_power_l2": 1,
    "free_power_l3": 2,
}


@dataclass(frozen=True, kw_only=True)
class SmartBatterySensorDescription(SensorEntityDescription):
    """Sensor description with value getter."""

    value_fn: Callable[[SmartBatteryCoordinator], Any]
    attr_fn: Callable[[SmartBatteryCoordinator], dict[str, Any]] | None = None
    unit_fn: Callable[[str], str] | None = None


def _money(value: float | None) -> float | None:
    return None if value is None else round(value, 4)


def _pv_accuracy(c: SmartBatteryCoordinator) -> float | None:
    """Measured PV energy in percent of the forecast (last weeks)."""
    ratio = c.pv_correction.accuracy.ratio
    return None if ratio is None else round(ratio * 100, 1)


def _pv_accuracy_attrs(c: SmartBatteryCoordinator) -> dict[str, Any]:
    accuracy = c.pv_correction.accuracy
    return {
        "days": accuracy.days,
        "days_needed": MIN_DAYS,
        "enabled": c.pv_correction.enabled,
        "active": c.pv_correction.active,
        "factors": {str(h): round(f * 100) for h, f in sorted(accuracy.factors.items())},
    }


def _target_soc(c: SmartBatteryCoordinator) -> float | None:
    """Planned SoC at the end of the current or next charge block."""
    for block in c.data.plan.blocks():
        if block["action"] is Action.CHARGE:
            soc_end: float = block["soc_end"]
            return round(soc_end * 100, 1)
    return None


def _break_even(c: SmartBatteryCoordinator) -> float | None:
    plan = c.data.plan
    if not plan.slots:
        return None
    return round(plan.marginal_value * c.battery_params().eta, 4)


def _plan_attributes(c: SmartBatteryCoordinator) -> dict[str, Any]:
    plan = c.data.plan
    blocks = [
        {
            "start": dt_util.as_local(b["start"]).isoformat(timespec="minutes"),
            "end": dt_util.as_local(b["end"]).isoformat(timespec="minutes"),
            "action": b["action"].value,
            "soc_end": round(b["soc_end"] * 100),
            "min_price": round(b["min_price"], 4),
            "max_price": round(b["max_price"], 4),
        }
        for b in plan.blocks()[:24]
    ]
    return {
        "mode": c.mode.value,
        "status": c.data.status,
        "away": c.data.away,
        "away_until": _iso(c.data.away_until),
        "next_charge": _iso(plan.next_start_of(Action.CHARGE)),
        "next_discharge": _iso(plan.next_start_of(Action.DISCHARGE)),
        "prices_until": _iso(c.data.prices_until),
        "plan": blocks,
        "forecast": _forecast(c),
    }


_ACTION_CODES = {Action.CHARGE: "c", Action.HOLD: "h", Action.DISCHARGE: "d", Action.FEED_IN: "f"}


def _forecast(c: SmartBatteryCoordinator) -> dict[str, Any] | None:
    """Compact per-slot plan for the dashboard card (columnar, a few kB)."""
    slots = c.data.plan.slots[:192]
    if not slots:
        return None
    day_start = dt_util.start_of_local_day()
    past = c.prices_between(day_start, slots[0].start)
    pv_entities = c.options.get(CONF_PV_PRODUCTION) or c.options.get(CONF_PV_POWER) or []
    if isinstance(pv_entities, str):
        pv_entities = [pv_entities]
    return {
        "day_start": int(day_start.timestamp()),
        "past": {
            "t": [int(start.timestamp()) for start, _end, _price in past],
            "p": [round(price, 4) for _start, _end, price in past],
        },
        # Planning SoC (sensor, fallback or estimate) for the history line; the
        # configured sensor covers the time before the planning sensor existed.
        "soc_entity": _own_entity_id(c, "soc") or c.options.get(CONF_SOC_ENTITY),
        "soc_raw": c.options.get(CONF_SOC_ENTITY),
        "sc_entity": _own_entity_id(c, "stored_energy_cost"),
        "pv_entities": list(pv_entities),
        "t": [int(s.start.timestamp()) for s in slots],
        "end": int(slots[-1].end.timestamp()),
        "a": "".join(_ACTION_CODES.get(s.action, "h") for s in slots),
        "p": [round(s.price, 4) for s in slots],
        "s": [round(s.soc_start * 100, 1) for s in slots] + [round(slots[-1].soc_end * 100, 1)],
        "pv": [round(s.pv_kwh / max(_slot_hours(s), 1e-6), 3) for s in slots],
        "l": [round(s.load_kwh / max(_slot_hours(s), 1e-6), 3) for s in slots],
        # PV surplus going to the grid (kW) and its price: what extra consumption
        # costs while the battery cannot take the sun anyway ("cheap times" card).
        "ex": [round(s.grid_export_kwh / max(_slot_hours(s), 1e-6), 3) for s in slots],
        "fi": _feed_in(c, slots),
        "sc": _stored_cost(c, slots),
        "cur": c.hass.config.currency,
        "live": _live_entities(c),
        "runs": _planned_runs(c),
        "devices": _plannable_devices(c),
    }


def _feed_in(c: SmartBatteryCoordinator, slots: list[PlannedSlot]) -> float | list[float]:
    """The fixed compensation, or the one of each slot."""
    fixed = float(c.options.get(CONF_FEED_IN_PRICE, DEFAULT_FEED_IN_PRICE)) / 100
    if all(slot.feed_in is None for slot in slots):
        return round(fixed, 4)
    return [round(fixed if slot.feed_in is None else slot.feed_in, 4) for slot in slots]


def _planned_runs(c: SmartBatteryCoordinator) -> list[dict[str, Any]]:
    """Running and coming runs of the appliances and cars, oldest first."""
    rows = []
    for run in c.appliances.timeline(dt_util.utcnow()) + c.consumers.timeline():
        start, end = (dt_util.parse_datetime(run.get(key) or "") for key in ("start", "end"))
        if run["state"] == "done" or start is None or end is None:
            continue
        rows.append(
            {
                "id": run["id"],
                "name": run["name"],
                "state": run["state"],
                "start": int(start.timestamp()),
                "end": int(end.timestamp()),
                "kwh": run["energy_kwh"],
                "program": run["program"],
                "program_entity": run["program_entity"],
            }
        )
    return sorted(rows, key=lambda row: row["start"])


def _plannable_devices(c: SmartBatteryCoordinator) -> list[dict[str, str]]:
    """Appliances and wallboxes to choose from in the "planned devices" card."""
    rows = [
        {"id": a.id, "name": a.name, "kind": SUBENTRY_APPLIANCE}
        for a in c.appliances.appliances.values()
    ]
    return rows + [
        {"id": b.id, "name": b.name, "kind": b.kind.value} for b in c.consumers.wallboxes
    ]


def _entity_list(value: Any) -> list[str]:
    if not value:
        return []
    return [value] if isinstance(value, str) else list(value)


def _live_entities(c: SmartBatteryCoordinator) -> dict[str, Any]:
    """Power sensors for the energy flow card (it reads them live)."""
    opts = c.options
    return {
        "grid": _entity_list(opts.get(CONF_GRID_POWER)),
        "export": _entity_list(opts.get(CONF_GRID_EXPORT_POWER)),
        "out": _entity_list(opts.get(CONF_PV_POWER)),
        "charge": _entity_list(opts.get(CONF_BATTERY_AC_CHARGE_POWER)),
        "pv": _entity_list(opts.get(CONF_PV_PRODUCTION)),
        "battery": _entity_list(opts.get(CONF_BATTERY_POWER)),
        "battery_sign": -1 if opts.get(CONF_BATTERY_POWER_CHARGE_POSITIVE) else 1,
        "price": _own_entity_id(c, "current_price"),
        "savings": _own_entity_id(c, "savings_today"),
        "devices": _live_devices(c),
        "pv_days": c.pv_expected_days(),
    }


def _live_devices(c: SmartBatteryCoordinator) -> list[dict[str, Any]]:
    """The single devices behind the sums, large consumers and appliances."""
    rows: list[dict[str, Any]] = []
    for kind, key in ((SUBENTRY_PV, CONF_PV_PRODUCTION), (SUBENTRY_INVERTER, CONF_PV_POWER)):
        devices = [(sub.title, sub.data.get(key)) for sub in of_type(c.config_entry, kind)]
        if len(devices) > 1:  # a single one is shown by the diagram already
            rows += [
                {"kind": kind, "name": name, "power": _entity_list(entities)}
                for name, entities in devices
                if entities
            ]
    rows += [
        {
            "kind": consumer.kind.value,
            "name": consumer.name,
            "power": [consumer.config[CONF_CONSUMER_POWER]],
        }
        for consumer in c.consumers.consumers.values()
    ]
    now = dt_util.utcnow()
    for appliance in c.appliances.appliances.values():
        run = appliance.run(now) if appliance.current is not None else None
        end = run.end.timestamp() if run is not None else None  # None: not running
        rows.append(
            {
                "kind": SUBENTRY_APPLIANCE,
                "type": appliance.type,
                "name": appliance.name,
                "end": end,
            }
        )
    return rows


def _own_entity_id(c: SmartBatteryCoordinator, key: str) -> str | None:
    """Entity id of one of this entry's sensors."""
    unique_id = f"{c.config_entry.entry_id}_{key}"
    return er.async_get(c.hass).async_get_entity_id("sensor", DOMAIN, unique_id)


def _stored_cost(c: SmartBatteryCoordinator, slots: list[PlannedSlot]) -> list[float | None]:
    """Planned average cost of the stored energy (per slot start + plan end)."""
    values = project_stored_cost(
        c.tracker,
        slots,
        feed_in_price=float(c.options.get(CONF_FEED_IN_PRICE, DEFAULT_FEED_IN_PRICE)) / 100,
        efficiency=c.data.efficiency,
        min_soc=float(c.options.get(CONF_MIN_SOC, DEFAULT_MIN_SOC)) / 100,
    )
    wear = c.battery_params().cycle_cost
    usable = (usable_cost(v, c.data.efficiency, wear) for v in values)
    return [None if v is None else round(v, 4) for v in usable]


def _usable_stored_cost(c: SmartBatteryCoordinator) -> float | None:
    """Cost of a kWh taken out of the battery now (losses and wear included)."""
    params = c.battery_params()
    return usable_cost(
        c.tracker.stored_energy_cost, params.round_trip_efficiency, params.cycle_cost
    )


def _slot_hours(slot: PlannedSlot) -> float:
    """Slot duration in hours."""
    return (slot.end - slot.start).total_seconds() / 3600


def _iso(value: datetime | None) -> str | None:
    return dt_util.as_local(value).isoformat(timespec="minutes") if value else None


def _price_unit(currency: str) -> str:
    return f"{currency}/{UnitOfEnergy.KILO_WATT_HOUR}"


SENSORS: tuple[SmartBatterySensorDescription, ...] = (
    SmartBatterySensorDescription(
        key="soc",
        device_class=SensorDeviceClass.BATTERY,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=PERCENTAGE,
        suggested_display_precision=0,
        value_fn=lambda c: None if c.data.soc is None else round(c.data.soc * 100, 1),
        attr_fn=lambda c: {"source": c.data.soc_source},
    ),
    SmartBatterySensorDescription(
        key="target_soc",
        native_unit_of_measurement=PERCENTAGE,
        value_fn=_target_soc,
    ),
    SmartBatterySensorDescription(
        key="current_price",
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=3,
        unit_fn=_price_unit,
        value_fn=lambda c: _money(c.data.price),
    ),
    SmartBatterySensorDescription(
        key="break_even_price",
        entity_registry_enabled_default=False,
        suggested_display_precision=3,
        unit_fn=_price_unit,
        value_fn=_break_even,
    ),
    SmartBatterySensorDescription(
        key="stored_energy_cost",
        suggested_display_precision=3,
        unit_fn=_price_unit,
        value_fn=lambda c: _money(_usable_stored_cost(c)),
    ),
    SmartBatterySensorDescription(
        key="expected_savings",
        device_class=SensorDeviceClass.MONETARY,
        suggested_display_precision=2,
        unit_fn=lambda cur: cur,
        value_fn=lambda c: _money(c.data.plan.expected_savings) if c.data.plan.slots else None,
    ),
    SmartBatterySensorDescription(
        key="savings_total",
        device_class=SensorDeviceClass.MONETARY,
        state_class=SensorStateClass.TOTAL,
        suggested_display_precision=2,
        unit_fn=lambda cur: cur,
        value_fn=lambda c: _money(c.tracker.savings_total),
    ),
    SmartBatterySensorDescription(
        key="savings_grid",
        device_class=SensorDeviceClass.MONETARY,
        state_class=SensorStateClass.TOTAL,
        suggested_display_precision=2,
        unit_fn=lambda cur: cur,
        value_fn=lambda c: _money(c.tracker.savings_grid),
    ),
    SmartBatterySensorDescription(
        key="savings_pv",
        device_class=SensorDeviceClass.MONETARY,
        state_class=SensorStateClass.TOTAL,
        suggested_display_precision=2,
        unit_fn=lambda cur: cur,
        value_fn=lambda c: _money(c.tracker.savings_pv),
    ),
    SmartBatterySensorDescription(
        key="savings_today",
        device_class=SensorDeviceClass.MONETARY,
        state_class=SensorStateClass.TOTAL,
        suggested_display_precision=2,
        unit_fn=lambda cur: cur,
        value_fn=lambda c: _money(c.tracker.savings_today),
    ),
    SmartBatterySensorDescription(
        key="measured_efficiency",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda c: (
            None
            if c.tracker.efficiency.value is None
            else round(c.tracker.efficiency.value * 100, 1)
        ),
        attr_fn=lambda c: {
            "samples": [round(s * 100, 1) for s in c.tracker.efficiency.samples],
            "samples_needed": SAMPLES_NEEDED,
            "window": SAMPLES_WINDOW,
            "progress": round(c.tracker.efficiency.progress * 100),
            "standby_w": (None if (watts := c.tracker.standby.watts) is None else round(watts, 1)),
        },
    ),
    SmartBatterySensorDescription(
        key="planning_efficiency",
        entity_registry_enabled_default=False,
        native_unit_of_measurement=PERCENTAGE,
        entity_category=EntityCategory.DIAGNOSTIC,
        suggested_display_precision=1,
        value_fn=lambda c: round(c.data.efficiency * 100, 1),
    ),
    SmartBatterySensorDescription(
        key="next_charge",
        device_class=SensorDeviceClass.TIMESTAMP,
        value_fn=lambda c: (
            dt_util.utcnow()
            if c.data.action is Action.CHARGE
            else c.data.plan.next_start_of(Action.CHARGE)
        ),
    ),
    SmartBatterySensorDescription(
        key="load_forecast",
        entity_registry_enabled_default=False,
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        suggested_display_precision=2,
        value_fn=lambda c: c.data.load_next_24h,
        attr_fn=lambda c: {"hours_learned": c.profile.hours_learned},
    ),
    SmartBatterySensorDescription(
        key="pv_forecast",
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        suggested_display_precision=2,
        value_fn=lambda c: c.data.pv_next_24h,
    ),
    SmartBatterySensorDescription(
        key="pv_forecast_accuracy",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=_pv_accuracy,
        attr_fn=_pv_accuracy_attrs,
    ),
    SmartBatterySensorDescription(
        key="charged_grid",
        device_class=SensorDeviceClass.ENERGY,
        state_class=SensorStateClass.TOTAL_INCREASING,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        suggested_display_precision=2,
        value_fn=lambda c: round(c.tracker.charged_grid_kwh, 3),
    ),
    SmartBatterySensorDescription(
        key="charged_pv",
        device_class=SensorDeviceClass.ENERGY,
        state_class=SensorStateClass.TOTAL_INCREASING,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        suggested_display_precision=2,
        value_fn=lambda c: round(c.tracker.charged_pv_kwh, 3),
    ),
    SmartBatterySensorDescription(
        key="discharged",
        device_class=SensorDeviceClass.ENERGY,
        state_class=SensorStateClass.TOTAL_INCREASING,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        suggested_display_precision=2,
        value_fn=lambda c: round(c.tracker.discharged_kwh, 3),
    ),
    # Last: its forecast attribute links to the entity ids of the sensors above.
    SmartBatterySensorDescription(
        key="action",
        device_class=SensorDeviceClass.ENUM,
        options=[a.value for a in Action],
        value_fn=lambda c: c.data.action.value,
        attr_fn=_plan_attributes,
    ),
)


# Only with a changing compensation; its history prices the balance.
FEED_IN_SENSOR = SmartBatterySensorDescription(
    key="current_feed_in",
    state_class=SensorStateClass.MEASUREMENT,
    suggested_display_precision=3,
    unit_fn=_price_unit,
    value_fn=lambda c: _money(c.feed_in_price(dt_util.utcnow())),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SmartBatteryConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up sensors."""
    coordinator = entry.runtime_data
    async_add_entities(SmartBatterySensor(coordinator, d) for d in SENSORS)
    if uses_sensor(coordinator.options):
        async_add_entities([SmartBatterySensor(coordinator, FEED_IN_SENSOR)])
    else:
        _remove_sensor(hass, entry, FEED_IN_SENSOR.key)
    _add_free_power(hass, entry, async_add_entities)
    for appliance in coordinator.appliances.appliances.values():
        async_add_entities(
            [
                ApplianceStartSensor(coordinator, appliance, "planned_start"),
                ApplianceEnergySensor(coordinator, appliance, "run_energy"),
            ],
            config_subentry_id=appliance.id,
        )


def _remove_sensor(hass: HomeAssistant, entry: SmartBatteryConfigEntry, key: str) -> None:
    """A sensor the settings no longer need."""
    registry = er.async_get(hass)
    unique_id = f"{entry.entry_id}_{key}"
    if entity_id := registry.async_get_entity_id(SENSOR_DOMAIN, DOMAIN, unique_id):
        registry.async_remove(entity_id)


def _add_free_power(
    hass: HomeAssistant,
    entry: SmartBatteryConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """One sensor per limit of the grid import; without a limit there is nothing to show."""
    coordinator = entry.runtime_data
    limits = coordinator.limiter.limits if coordinator.limiter is not None else None
    for key, phase in FREE_POWER.items():
        limit = limits and (limits.total_w if phase is None else limits.phase_w)
        if limit:
            async_add_entities([FreePowerSensor(coordinator, key, phase)])
        else:
            _remove_sensor(hass, entry, key)


class FreePowerSensor(SmartBatteryEntity, SensorEntity):
    """What a car may still draw from the grid; follows the meter, not the plan."""

    _attr_device_class = SensorDeviceClass.POWER
    _attr_native_unit_of_measurement = UnitOfPower.WATT
    _attr_suggested_display_precision = 0

    def __init__(self, coordinator: SmartBatteryCoordinator, key: str, phase: int | None) -> None:
        """Initialize."""
        super().__init__(coordinator, key)
        self._phase = phase

    async def async_added_to_hass(self) -> None:
        """Update with every reading of the meter and of the battery."""
        await super().async_added_to_hass()
        options = self.coordinator.options
        battery = _entity_list(options.get(CONF_BATTERY_AC_CHARGE_POWER)) + _entity_list(
            options.get(CONF_BATTERY_POWER)
        )
        self.async_on_remove(
            async_track_state_change_event(
                self.hass, [*self.coordinator.limit_meters, *battery], self._async_on_reading
            )
        )

    @callback
    def _async_on_reading(self, _event: Event[EventStateChangedData]) -> None:
        self.async_write_ha_state()

    def _free(self, battery_yields: bool) -> int | None:
        value = self.coordinator.free_power(self._phase, battery_yields=battery_yields)
        return None if value is None else round(value / 10) * 10

    @property
    def native_value(self) -> int | None:
        """The car comes first: what the battery charges counts as free."""
        return self._free(True)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """The same while the battery goes on charging."""
        return {"battery_first": self._free(False)}


class SmartBatterySensor(SmartBatteryEntity, SensorEntity):
    """Sensor driven by a description."""

    entity_description: SmartBatterySensorDescription
    # The plan changes often; keep it out of the recorder database.
    _unrecorded_attributes = frozenset(
        {
            "plan",
            "forecast",
            "samples",
            "progress",
            "factors",
            "next_charge",
            "next_discharge",
            "prices_until",
        }
    )

    def __init__(
        self,
        coordinator: SmartBatteryCoordinator,
        description: SmartBatterySensorDescription,
    ) -> None:
        """Initialize."""
        super().__init__(coordinator, description.key)
        self.entity_description = description
        if description.unit_fn is not None:
            self._attr_native_unit_of_measurement = description.unit_fn(
                coordinator.hass.config.currency
            )

    @property
    def native_value(self) -> Any:
        """Return the sensor value."""
        return self.entity_description.value_fn(self.coordinator)

    @property
    def last_reset(self) -> datetime | None:
        """Daily savings reset at local midnight; the totals since the last reset."""
        key = self.entity_description.key
        if key == "savings_today":
            return dt_util.start_of_local_day()
        if key in ("savings_total", "savings_grid", "savings_pv"):
            return self.coordinator.savings_since
        return None

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Return extra attributes."""
        if self.entity_description.attr_fn is None:
            return None
        return self.entity_description.attr_fn(self.coordinator)


class ApplianceStartSensor(ApplianceEntity, SensorEntity):
    """When the appliance starts: delayed start of the appliance or reserved by ``best_start``."""

    _attr_device_class = SensorDeviceClass.TIMESTAMP

    @property
    def native_value(self) -> datetime | None:
        """Start of the planned run."""
        run = self._run
        return run.start if run is not None else None

    @property
    def _run(self) -> ApplianceRun | None:
        if self.appliance.current is not None:
            return None
        return self.appliance.upcoming(dt_util.utcnow())

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Whether the appliance may still be started earlier."""
        run = self._run
        return {} if run is None else {"latest": self.appliance.is_latest(run)}


class ApplianceEnergySensor(ApplianceEntity, SensorEntity):
    """Expected energy of a run with the selected program."""

    _attr_native_unit_of_measurement = UnitOfEnergy.KILO_WATT_HOUR
    _attr_suggested_display_precision = 2
    _unrecorded_attributes = frozenset({"programs"})

    @property
    def native_value(self) -> float:
        """Learned energy, or the configured one before the first run."""
        return round(self.appliance.estimate().energy_kwh, 3)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Where the value comes from and what was learned per program."""
        estimate = self.appliance.estimate()
        learned = self.appliance.learned
        return {
            "source": estimate.source,
            "minutes": round(estimate.minutes),
            "programs": {
                program or "unknown": {
                    "energy_kwh": learned.energy(program),
                    "minutes": learned.minutes(program),
                    "runs": len(runs),
                }
                for program, runs in learned.runs.items()
            },
        }

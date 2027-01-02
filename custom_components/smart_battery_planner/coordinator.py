"""Coordinator: gathers data, plans, tracks savings and controls the battery."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field, replace
from datetime import datetime, timedelta
from functools import partial
from itertools import pairwise
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EVENT_HOMEASSISTANT_STOP, STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import CALLBACK_TYPE, Event, EventStateChangedData, HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.event import (
    async_call_later,
    async_track_state_change_event,
    async_track_time_change,
)
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator
from homeassistant.util import dt as dt_util

from . import feed_in as compensation
from .ac_meter import AcMeter, ChargeOrigin
from .advice import AdviceLog
from .appliances import Appliance, ApplianceManager
from .const import (
    CONF_ALWAYS_CHARGE_PRICE,
    CONF_BATTERY_AC_CHARGE_POWER,
    CONF_BATTERY_POWER,
    CONF_BATTERY_POWER_CHARGE_POSITIVE,
    CONF_CAPACITY_KWH,
    CONF_CHARGE_ENERGY,
    CONF_CHARGE_POWER_NUMBER,
    CONF_CHEAP_FILL,
    CONF_CHEAP_FILL_HOURS,
    CONF_CHEAP_FILL_PERCENT,
    CONF_CYCLE_COST,
    CONF_DISCHARGE_ENERGY,
    CONF_EFFICIENCY,
    CONF_FEED_IN_PRICE,
    CONF_FULL_CHARGE_DAYS,
    CONF_GRID_CHARGE_ENERGY,
    CONF_GRID_EXPORT_POWER,
    CONF_GRID_FRIENDLY,
    CONF_GRID_FRIENDLY_RESERVE,
    CONF_GRID_POWER,
    CONF_GRID_SIGNAL,
    CONF_GRID_SIGNAL_ENTITY,
    CONF_GRID_SIGNAL_HIGH_MEANS,
    CONF_LOAD_MARGIN,
    CONF_LOAD_SHARE,
    CONF_MAX_CHARGE_W,
    CONF_MAX_DISCHARGE_W,
    CONF_MAX_SOC,
    CONF_MIN_SOC,
    CONF_NEGATIVE_PRICE_CHARGE,
    CONF_PHASE_POWER,
    CONF_PV_FORECAST_ENTRY,
    CONF_PV_HINT_KWH,
    CONF_PV_POWER,
    CONF_PV_PRODUCTION,
    CONF_PV_SYSTEMS,
    CONF_RETURN_ENTITY,
    CONF_SOC_ENTITY,
    CONF_SOC_ESTIMATE,
    CONF_SOC_FALLBACK,
    CONF_USE_MEASURED_EFFICIENCY,
    CONF_WAKE_PULSE,
    CONF_WAKE_PULSE_SECONDS,
    DEFAULT_CHEAP_FILL_HOURS,
    DEFAULT_CHEAP_FILL_PERCENT,
    DEFAULT_CYCLE_COST,
    DEFAULT_EFFICIENCY,
    DEFAULT_FEED_IN_PRICE,
    DEFAULT_FULL_CHARGE_DAYS,
    DEFAULT_GRID_FRIENDLY_RESERVE,
    DEFAULT_LOAD_MARGIN,
    DEFAULT_LOAD_SHARE,
    DEFAULT_MAX_SOC,
    DEFAULT_MIN_SOC,
    DEFAULT_PV_HINT_KWH,
    DEFAULT_WAKE_PULSE_SECONDS,
    DOMAIN,
    PRICE_REFRESH_INTERVAL,
    PRICE_RETRY_INTERVAL,
    PROFILE_REFRESH_INTERVAL,
    PV_FORECAST_KEEP,
    PV_FORECAST_REFRESH_INTERVAL,
    SOC_ESTIMATE_MAX,
    SOC_SENSOR_STALE,
    SOC_STALE_DEVIATION,
    SOC_STALE_MAX,
    STORAGE_SAVE_DELAY,
    STORAGE_VERSION,
    SUBENTRY_PV,
    UPDATE_INTERVAL,
    Action,
    CheapFill,
    GridSignal,
    Mode,
    SignalMeaning,
)
from .consumers import CarCharging, ConsumerManager
from .controller import BatteryController
from .devices import as_list, of_type, pv_part
from .grid_limit import GridLimiter, Reading, allowed_w, free_w, limits_from
from .health import (
    DEVICE_GRACE,
    FAILING_AFTER,
    MISMATCH_AFTER,
    Watchdog,
    broken_device_entries,
    charge_without_power,
    holding_but_discharging,
)
from .outlook import SurplusLog
from .planner import (
    ApplianceRun,
    BatteryParams,
    Plan,
    Slot,
    StartChoice,
    add_charging,
    add_runs,
    below_average_flags,
    best_start,
    build_slots,
    build_tail,
    cheapest_hours_flags,
    energy_in_window,
    extend_blocks,
    fill_window_flags,
    grid_friendly_feed_in,
    optimize,
    phase_ends,
)
from .presence import PresenceConfig, is_away, long_away, presence_config, return_time
from .pv_forecast import FULL_MARGIN, PvForecastCorrector
from .pv_path import limits_battery_only, pv_route
from .silent_test import SilentTestRunner
from .soc_estimator import SocEstimator
from .sources import (
    IncompleteForecast,
    LoadProfile,
    PriceSeries,
    SourceError,
    async_fetch_prices,
    async_fetch_pv_forecast,
    async_learn_load_profile,
    current_price,
    energy_between,
    parse_price_attributes,
    pv_learning_shifted,
)
from .standby import MAX_STEP_HOURS as STANDBY_MAX_STEP_H
from .tracker import CounterWatch, EfficiencyEstimator, SavingsTracker
from .wake import WakeMonitor

_LOGGER = logging.getLogger(__name__)
COMMAND_SETTLES = timedelta(seconds=20)  # a battery follows a new charging power with a delay
CHARGE_RATE_MIN_W = 50  # below this the plug sees no charging (standby)

WAKE_LOG_KEEP = timedelta(days=35)
DEFAULT_START_WINDOW = timedelta(hours=24)  # appliance start without a deadline
COUNTER_FRESH = timedelta(minutes=15)  # battery counter belongs to the current SoC

PV_HOURS = 2  # recorded PV hours: 1 (absent) had Forecast.Solar an hour early since HA 2026.11
PRICE_ISSUE_AFTER = timedelta(hours=3)

type SmartBatteryConfigEntry = ConfigEntry[SmartBatteryCoordinator]


@dataclass(slots=True, frozen=True)
class PlanInputs:
    """What the current plan was made from, without the appliance runs."""

    slots: list[Slot]
    params: BatteryParams
    fill_by: set[int]
    tail: list[Slot]

    def at(self, now: datetime) -> PlanInputs:
        """The same without the slots that are over by now."""
        over = sum(1 for slot in self.slots if slot.end <= now)
        fill_by = {index - over for index in self.fill_by if index > over}
        return replace(self, slots=self.slots[over:], fill_by=fill_by)


@dataclass(slots=True, frozen=True)
class StartRequest:
    """An appliance run that is looking for its start time."""

    duration: timedelta
    energy_kwh: float
    latest_start: datetime | None
    appliance: Appliance | None = None
    reserve: bool = False  # keep the run in the battery plan


@dataclass(slots=True)
class PlannerData:
    """Snapshot exposed to entities."""

    plan: Plan = field(default_factory=Plan)
    action: Action = Action.HOLD
    soc: float | None = None
    price: float | None = None
    efficiency: float = DEFAULT_EFFICIENCY / 100
    load_next_24h: float | None = None
    pv_next_24h: float | None = None
    prices_until: datetime | None = None
    status: str = "ok"
    charge_wanted: bool = False  # before the limit of the grid import
    soc_stale: bool = False  # last known SoC used (sensor briefly unavailable)
    soc_source: str = "sensor"  # sensor | fallback | estimated | stale
    away: bool = False  # long absence: planned with the base load
    away_until: datetime | None = None  # end of the absence (return helper), if known


def _as_list(value: Any) -> list[str]:
    if not value:
        return []
    return [value] if isinstance(value, str) else list(value)


def _numeric(state: Any) -> bool:
    """State object holds a number (not unknown/unavailable)."""
    if state is None or state.state in (STATE_UNAVAILABLE, STATE_UNKNOWN):
        return False
    try:
        float(state.state)
    except ValueError:
        return False
    return True


class SmartBatteryCoordinator(DataUpdateCoordinator[PlannerData]):
    """Central update logic."""

    config_entry: SmartBatteryConfigEntry

    def __init__(self, hass: HomeAssistant, entry: SmartBatteryConfigEntry) -> None:
        """Initialize."""
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=UPDATE_INTERVAL,
            always_update=False,
        )
        self.options: dict[str, Any] = dict(entry.options)
        self.controller = BatteryController(hass, self.options)
        self.pv_route = pv_route(hass, self.options)
        limits = limits_from(self.options)
        self.limiter = GridLimiter(limits) if limits.active else None
        self._commands: list[tuple[datetime, float]] = []  # last charging powers, for the limiter
        self.tracker = SavingsTracker()
        self.mode: Mode = Mode.AUTO
        self.profile = LoadProfile(0.3)
        self._store: Store[dict[str, Any]] = Store(
            hass, STORAGE_VERSION, f"{DOMAIN}.{entry.entry_id}"
        )
        self._prices: PriceSeries = []
        self.feed_in: compensation.FeedIn | None = None  # None: a fixed amount
        self._unavailable: set[str] = set()
        self._prices_fetched: datetime | None = None
        self._prices_ok_since: datetime = dt_util.utcnow()
        self._pv: PriceSeries = []
        self._pv_raw: PriceSeries = []
        self.pv_correction = PvForecastCorrector(hass, self.options)
        self._pv_fetched: datetime | None = None
        self._pv_complete: datetime | None = None  # last time every PV forecast had data
        self._profile_fetched: datetime | None = None
        self._unsubs: list[CALLBACK_TYPE] = []
        self._last_soc: tuple[float, datetime] | None = None
        self._once_until: datetime | None = None  # charge_once: end of the started window
        self.wake = WakeMonitor()
        self.charge_counter = CounterWatch()
        self.discharge_counter = CounterWatch()
        self._soc_seen = False  # a real reading arrived since the start
        self.last_wake: datetime | None = None
        self.balance_cache: tuple[datetime, dict[str, Any]] | None = None  # panel: monthly balance
        self.advice = AdviceLog()  # recommendations of the mode "Recommend only"
        self.surplus_log = SurplusLog()  # for the comparison with a timer in the balance
        self.balance_months: dict[str, Any] = {}  # closed months of the balance (persisted)
        self.last_full: datetime | None = None  # last time the battery was full (calibration)
        # Charge power the battery really takes while its power setting cannot be changed
        # (device offline): it charges with its last stored setting, the plan uses that.
        self.charge_limit_kw: float | None = None
        self.watchdog = Watchdog()
        self.health: dict[str, dict[str, Any]] = {}  # current problems (diagnosis)
        self._health_issues: set[str] = set()
        self._started = dt_util.utcnow()
        # Long absence: the load forecast is the base load until this time (None: whole plan).
        self._away: tuple[bool, datetime | None] = (False, None)
        self.wake_log: list[dict[str, Any]] = []  # {"t": iso, "s": seconds, "ok": bool | None}
        self._once_done = False
        self.appliances = ApplianceManager(hass, entry, self._async_appliance_changed)
        self.consumers = ConsumerManager(
            hass, entry, self._async_appliance_changed, self._async_on_car_power
        )
        self._cars = CarCharging([], [])
        self._busy: dict[str, datetime] = {}  # appliances whose next run is known
        self._plan_inputs: PlanInputs | None = None
        self.silent_test = SilentTestRunner(self)
        self._estimator: SocEstimator | None = None
        # Efficiency on the AC side: smart plug in front of the charger + inverter output.
        self._ac_meter: AcMeter | None = None
        has_battery_power = bool(self.options.get(CONF_BATTERY_POWER))
        has_charge = has_battery_power or bool(self.options.get(CONF_BATTERY_AC_CHARGE_POWER))
        has_output = has_battery_power or bool(self.options.get(CONF_PV_POWER))
        if has_charge and has_output:
            self._ac_meter = AcMeter()
        # Without a counter for grid charging: what the grid supplied while charging.
        self._charge_origin: ChargeOrigin | None = None
        if (
            has_charge
            and self.options.get(CONF_GRID_POWER)
            and not self.options.get(CONF_GRID_CHARGE_ENERGY)
        ):
            self._charge_origin = ChargeOrigin()
        self._soc_anchor: tuple[str, datetime] | None = None
        self._standby_time: datetime | None = None
        if self.options.get(CONF_SOC_ESTIMATE, True) and (has_charge or has_output):
            self._estimator = SocEstimator(
                float(self.options.get(CONF_CAPACITY_KWH, 0) or 0),
                float(self.options.get(CONF_EFFICIENCY, DEFAULT_EFFICIENCY)) / 100,
                SOC_ESTIMATE_MAX,
            )

    # --- lifecycle --------------------------------------------------------------

    def _restore(self, stored: dict[str, Any]) -> None:
        """Persisted tracker, learning data, mode and last state of charge."""
        self.tracker = SavingsTracker.from_dict(stored.get("tracker"))
        self.pv_correction.load(stored.get("pv_learning"))
        if stored.get("pv_hours") != PV_HOURS and pv_learning_shifted(self.hass, self.options):
            self.pv_correction.reset()  # forecast and measurement were compared one hour apart
        self._reset_changed_measurements(stored.get("setup_keys"))
        self.wake_log = [dict(w) for w in stored.get("wake_log") or [] if isinstance(w, dict)]
        if self.wake_log:
            self.last_wake = dt_util.parse_datetime(self.wake_log[-1].get("t", ""))
        self.charge_counter.restore(stored.get("counter"))
        self.discharge_counter.restore(stored.get("counter_out"))
        last_soc = stored.get("last_soc") or {}
        if (value := last_soc.get("v")) is not None and (
            when := dt_util.parse_datetime(str(last_soc.get("t", "")))
        ):
            self._last_soc = (float(value), when)
            if self._estimator is not None and dt_util.utcnow() - when <= SOC_STALE_MAX:
                self._estimator.reset(float(value), when)
        self.last_full = dt_util.parse_datetime(str(stored.get("last_full") or ""))
        self.silent_test.test.load(stored.get("silent_test"))
        self.appliances.restore(stored.get("appliances"))
        self.consumers.restore(stored.get("consumers"))
        self.advice.load(stored.get("advice"))
        self.surplus_log.load(stored.get("surplus_log"))
        balance_months = stored.get("balance_months")
        self.balance_months = dict(balance_months) if isinstance(balance_months, dict) else {}
        try:
            self.mode = Mode(stored.get("mode", Mode.AUTO))
        except ValueError:
            self.mode = Mode.AUTO

    async def async_load(self) -> None:
        """Restore persisted state and register listeners."""
        self._restore(await self._store.async_load() or {})

        self._unsubs.append(
            self.hass.bus.async_listen(EVENT_HOMEASSISTANT_STOP, self._async_save_on_stop)
        )
        self._unsubs.extend(self.appliances.async_start())
        self._unsubs.extend(self.consumers.async_start())
        self._unsubs.append(self.silent_test.async_start())
        # Re-plan at every quarter hour (price slot boundaries).
        self._unsubs.append(
            async_track_time_change(
                self.hass, self._async_on_slot, minute=(0, 15, 30, 45), second=5
            )
        )
        if self.controller.follows_grid and self.options.get(CONF_GRID_POWER):
            self._unsubs.append(
                async_track_state_change_event(
                    self.hass, [self.options[CONF_GRID_POWER]], self._async_on_grid
                )
            )
        if self.limiter is not None:
            self._unsubs.append(
                async_track_state_change_event(self.hass, self.limit_meters, self._async_on_limit)
            )
        self._register_feed_in_listener()
        # Watch every controlled entity: set it again as soon as the device is back
        # online or something else changed it (e.g. the manufacturer's app).
        if controlled := self.controller.controlled_entities:
            self._unsubs.append(
                async_track_state_change_event(self.hass, controlled, self._async_on_control)
            )
        # Re-plan right away when the state of charge becomes available again.
        soc_entities = [self.options[CONF_SOC_ENTITY]]
        if self.options.get(CONF_SOC_FALLBACK):
            soc_entities.append(self.options[CONF_SOC_FALLBACK])
        self._unsubs.append(
            async_track_state_change_event(self.hass, soc_entities, self._async_on_soc)
        )
        # Feed the energy balance estimator and the AC meter with every power change.
        if self._measures_power:
            power_entities = [
                e
                for key in (
                    CONF_BATTERY_AC_CHARGE_POWER,
                    CONF_PV_POWER,
                    CONF_PV_PRODUCTION,
                    CONF_BATTERY_POWER,
                )
                for e in _as_list(self.options.get(key))
            ]
            self._unsubs.append(
                async_track_state_change_event(self.hass, power_entities, self._async_on_power)
            )

    @callback
    def _async_on_power(self, event: Event[EventStateChangedData]) -> None:
        self._sample_powers(dt_util.utcnow())

    @property
    def _measures_power(self) -> bool:
        return any((self._estimator, self._ac_meter, self._charge_origin))

    @property
    def _battery_measured_directly(self) -> bool:
        """The battery power itself is measured (hybrid inverter), not plug and inverter."""
        return bool(self.options.get(CONF_BATTERY_POWER)) and not self.options.get(
            CONF_BATTERY_AC_CHARGE_POWER
        )

    def _sample_powers(self, now: datetime) -> None:
        if not self._measures_power:
            return
        if self._charge_origin is not None:
            grid = self._grid_power_raw()
            self._charge_origin.sample(
                now, self.charging_w(), None if grid is None else grid * self.load_share
            )

        def total(key: str) -> float:
            return sum(
                value
                for e in _as_list(self.options.get(key))
                if (value := self._float_state(e)) is not None
            )

        battery = self.battery_power_w() or 0.0
        powers = (
            total(CONF_BATTERY_AC_CHARGE_POWER) + max(0.0, -battery),
            total(CONF_PV_POWER) + max(0.0, battery),
            total(CONF_PV_PRODUCTION),
        )
        if self._estimator is not None:
            self._estimator.sample(now, *powers)
        if self._ac_meter is not None:
            if self._battery_measured_directly:
                # Nothing to tell apart: solar power does not disturb this measurement.
                powers = (max(0.0, -battery), max(0.0, battery), 0.0)
            self.tracker.add_ac(*self._ac_meter.sample(now, *powers))

    def _soc_reading(self, entity_id: str | None, fallback: bool) -> tuple[float, datetime] | None:
        """Value (0..1) and time of the last report; a 0 from a fallback counts as offline."""
        value = self._float_state(entity_id)
        if value is None or (fallback and value <= 0):
            return None
        state = self.hass.states.get(entity_id) if entity_id else None
        reported = getattr(state, "last_reported", None) or getattr(state, "last_updated", None)
        return max(0.0, min(1.0, value / 100)), reported or dt_util.utcnow()

    def _read_soc(self, now: datetime) -> tuple[float | None, str, datetime | None]:
        """Pick the valid reading: the main sensor while fresh, else the newest.

        Cloud devices often keep their old value when the connection drops, so a
        reading that has not been reported for a while only counts if no newer
        source exists and the energy balance does not contradict it. While the
        main sensor reports, it wins - sources that change by 1 % at slightly
        different times would otherwise take turns.
        """
        primary = self._soc_reading(self.options[CONF_SOC_ENTITY], fallback=False)
        if primary and now - primary[1] <= SOC_SENSOR_STALE:
            return primary[0], "sensor", primary[1]
        backup = self._soc_reading(self.options.get(CONF_SOC_FALLBACK), fallback=True)
        candidates = [(r, src) for r, src in ((primary, "sensor"), (backup, "fallback")) if r]
        candidates.sort(key=lambda item: item[0][1], reverse=True)  # newest first
        for (value, reported), source in candidates:
            if now - reported <= SOC_SENSOR_STALE:
                return value, source, reported
            estimate = self._estimator.estimate(now) if self._estimator else None
            if estimate is None or abs(estimate - value) < SOC_STALE_DEVIATION:
                return value, source, reported
        return None, "none", None

    @callback
    def _async_on_soc(self, event: Event[EventStateChangedData]) -> None:
        old, new = event.data["old_state"], event.data["new_state"]
        if not _numeric(new):
            return
        waiting = self.data is not None and (
            self.data.soc is None or self.data.soc_source not in ("sensor", "fallback")
        )
        if not _numeric(old) or waiting:
            self.hass.async_create_task(self.async_request_refresh(), eager_start=False)

    def _register_feed_in_listener(self) -> None:
        # PV production steers the output while feeding in and while holding.
        if not (entities := self.pv_route.through):
            return
        self._unsubs.append(async_track_state_change_event(self.hass, entities, self._async_on_pv))

    async def _async_on_pv(self, event: Event[EventStateChangedData]) -> None:
        if self.mode is Mode.RECOMMEND:
            return
        power = self._pv_through()
        if power is not None:
            await self.controller.async_regulate_feed_in(power)

    async def async_shutdown(self) -> None:
        """Stop listeners, persist and release the battery."""
        for unsub in self._unsubs:
            unsub()
        self._unsubs.clear()
        if self.mode is not Mode.RECOMMEND:
            await self.controller.async_release()
        await self._store.async_save(self._serialize())
        await super().async_shutdown()

    def _serialize(self) -> dict[str, Any]:
        data: dict[str, Any] = {
            "tracker": self.tracker.as_dict(),
            "mode": self.mode.value,
            "pv_learning": self.pv_correction.as_dict(),
            "pv_hours": PV_HOURS,
            "wake_log": self.wake_log,
            "setup_keys": self._setup_keys(),
        }
        if self.last_full is not None:
            data["last_full"] = self.last_full.isoformat()
        if (advice := self.advice.as_dict()) is not None:
            data["advice"] = advice
        if self.surplus_log.hours:
            data["surplus_log"] = self.surplus_log.as_dict()
        if self.balance_months:
            data["balance_months"] = self.balance_months
        if (silent := self.silent_test.test.as_dict()) is not None:
            data["silent_test"] = silent
        if self.appliances.appliances:
            data["appliances"] = self.appliances.as_dict()
        if self.consumers.consumers:
            data["consumers"] = self.consumers.as_dict()
        if self._last_soc is not None:
            data["last_soc"] = {"v": self._last_soc[0], "t": self._last_soc[1].isoformat()}
        for key, counter in (
            ("counter", self.charge_counter),
            ("counter_out", self.discharge_counter),
        ):
            if (state := counter.as_dict()) is not None:
                data[key] = state
        return data

    async def _async_save_on_stop(self, _event: Event) -> None:
        """Save the latest state: what runs now may end while Home Assistant is down."""
        await self._store.async_save(self._serialize())

    def store_balance_months(self, cache: dict[str, Any]) -> None:
        """Keep the closed months of the balance (saved with the other state)."""
        if cache != self.balance_months:
            self.balance_months = cache
            self._schedule_save()

    def async_schedule_save(self) -> None:
        """Save soon."""
        self._schedule_save()

    def _schedule_save(self) -> None:
        self._store.async_delay_save(self._serialize, STORAGE_SAVE_DELAY)

    async def async_set_mode(self, mode: Mode) -> None:
        """Change the operating mode and apply immediately."""
        if mode is Mode.RECOMMEND and self.mode is not Mode.RECOMMEND:
            await self.controller.async_release()
        self.mode = mode
        self._once_until, self._once_done = None, False
        self._schedule_save()
        await self.async_refresh()

    @callback
    def _async_appliance_changed(self) -> None:
        """An appliance or a car started or finished: keep what was learned and plan anew."""
        self._schedule_save()
        self.config_entry.async_create_task(
            self.hass, self.async_request_refresh(), "appliance run changed", eager_start=False
        )

    @callback
    def _async_on_car_power(self) -> None:
        """The charging power changed: the battery supplies the rest of the house only."""
        if self.controller.follows_grid and self.mode is not Mode.RECOMMEND:
            self.config_entry.async_create_task(
                self.hass, self._async_regulate(), "car power changed", eager_start=False
            )

    def _slots_without(
        self,
        slots: list[Slot],
        appliance: Appliance | None,
        follow_up: Appliance | None,
        now: datetime,
    ) -> list[Slot]:
        """The slots with the runs of the others, without the usual use of these two."""
        others = self.appliances.runs(now, exclude=appliance.id if appliance else None)
        own = {a.id for a in (appliance, follow_up) if a is not None}
        parts = {key: part for key, part in self.profile.parts.items() if key in own}
        if not parts:
            return add_runs(slots, others, now)
        until = now + timedelta(hours=24)

        def usual(slot: Slot) -> float:
            if slot.start >= until:
                return 0.0
            kwh = self.appliances.usual_kwh(slot.start, parts, self._busy)
            return kwh * slot.hours * self.load_share * self._load_margin

        slots = [replace(slot, load_kwh=max(0.0, slot.load_kwh - usual(slot))) for slot in slots]
        return add_runs(slots, others, now)

    def plan_inputs_at(self, now: datetime) -> PlanInputs | None:
        """What the current plan was made from, starting with the current slot."""
        return self._plan_inputs.at(now) if self._plan_inputs is not None else None

    async def async_best_start(self, request: StartRequest, now: datetime) -> StartChoice:
        """Start time with the lowest cost of house, battery and appliance together."""
        inputs = self.plan_inputs_at(now)
        appliance = request.appliance
        choice = None
        follow_up = self.appliances.follow_up(appliance) if appliance else None
        estimate = follow_up.estimate() if follow_up else None
        if inputs is not None and inputs.slots:
            slots = self._slots_without(inputs.slots, appliance, follow_up, now)
            choice = await self.hass.async_add_executor_job(
                partial(
                    best_start,
                    slots,
                    inputs.params,
                    self.data.soc if self.data.soc is not None else inputs.params.min_soc,
                    now,
                    request.duration,
                    request.energy_kwh,
                    request.latest_start or now + DEFAULT_START_WINDOW,
                    fill_by=inputs.fill_by,
                    tail=inputs.tail,
                    follow_up=(timedelta(minutes=estimate.minutes), estimate.energy_kwh)
                    if estimate
                    else None,
                )
            )
        if choice is None:
            raise HomeAssistantError(translation_domain=DOMAIN, translation_key="no_start_found")
        if appliance is not None and request.reserve and appliance.current is None:
            appliance.planned = ApplianceRun(
                choice.start, choice.start + request.duration, request.energy_kwh
            )
            self._async_appliance_changed()
        return choice

    async def async_reset_savings(self) -> None:
        """Savings start from zero; the stored energy and its cost stay."""
        self.tracker.reset_savings(dt_util.utcnow().isoformat())
        self._schedule_save()
        self.async_update_listeners()

    @property
    def savings_since(self) -> datetime:
        """Since when the savings count: last reset, else when the entry was set up."""
        if self.tracker.savings_since and (
            when := dt_util.parse_datetime(self.tracker.savings_since)
        ):
            return when
        return self.config_entry.created_at

    async def async_reset_efficiency(self) -> None:
        """Measure the round-trip efficiency from scratch (e.g. other counters)."""
        self.tracker.efficiency = EfficiencyEstimator()
        self._schedule_save()
        self.async_update_listeners()

    async def async_reset_balance(self) -> None:
        """Compute the balance from scratch (e.g. after corrected statistics)."""
        self.balance_months = {}
        self.balance_cache = None
        self._schedule_save()

    async def async_reset_pv_learning(self) -> None:
        """Compare the PV forecast with the production from scratch."""
        self.pv_correction.reset()
        ir.async_delete_issue(self.hass, DOMAIN, f"pv_forecast_off_{self.config_entry.entry_id}")
        self._schedule_save()
        self.async_update_listeners()

    def _setup_keys(self) -> dict[str, list[str]]:
        """Settings the measurements depend on; a change starts them anew."""

        def entities(*keys: str) -> list[str]:
            return sorted(e for k in keys for e in _as_list(self.options.get(k)))

        return {
            "efficiency": (
                [
                    "ac",
                    *entities(
                        CONF_BATTERY_AC_CHARGE_POWER,
                        CONF_PV_POWER,
                        CONF_PV_PRODUCTION,
                        CONF_BATTERY_POWER,
                    ),
                ]
                if self._ac_meter is not None
                else entities(CONF_CHARGE_ENERGY, CONF_DISCHARGE_ENERGY)
            ),
            "pv_learning": entities(CONF_PV_PRODUCTION, CONF_PV_FORECAST_ENTRY),
        }

    def _reset_changed_measurements(self, stored_keys: dict[str, Any] | None) -> None:
        """After the user swapped counters or PV sensors, old measurements no longer fit."""
        if not stored_keys:
            return  # first start with this version: nothing to compare
        current = self._setup_keys()
        if stored_keys.get("efficiency") != current["efficiency"]:
            self.tracker.efficiency = EfficiencyEstimator()
        if stored_keys.get("pv_learning") != current["pv_learning"]:
            self.pv_correction.reset()

    @callback
    def _async_on_slot(self, _now: datetime) -> None:
        self.hass.async_create_task(self.async_refresh(), eager_start=False)

    async def _async_on_control(self, event: Event[EventStateChangedData]) -> None:
        """A controlled entity changed: bring it back to what the plan wants."""
        old, new = event.data["old_state"], event.data["new_state"]
        action = self.controller.last_action
        if self.mode is Mode.RECOMMEND or action is None or new is None:
            return
        if new.state in (STATE_UNAVAILABLE, STATE_UNKNOWN):
            return
        back = old is None or old.state in (STATE_UNAVAILABLE, STATE_UNKNOWN)
        if not back and event.data["entity_id"] == self.controller.discharge_number:
            return  # the regulated output changes all the time; only after an outage
        await self.controller.async_apply(
            action, self._grid_power(), self._pv_through(), force=back
        )

    async def _async_on_grid(self, event: Event[EventStateChangedData]) -> None:
        if self.mode is not Mode.RECOMMEND:
            await self._async_regulate()

    @property
    def limit_meters(self) -> list[str]:
        """Sensors of the grid meter the limit of the grid import depends on."""
        keys = (CONF_GRID_POWER, CONF_GRID_EXPORT_POWER, CONF_PHASE_POWER)
        return list({e for key in keys for e in _as_list(self.options.get(key))})

    def free_power(self, phase: int | None, *, battery_yields: bool) -> float | None:
        """Power (W) below the limit for other devices: whole home, or a phase (0 to 2).

        The battery only gives up what it charges on behalf of the plan.
        """
        if self.limiter is None:
            return None
        reading = self.grid_reading(dt_util.utcnow())
        controls = self.mode is not Mode.RECOMMEND and self.controller.has_controls
        charging = reading.charging if controls and self.limiter.power else 0.0
        total, phases = free_w(self.limiter.limits, reading, charging * battery_yields)
        if phase is None:
            return total
        return phases[phase] if phase < len(phases) else None

    async def _async_on_limit(self, _event: Event[EventStateChangedData]) -> None:
        """The grid import changed: slow charging down at once if it is too much."""
        if self.limiter is None or self.data is None or not self.data.charge_wanted:
            return
        if self.mode is Mode.RECOMMEND or not self.controller.has_controls:
            return
        before = self.limiter.power
        action = self._within_limit(Action.CHARGE, dt_util.utcnow())
        if self.limiter.power == before:
            return
        self.data.action = action
        await self.controller.async_apply(
            action, self._grid_power(), self._pv_through(), force=True
        )
        self.async_update_listeners()

    def _within_limit(self, action: Action, now: datetime) -> Action:
        """Charge only as fast as the limit of the grid import allows, or hold."""
        if self.limiter is None:
            return action
        self.limiter.share = self.load_share or 1.0
        if action is not Action.CHARGE:
            self.limiter.reset()
            self._commands = []
            self.controller.charge_cap_w = None
            return action
        power = self.limiter.update(now, self.grid_reading(now), self.controller.charge_ability())
        self.controller.charge_cap_w = power or None
        if not self._commands or self._commands[-1][1] != power:
            self._commands = [*self._commands[-1:], (now, power)]
        return Action.CHARGE if power else Action.HOLD

    def grid_reading(self, now: datetime) -> Reading:
        """What grid meter and battery measure for the limit of the grid import."""
        charging = self.charging_w()
        if charging is None:
            charging = self._commanded_w(now)
        supplying = 0.0
        if charging < CHARGE_RATE_MIN_W:
            # A hybrid battery is measured itself; solar power of the inverter goes on.
            battery = self.battery_power_w()
            supplying = max(0.0, battery if battery is not None else self.output_w() or 0.0)
        phases = [self._float_state(e) for e in _as_list(self.options.get(CONF_PHASE_POWER))]
        return Reading(self._grid_power_raw(), phases, charging, supplying)

    def _commanded_w(self, now: datetime) -> float:
        """Charging power without a measurement: the last command, once it has had time."""
        if self.controller.last_action is not Action.CHARGE:
            return 0.0
        settled = [power for when, power in self._commands if now - when >= COMMAND_SETTLES]
        return settled[-1] if settled else 0.0

    async def _async_regulate(self) -> None:
        power = self._grid_power()
        if power is not None:
            await self.controller.async_regulate(power)

    # --- helpers ------------------------------------------------------------------

    def _float_state(self, entity_id: str | None) -> float | None:
        if not entity_id or (state := self.hass.states.get(entity_id)) is None:
            return None
        if state.state in (STATE_UNAVAILABLE, STATE_UNKNOWN):
            return None
        try:
            value = float(state.state)
        except ValueError:
            return None
        unit = state.attributes.get("unit_of_measurement")
        if unit == "kW":
            value *= 1000
        elif unit == "Wh":
            value /= 1000
        elif unit == "MWh":
            value *= 1000
        return value

    def battery_power_w(self) -> float | None:
        """Signed battery power (W, discharging positive) of a hybrid system, if set."""
        value = self._sum_states(self.options.get(CONF_BATTERY_POWER))
        if value is None:
            return None
        return -value if self.options.get(CONF_BATTERY_POWER_CHARGE_POSITIVE) else value

    def _with_battery(self, key: str, sign: float) -> float | None:
        """A measured flow plus the matching part of the battery power."""
        measured = self._sum_states(self.options.get(key))
        battery = self.battery_power_w()
        if battery is None:
            return measured
        return (measured or 0.0) + max(0.0, sign * battery)

    def charging_w(self) -> float | None:
        """Power going into the battery: AC charging plus a hybrid battery charging."""
        return self._with_battery(CONF_BATTERY_AC_CHARGE_POWER, -1.0)

    def output_w(self) -> float | None:
        """Power the system feeds into the house: inverters plus a hybrid battery."""
        return self._with_battery(CONF_PV_POWER, 1.0)

    def _sum_states(self, entity_ids: str | list[str] | None) -> float | None:
        """Sum of several counters (all must be available)."""
        if not entity_ids:
            return None
        if isinstance(entity_ids, str):
            entity_ids = [entity_ids]
        total = 0.0
        for entity_id in entity_ids:
            value = self._float_state(entity_id)
            if value is None:
                return None
            total += value
        return total

    def prices_between(self, start: datetime, end: datetime) -> PriceSeries:
        """Known prices overlapping [start, end) - e.g. the past part of today."""
        return [p for p in self._prices if p[1] > start and p[0] < end]

    def pv_expected_days(self) -> list[float | None]:
        """Expected PV production of today and tomorrow (kWh), None without a forecast."""
        today = dt_util.start_of_local_day()
        bounds = [dt_util.start_of_local_day(today.date() + timedelta(days=d)) for d in range(3)]
        return [
            round(energy_between(self._pv, start, end), 2)
            if any(s < end and e > start for s, e, _ in self._pv)
            else None
            for start, end in pairwise(bounds)
        ]

    @property
    def load_share(self) -> float:
        """Share (0..1) of the household load this battery is responsible for."""
        return (
            max(0.0, min(100.0, float(self.options.get(CONF_LOAD_SHARE, DEFAULT_LOAD_SHARE)))) / 100
        )

    @property
    def _load_margin(self) -> float:
        return 1 + float(self.options.get(CONF_LOAD_MARGIN, DEFAULT_LOAD_MARGIN)) / 100

    def _load_kwh_per_hour(self, when: datetime) -> float:
        away, until = self._away
        absent = away and (until is None or when < until)
        # During an absence the heating goes on, everything else rests.
        load = self.consumers.kwh_per_hour(when, self.profile, heating_only=absent)
        if absent:
            return (load + self.profile.base_load_kw) * self.load_share
        load += self.profile.kwh_per_hour(when)
        load += self.appliances.usual_kwh(when, self.profile.parts, self._busy)
        return load * self.load_share

    def _max_charge_kw(self) -> float:
        """Configured charge power, or the measured one while it cannot be set."""
        configured = float(self.options.get(CONF_MAX_CHARGE_W, 0)) / 1000
        if self.limiter is not None:
            configured = min(configured, self.limiter.limits.most_w() / 1000)
        if self.charge_limit_kw is not None and configured > 0:
            return min(configured, self.charge_limit_kw)
        return configured

    @property
    def charge_power_unavailable(self) -> bool:
        """The battery's charge power setting is configured but cannot be changed now."""
        number = self.options.get(CONF_CHARGE_POWER_NUMBER)
        state = self.hass.states.get(number) if number else None
        return bool(number) and (state is None or state.state in (STATE_UNAVAILABLE, STATE_UNKNOWN))

    def _observe_charge_rate(self) -> None:
        """While the charge power cannot be set, learn the rate the plug measures."""
        if not self.charge_power_unavailable:
            self.charge_limit_kw = None
            return
        if self.controller.last_action is not Action.CHARGE:
            return  # keep the last measured rate for planning
        measured = self.charging_w()
        if measured is not None and measured >= CHARGE_RATE_MIN_W:
            self.charge_limit_kw = round(measured / 1000, 3)

    @property
    def presence_config(self) -> PresenceConfig | None:
        """What counts as a long absence (None without a presence entity)."""
        return presence_config(self.options)

    def _read_absence(self, now: datetime) -> tuple[bool, datetime | None]:
        """Whether a long absence is going on, and until when (return helper)."""
        cfg = self.presence_config
        state = self.hass.states.get(cfg.entity_id) if cfg else None
        if cfg is None or state is None:
            return False, None
        away = is_away(state.state, cfg.entity_id, state.attributes.get("device_class"), cfg)
        if not long_away(away, state.last_changed, now, cfg):
            return False, None
        back = self.hass.states.get(self.options.get(CONF_RETURN_ENTITY) or "")
        return True, return_time(back.state if back else None, now)

    def _grid_power(self) -> float | None:
        """Grid exchange this instance regulates (its share when several batteries exist).

        Without a charging car the battery must not supply.
        """
        raw = self._grid_power_raw()
        if raw is None:
            return None
        return (raw - self.consumers.shielded_w(self.profile.beyond)) * self.load_share

    def _grid_power_raw(self) -> float | None:
        grid = self._float_state(self.options.get(CONF_GRID_POWER))
        if grid is None:
            return None
        export = self._float_state(self.options.get(CONF_GRID_EXPORT_POWER))
        return grid - (export or 0.0)

    def battery_params(self) -> BatteryParams:
        """Current battery parameters (incl. measured efficiency if enabled)."""
        opts = self.options
        return BatteryParams(
            capacity_kwh=float(opts[CONF_CAPACITY_KWH]),
            min_soc=float(opts.get(CONF_MIN_SOC, DEFAULT_MIN_SOC)) / 100,
            max_soc=float(opts.get(CONF_MAX_SOC, DEFAULT_MAX_SOC)) / 100,
            max_charge_kw=self._max_charge_kw(),
            max_discharge_kw=float(opts.get(CONF_MAX_DISCHARGE_W, 0)) / 1000,
            round_trip_efficiency=self.efficiency,
            cycle_cost=float(opts.get(CONF_CYCLE_COST, DEFAULT_CYCLE_COST)) / 100,
            feed_in_price=float(opts.get(CONF_FEED_IN_PRICE, DEFAULT_FEED_IN_PRICE)) / 100,
            standby_kw=self.standby_kw,
            max_import_kw=self._max_import_kw,
            steers_pv=self.feed_in is not None and self._steers_pv,
        )

    @property
    def _steers_pv(self) -> bool:
        """The discharge power lets solar power through, so it can pass the battery."""
        return bool(self.controller.discharge_number and self.pv_route.through)

    def feed_in_price(self, now: datetime) -> float:
        """Compensation right now (currency/kWh); the fixed amount if the sensor knows none."""
        value = self.feed_in.now(now) if self.feed_in is not None else None
        return self.battery_params().feed_in_price if value is None else value

    def _with_feed_in(self, slots: list[Slot]) -> list[Slot]:
        """The slots with the compensation of their time."""
        if (feed_in := self.feed_in) is None:
            return slots
        return [replace(slot, feed_in=feed_in.at(slot.start)) for slot in slots]

    @property
    def _max_import_kw(self) -> float | None:
        """This battery's share of what the home may draw (as its share of the load)."""
        total = self.limiter.limits.total_w if self.limiter is not None else None
        return None if total is None else total / 1000 * (self.load_share or 1.0)

    @property
    def efficiency(self) -> float:
        """Round-trip efficiency used for planning (0..1)."""
        configured = float(self.options.get(CONF_EFFICIENCY, DEFAULT_EFFICIENCY)) / 100
        measured = self.tracker.efficiency.planning_value
        if self.options.get(CONF_USE_MEASURED_EFFICIENCY, True) and measured is not None:
            return measured
        return configured

    # --- data refresh ---------------------------------------------------------------

    def _availability(self, source: str, available: bool, detail: object = "") -> None:
        """Log once (info) when a source goes missing and once when it is back."""
        if not available and source not in self._unavailable:
            self._unavailable.add(source)
            _LOGGER.info("%s: %s unavailable %s", self.config_entry.title, source, detail)
        elif available and source in self._unavailable:
            self._unavailable.discard(source)
            _LOGGER.info("%s: %s available again", self.config_entry.title, source)

    async def _async_refresh_sources(self, now: datetime) -> None:
        await self._async_refresh_prices(now)
        if self._pv_fetched is None or now - self._pv_fetched >= PV_FORECAST_REFRESH_INTERVAL:
            await self._async_refresh_pv(now)
        await self._async_refresh_pv_correction(now)
        if self._profile_fetched is None or now - self._profile_fetched >= PROFILE_REFRESH_INTERVAL:
            self._profile_fetched = now
            try:
                self.profile = await async_learn_load_profile(
                    self.hass, self.options, self.appliances.sources() | self.consumers.sources()
                )
                await self.consumers.async_learn_days(now)
            except Exception:  # noqa: BLE001 - recorder may be unavailable
                _LOGGER.exception("Learning the load profile failed")

        weather = await self.consumers.async_refresh_weather(now)
        if weather is not None:
            self._availability("weather forecast", weather)

    async def _async_refresh_pv(self, now: datetime) -> None:
        """Fetch the PV forecast; without all of its parts try again with the next refresh.

        While Home Assistant starts, the forecast integrations may load after the planner.
        A complete forecast of the last hours is better than the sum of a few parts.
        """
        try:
            self._pv_raw = await async_fetch_pv_forecast(self.hass, self.options)
        except SourceError as err:
            self._availability("PV forecast", False, f"({err})")
            if isinstance(err, IncompleteForecast) and not self._pv_usable(now):
                self._pv_raw = err.series
                self._pv_complete = None
            return
        self._pv_fetched = self._pv_complete = now
        self._availability("PV forecast", True)
        await self._async_note_pv_systems()

    async def _async_note_pv_systems(self) -> None:
        """Keep today's forecast of every PV system, if there are several."""
        systems = of_type(self.config_entry, SUBENTRY_PV)
        today = dt_util.start_of_local_day()
        kept = self.pv_correction.learning.systems
        if len(systems) < 2 or today.date().isoformat() in kept:
            return
        end = dt_util.start_of_local_day(today.date() + timedelta(days=1))
        try:
            kept[today.date().isoformat()] = {
                sub.subentry_id: round(
                    energy_between(
                        await async_fetch_pv_forecast(
                            self.hass, {CONF_PV_SYSTEMS: [pv_part(sub.data)]}
                        ),
                        today,
                        end,
                    ),
                    3,
                )
                for sub in systems
                if sub.data.get(CONF_PV_FORECAST_ENTRY)
            }
        except SourceError as err:
            _LOGGER.debug("The forecast per PV system is not available: %s", err)

    def _pv_usable(self, now: datetime) -> bool:
        """The forecast in use contains all parts and is recent."""
        return self._pv_complete is not None and now - self._pv_complete < PV_FORECAST_KEEP

    async def _async_refresh_pv_correction(self, now: datetime) -> None:
        try:
            if await self.pv_correction.async_update_actuals(now):
                self._update_pv_issue()
                self._schedule_save()
        except Exception:  # noqa: BLE001 - recorder may be unavailable
            _LOGGER.exception("Comparing the PV forecast with the production failed")
        self._pv = self.pv_correction.correct(self._pv_raw)

    def _update_pv_issue(self) -> None:
        """Repair hint while the forecast is systematically far off."""
        issue_id = f"pv_forecast_off_{self.config_entry.entry_id}"
        accuracy = self.pv_correction.accuracy
        min_kwh = float(self.options.get(CONF_PV_HINT_KWH, DEFAULT_PV_HINT_KWH))
        if accuracy.ratio is None or not accuracy.far_off(min_kwh):
            ir.async_delete_issue(self.hass, DOMAIN, issue_id)
            return
        ir.async_create_issue(
            self.hass,
            DOMAIN,
            issue_id,
            is_fixable=False,
            severity=ir.IssueSeverity.WARNING,
            translation_key="pv_forecast_off",
            translation_placeholders={
                "title": self.config_entry.title,
                "percent": str(round(accuracy.ratio * 100)),
                "days": str(accuracy.days),
            },
        )

    def _observe_pv(self, data: PlannerData, params: BatteryParams, now: datetime) -> None:
        full = data.soc is not None and data.soc >= params.max_soc - FULL_MARGIN
        # Nothing is learned from a forecast that lacks a part.
        raw = self._pv_raw if self._pv_complete is not None else []
        self.pv_correction.observe(raw, now, full, self._pv_production() is not None)

    def _price_interval(self, now: datetime) -> timedelta:
        """Retry more often in the afternoon while tomorrow's prices are missing."""
        tomorrow_missing = not self._prices or self._prices[-1][1] <= dt_util.as_utc(
            dt_util.start_of_local_day() + timedelta(days=1, hours=1)
        )
        if tomorrow_missing and dt_util.as_local(now).hour >= 13:
            return PRICE_RETRY_INTERVAL
        return PRICE_REFRESH_INTERVAL

    async def _async_refresh_prices(self, now: datetime) -> None:
        interval = self._price_interval(now)
        due = (
            self._prices_fetched is None
            or now - self._prices_fetched >= interval
            or not self._prices
            or self._prices[-1][1] <= now
        )
        if not due:
            return
        issue_id = f"prices_{self.config_entry.entry_id}"
        try:
            self._prices = await async_fetch_prices(self.hass, self.options)
        except SourceError as err:
            self._availability("price source", False, f"({err})")
            self._prices_fetched = now - interval + PRICE_RETRY_INTERVAL
            if now - self._prices_ok_since > PRICE_ISSUE_AFTER:
                ir.async_create_issue(
                    self.hass,
                    DOMAIN,
                    issue_id,
                    is_fixable=False,
                    severity=ir.IssueSeverity.WARNING,
                    translation_key="prices_unavailable",
                    translation_placeholders={"title": self.config_entry.title},
                )
            return
        self._prices_fetched = self._prices_ok_since = now
        self._availability("price source", True)
        ir.async_delete_issue(self.hass, DOMAIN, issue_id)

    def _resolve_soc(self, now: datetime) -> tuple[float | None, str]:
        """Real reading, else energy balance estimate, else briefly the last value."""
        soc, source, reported = self._read_soc(now)
        self._availability(
            "state of charge", soc is not None, f"({self.options.get(CONF_SOC_ENTITY)})"
        )
        if soc is not None:
            self._soc_seen = True
            self._last_soc = (soc, now)
            # Re-anchor only on a new report (or another source), so an old value
            # can not hide the drift.
            if self._estimator is not None and reported is not None:
                anchor = (source, reported)
                if anchor != self._soc_anchor:
                    self._estimator.reset(soc, reported)
                    self._soc_anchor = anchor
            return soc, source
        if self._estimator is not None and (est := self._estimator.estimate(now)) is not None:
            return est, "estimated"
        if self._last_soc is not None and now - self._last_soc[1] <= SOC_STALE_MAX:
            return self._last_soc[0], "stale"
        return None, source

    def _fill_forecasts(self, data: PlannerData, now: datetime) -> None:
        data.price = current_price(self._prices, now)
        data.prices_until = self._prices[-1][1] if self._prices else None
        horizon_end = now + timedelta(hours=24)
        data.pv_next_24h = (
            round(energy_in_window(self._pv, now, horizon_end), 2) if self._pv else None
        )
        runs = sum(r.energy_between(now, horizon_end) for r in self.appliances.runs(now))
        runs += self._cars.energy_between(now, horizon_end) * self.load_share
        data.load_next_24h = round(
            sum(self._load_kwh_per_hour(now + timedelta(hours=h)) for h in range(24)) + runs, 2
        )

    def _note_surplus(self, now: datetime) -> None:
        """Write down the solar surplus expected for the next 24 hours, once per hour."""
        if not self._pv or self._pv_complete is None or not self.surplus_log.due(now.timestamp()):
            return
        surplus = 0.0
        full_hour = now.replace(minute=0, second=0, microsecond=0)
        for hour in range(24):
            start = full_hour + timedelta(hours=hour)
            pv = energy_in_window(self._pv, start, start + timedelta(hours=1))
            surplus += max(0.0, pv - self._load_kwh_per_hour(start))
        self.surplus_log.note(now.timestamp(), surplus)
        self._schedule_save()

    async def _async_plan(self, data: PlannerData, params: BatteryParams, now: datetime) -> None:
        if data.soc is None or not self._prices:
            return
        margin = self._load_margin

        def load(when: datetime) -> float:
            return self._load_kwh_per_hour(when) * margin

        base = self._add_cars(build_slots(self._prices, now, load, self._pv), now)
        base = self._with_feed_in(base)
        if not base:
            return
        slots = add_runs(base, self.appliances.runs(now), now)
        tail = self._with_feed_in(build_tail(self._prices, slots[-1].end, load, self._pv))
        running = self.data.action if self.data else None
        flags = self._fill_flags(slots)
        if self.mode is Mode.CHARGE_ONCE:
            once = self._charge_once_flags(slots, data.soc, params)
            flags = [a or b for a, b in zip(flags, once, strict=True)]
        elif self.full_charge_due(now) and self.mode in (Mode.AUTO, Mode.RECOMMEND):
            window = fill_window_flags(slots, data.soc, params)
            flags = [a or b for a, b in zip(flags, window, strict=True)]
        data.plan = await self.hass.async_add_executor_job(
            partial(
                optimize,
                slots,
                params,
                data.soc,
                now,
                fill_by=phase_ends(flags),
                tail=tail,
                running=running,
            )
        )
        self._plan_inputs = PlanInputs(base, params, phase_ends(flags), tail)
        if self.options.get(CONF_CHEAP_FILL) == CheapFill.WHEN_CHARGING:
            charging = self._charging_phases(flags, data.plan, slots)
            if charging != flags:
                data.plan = await self.hass.async_add_executor_job(
                    partial(
                        optimize,
                        slots,
                        params,
                        data.soc,
                        now,
                        fill_by=phase_ends(charging),
                        tail=tail,
                        running=running,
                    )
                )
        self._apply_grid_friendly(data, slots, params)

    def _add_cars(self, slots: list[Slot], now: datetime) -> list[Slot]:
        """The slots with the charging of the cars."""

        def share(runs: list[ApplianceRun]) -> list[ApplianceRun]:
            return [replace(run, energy_kwh=run.energy_kwh * self.load_share) for run in runs]

        slots = add_runs(slots, share(self._cars.shared), now)
        held = not self.controller.limits_output
        return add_charging(slots, share(self._cars.shielded), now, held=held)

    @staticmethod
    def _charging_phases(flags: list[bool], plan: Plan, slots: list[Slot]) -> list[bool]:
        """'When charging, fill up': planned charging blocks, grown to the whole cheap period."""
        planned = [p.action is Action.CHARGE for p in plan.slots]
        blocks = extend_blocks(planned, [slot.price for slot in slots])
        return [f or b for f, b in zip(flags, blocks, strict=True)]

    def _charge_once_flags(
        self, slots: list[Slot], soc: float, params: BatteryParams
    ) -> list[bool]:
        """Cheapest window long enough to fill the battery once.

        Until it begins the window may move with the prices. Once charging has
        started it is kept: as the battery fills, a shorter window could lie
        later, which must not end the charge early.
        """
        if self._once_until is not None:
            if slots[0].start >= self._once_until:
                self._once_done = True  # the window is over
                return [False] * len(slots)
            return [slot.start < self._once_until for slot in slots]
        flags = fill_window_flags(slots, soc, params)
        if flags[0]:
            self._once_until = max(s.end for s, f in zip(slots, flags, strict=True) if f)
        return flags

    def _finish_charge_once(self, data: PlannerData, params: BatteryParams) -> None:
        """Back to automatic once the battery is full or the cheap window has passed."""
        if self.mode is not Mode.CHARGE_ONCE:
            return
        full = data.soc is not None and data.soc >= params.max_soc - 0.01
        if full or self._once_done:
            self.mode = Mode.AUTO
            self._once_until, self._once_done = None, False
            self._schedule_save()

    def _note_full(self, data: PlannerData, params: BatteryParams) -> None:
        """Remember when the battery was last full; unknown history counts from now."""
        now = dt_util.utcnow()
        full = (
            data.soc is not None
            and data.soc_source != "assumed"
            and data.soc >= params.max_soc - 0.01
        )
        if full or self.last_full is None:
            self.last_full = now
            self._schedule_save()

    @property
    def full_charge_days(self) -> int:
        """Interval of the calibration full charge in days (0 = off)."""
        return int(float(self.options.get(CONF_FULL_CHARGE_DAYS, DEFAULT_FULL_CHARGE_DAYS) or 0))

    def full_charge_due(self, now: datetime) -> bool:
        """A calibration full charge is due (interval since the last full battery passed)."""
        due = self.full_charge_next
        return due is not None and now >= due

    @property
    def full_charge_next(self) -> datetime | None:
        """When the next calibration full charge is due, if enabled."""
        if self.full_charge_days <= 0 or self.last_full is None:
            return None
        return self.last_full + timedelta(days=self.full_charge_days)

    def _fill_flags(self, slots: list[Slot]) -> list[bool]:
        """Slots of phases that must end with a full battery (rules of the strategy)."""
        flags = [self._force_charge(s.price) for s in slots]
        mode = self.options.get(CONF_CHEAP_FILL, CheapFill.OFF)
        if mode == CheapFill.CHEAPEST_HOURS:
            hours = float(self.options.get(CONF_CHEAP_FILL_HOURS, DEFAULT_CHEAP_FILL_HOURS))
            extra = cheapest_hours_flags(slots, hours, lambda t: dt_util.as_local(t).date())
        elif mode == CheapFill.BELOW_AVERAGE:
            percent = float(self.options.get(CONF_CHEAP_FILL_PERCENT, DEFAULT_CHEAP_FILL_PERCENT))
            extra = below_average_flags(slots, percent)
        else:
            return flags
        return [a or b for a, b in zip(flags, extra, strict=True)]

    def _measure_standby(self, data: PlannerData, params: BatteryParams, now: datetime) -> None:
        """Measure the idle drain; on the AC side it counts as battery output."""
        holding = self.controller.last_action is Action.HOLD
        charge = self.charging_w()
        output = self.output_w()
        pv = self._pv_production() or 0.0
        battery_out = None if output is None else max(0.0, output - pv)
        self.tracker.standby.update(
            now.timestamp(),
            data.soc if data.soc_source in ("sensor", "fallback") else None,
            params.capacity_kwh,
            charge_w=charge if charge is not None else (0.0 if holding else None),
            output_w=battery_out if battery_out is not None else (0.0 if holding else None),
            pv_w=pv,
        )
        last, self._standby_time = self._standby_time, now
        watts = self.tracker.standby.watts
        if self._ac_meter is None or watts is None or last is None:
            return
        hours = min(STANDBY_MAX_STEP_H, (now - last).total_seconds() / 3600)
        soc = data.soc if data.soc_source != "assumed" else None
        if hours > 0 and soc is not None and soc > params.min_soc + 0.01:
            self.tracker.add_ac(0.0, watts / 1000 * hours * params.eta, 0.0)

    @property
    def standby_kw(self) -> float:
        """Measured standby consumption used for planning (kW, 0 if not measured)."""
        watts = self.tracker.standby.watts
        if watts is None or not self.options.get(CONF_USE_MEASURED_EFFICIENCY, True):
            return 0.0
        return watts / 1000

    def _import_share(self, charged: float | None) -> float | None:
        """Measured grid share of what the battery's charge counter added."""
        last = self.tracker.last_charged
        if self._charge_origin is None or charged is None or last is None or charged <= last:
            return None
        return self._charge_origin.take(charged - last)

    def _update_tracker(self, data: PlannerData, params: BatteryParams) -> None:
        self._measure_standby(data, params, dt_util.utcnow())
        charged = self._sum_states(self.options.get(CONF_CHARGE_ENERGY))
        discharged = self._sum_states(self.options.get(CONF_DISCHARGE_ENERGY))
        counters_set = bool(
            self.options.get(CONF_CHARGE_ENERGY) and self.options.get(CONF_DISCHARGE_ENERGY)
        )
        measured = None
        if counters_set and charged is None and self._charge_origin is not None:
            measured = self._charge_origin.drain()
        # For the diagnosis; the charge counter also tells when the efficiency can be measured.
        now = dt_util.utcnow()
        self.charge_counter.update(charged, data.soc, now)
        self.discharge_counter.update(discharged, data.soc, now)
        seen = self.charge_counter.seen
        self.tracker.update(
            today=dt_util.now().date(),
            charged_total=charged,
            discharged_total=discharged,
            grid_charged_total=self._float_state(self.options.get(CONF_GRID_CHARGE_ENERGY)),
            grid_charging_active=self.controller.last_action is Action.CHARGE,
            price=data.price,
            feed_in_price=self.feed_in_price(now),
            efficiency=params.round_trip_efficiency,
            soc=None if data.soc_source == "assumed" else data.soc,
            capacity_kwh=params.capacity_kwh,
            min_soc=params.min_soc,
            counters_fresh=seen is not None and now - seen[0] <= COUNTER_FRESH,
            ac_efficiency=self._ac_meter is not None,
            import_share=self._import_share(charged),
            bridge=counters_set,
            measured_charge=measured,
        )
        self._schedule_save()

    async def _async_update_data(self) -> PlannerData:
        now = dt_util.utcnow()
        await self._async_refresh_sources(now)
        self._observe_charge_rate()
        self.feed_in = compensation.read(self.hass, self.options, self.feed_in, now)
        params = self.battery_params()
        data = PlannerData(efficiency=params.round_trip_efficiency)
        self._sample_powers(now)
        data.soc, data.soc_source = self._resolve_soc(now)
        if data.soc is None:
            # No value at all (e.g. after a restart while the battery is empty and
            # offline): plan as if it were empty. Charging is then still planned;
            # it wakes many devices, and the next real value replaces the assumption.
            data.soc, data.soc_source = params.min_soc, "assumed"
        data.soc_stale = data.soc_source == "stale"
        self._away = self._read_absence(now)
        data.away, data.away_until = self._away
        self._observe_pv(data, params, now)
        self._observe_consumers(now)
        self._fill_forecasts(data, now)
        self._note_surplus(now)
        await self._async_plan(data, params, now)
        self._finish_charge_once(data, params)
        data.action, data.status = self._decide(data)
        data.action = self._keep_from_car(data.action)
        data.charge_wanted = data.action is Action.CHARGE
        if self.mode is not Mode.RECOMMEND and self.controller.has_controls:
            data.action = self._within_limit(data.action, now)
        self._note_advice(data, now)
        self._update_tracker(data, params)
        self._note_full(data, params)
        self._check_health(data, params, now)
        if self.mode is not Mode.RECOMMEND and self.controller.has_controls:
            await self.controller.async_apply(
                data.action,
                self._grid_power(),
                self._pv_through(),
                limited=self.consumers.shielded_w(self.profile.beyond) > 0,
            )
            await self._async_wake_if_needed(data, now)
        return data

    def _note_advice(self, data: PlannerData, now: datetime) -> None:
        """Write the recommendation down while the planner does not control the battery."""
        target = 1.0
        for slot in data.plan.slots if data.plan else []:
            if slot.action is not Action.CHARGE:
                break
            target = slot.soc_end
        advised = data.action if self.mode is Mode.RECOMMEND else None
        if self.advice.note(now.timestamp(), advised, target):
            self._schedule_save()

    def _observe_consumers(self, now: datetime) -> None:
        """Follow the large consumers and see which runs are known."""
        self.consumers.observe(now)
        self.consumers.note_forecasts(now, self.profile)
        self._busy = self.appliances.busy(now)
        self._cars = self.consumers.charging(
            now, self._prices, self._pv_production() or 0.0, self.profile.beyond
        )

    def _keep_from_car(self, action: Action) -> Action:
        """Hold while a car charges if the output of the battery cannot be limited."""
        if action is not Action.DISCHARGE or not self.consumers.shielded_w(self.profile.beyond):
            return action
        if self.controller.limits_output and self.mode is not Mode.RECOMMEND:
            return action
        return Action.HOLD

    def soc_missing(self, data: PlannerData) -> bool:
        """No real state of charge: none since the start, or not even an estimate."""
        return not self._soc_seen or data.soc_source == "assumed"

    async def _async_wake_if_needed(self, data: PlannerData, now: datetime) -> None:
        """Short grid charging pulse while no real state of charge is known."""
        if not self.options.get(CONF_WAKE_PULSE) or not self.controller.charge_switch:
            return
        if self.limiter is not None:
            allowed = allowed_w(self.limiter.limits, self.grid_reading(now))
            if allowed is None or allowed < self.controller.max_charge_w:
                return  # the pulse charges with full power: try again later
        due = self.wake.update(now, self.soc_missing(data))
        self._update_wake_issue()
        self._settle_wake_log()
        if not due:
            return
        seconds = float(self.options.get(CONF_WAKE_PULSE_SECONDS, DEFAULT_WAKE_PULSE_SECONDS))
        if await self.controller.async_wake_pulse(seconds):
            self.last_wake = now
            self.wake_log.append({"t": now.isoformat(), "s": seconds, "ok": None})
            cutoff = (now - WAKE_LOG_KEEP).isoformat()
            self.wake_log = [w for w in self.wake_log if w["t"] >= cutoff]
            self._schedule_save()
            _LOGGER.info("No state of charge: wake-up pulse for %s s", seconds)
            self._log_wake(seconds)
            self._unsubs.append(async_call_later(self.hass, seconds, self._async_end_wake_pulse))

    def _settle_wake_log(self) -> None:
        """Mark open wake-up attempts as successful or not once that is known."""
        outcome = {"woke": True, "failed": False}.get(self.wake.result or "")
        if outcome is None or not any(w["ok"] is None for w in self.wake_log):
            return
        if outcome or self.wake.failed:
            for entry in self.wake_log:
                if entry["ok"] is None:
                    entry["ok"] = outcome
            self._schedule_save()

    def _log_wake(self, seconds: float) -> None:
        """Logbook entry for the wake-up pulse (if the logbook is loaded)."""
        if not self.hass.services.has_service("logbook", "log"):
            return
        self.hass.async_create_task(
            self.hass.services.async_call(
                "logbook",
                "log",
                {
                    "name": self.config_entry.title,
                    "message": f"wake-up pulse: grid charging on for {seconds:g} s",
                    "entity_id": self.controller.charge_switch,
                    "domain": DOMAIN,
                },
            ),
            eager_start=False,
        )

    async def _async_end_wake_pulse(self, _now: datetime) -> None:
        await self.controller.async_end_pulse()

    # --- health: plan vs. measurement, device integrations, failing commands ------

    def _check_health(self, data: PlannerData, params: BatteryParams, now: datetime) -> None:
        """Watch plan vs. measurement and the controls; keep repair issues up to date."""
        problems: dict[str, dict[str, Any]] = {}
        if self.mode is not Mode.RECOMMEND and self.controller.has_controls:
            problems |= self._mismatches(data, params, now)
            if failing := self._failing_controls(now):
                problems["control_failed"] = failing
        broken = self._broken_devices(now)
        self.health = {
            **problems,
            **{f"device_{e.entry_id}": {"name": e.title, "domain": e.domain} for e in broken},
        }
        self._sync_health_issues(problems, broken)

    def _mismatches(
        self, data: PlannerData, params: BatteryParams, now: datetime
    ) -> dict[str, dict[str, Any]]:
        action = self.controller.last_action
        charge_w = self.charging_w()
        output_w = self.output_w()
        no_power = charge_without_power(
            action is Action.CHARGE and not self.controller.pulse_active,
            charge_w,
            None if data.soc_source == "assumed" else data.soc,
            params.max_soc,
        )
        draining = holding_but_discharging(action is Action.HOLD, *self._held_output(output_w))
        found: dict[str, dict[str, Any]] = {}
        for key, active in (("charge_no_power", no_power), ("hold_discharging", draining)):
            if self.watchdog.lasting(key, active, now, MISMATCH_AFTER):
                found[key] = {"minutes": self.watchdog.minutes(key, now)}
        return found

    def _held_output(self, output_w: float | None) -> tuple[float | None, float | None]:
        """What may come from the battery while it holds, and the PV power contained in it."""
        if (battery := self.battery_power_w()) is not None:
            return max(0.0, battery), None  # measured at the battery itself
        if output_w is None:
            return None, None
        outputs = as_list(self.options.get(CONF_PV_POWER))
        if len(outputs) == 1 and not limits_battery_only(self.options):
            return output_w, self._pv_through()
        return output_w, self._pv_production()  # inverters of other PV systems are included

    def _failing_controls(self, now: datetime) -> dict[str, Any] | None:
        failing = [
            e for e, since in self.controller.failing.items() if now - since >= FAILING_AFTER
        ]
        if not failing:
            return None
        first = min(self.controller.failing[e] for e in failing)
        return {
            "entities": ", ".join(sorted(failing)),
            "minutes": int((now - first).total_seconds() // 60),
        }

    def _broken_devices(self, now: datetime) -> list[ConfigEntry]:
        """Device integrations that failed to load - after a grace period at the start."""
        if now - self._started < DEVICE_GRACE:
            return []
        entities = [*self.controller.controlled_entities, self.options.get(CONF_SOC_ENTITY)]
        return broken_device_entries(self.hass, [e for e in entities if e])

    def _sync_health_issues(
        self, problems: dict[str, dict[str, Any]], broken: list[ConfigEntry]
    ) -> None:
        own = self.config_entry.entry_id
        wanted: set[str] = set()
        for key, params in problems.items():
            issue_id = f"{key}_{own}"
            wanted.add(issue_id)
            ir.async_create_issue(
                self.hass,
                DOMAIN,
                issue_id,
                is_fixable=False,
                severity=ir.IssueSeverity.WARNING,
                translation_key=key,
                translation_placeholders={
                    "title": self.config_entry.title,
                    **{k: str(v) for k, v in params.items()},
                },
            )
        for entry in broken:
            issue_id = f"device_not_loaded_{entry.entry_id}_{own}"
            wanted.add(issue_id)
            ir.async_create_issue(
                self.hass,
                DOMAIN,
                issue_id,
                is_fixable=True,
                severity=ir.IssueSeverity.ERROR,
                translation_key="device_not_loaded",
                translation_placeholders={"title": self.config_entry.title, "name": entry.title},
                data={"entry_id": entry.entry_id},
            )
        for issue_id in self._health_issues - wanted:
            ir.async_delete_issue(self.hass, DOMAIN, issue_id)
        self._health_issues = wanted

    def _update_wake_issue(self) -> None:
        """Repair hint when the pulses did not bring the battery back."""
        issue_id = f"wake_failed_{self.config_entry.entry_id}"
        if not self.wake.failed:
            ir.async_delete_issue(self.hass, DOMAIN, issue_id)
            return
        ir.async_create_issue(
            self.hass,
            DOMAIN,
            issue_id,
            is_fixable=False,
            severity=ir.IssueSeverity.WARNING,
            translation_key="wake_failed",
            translation_placeholders={"title": self.config_entry.title},
        )

    def _force_charge(self, price: float) -> bool:
        """Slot belongs to a phase that must end with a full battery.

        (price at/below the 'always charge' threshold, or negative). The
        optimizer decides *when* within the phase to charge - cheapest first.
        """
        threshold = self.options.get(CONF_ALWAYS_CHARGE_PRICE)
        if threshold not in (None, "") and price <= float(threshold) / 100:
            return True
        return bool(self.options.get(CONF_NEGATIVE_PRICE_CHARGE, True)) and price < 0

    @property
    def grid_friendly_active(self) -> bool:
        """Grid friendly PV charging is enabled and has the data it needs."""
        return bool(
            self.options.get(CONF_GRID_FRIENDLY)
            and self.options.get(CONF_PV_PRODUCTION)
            and self.controller.discharge_number
        )

    def _apply_grid_friendly(
        self, data: PlannerData, slots: list[Slot], params: BatteryParams
    ) -> None:
        """Mark slots where PV goes to the grid first and the battery charges later."""
        if not self.grid_friendly_active or not self._pv or data.soc is None:
            return
        need = max(0.0, params.max_soc - data.soc) * params.capacity_kwh / params.eta
        reserve = (
            float(self.options.get(CONF_GRID_FRIENDLY_RESERVE, DEFAULT_GRID_FRIENDLY_RESERVE)) / 100
        )
        day_end = dt_util.as_utc(dt_util.start_of_local_day() + timedelta(days=1))
        feed_in = grid_friendly_feed_in(
            slots,
            data.plan,
            need,
            reserve,
            params.max_discharge_kw,
            day_end,
            self._grid_usefulness(),
        )
        for planned in data.plan.slots:
            if planned.start in feed_in and planned.action is not Action.CHARGE:
                planned.action = Action.FEED_IN

    def _grid_usefulness(self) -> Callable[[Slot], float] | None:
        """How helpful feeding in is per slot (higher = more helpful); None = PV peak."""
        signal = self.options.get(CONF_GRID_SIGNAL, GridSignal.PRICE)
        if signal == GridSignal.PRICE:
            return lambda slot: slot.price
        if signal != GridSignal.SENSOR:
            return None
        entity_id = self.options.get(CONF_GRID_SIGNAL_ENTITY)
        state = self.hass.states.get(entity_id) if entity_id else None
        if state is None:
            return None
        series = parse_price_attributes(dict(state.attributes), 1.0)
        if not series:
            return None  # no forecast in the attributes -> fall back to PV peak
        sign = (
            1.0
            if self.options.get(CONF_GRID_SIGNAL_HIGH_MEANS, SignalMeaning.SURPLUS)
            == SignalMeaning.SHORTAGE
            else -1.0
        )

        def usefulness(slot: Slot) -> float:
            value = current_price(series, slot.start)
            return 0.0 if value is None else sign * value

        return usefulness

    def _pv_production(self) -> float | None:
        return self._sum_states(self.options.get(CONF_PV_PRODUCTION))

    def _pv_through(self) -> float | None:
        """PV power that runs through the discharge power; None without a measurement."""
        if not self.pv_route.through:
            return None
        return self._sum_states(list(self.pv_route.through))

    def _decide(self, data: PlannerData) -> tuple[Action, str]:
        """Pick the action for now based on mode and plan (with safety fallbacks)."""
        max_soc = float(self.options.get(CONF_MAX_SOC, DEFAULT_MAX_SOC)) / 100
        if self.mode is Mode.SELF_CONSUMPTION:
            return Action.DISCHARGE, "ok"
        if self.mode is Mode.HOLD:
            return Action.HOLD, "ok"
        if self.mode is Mode.FORCE_CHARGE:
            if data.soc is not None and data.soc >= max_soc - 0.005:
                return Action.HOLD, "ok"
            return Action.CHARGE, "ok"
        if data.soc is None:
            return Action.DISCHARGE, "soc_unavailable"
        current = data.plan.current
        if current is None:
            # No prices: never charge from grid, just use what is there.
            return Action.DISCHARGE, "no_prices"
        if data.soc_stale:
            # Planning continues with the last known value. Grid charging goes on as
            # planned: it is harmless when the battery is fuller than thought, and
            # it brings back devices that switched off when empty.
            return current.action, "soc_stale"
        if data.soc_source == "assumed":
            return current.action, "soc_assumed"
        if data.soc_source == "estimated":
            return current.action, "soc_estimated"
        if data.soc_source == "fallback":
            return current.action, "soc_fallback"
        return current.action, "ok"

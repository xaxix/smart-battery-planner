"""Diagnosis for the sidebar panel: is the setup complete, and why (not) charge?

Each check returns ``{"group", "id", "level", "params"}``; the panel turns the
id into a sentence (de/en) and fills in the params. Levels: ok, info, warn, error.
"""

from __future__ import annotations

from collections.abc import Iterable
from datetime import datetime, timedelta
from statistics import median
from typing import TYPE_CHECKING, Any

from homeassistant.components.recorder.statistics import statistics_during_period
from homeassistant.const import STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import HomeAssistant, valid_entity_id
from homeassistant.helpers.recorder import get_instance
from homeassistant.util import dt as dt_util

from .const import (
    APPLIANCE_ENTITIES,
    CONF_BATTERY_AC_CHARGE_POWER,
    CONF_CHARGE_ENERGY,
    CONF_CHARGE_POWER_NUMBER,
    CONF_CHARGE_SWITCH,
    CONF_CONSUMER_POWER,
    CONF_DISCHARGE_ENERGY,
    CONF_EFFICIENCY,
    CONF_GRID_CHARGE_ENERGY,
    CONF_GRID_EXPORT_POWER,
    CONF_GRID_POWER,
    CONF_LEARNING_DAYS,
    CONF_MODE_SELECT,
    CONF_PV_HINT_KWH,
    CONF_PV_POWER,
    CONF_PV_PRODUCTION,
    CONF_SELECT_CHARGE,
    CONF_SOC_ENTITY,
    CONF_SOC_FALLBACK,
    CONF_USE_MEASURED_EFFICIENCY,
    CONF_WAKE_PULSE,
    DEFAULT_EFFICIENCY,
    DEFAULT_LEARNING_DAYS,
    DEFAULT_PV_HINT_KWH,
    Action,
    Mode,
)
from .consumers import Consumer, HeatPump, evcc_controls_battery
from .flow_check import DAYS as FLOW_DAYS, async_flows, find_mismatches
from .grid_limit import LimitState, allowed_w
from .planner import BatteryParams, PlannedSlot
from .pv_learning import MIN_DAYS, WINDOW_DAYS
from .sources import MIN_PART_HOURS, pv_forecast_entries
from .standby import MIN_HOURS as STANDBY_MIN_HOURS, StandbyMeter, holding_loss
from .timeline import mean_price
from .tracker import (
    MIN_THROUGHPUT_FRACTION,
    SAMPLES_NEEDED,
    SAMPLES_WINDOW,
    SavingsTracker,
    usable_cost,
)

if TYPE_CHECKING:
    from .appliances import Appliance
    from .coordinator import SmartBatteryCoordinator

Check = dict[str, Any]

# Values the consumption is learned from (and the PV production for the forecast check).
HISTORY_KEYS = (
    CONF_GRID_POWER,
    CONF_GRID_EXPORT_POWER,
    CONF_PV_POWER,
    CONF_BATTERY_AC_CHARGE_POWER,
)
HISTORY_OK = 0.8  # share of hours with values
# Some integrations fetch all values only once an hour; until then a restarted sensor is unknown.
FIRST_VALUE_GRACE = timedelta(minutes=65)
HISTORY_POOR = 0.2
NEW_SENSOR_GRACE = 86400  # first value more than a day after the window start: new sensor
LOW_LOAD_SHARE = 0.5  # learned average below half the base load looks wrong
MIN_PROFILE_HOURS = 72
COUNTER_STALE_S = 3 * 3600  # battery counter unchanged this long ...
COUNTER_SOC_MOVE = 0.15  # ... while the state of charge moved this much
ALMOST_FULL = 0.05  # less room than this part of the capacity: nothing worth charging
LOW_EFFICIENCY = 0.7  # measured round trip below this: counters probably miss something
POOL_MISMATCH = 0.25  # of capacity: computed content vs. state of charge


def _check(group: str, check_id: str, level: str, **params: Any) -> Check:
    return {"group": group, "id": check_id, "level": level, "params": params}


def _entities(value: Any) -> list[str]:
    if isinstance(value, str):
        values = [value]
    elif isinstance(value, (list, tuple)):
        values = list(value)
    else:
        return []
    return [v for v in values if isinstance(v, str) and valid_entity_id(v)]


def _local(when: Any) -> str:
    return dt_util.as_local(when).isoformat(timespec="minutes")


# --- grid charging: why (not)? ------------------------------------------------------


def charge_analysis(slots: list[PlannedSlot], params: BatteryParams) -> Check:
    """Explain the plan: when it charges, or why charging does not pay off."""
    charging = [s for s in slots if s.action is Action.CHARGE]
    if charging:
        return _check(
            "charge",
            "charge_planned",
            "ok",
            start=_local(charging[0].start),
            soc=round(max(s.soc_end for s in charging) * 100),
        )
    if not slots:
        return _check("charge", "charge_no_plan", "warn")
    cheapest = min(slots, key=lambda s: s.price)
    later = [s for s in slots if s.start > cheapest.start] or [cheapest]
    cost = cheapest.price / max(0.01, params.round_trip_efficiency) + params.cycle_cost
    base = {
        "cheap_price": round(cheapest.price, 4),
        "cheap_at": _local(cheapest.start),
        "cost": round(cost, 4),
        "efficiency": round(params.round_trip_efficiency * 100),
        "cycle_cost": round(params.cycle_cost, 4),
    }
    expensive = [s for s in later if s.price > cost]
    if not expensive:
        peak = max(later, key=lambda s: s.price)
        return _check(
            "charge",
            "charge_spread",
            "info",
            **base,
            peak_price=round(peak.price, 4),
            peak_at=_local(peak.start),
        )
    return _unplanned_check(cheapest, expensive, cost, base, params)


def _unplanned_check(
    cheapest: PlannedSlot,
    expensive: list[PlannedSlot],
    cost: float,
    base: dict[str, Any],
    params: BatteryParams,
) -> Check:
    """Charging could pay off but is not planned: covered, full, eaten by standby, or too small."""
    need = sum(max(0.0, s.load_kwh - s.shielded_kwh - s.pv_kwh) for s in expensive)
    stored = max(0.0, cheapest.soc_start - params.min_soc) * params.capacity_kwh * params.eta
    hours = sum((s.end - s.start).total_seconds() for s in expensive) / 3600
    detail = {**base, "need": round(need, 2), "stored": round(stored, 2), "hours": round(hours, 1)}
    if need <= stored + 0.05:
        return _check("charge", "charge_covered", "info", **detail)
    if cheapest.soc_start >= params.max_soc - ALMOST_FULL:
        full = {"soc": round(cheapest.soc_start * 100), "max": round(params.max_soc * 100)}
        return _check("charge", "charge_full", "info", **detail, **full)
    if standby := _standby_outweighs(cheapest, expensive, cost, params):
        return _check("charge", "charge_standby", "info", **detail, **standby)
    return _check("charge", "charge_small", "warn", **detail)


def _standby_outweighs(
    cheapest: PlannedSlot, expensive: list[PlannedSlot], cost: float, params: BatteryParams
) -> dict[str, float] | None:
    """Gain of charging vs. what the battery's own consumption costs until the energy is used."""
    if params.standby_kw <= 0:
        return None
    gain = sum(
        max(0.0, s.load_kwh - s.shielded_kwh - s.pv_kwh) * (s.price - cost) for s in expensive
    )
    held = (max(s.end for s in expensive) - cheapest.start).total_seconds() / 3600
    loss = params.standby_kw * held * cost
    if gain > loss:
        return None
    return {
        "gain": round(gain, 2),
        "loss": round(loss, 2),
        "watts": round(params.standby_kw * 1000),
    }


def _charge_checks(coordinator: SmartBatteryCoordinator) -> list[Check]:
    options = coordinator.options
    checks: list[Check] = []
    by_mode = options.get(CONF_MODE_SELECT) and options.get(CONF_SELECT_CHARGE)
    if not (options.get(CONF_CHARGE_SWITCH) or options.get(CONF_CHARGE_POWER_NUMBER) or by_mode):
        checks.append(_check("charge", "charge_not_configured", "info"))
    if coordinator.mode is Mode.RECOMMEND:
        checks.append(_check("charge", "mode_recommend", "info"))
    data = coordinator.data
    if data is None or data.soc is None:
        checks.append(_check("charge", "charge_no_soc", "error"))
        return checks
    checks.append(charge_analysis(data.plan.slots, coordinator.battery_params()))
    if (power := charge_power_check(coordinator)) is not None:
        checks.append(power)
    if (limit := limit_check(coordinator)) is not None:
        checks.append(limit)
    checks.extend(health_checks(coordinator.health))
    if (full := full_charge_check(coordinator)) is not None:
        checks.append(full)
    return checks


def health_checks(health: dict[str, dict[str, Any]]) -> list[Check]:
    """Current mismatches between plan and measurement, failing controls, broken devices."""
    checks: list[Check] = []
    for key, params in health.items():
        check_id = "device_not_loaded" if key.startswith("device_") else key
        checks.append(
            _check(
                "charge", check_id, "error" if check_id == "device_not_loaded" else "warn", **params
            )
        )
    return checks


def charge_power_check(coordinator: SmartBatteryCoordinator) -> Check | None:
    """The charge power cannot be set (device offline): with what the plan charges."""
    if not coordinator.charge_power_unavailable:
        return None
    entity = coordinator.options.get(CONF_CHARGE_POWER_NUMBER)
    if coordinator.charge_limit_kw is None:
        return _check("charge", "charge_power_unavailable", "warn", entity=entity)
    measured = round(coordinator.charge_limit_kw * 1000)
    return _check("charge", "charge_power_measured", "warn", entity=entity, measured=measured)


def limit_check(coordinator: SmartBatteryCoordinator) -> Check | None:
    """What the limit of the grid import does to charging right now."""
    if (limiter := coordinator.limiter) is None:
        return None
    allowed = allowed_w(limiter.limits, coordinator.grid_reading(dt_util.utcnow()))
    if allowed is None:
        return _check("charge", "limit_no_value", "warn")
    free = round(max(0.0, allowed))
    if limiter.state in (LimitState.PAUSED, LimitState.NO_VALUE):
        return _check("charge", "limit_paused", "info", free=free)
    if limiter.state is LimitState.SLOWED:
        watts = round(limiter.power or 0.0)
        return _check("charge", "limit_slowed", "info", free=free, watts=watts)
    return _check("charge", "limit_ok", "ok", free=free)


def full_charge_check(coordinator: SmartBatteryCoordinator) -> Check | None:
    """When the battery was last full and when the calibration full charge is due."""
    due = coordinator.full_charge_next
    if due is None or coordinator.last_full is None:
        return None
    params = {"last": coordinator.last_full.isoformat(), "days": coordinator.full_charge_days}
    if coordinator.full_charge_due(dt_util.utcnow()):
        return _check("charge", "full_charge_due", "info", **params)
    return _check("charge", "full_charge_ok", "ok", **params, next=due.isoformat())


# --- sensors, history, learned values -----------------------------------------------


def appliance_checks(hass: HomeAssistant, appliances: Iterable[Appliance]) -> list[Check]:
    """Entities of household appliances that do not exist (anymore), e.g. after renaming.

    Without a value is fine: many appliances report nothing while switched off.
    """
    return [
        _check("sensors", "appliance_missing", "error", name=appliance.name, entity=entity_id)
        for appliance in appliances
        for key in APPLIANCE_ENTITIES
        if (entity_id := appliance.config.get(key)) and hass.states.get(entity_id) is None
    ]


def sensor_checks(
    hass: HomeAssistant,
    fields: dict[str, Any],
    options: dict[str, Any],
    appliances: Iterable[Appliance] = (),
) -> list[Check]:
    """Every configured entity exists and currently has a value."""
    checks = appliance_checks(hass, appliances)
    for key in fields:
        for entity_id in _entities(options.get(key)):
            state = hass.states.get(entity_id)
            if state is None:
                checks.append(
                    _check("sensors", "sensor_missing", "error", field=key, entity=entity_id)
                )
            elif (
                state.state == STATE_UNKNOWN
                and dt_util.utcnow() - state.last_changed < FIRST_VALUE_GRACE
            ):
                checks.append(
                    _check("sensors", "sensor_waiting", "info", field=key, entity=entity_id)
                )
            elif state.state in (STATE_UNAVAILABLE, STATE_UNKNOWN):
                checks.append(
                    _check("sensors", "sensor_unavailable", "warn", field=key, entity=entity_id)
                )
    if not checks:
        checks.append(_check("sensors", "sensors_ok", "ok"))
    return checks


def history_level(share: float) -> str:
    """Level for the share of hours with recorded values."""
    if share >= HISTORY_OK:
        return "ok"
    return "warn" if share >= HISTORY_POOR else "error"


async def _history_checks(hass: HomeAssistant, options: dict[str, Any]) -> list[Check]:
    """Do the learned values reach back far enough (long term statistics)?"""
    days = int(options.get(CONF_LEARNING_DAYS, DEFAULT_LEARNING_DAYS))
    wanted = {e: (key, days) for key in HISTORY_KEYS for e in _entities(options.get(key))}
    wanted |= {
        e: (CONF_PV_PRODUCTION, WINDOW_DAYS) for e in _entities(options.get(CONF_PV_PRODUCTION))
    }
    if not wanted:
        return [_check("history", "history_no_meter", "warn")]
    end = dt_util.utcnow().replace(minute=0, second=0, microsecond=0)
    longest = max(d for _k, d in wanted.values())
    stats = await get_instance(hass).async_add_executor_job(
        statistics_during_period,
        hass,
        end - timedelta(days=longest),
        end,
        set(wanted),
        "hour",
        None,
        {"mean"},
    )
    checks = []
    for entity_id, (key, span) in wanted.items():
        since = (end - timedelta(days=span)).timestamp()
        starts = [_ts(r["start"]) for r in stats.get(entity_id, []) if r.get("mean") is not None]
        checks.append(
            history_check(
                key, entity_id, [t for t in starts if t >= since], since, end.timestamp(), span
            )
        )
    return checks


async def _flow_checks(hass: HomeAssistant, options: dict[str, Any]) -> list[Check]:
    """Power sensors that contradict each other (see ``flow_check``)."""
    return [
        _check(
            "sensors",
            finding.check_id,
            "warn",
            first_kwh=round(finding.first, 1),
            second_kwh=round(finding.second, 1),
            days=FLOW_DAYS,
        )
        for finding in find_mismatches(await async_flows(hass, options), options)
    ]


def history_check(
    key: str, entity_id: str, starts: list[float], since: float, end: float, span: int
) -> Check:
    """Coverage of one sensor; a sensor that only started recently is told apart."""
    hours = len(starts)
    share = hours / (span * 24)
    params = {
        "field": key,
        "entity": entity_id,
        "hours": hours,
        "expected": span * 24,
        "percent": round(share * 100),
        "days": span,
    }
    level = history_level(share)
    if level == "ok" or not starts:
        return _check("history", "history", level, **params)
    first = min(starts)
    hours_since_first = max(1.0, (end - first) / 3600)
    if first - since > NEW_SENSOR_GRACE and hours / hours_since_first >= HISTORY_OK:
        # Values are complete since the first one: a new sensor or a fresh installation.
        return _check(
            "history",
            "history_new",
            "info",
            **params,
            first=dt_util.utc_from_timestamp(first).isoformat(),
            complete=dt_util.utc_from_timestamp(first + span * 86400).isoformat(),
        )
    return _check("history", "history", level, **params)


def _ts(value: Any) -> float:
    return value.timestamp() if hasattr(value, "timestamp") else float(value)


def profile_check(hours: int, by_hour: dict[int, float], base_load_kw: float) -> Check:
    """Learned household consumption: enough data, and plausible?"""
    if hours < MIN_PROFILE_HOURS or not by_hour:
        return _check("load", "load_learning", "info", hours=hours, base=round(base_load_kw * 1000))
    average = sum(by_hour.values()) / len(by_hour)
    params = {
        "hours": hours,
        "average": round(average * 1000),
        "base": round(base_load_kw * 1000),
        "evening": round(sum(by_hour.get(h, 0.0) for h in range(17, 22)) / 5 * 1000),
    }
    if average < base_load_kw * LOW_LOAD_SHARE:
        return _check("load", "load_low", "warn", **params)
    return _check("load", "load_ok", "ok", **params)


def _state_checks(coordinator: SmartBatteryCoordinator) -> list[Check]:
    data = coordinator.data
    checks = []
    source = data.soc_source if data else "sensor"
    if data is None or data.soc is None:
        checks.append(_check("state", "soc_missing", "error"))
    elif source == "fallback":
        entity = coordinator.options.get(CONF_SOC_FALLBACK)
        checks.append(
            _check(
                "state",
                "soc_fallback",
                "warn",
                soc=round(data.soc * 100),
                **_named(coordinator, entity),
            )
        )
    elif source != "sensor":
        checks.append(_check("state", "soc_source", "warn", source=source))
    else:
        entity = coordinator.options.get(CONF_SOC_ENTITY)
        checks.append(
            _check(
                "state", "soc_ok", "ok", soc=round(data.soc * 100), **_named(coordinator, entity)
            )
        )
    if data is None or data.prices_until is None:
        checks.append(_check("state", "prices_missing", "error"))
    else:
        checks.append(_check("state", "prices_ok", "ok", until=_local(data.prices_until)))
    if check := feed_in_check(coordinator):
        checks.append(check)
    return checks


def feed_in_check(coordinator: SmartBatteryCoordinator) -> Check | None:
    """What is known about a changing feed-in compensation."""
    if (feed_in := coordinator.feed_in) is None:
        return None
    if feed_in.until is not None:
        steers = coordinator.battery_params().steers_pv
        check_id = "feed_in_ok" if steers else "feed_in_stored_first"
        return _check("state", check_id, "ok", until=_local(feed_in.until))
    if feed_in.state is not None:
        return _check("state", "feed_in_now_only", "info")
    return _check("state", "feed_in_missing", "warn")


def _first(value: Any) -> str | None:
    entities = _entities(value)
    return entities[0] if entities else None


def _named(coordinator: SmartBatteryCoordinator, entity_id: str | None) -> dict[str, Any]:
    """Entity id and its display name for a check text."""
    state = coordinator.hass.states.get(entity_id) if entity_id else None
    name = state.attributes.get("friendly_name") if state else None
    return {"entity": entity_id or "–", "name": name or entity_id or "–"}


def counter_check(
    name: dict[str, Any],
    seen: tuple[datetime, float | None] | None,
    soc_now: float | None,
    now: datetime,
    *,
    charge: bool,
) -> Check | None:
    """A counter stands still although the battery charged or, for the other one, discharged."""
    since, soc_then = seen or (None, None)
    if since is None or soc_then is None or soc_now is None:
        return None
    moved = soc_now - soc_then if charge else soc_then - soc_now
    if (now - since).total_seconds() < COUNTER_STALE_S or moved < COUNTER_SOC_MOVE:
        return None
    return _check(
        "money",
        "counter_stale" if charge else "counter_stale_out",
        "warn" if charge else "info",
        **name,
        since=_local(since),
        soc_from=round(soc_then * 100),
        soc_to=round(soc_now * 100),
    )


def _logged_result(log: list[dict[str, Any]]) -> str | None:
    """Outcome of the last stored wake-up attempt (survives restarts)."""
    if not log or log[-1].get("ok") is None:
        return None
    return "woke" if log[-1]["ok"] else "failed"


def wake_check(
    enabled: bool, has_switch: bool, online: bool, attempts: int, result: str | None, last: Any
) -> Check | None:
    """Wake-up after connection loss: what happened, or a hint when it could help."""
    when = None if last is None else _local(last)
    if enabled and not online and result == "failed":
        return _check("state", "wake_failed", "warn", attempts=attempts, last=when)
    if enabled and when is not None:
        if result == "failed":
            return _check("state", "wake_past_failed", "info", last=when)
        return _check("state", "wake_done", "ok" if result == "woke" else "info", last=when)
    if not enabled and has_switch and not online:
        return _check("state", "wake_hint", "info")
    return None


def _pv_checks(coordinator: SmartBatteryCoordinator) -> list[Check]:
    if not pv_forecast_entries(coordinator.options):
        return [_check("pv", "pv_no_forecast", "info")]
    correction = coordinator.pv_correction
    accuracy = correction.accuracy
    ratio = None if accuracy.ratio is None else round(accuracy.ratio * 100)
    if not coordinator.options.get(CONF_PV_PRODUCTION):
        return [_check("pv", "pv_no_production", "info")]
    if not accuracy.ready:
        return [
            _check("pv", "pv_learning", "info", days=accuracy.days, needed=MIN_DAYS, percent=ratio)
        ]
    min_kwh = float(coordinator.options.get(CONF_PV_HINT_KWH, DEFAULT_PV_HINT_KWH))
    level = "warn" if accuracy.far_off(min_kwh) else "info" if accuracy.outside else "ok"
    return [
        _check("pv", "pv_ready", level, days=accuracy.days, percent=ratio, active=correction.active)
    ]


# --- computed values: efficiency, stored energy, savings -----------------------------


def efficiency_check(
    samples: list[float],
    configured: float,
    use_measured: bool,
    counters: bool,
    capacity: float,
    ac: bool = False,
) -> Check:
    """Measured round-trip efficiency: available, plausible, used?

    ``ac``: measured with the smart plugs (AC charging, inverter output) instead
    of the battery's counters.
    """
    base = {"configured": round(configured * 100)}
    if not (counters or ac):
        return _check("efficiency", "eff_no_counters", "info", **base)
    if len(samples) < SAMPLES_NEEDED:
        threshold = round(max(0.05, capacity * MIN_THROUGHPUT_FRACTION), 1)
        key = "eff_learning_ac" if ac else "eff_learning"
        return _check(
            "efficiency",
            key,
            "info",
            **base,
            samples=len(samples),
            needed=SAMPLES_NEEDED,
            kwh=threshold,
        )
    recent = samples[-SAMPLES_WINDOW:]
    value = median(recent)  # the same value the planning uses
    params = {
        **base,
        "value": round(value * 100, 1),
        "samples": len(recent),
        "low": round(min(recent) * 100),
        "high": round(max(recent) * 100),
        "used": use_measured,
    }
    if value < LOW_EFFICIENCY:
        return _check("efficiency", "eff_low", "warn", **params)
    return _check("efficiency", "eff_ok", "ok", **params)


def standby_check(meter: StandbyMeter, value: float | None = None) -> Check:
    """The battery's own consumption while idle: measured, or how far the measurement is.

    ``value``: worth of a kWh in the battery, to show what a day of holding costs.
    """
    watts = meter.watts
    if watts is None:
        return _check(
            "efficiency",
            "standby_learning",
            "info",
            hours=round(meter.hours, 1),
            needed=round(STANDBY_MIN_HOURS),
        )
    day = holding_loss(watts, 24, meter.capacity_kwh, value or 0.0)
    params = {
        "watts": round(watts),
        "kwh_day": round(day["kwh"], 2),
        "percent_day": day["percent"],
    }
    if value is None:
        return _check("efficiency", "standby_ok", "ok", **params)
    return _check("efficiency", "standby_cost", "ok", **params, money_day=day["cost"])


def _stored_value(coordinator: SmartBatteryCoordinator, params: BatteryParams) -> float | None:
    """Worth of a kWh in the battery: the mean price of the plan, less the losses."""
    slots = coordinator.data.plan.slots if coordinator.data else []
    price = mean_price(slots, slots[0].start, slots[-1].end) if slots else None
    return None if price is None else price * params.eta


def stored_check(
    tracker: SavingsTracker,
    content: float | None,
    capacity: float,
    battery: BatteryParams | None = None,
) -> Check:
    """Cost of stored energy: what it is made of, and does it match the SoC?

    ``battery``: shows the cost of a kWh taken out (losses and wear included).
    """
    pool = tracker.grid_pool_kwh + tracker.pv_pool_kwh
    cost = tracker.stored_energy_cost
    if battery is not None:
        cost = usable_cost(cost, battery.round_trip_efficiency, battery.cycle_cost)
    params = {
        "grid": round(tracker.grid_pool_kwh, 2),
        "pv": round(tracker.pv_pool_kwh, 2),
        "cost": None if cost is None else round(cost, 4),
        "content": None if content is None else round(content, 2),
    }
    if content is not None and abs(pool - content) > capacity * POOL_MISMATCH:
        return _check("money", "stored_mismatch", "warn", **params)
    if pool <= 1e-6:
        return _check("money", "stored_empty", "info", **params)
    return _check("money", "stored_ok", "ok", **params)


def savings_check(tracker: SavingsTracker, exact_split: bool) -> Check:
    """Savings so far, split into cheap grid charging and PV."""
    params = {
        "total": round(tracker.savings_total, 2),
        "saved_grid": round(tracker.savings_grid, 2),
        "saved_pv": round(tracker.savings_pv, 2),
        "exact": exact_split,
    }
    if tracker.savings_grid < -0.05:
        params["saved_grid"] = abs(params["saved_grid"])
        return _check("money", "savings_grid_negative", "warn", **params)
    return _check("money", "savings", "ok", **params)


def _computed_checks(coordinator: SmartBatteryCoordinator) -> list[Check]:
    options = coordinator.options
    params = coordinator.battery_params()
    tracker = coordinator.tracker
    data = coordinator.data
    content = None
    if data is not None and data.soc is not None:
        content = max(0.0, data.soc - params.min_soc) * params.capacity_kwh
    counters = bool(options.get(CONF_CHARGE_ENERGY) and options.get(CONF_DISCHARGE_ENERGY))
    checks = [
        efficiency_check(
            tracker.efficiency.samples,
            float(options.get(CONF_EFFICIENCY, DEFAULT_EFFICIENCY)) / 100,
            bool(options.get(CONF_USE_MEASURED_EFFICIENCY, True)),
            counters,
            params.capacity_kwh,
            ac=bool(options.get(CONF_BATTERY_AC_CHARGE_POWER) and options.get(CONF_PV_POWER)),
        ),
        standby_check(tracker.standby, _stored_value(coordinator, params)),
    ]
    if counters:
        soc = None if data is None else data.soc
        for key, counter, charge in (
            (CONF_CHARGE_ENERGY, coordinator.charge_counter, True),
            (CONF_DISCHARGE_ENERGY, coordinator.discharge_counter, False),
        ):
            name = _named(coordinator, _first(options.get(key)))
            stale = counter_check(name, counter.seen, soc, dt_util.utcnow(), charge=charge)
            if stale is not None:
                checks.append(stale)
        checks.append(stored_check(tracker, content, params.capacity_kwh, params))
        checks.append(savings_check(tracker, bool(options.get(CONF_GRID_CHARGE_ENERGY))))
    if data is not None and data.load_next_24h is not None:
        checks.append(
            _check("load", "forecast_24h", "info", load=data.load_next_24h, pv=data.pv_next_24h)
        )
    if (presence := presence_check(coordinator)) is not None:
        checks.append(presence)
    return checks


def presence_check(coordinator: SmartBatteryCoordinator) -> Check | None:
    """Long absence: planned with the base load (until the return time, if known)."""
    cfg = coordinator.presence_config
    if cfg is None or (data := coordinator.data) is None:
        return None
    state = coordinator.hass.states.get(cfg.entity_id)
    params = {"entity": cfg.entity_id, "state": state.state if state else None}
    if not data.away:
        return _check("load", "presence_home", "ok", **params)
    base = round(coordinator.profile.base_load_kw * 1000)
    if data.away_until is None:
        return _check("load", "presence_away", "info", **params, base=base)
    until = data.away_until.isoformat()
    return _check("load", "presence_away_until", "info", **params, base=base, until=until)


def pv_path_check(coordinator: SmartBatteryCoordinator) -> Check | None:
    """The battery could discharge while holding: it is not known how the PV power flows."""
    if not coordinator.pv_route.unsure:
        return None
    return _check("pv", "pv_path_unsure", "warn")


def consumer_checks(coordinator: SmartBatteryCoordinator) -> list[Check]:
    """Large consumers: told apart from the house, forecast, and who controls the battery."""
    manager = coordinator.consumers
    checks = [_consumer_check(coordinator, consumer) for consumer in manager.consumers.values()]
    controls = bool(coordinator.controller.has_controls) and coordinator.mode is not Mode.RECOMMEND
    if manager.wallboxes and controls and (found := evcc_controls_battery(coordinator.hass)):
        checks.append(_check("load", "evcc_battery", "warn", entities=", ".join(found)))
    return checks


def _consumer_check(coordinator: SmartBatteryCoordinator, consumer: Consumer) -> Check:
    profile = coordinator.profile
    name = consumer.name
    if consumer.power_w is None:
        entity = consumer.config[CONF_CONSUMER_POWER]
        return _check("load", "consumer_no_value", "warn", name=name, entity=entity)
    if consumer.id in profile.beyond:
        return _check("load", "consumer_beyond", "warn", name=name)
    if consumer.id not in profile.parts:
        return _check("load", "consumer_learning", "info", name=name, days=MIN_PART_HOURS // 24)
    if isinstance(consumer, HeatPump) and consumer.curve is None:
        return _check("load", "consumer_no_curve", "info", name=name)
    if (deviation := consumer.deviation()) is None:
        return _check("load", "consumer_ok", "ok", name=name)
    share, days = deviation
    return _check(
        "load", "consumer_deviation", "ok", name=name, percent=round(share * 100), days=days
    )


async def async_diagnose(
    hass: HomeAssistant, coordinator: SmartBatteryCoordinator, fields: dict[str, Any]
) -> list[Check]:
    """All checks, most important first."""
    options = coordinator.options
    profile = coordinator.profile
    checks = _charge_checks(coordinator)
    checks += _state_checks(coordinator)
    checks += sensor_checks(hass, fields, options, coordinator.appliances.appliances.values())
    checks.append(
        profile_check(profile.hours_learned, profile.total_by_hour(), profile.base_load_kw)
    )
    checks += _computed_checks(coordinator)
    checks += consumer_checks(coordinator)
    wake = coordinator.wake
    if hint := wake_check(
        bool(options.get(CONF_WAKE_PULSE)),
        bool(options.get(CONF_CHARGE_SWITCH)),
        coordinator.data is None or not coordinator.soc_missing(coordinator.data),
        wake.attempts,
        wake.result or _logged_result(coordinator.wake_log),
        coordinator.last_wake,
    ):
        checks.append(hint)
    try:
        checks += await _history_checks(hass, options)
        checks += await _flow_checks(hass, options)
    except Exception:  # noqa: BLE001 - recorder may be unavailable
        checks.append(_check("history", "history_unavailable", "warn"))
    if (path := pv_path_check(coordinator)) is not None:
        checks.append(path)
    checks += _pv_checks(coordinator)
    return checks

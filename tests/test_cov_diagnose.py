"""Diagnosis checks that need the coordinator: charge, state, PV, counters, history."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from typing import Any

from custom_components.smart_battery_planner import diagnose
from custom_components.smart_battery_planner.const import (
    CONF_CHARGE_ENERGY,
    CONF_CHARGE_SWITCH,
    CONF_DISCHARGE_ENERGY,
    CONF_GRID_POWER,
    CONF_LEARNING_DAYS,
    CONF_PV_FORECAST_ENTRY,
    CONF_PV_PRODUCTION,
    CONF_SOC_ENTITY,
    CONF_SOC_FALLBACK,
    CONF_WAKE_PULSE,
    Mode,
)
from custom_components.smart_battery_planner.coordinator import PlannerData
from custom_components.smart_battery_planner.diagnose import (
    _charge_checks,
    _computed_checks,
    _entities,
    _first,
    _history_checks,
    _logged_result,
    _pv_checks,
    _state_checks,
    _ts,
    async_diagnose,
    counter_check,
    sensor_checks,
)
from custom_components.smart_battery_planner.planner import BatteryParams
from custom_components.smart_battery_planner.pv_learning import MIN_DAYS, PvAccuracy
from custom_components.smart_battery_planner.tracker import SavingsTracker
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util

from .test_diagnose import _slots

PARAMS = BatteryParams(4.0, 0.0, 1.0, 1.0, 0.8, 0.85, cycle_cost=0.03)


def _coordinator(
    hass: HomeAssistant | None = None,
    options: dict[str, Any] | None = None,
    data: PlannerData | None = None,
    **extra: Any,
) -> SimpleNamespace:
    """Minimal stand-in with what the diagnosis reads from the coordinator."""
    values = {
        "hass": hass or SimpleNamespace(states=SimpleNamespace(get=lambda _e: None)),
        "options": options or {},
        "data": data,
        "mode": Mode.AUTO,
        "battery_params": lambda: PARAMS,
        "tracker": SavingsTracker(),
        "limiter": None,
        "charge_counter": SimpleNamespace(seen=None),
        "discharge_counter": SimpleNamespace(seen=None),
        "profile": SimpleNamespace(hours_learned=0, total_by_hour=dict, base_load_kw=0.16),
        "consumers": SimpleNamespace(consumers={}, wallboxes=[]),
        "appliances": SimpleNamespace(appliances={}),
        "controller": SimpleNamespace(has_controls=False),
        "wake": SimpleNamespace(attempts=0, result=None),
        "wake_log": [],
        "last_wake": None,
        "soc_missing": lambda _d: False,
        "pv_route": SimpleNamespace(unsure=False),
        "feed_in": None,
        "pv_correction": SimpleNamespace(accuracy=PvAccuracy(), active=False),
        "full_charge_next": None,
        "presence_config": None,
        "charge_power_unavailable": False,
        "charge_limit_kw": None,
        "health": {},
        "last_full": None,
    }
    values.update(extra)
    return SimpleNamespace(**values)


def _ids(checks: list[dict[str, Any]]) -> list[str]:
    return [c["id"] for c in checks]


def test_entity_helpers() -> None:
    assert _entities(["sensor.a", "not an id", 3, "sensor.b"]) == ["sensor.a", "sensor.b"]
    assert _entities(("sensor.a",)) == ["sensor.a"]
    assert _entities(None) == []
    assert _first(["bad", "sensor.b"]) == "sensor.b"
    assert _first(None) is None
    when = datetime(2026, 12, 2, tzinfo=UTC)
    assert _ts(when) == when.timestamp()
    assert _ts("1800000000") == 1_800_000_000.0


def test_logged_wake_result() -> None:
    assert _logged_result([]) is None
    assert _logged_result([{"ok": None}]) is None
    assert _logged_result([{"ok": False}, {"ok": True}]) == "woke"
    assert _logged_result([{"ok": False}]) == "failed"


def test_counter_check_without_reference_is_silent() -> None:
    name = {"entity": "sensor.charge", "name": "Charge"}
    now = datetime(2026, 12, 2, tzinfo=UTC)
    assert counter_check(name, None, 0.8, now, charge=True) is None
    assert counter_check(name, (now, None), 0.8, now, charge=True) is None
    assert counter_check(name, (now, 0.4), None, now, charge=True) is None


def test_charge_checks_without_control_and_soc() -> None:
    """No charge switch, recommend mode and no state of charge: three hints."""
    checks = _charge_checks(_coordinator(mode=Mode.RECOMMEND))
    assert _ids(checks) == ["charge_not_configured", "mode_recommend", "charge_no_soc"]
    assert checks[-1]["level"] == "error"


def test_charging_by_operating_mode_is_set_up() -> None:
    """A hybrid inverter charges by its operating mode, without a switch or a power."""
    mode = {"mode_select": "select.inverter", "select_option_charge": "Forced charge"}
    assert _ids(_charge_checks(_coordinator(options=mode))) == ["charge_no_soc"]
    no_soc = _charge_checks(
        _coordinator(options={CONF_CHARGE_SWITCH: "switch.c"}, data=PlannerData())
    )
    assert _ids(no_soc) == ["charge_no_soc"]


def test_charge_checks_explain_the_plan() -> None:
    data = PlannerData(soc=0.5)
    data.plan.slots = _slots([0.40, 0.45, 0.48])
    checks = _charge_checks(_coordinator(options={CONF_CHARGE_SWITCH: "switch.c"}, data=data))
    assert _ids(checks) == ["charge_spread"]
    data.plan.slots = []
    assert _ids(_charge_checks(_coordinator(options={CONF_CHARGE_SWITCH: "s.c"}, data=data))) == [
        "charge_no_plan"
    ]


def test_state_checks_by_soc_source(hass: HomeAssistant) -> None:
    hass.states.async_set("sensor.fallback", "40", {"friendly_name": "Fallback SoC"})
    options = {CONF_SOC_FALLBACK: "sensor.fallback", CONF_SOC_ENTITY: "sensor.soc"}
    missing = _state_checks(_coordinator(hass, options))
    assert _ids(missing) == ["soc_missing", "prices_missing"]
    assert {c["level"] for c in missing} == {"error"}

    fallback = _state_checks(
        _coordinator(hass, options, PlannerData(soc=0.4, soc_source="fallback"))
    )
    assert fallback[0]["id"] == "soc_fallback" and fallback[0]["level"] == "warn"
    assert fallback[0]["params"] == {"soc": 40, "entity": "sensor.fallback", "name": "Fallback SoC"}

    estimated = _state_checks(_coordinator(hass, options, PlannerData(soc=0.4, soc_source="stale")))
    assert estimated[0]["id"] == "soc_source" and estimated[0]["params"]["source"] == "stale"

    until = datetime(2026, 12, 3, 0, 0, tzinfo=UTC)
    ok = _state_checks(_coordinator(hass, options, PlannerData(soc=0.55, prices_until=until)))
    assert ok[0]["id"] == "soc_ok" and ok[0]["params"]["name"] == "sensor.soc"  # no state: id
    assert ok[1]["id"] == "prices_ok" and ok[1]["params"]["until"] == diagnose._local(until)  # noqa: SLF001


def test_sensor_checks_report_missing_and_unavailable(hass: HomeAssistant) -> None:
    hass.states.async_set("sensor.grid", "unavailable")
    hass.states.async_set("sensor.pv", "120")
    fields = {CONF_GRID_POWER: None, "pv_power_entity": None, "absent_field": None}
    options = {CONF_GRID_POWER: ["sensor.grid", "sensor.gone"], "pv_power_entity": "sensor.pv"}
    checks = sensor_checks(hass, fields, options)
    assert [(c["id"], c["params"]["entity"]) for c in checks] == [
        ("sensor_unavailable", "sensor.grid"),
        ("sensor_missing", "sensor.gone"),
    ]
    assert _ids(sensor_checks(hass, fields, {"pv_power_entity": "sensor.pv"})) == ["sensors_ok"]


def test_sensor_checks_report_missing_appliance_entities(hass: HomeAssistant) -> None:
    """A renamed entity is reported; one without a value (switched off) is not."""
    hass.states.async_set("sensor.washer_status", "unavailable")
    config = {
        "status_entity": "sensor.washer_status",
        "program_entity": "sensor.old_program",
        "remaining_entity": "",
    }
    washer = SimpleNamespace(name="Washer", config=config)
    checks = sensor_checks(hass, {}, {}, [washer])
    assert [(c["id"], c["level"], c["params"]) for c in checks] == [
        ("appliance_missing", "error", {"name": "Washer", "entity": "sensor.old_program"})
    ]
    hass.states.async_set("sensor.old_program", "cottons")
    assert _ids(sensor_checks(hass, {}, {}, [washer])) == ["sensors_ok"]


def test_sensor_without_value_after_a_restart_is_no_warning(hass: HomeAssistant, freezer) -> None:
    """Some integrations deliver a value only up to an hour after they were loaded."""
    hass.states.async_set("sensor.pv", "unknown")
    fields, options = {"pv_power_entity": None}, {"pv_power_entity": "sensor.pv"}
    freezer.tick(timedelta(minutes=61))
    waiting = sensor_checks(hass, fields, options)
    assert [(c["id"], c["level"]) for c in waiting] == [("sensor_waiting", "info")]
    freezer.tick(timedelta(minutes=5))
    late = sensor_checks(hass, fields, options)
    assert [(c["id"], c["level"]) for c in late] == [("sensor_unavailable", "warn")]


def _pv(
    ratio: float | None,
    days: int,
    ready: bool,
    options: dict[str, Any] | None = None,
    gap: float = 1.0,
):
    factors = {12: 1.0} if ready else {}
    accuracy = PvAccuracy(days=days, ratio=ratio, factors=factors, gap_kwh=gap)
    coordinator = _coordinator(
        options={CONF_PV_FORECAST_ENTRY: ["abc"], CONF_PV_PRODUCTION: "sensor.pv_energy"}
        if options is None
        else options,
        pv_correction=SimpleNamespace(accuracy=accuracy, active=ready),
    )
    return _pv_checks(coordinator)[0]


def test_pv_checks() -> None:
    assert _pv(None, 0, False, {})["id"] == "pv_no_forecast"
    assert _pv(None, 0, False, {CONF_PV_FORECAST_ENTRY: "abc"})["id"] == "pv_no_production"
    learning = _pv(0.9, 2, False)
    assert learning["id"] == "pv_learning"
    assert learning["params"] == {"days": 2, "needed": MIN_DAYS, "percent": 90}
    ready = _pv(1.1, 10, True)
    assert (ready["id"], ready["level"], ready["params"]["active"]) == ("pv_ready", "ok", True)
    off = _pv(0.5, 10, True)
    assert off["level"] == "warn" and off["params"]["percent"] == 50
    assert _pv(0.4, 7, True, gap=0.1)["level"] == "info"  # a small system in winter
    sources = {CONF_PV_FORECAST_ENTRY: ["abc"], CONF_PV_PRODUCTION: "sensor.pv_energy"}
    assert _pv(0.4, 7, True, {**sources, "pv_forecast_hint_kwh": 0}, gap=0.1)["level"] == "warn"


def test_computed_checks_flag_stale_counter() -> None:
    """Counters configured, SoC moved by 30 % in 4 hours without the counter changing."""
    options = {CONF_CHARGE_ENERGY: ["sensor.charge"], CONF_DISCHARGE_ENERGY: "sensor.discharge"}
    since = dt_util.utcnow() - timedelta(hours=4)
    data = PlannerData(soc=0.8, load_next_24h=3.2, pv_next_24h=1.1)
    counter = SimpleNamespace(seen=(since, 0.5))
    checks = _computed_checks(
        _coordinator(options=options, data=data, charge_counter=counter, discharge_counter=counter)
    )
    assert _ids(checks) == [
        "eff_learning",
        "standby_learning",
        "counter_stale",
        "stored_mismatch",
        "savings",
        "forecast_24h",
    ]
    stale = checks[2]
    assert stale["params"]["entity"] == "sensor.charge" and stale["params"]["soc_to"] == 80
    assert checks[3]["params"]["content"] == 3.2  # 0.8 * 4 kWh, nothing booked in the pools
    assert checks[-1]["params"] == {"load": 3.2, "pv": 1.1}


def test_computed_checks_without_reference_or_data() -> None:
    options = {CONF_CHARGE_ENERGY: "sensor.charge", CONF_DISCHARGE_ENERGY: "sensor.discharge"}
    checks = _computed_checks(_coordinator(options=options))
    assert _ids(checks) == ["eff_learning", "standby_learning", "stored_empty", "savings"]
    assert checks[2]["params"]["content"] is None


async def test_history_checks_from_statistics(hass: HomeAssistant, monkeypatch) -> None:
    """Hours with a mean inside each sensor's own window count, older or empty ones do not."""
    end = dt_util.utcnow().replace(minute=0, second=0, microsecond=0)
    requested: dict[str, Any] = {}

    def fake_stats(_hass, start, stop, ids, period, _units, types):
        requested.update(start=start, stop=stop, ids=ids, period=period, types=types)
        grid = [{"start": end - timedelta(hours=h), "mean": 100.0} for h in range(1, 25)]
        grid.append({"start": end - timedelta(hours=2), "mean": None})  # no value
        grid.append({"start": end - timedelta(days=5), "mean": 50.0})  # before its window
        pv = [{"start": (end - timedelta(hours=h)).timestamp(), "mean": 1.0} for h in range(10)]
        return {"sensor.grid": grid, "sensor.pv_energy": pv}

    monkeypatch.setattr(diagnose, "statistics_during_period", fake_stats)
    options = {
        CONF_LEARNING_DAYS: 1,
        CONF_GRID_POWER: "sensor.grid",
        CONF_PV_PRODUCTION: "sensor.pv_energy",
    }
    checks = await _history_checks(hass, options)
    assert requested["ids"] == {"sensor.grid", "sensor.pv_energy"}
    assert requested["period"] == "hour" and requested["types"] == {"mean"}
    assert requested["stop"] - requested["start"] == timedelta(days=diagnose.WINDOW_DAYS)
    grid, pv = checks
    assert (grid["id"], grid["level"], grid["params"]["hours"]) == ("history", "ok", 24)
    assert grid["params"]["expected"] == 24
    assert pv["params"]["field"] == CONF_PV_PRODUCTION
    assert pv["params"]["hours"] == 10 and pv["params"]["days"] == diagnose.WINDOW_DAYS
    assert (pv["id"], pv["level"]) == ("history_new", "info")  # complete since it appeared


async def test_history_checks_with_empty_recorder(hass: HomeAssistant) -> None:
    """A meter without any long term statistics is reported as missing history."""
    assert _ids(await _history_checks(hass, {})) == ["history_no_meter"]
    checks = await _history_checks(hass, {CONF_LEARNING_DAYS: 2, CONF_GRID_POWER: "sensor.grid"})
    assert len(checks) == 1
    assert checks[0]["level"] == "error" and checks[0]["params"]["hours"] == 0
    assert checks[0]["params"]["expected"] == 48


async def test_async_diagnose_with_wake_hint_and_broken_recorder(
    hass: HomeAssistant, monkeypatch
) -> None:
    """The wake-up result from the stored log is shown, a recorder error is only a warning."""

    async def broken(_hass, _options):
        raise RuntimeError("recorder gone")

    monkeypatch.setattr(diagnose, "_history_checks", broken)
    last = dt_util.utcnow() - timedelta(hours=1)
    coordinator = _coordinator(
        hass,
        options={CONF_WAKE_PULSE: True},
        data=PlannerData(soc=0.5),
        wake_log=[{"t": last.isoformat(), "ok": True}],
        last_wake=last,
    )
    checks = await async_diagnose(hass, coordinator, {})
    by_id = {c["id"]: c for c in checks}
    assert by_id["wake_done"]["level"] == "ok"
    assert by_id["history_unavailable"]["level"] == "warn"
    assert checks[-1]["id"] == "pv_no_forecast"

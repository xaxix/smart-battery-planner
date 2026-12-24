"""Large consumers: heat curve, separate learning, car charging, flow, diagnosis."""

from datetime import UTC, date, datetime, timedelta
from types import MappingProxyType, SimpleNamespace
from typing import Any

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.smart_battery_planner import consumers as module
from custom_components.smart_battery_planner.const import DOMAIN, Action, Mode
from custom_components.smart_battery_planner.consumers import HeatPump, Wallbox
from custom_components.smart_battery_planner.devices import of_type
from custom_components.smart_battery_planner.diagnose import consumer_checks
from custom_components.smart_battery_planner.diagnostics import async_get_config_entry_diagnostics
from custom_components.smart_battery_planner.heat_curve import fit
from custom_components.smart_battery_planner.planner import (
    ApplianceRun,
    BatteryParams,
    Slot,
    add_charging,
    optimize,
    spread_cheapest,
)
from custom_components.smart_battery_planner.sources import (
    HourlyAverage,
    LoadProfile,
    Part,
    build_profile,
)
from homeassistant.config_entries import (
    SOURCE_RECONFIGURE,
    SOURCE_USER,
    ConfigSubentry,
    ConfigSubentryData,
)
from homeassistant.core import HomeAssistant, SupportsResponse
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.util import dt as dt_util

from .test_init import OPTIONS, _flat_tibber

NOW = datetime(2026, 12, 2, 12, tzinfo=UTC)
FLAT = HourlyAverage({h: 0.5 for h in range(24)}, {})
PUMP = {
    "consumer_kind": "heat_pump",
    "consumer_power_entity": "sensor.pump_power",
    "consumer_weather_entity": "weather.home",
    "consumer_outdoor_entity": "sensor.outdoor",
}
CAR = {
    "consumer_kind": "wallbox",
    "consumer_power_entity": "sensor.car_power",
    "protect_battery": True,
    "plan_start_entity": "sensor.plan_start",
    "plan_end_entity": "sensor.plan_end",
    "charge_remaining_entity": "sensor.car_rest",
}


def _sub(data: dict[str, Any], title: str = "Consumer") -> ConfigSubentry:
    return ConfigSubentry(
        data=MappingProxyType(data), subentry_type="consumer", title=title, unique_id=None
    )


def _w(hass: HomeAssistant, entity: str, value: Any, unit: str = "W") -> None:
    hass.states.async_set(entity, str(value), {"unit_of_measurement": unit})


async def _setup(hass: HomeAssistant, *data: dict[str, Any], **options: Any) -> MockConfigEntry:
    _w(hass, "sensor.battery_soc", 50, "%")
    _w(hass, "sensor.grid_power", 300)
    _flat_tibber(hass, lambda i: 0.30)
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Planner",
        options={**OPTIONS, "grid_power_entity": "sensor.grid_power", **options},
        subentries_data=[
            ConfigSubentryData(data=d, subentry_type="consumer", title=f"C{i}", unique_id=None)
            for i, d in enumerate(data)
        ],
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


# --- pure parts ---------------------------------------------------------------------


def test_heat_curve() -> None:
    days = [(t, 4 + 1.5 * (15 - t)) for t in range(-2, 10)]
    curve = fit(days)
    assert curve is not None
    assert curve.kwh(0) == pytest.approx(26.5)
    assert curve.kwh(-40) == pytest.approx(curve.kwh(-5))  # only a little beyond the known days
    assert fit(days[:5]) is None
    assert fit([(5.0, 10.0)] * 20) is None


def test_parts_are_taken_out_of_the_house() -> None:
    start = NOW - timedelta(days=10)
    stamps = [(start + timedelta(hours=h)).timestamp() for h in range(240)]
    pump = {ts: 1.0 if i % 2 else 0.4 for i, ts in enumerate(stamps)}
    grid = [{"start": ts, "mean": 0.3 + pump[ts]} for ts in stamps]
    profile = build_profile(
        LoadProfile(0.2), {"g": grid}, {"g": 1.0}, "g", NOW, parts={"p": Part(pump, sparse=False)}
    )
    assert profile.kwh_per_hour(NOW) == pytest.approx(0.3)
    total = profile.total_by_hour()
    assert sum(total.values()) / 24 == pytest.approx(1.0, abs=0.01)
    few = Part(dict(list(pump.items())[:20]), sparse=False)
    profile = build_profile(LoadProfile(0.2), {"g": grid}, {"g": 1.0}, "g", NOW, parts={"p": few})
    assert not profile.parts
    flat = [{"start": ts, "mean": 0.3} for ts in stamps]
    car = Part(dict.fromkeys(stamps, 5.0), sparse=False)
    profile = build_profile(LoadProfile(0.2), {"g": flat}, {"g": 1.0}, "g", NOW, parts={"p": car})
    assert profile.beyond == {"p"} and profile.kwh_per_hour(NOW) == pytest.approx(0.3)


def _slots(prices: list[float], load: float = 0.5) -> list[Slot]:
    return [
        Slot(NOW + timedelta(hours=i), NOW + timedelta(hours=i + 1), p, load, 0.0)
        for i, p in enumerate(prices)
    ]


PARAMS = BatteryParams(4.0, 0.0, 1.0, 2.4, 3.0, 0.85)


def test_battery_leaves_out_the_car() -> None:
    slots = _slots([0.4, 0.4, 0.2])
    run = [ApplianceRun(NOW, NOW + timedelta(hours=1), 11.0)]
    plan = optimize(add_charging(slots, run, NOW, held=False), PARAMS, 1.0, NOW)
    assert plan.slots[0].battery_out_kwh == pytest.approx(0.5)
    assert plan.slots[0].load_kwh == pytest.approx(11.5)
    held = optimize(add_charging(slots, run, NOW, held=True), PARAMS, 1.0, NOW)
    assert held.slots[0].battery_out_kwh == 0
    assert held.slots[1].battery_out_kwh == pytest.approx(0.5)
    assert add_charging(slots, [], NOW, held=True) is slots


def test_spread_cheapest() -> None:
    prices = [(s.start, s.end, s.price) for s in _slots([0.3, 0.1, 0.3, 0.2])]
    end = NOW + timedelta(hours=4)
    runs = spread_cheapest(prices, NOW, end, 15.0, 10.0)
    assert [(r.start.hour, r.energy_kwh) for r in runs] == [(13, 10.0), (15, 5.0)]
    assert spread_cheapest(prices, NOW, end, 40.0, 10.0) == [ApplianceRun(NOW, end, 40.0)]
    assert spread_cheapest([], NOW, end, 5.0, 10.0) == [ApplianceRun(NOW, end, 5.0)]
    assert spread_cheapest(prices, NOW, NOW, 5.0, 10.0) == []
    joined = spread_cheapest(prices, NOW, end, 25.0, 10.0)
    assert sum(r.energy_kwh for r in joined) == pytest.approx(25.0)


# --- heat pump ----------------------------------------------------------------------


async def test_heat_pump_follows_the_forecast(hass: HomeAssistant) -> None:
    pump = HeatPump(hass, _sub(PUMP))
    start = date(2026, 11, 1)
    days = [(start + timedelta(days=i)).isoformat() for i in range(20)]
    pump.energy = {day: 10.0 + i for i, day in enumerate(days)}
    pump.measured = {day: 12.0 - i for i, day in enumerate(days)}
    pump.seen = {day: 10.0 - i for i, day in enumerate(days)}  # the service reads 2 K lower
    assert pump.kwh_per_hour(NOW, FLAT) == 0.5  # no curve, no forecast: the usual average
    pump.learn()
    attrs = {"temperature": 41, "temperature_unit": "°F"}
    hass.states.async_set("weather.home", "cloudy", attrs)
    today = dt_util.as_local(NOW).date()
    daily = [
        {"datetime": NOW.isoformat(), "temperature": 41, "templow": 23},
        {"datetime": (NOW + timedelta(days=1)).isoformat(), "temperature": 32},
        {"datetime": "nonsense", "temperature": 32},
    ]
    pump.take_forecast([{"datetime": NOW.isoformat(), "temperature": None}], daily, NOW)
    assert pump.temperature(today) == pytest.approx(2.0)
    assert pump.temperature(today + timedelta(days=1)) == pytest.approx(2.0)
    assert pump.day_kwh(today, FLAT) == pytest.approx(20.0, abs=0.01)
    details = pump.details(NOW)
    assert details["temperatures"] == [2.0, 2.0] and details["curve_days"] == 20
    # Hourly values win where they cover the day; the hours that are over were collected.
    pump._sample = (today.isoformat(), 50.0, 10)
    ahead = [
        {"datetime": (NOW + timedelta(hours=h)).isoformat(), "temperature": 50} for h in range(6)
    ]
    pump.take_forecast(ahead, [], NOW)
    assert 5.0 < pump.forecast[today] < 10.0


async def test_heat_pump_collects_temperatures(hass: HomeAssistant) -> None:
    pump = HeatPump(hass, _sub(PUMP))
    pump.observe(NOW)
    hass.states.async_set("weather.home", "cloudy", {"temperature": "unknown"})
    pump.observe(NOW)
    assert not pump.seen
    hass.states.async_set("weather.home", "cloudy", {"temperature": 4.0})
    day = dt_util.as_local(NOW).date().isoformat()
    for _ in range(module.TEMPERATURE_SAMPLES):
        pump.observe(NOW)
    pump.observe(NOW + timedelta(days=1))
    assert pump.seen == {day: 4.0}
    again = HeatPump(hass, _sub(PUMP))
    again.restore(pump.as_dict())
    assert again.seen == pump.seen and again._sample == pump._sample
    again.restore(None)


async def test_deviation(hass: HomeAssistant) -> None:
    pump = HeatPump(hass, _sub(PUMP))
    pump.energy = {"a": 10.0, "b": 10.0, "c": 10.0}
    pump.forecasts = {"a": 9.0, "b": 12.0}
    assert pump.deviation() is None
    pump.forecasts["c"] = 10.0
    assert pump.deviation() == (pytest.approx(0.1), 3)


async def test_learning_from_statistics(hass: HomeAssistant, monkeypatch) -> None:
    entry = await _setup(hass, PUMP, CAR)
    manager = entry.runtime_data.consumers
    midnight = dt_util.as_utc(dt_util.start_of_local_day())
    rows = [((midnight - timedelta(days=d)).timestamp(), d) for d in range(1, 13)]
    monkeypatch.setattr(
        module,
        "statistics_during_period",
        lambda *_a: {
            "sensor.pump_power": [{"start": ts, "mean": 0.5 + d / 10} for ts, d in rows],
            "sensor.outdoor": [{"start": ts, "mean": 10.0 - d} for ts, d in rows],
        },
    )
    await manager.async_learn_days(dt_util.utcnow())
    pump = manager.heat_pumps[0]
    assert pump.curve is not None and pump.curve.slope == pytest.approx(2.4)
    assert manager.diagnostics(LoadProfile(0.2))[pump.id]["curve"]["days"] == 12


async def test_weather_is_fetched_hourly(hass: HomeAssistant) -> None:
    calls: list[str] = []
    answer: dict[str, Any] = {"weather.home": {"forecast": []}}

    async def forecast(call: Any) -> dict[str, Any]:
        calls.append(call.data["type"])
        return answer

    hass.services.async_register(
        "weather", "get_forecasts", forecast, supports_response=SupportsResponse.ONLY
    )
    entry = await _setup(hass, PUMP)
    manager = entry.runtime_data.consumers
    now = dt_util.utcnow()
    assert await manager.async_refresh_weather(now) is False  # nothing yet: tried again
    answer["weather.home"]["forecast"] = [{"datetime": now.isoformat(), "temperature": 3.0}]
    calls.clear()
    assert await manager.async_refresh_weather(now) is True
    assert calls == ["hourly", "daily"]
    assert await manager.async_refresh_weather(now) is None
    assert manager.heat_pumps[0].forecast


# --- car ----------------------------------------------------------------------------


async def test_charging_runs(hass: HomeAssistant) -> None:
    box = Wallbox(hass, _sub(CAR, "Car"))
    prices = [(s.start, s.end, s.price) for s in _slots([0.3] * 12)]
    assert box.runs(NOW, prices, 0) == [] and box.details(NOW)["start"] is None
    _w(hass, "sensor.car_power", 11, "kW")
    assert box.runs(NOW, prices, 0) == [ApplianceRun(NOW, NOW + timedelta(hours=1), 11.0)]
    _w(hass, "sensor.car_rest", 22, "kWh")
    assert box.runs(NOW, prices, 0) == [ApplianceRun(NOW, NOW + timedelta(hours=2), 22.0)]
    # Charging from surplus ends with the sun.
    assert box.runs(NOW, prices, 9000)[0].energy_kwh == 11.0
    box.observe(NOW)
    assert box.charge_kw == 11.0 and box.timeline()[0]["state"] == "charging"
    # Planned: a window ahead, spread over its cheapest hours.
    _w(hass, "sensor.car_power", 0)
    box.observe(NOW)
    assert box.since is None
    hass.states.async_set("sensor.plan_start", (NOW + timedelta(hours=2)).isoformat())
    hass.states.async_set("sensor.plan_end", (NOW + timedelta(hours=8)).isoformat())
    runs = box.runs(NOW, prices, 0)
    assert sum(r.energy_kwh for r in runs) == pytest.approx(22.0)
    assert runs[0].start >= NOW + timedelta(hours=2)
    assert box.timeline()[0]["state"] == "planned"
    assert box.runs(NOW + timedelta(hours=9), prices, 0) == []
    again = Wallbox(hass, _sub(CAR))
    again.restore(box.as_dict())
    assert again.charge_kw == 11.0
    other = Wallbox(hass, _sub({**CAR, "consumer_power_entity": "sensor.other"}))
    other.restore(box.as_dict())
    assert other.charge_kw is None


async def test_charging_plan_limits_the_energy(hass: HomeAssistant) -> None:
    """The remaining energy goes up to the charging limit, the plan often ends earlier."""
    box = Wallbox(hass, _sub(CAR, "Car"))
    prices = [(s.start, s.end, s.price) for s in _slots([0.3] * 12)]
    _w(hass, "sensor.car_rest", 60, "kWh")
    hass.states.async_set("sensor.plan_start", (NOW + timedelta(hours=2)).isoformat())
    end = NOW + timedelta(hours=2, minutes=6)
    hass.states.async_set("sensor.plan_end", end.isoformat())
    (run,) = box.runs(NOW, prices, 0)
    assert run.energy_kwh == pytest.approx(1.1) and run.end == end
    # Slow charging from surplus does not lower the power that plans use.
    for power in (7.4, 1.4):
        _w(hass, "sensor.car_power", power, "kW")
        box.observe(NOW)
    assert box.charge_kw == 7.4
    _w(hass, "sensor.car_power", 0)
    assert box.runs(NOW, prices, 0)[0].energy_kwh == pytest.approx(0.74)
    # The car charges: before the plan up to the limit, during the plan until its end.
    _w(hass, "sensor.car_power", 10, "kW")
    assert box.runs(NOW, prices, 0)[0].energy_kwh == pytest.approx(60)
    later = NOW + timedelta(hours=2, minutes=3)
    assert box.runs(later, prices, 0) == [ApplianceRun(later, end, pytest.approx(0.5))]
    _w(hass, "sensor.car_rest", 0, "kWh")
    assert box.runs(later, prices, 0) == [ApplianceRun(later, end, pytest.approx(0.5))]
    # A small rest still counts.
    _w(hass, "sensor.car_rest", 0.3, "kWh")
    assert box.runs(later, prices, 0)[0].energy_kwh == pytest.approx(0.3)


async def test_battery_is_kept_from_the_car(hass: HomeAssistant) -> None:
    entry = await _setup(hass, CAR)
    coordinator = entry.runtime_data
    assert coordinator._keep_from_car(Action.DISCHARGE) is Action.DISCHARGE
    before = coordinator._grid_power()
    _w(hass, "sensor.car_power", 5000)
    await hass.async_block_till_done()
    assert coordinator._grid_power() == pytest.approx(before - 5000)
    coordinator.mode = Mode.RECOMMEND
    assert coordinator._keep_from_car(Action.DISCHARGE) is Action.HOLD
    assert coordinator._keep_from_car(Action.CHARGE) is Action.CHARGE
    box = coordinator.consumers.wallboxes[0]
    coordinator.profile.beyond = {box.id}  # not behind the meter: nothing to leave out
    assert coordinator._grid_power() == pytest.approx(before)
    assert coordinator._keep_from_car(Action.DISCHARGE) is Action.DISCHARGE


async def test_charging_counts_in_the_plan(hass: HomeAssistant) -> None:
    _w(hass, "sensor.car_rest", 11, "kWh")
    _w(hass, "sensor.car_power", 11000)
    entry = await _setup(hass, CAR)
    coordinator = entry.runtime_data
    first, *rest = coordinator.data.plan.slots
    left = (first.end - dt_util.utcnow()) / (first.end - first.start)
    charged = first.shielded_kwh * left + sum(s.shielded_kwh for s in rest)
    assert charged == pytest.approx(11, abs=0.3)
    with_car = coordinator.data.load_next_24h
    _w(hass, "sensor.car_power", 0)
    await hass.async_block_till_done(wait_background_tasks=True)
    await coordinator.async_refresh()
    assert with_car - coordinator.data.load_next_24h == pytest.approx(11, abs=0.2)


# --- forecast in the house ----------------------------------------------------------


async def test_load_with_consumers(hass: HomeAssistant) -> None:
    entry = await _setup(hass, PUMP, {**PUMP, "consumer_kind": "other"})
    coordinator = entry.runtime_data
    pump, other = coordinator.consumers.consumers
    now = dt_util.utcnow()
    plain = coordinator._load_kwh_per_hour(now)
    coordinator.profile.parts = {pump: FLAT, other: FLAT}
    assert coordinator._load_kwh_per_hour(now) == pytest.approx(plain + 1.0)
    coordinator._away = (True, None)
    base = coordinator.profile.base_load_kw
    assert coordinator._load_kwh_per_hour(now) == pytest.approx(base + 0.5)
    coordinator.consumers.note_forecasts(now, coordinator.profile)
    assert next(iter(coordinator.consumers.consumers[pump].forecasts.values())) == 12.0
    rows = coordinator.consumers.overview(now, coordinator.profile)
    assert [r["expected_kwh"] for r in rows] == [12.0, 12.0]


# --- diagnosis, panel, download -----------------------------------------------------


async def test_checks(hass: HomeAssistant) -> None:
    entry = await _setup(hass, PUMP, CAR)
    coordinator = entry.runtime_data
    pump, car = coordinator.consumers.consumers.values()

    def ids() -> list[str]:
        return [c["id"] for c in consumer_checks(coordinator)]

    assert ids() == ["consumer_no_value", "consumer_no_value"]
    _w(hass, "sensor.pump_power", 800)
    _w(hass, "sensor.car_power", 0)
    assert ids() == ["consumer_learning", "consumer_learning"]
    coordinator.profile.parts = {pump.id: FLAT}
    coordinator.profile.beyond = {car.id}
    assert ids() == ["consumer_no_curve", "consumer_beyond"]
    pump.curve = fit([(float(t), 20.0 - t) for t in range(10)])
    assert ids()[0] == "consumer_ok"
    pump.energy = pump.forecasts = {"a": 1.0, "b": 1.0, "c": 1.0}
    assert ids()[0] == "consumer_deviation"
    entity = er.async_get(hass).async_get_or_create(
        "switch", "evcc_intg", "x", translation_key="batterydischargecontrol"
    )
    assert module.evcc_controls_battery(hass) == []
    hass.states.async_set(entity.entity_id, "on")
    assert module.evcc_controls_battery(hass) == [entity.entity_id]
    fake = SimpleNamespace(
        hass=hass,
        consumers=SimpleNamespace(consumers={}, wallboxes=[car]),
        controller=SimpleNamespace(has_controls=True),
        mode=Mode.AUTO,
    )
    assert [c["id"] for c in consumer_checks(fake)] == ["evcc_battery"]


async def test_panel_and_diagnostics(hass: HomeAssistant, hass_ws_client) -> None:
    _w(hass, "sensor.car_power", 7000)
    entry = await _setup(hass, PUMP, CAR)
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": f"{DOMAIN}/appliances", "entry_id": entry.entry_id})
    result = (await client.receive_json())["result"]
    assert [c["kind"] for c in result["consumers"]] == ["heat_pump", "wallbox"]
    assert result["consumers"][1]["charging"] is True and result["evcc_battery"] == []
    await client.send_json_auto_id({"type": f"{DOMAIN}/timeline", "entry_id": entry.entry_id})
    timeline = (await client.receive_json())["result"]
    assert timeline["appliances"][0]["state"] == "charging"
    (run,) = hass.states.get("sensor.planner_action").attributes["forecast"]["runs"]
    assert run["state"] == "charging" and run["end"] > run["start"]
    data = await async_get_config_entry_diagnostics(hass, entry)
    pump = next(v for v in data["consumers"].values() if v["kind"] == "heat_pump")
    assert pump["consumer_weather_entity"] == "**REDACTED**"
    assert "weather.home" not in str(data)


async def test_state_survives_a_restart(hass: HomeAssistant) -> None:
    _w(hass, "sensor.car_power", 7000)
    entry = await _setup(hass, CAR)
    entry.runtime_data.consumers.wallboxes[0].charge_kw = 7.4
    _w(hass, "sensor.car_power", 0)
    assert await hass.config_entries.async_unload(entry.entry_id)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.runtime_data.consumers.wallboxes[0].charge_kw == pytest.approx(7.4)


# --- flow ---------------------------------------------------------------------------


async def test_flow_detects_evcc(hass: HomeAssistant) -> None:
    entry = await _setup(hass)
    evcc = MockConfigEntry(domain="evcc_intg")
    evcc.add_to_hass(hass)
    device = dr.async_get(hass).async_get_or_create(
        config_entry_id=evcc.entry_id, identifiers={("evcc_intg", "1")}, name="Garage"
    )
    ids = {}
    for key in ("chargepower", "planprojectedstart", "planprojectedend", "chargeremainingenergy"):
        ids[key] = (
            er.async_get(hass)
            .async_get_or_create(
                "sensor", "evcc_intg", key, translation_key=key, device_id=device.id
            )
            .entity_id
        )
    flows = hass.config_entries.subentries
    result = await flows.async_init((entry.entry_id, "consumer"), context={"source": SOURCE_USER})
    assert result["step_id"] == "user"
    result = await flows.async_configure(
        result["flow_id"], {"consumer_kind": "wallbox", "consumer_device": device.id}
    )
    assert result["step_id"] == "wallbox"
    suggested = {
        str(k): (k.description or {}).get("suggested_value") for k in result["data_schema"].schema
    }
    assert suggested["name"] == "Garage"
    assert suggested["consumer_power_entity"] == ids["chargepower"]
    assert suggested["plan_end_entity"] == ids["planprojectedend"]
    data = {
        "name": "Car",
        "consumer_power_entity": ids["chargepower"],
        "protect_battery": True,
        "plan_start_entity": ids["planprojectedstart"],
    }
    result = await flows.async_configure(result["flow_id"], data)
    assert result["errors"] == {"base": "plan_incomplete"}
    result = await flows.async_configure(
        result["flow_id"], {**data, "plan_end_entity": ids["planprojectedend"]}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    subentry = of_type(entry, "consumer")[0]
    assert subentry.title == "Car" and subentry.data["consumer_kind"] == "wallbox"
    assert len(entry.runtime_data.consumers.wallboxes) == 1


async def test_flow_checks_the_power_sensor(hass: HomeAssistant) -> None:
    entry = await _setup(hass, {"consumer_kind": "other", "consumer_power_entity": "sensor.pool"})
    hass.states.async_set("weather.home", "cloudy")
    _w(hass, "sensor.energy", 5, "kWh")
    flows = hass.config_entries.subentries
    result = await flows.async_init((entry.entry_id, "consumer"), context={"source": SOURCE_USER})
    result = await flows.async_configure(result["flow_id"], {"consumer_kind": "heat_pump"})
    suggested = {
        str(k): (k.description or {}).get("suggested_value") for k in result["data_schema"].schema
    }
    assert suggested["consumer_weather_entity"] == "weather.home"
    for sensor, error in (
        ("sensor.energy", "unit_power"),
        ("sensor.grid_power", "sensor_in_use"),
        ("sensor.pool", "sensor_in_use"),
    ):
        result = await flows.async_configure(
            result["flow_id"], {"name": "Pump", "consumer_power_entity": sensor}
        )
        assert result["errors"] == {"consumer_power_entity": error}
    subentry_id = of_type(entry, "consumer")[0].subentry_id
    context = {"source": SOURCE_RECONFIGURE, "subentry_id": subentry_id}
    result = await flows.async_init((entry.entry_id, "consumer"), context=context)
    assert result["step_id"] == "other"
    result = await flows.async_configure(
        result["flow_id"], {"name": "Pool pump", "consumer_power_entity": "sensor.pool"}
    )
    assert result["reason"] == "reconfigure_successful"
    await hass.async_block_till_done()
    assert entry.subentries[subentry_id].title == "Pool pump"

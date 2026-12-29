"""Monthly balance: simple battery, three scenarios, statistics, websocket."""

from datetime import UTC, datetime, timedelta

import pytest

from custom_components.smart_battery_planner import balance
from custom_components.smart_battery_planner.balance import (
    Month,
    RuleBattery,
    SimpleBattery,
    Sources,
    Step,
    add_sums,
    build_steps,
    coming_pv,
    first_month,
    frozen_starts,
    make_step,
    month_result,
    note_recorded,
    periods,
    price_ranks,
    simulate,
    sources,
)
from custom_components.smart_battery_planner.const import (
    CONF_BATTERY_AC_CHARGE_POWER,
    CONF_GRID_EXPORT_POWER,
    CONF_GRID_POWER,
    CONF_PV_POWER,
    CONF_PV_PRODUCTION,
    DOMAIN,
)
from custom_components.smart_battery_planner.planner import BatteryParams
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util

from .test_panel import _setup

PARAMS = BatteryParams(
    capacity_kwh=2.0,
    min_soc=0.0,
    max_soc=1.0,
    max_charge_kw=1.0,
    max_discharge_kw=0.5,
    round_trip_efficiency=1.0,
    feed_in_price=0.08,
)
SRC = Sources(
    grid=[("sensor.grid", 1.0)],
    output=["sensor.out"],
    charge=["sensor.charge"],
    pv=["sensor.pv"],
    price="sensor.price",
    soc="sensor.soc",
)
DAY = datetime(2026, 12, 10, 12, tzinfo=UTC).timestamp()


def test_simple_battery_stores_surplus_and_covers_the_house() -> None:
    """Surplus fills the battery within its limits; demand empties it, capped by power."""
    battery = SimpleBattery(PARAMS, 0.0)
    assert battery.step(-1.5, 1.0) == pytest.approx(-0.5)  # 1 kW charge limit
    assert battery.content == pytest.approx(1.0)
    assert battery.step(-3.0, 1.0) == pytest.approx(-2.0)  # full after 1 more kWh
    assert battery.step(-1.0, 1.0) == pytest.approx(-1.0)  # nothing fits any more
    assert battery.step(2.0, 1.0) == pytest.approx(1.5)  # 0.5 kW discharge limit
    assert battery.step(0.3, 0.0) == pytest.approx(0.3)  # no time, no energy
    lossy = SimpleBattery(BatteryParams(2.0, 0.0, 1.0, 0.0, 0.0, round_trip_efficiency=0.81), 0.0)
    lossy.step(-1.0, 1.0)
    assert lossy.content == pytest.approx(0.9)  # charging loss
    assert lossy.step(5.0, 1.0) == pytest.approx(5.0 - 0.81)  # discharge loss, no limit


def _step(hour: int, grid: float, net: float | None, price: float, soc: float | None) -> Step:
    return Step(DAY + hour * 3600, 1.0, grid, net, price, soc)


def test_planning_beats_a_simple_battery_by_charging_cheaply() -> None:
    """Charging at night for the evening shows up as the planning's gain."""
    steps = [
        _step(0, 1.5, 0.5, 0.10, 0.0),  # house 0.5 kW, battery charges 1 kW from the grid
        _step(1, 0.0, 0.5, 0.40, 0.5),  # battery covers the house at the expensive hour
        _step(2, 0.0, 0.5, 0.40, 0.25),
        _step(3, 0.5, 0.5, 0.40, 0.0),
    ]
    month = simulate(steps, PARAMS)["2026-12"]
    result = month_result(month, PARAMS)
    assert result["cost_none"] == pytest.approx(0.05 + 3 * 0.20)
    assert result["cost_simple"] == pytest.approx(result["cost_none"])  # no surplus to store
    assert result["cost_actual"] == pytest.approx(0.15 + 0.20)
    assert result["saved_battery"] == pytest.approx(0.30)
    assert result["planning_gain"] == pytest.approx(0.30)
    assert result["import"] == pytest.approx(2.0) and result["export"] == 0


def test_energy_left_in_the_battery_counts_at_the_mean_price() -> None:
    """A month that ends with a fuller battery is not counted as more expensive."""
    steps = [_step(0, 1.0, 0.0, 0.20, 0.0), _step(1, 0.0, 0.0, 0.20, 0.5)]
    result = month_result(simulate(steps, PARAMS)["2026-12"], PARAMS)
    # Paid 0.20 for 1 kWh that is still stored and worth the mean price (0.20).
    assert result["cost_actual"] == pytest.approx(0.0)
    assert result["planning_gain"] == pytest.approx(0.0)


def test_steps_without_the_battery_flows_only_count_energy() -> None:
    """Without inverter output and AC charging there is no comparison, only energy."""
    steps = [_step(0, -0.5, None, 0.30, None), _step(1, 0.4, None, 0.30, None)]
    result = month_result(simulate(steps, PARAMS)["2026-12"], PARAMS)
    assert result["export"] == pytest.approx(0.5) and result["import"] == pytest.approx(0.4)
    assert "planning_gain" not in result
    # Without a state of charge the stored energy is not valued (no content known).
    month = simulate([_step(0, 0.2, 0.2, 0.30, None)], PARAMS)["2026-12"]
    assert month.content == {} and month_result(month, PARAMS)["planning_gain"] == 0


def test_make_step_derives_the_demand_without_battery() -> None:
    """Net demand = grid + inverter output - PV - AC charging; gaps leave it open."""
    values = {"sensor.grid": 0.1, "sensor.out": 0.6, "sensor.pv": 0.2, "sensor.charge": 0.0}
    values |= {"sensor.price": 0.3, "sensor.soc": 40.0}
    step = make_step(DAY, 1.0, values, SRC)
    assert step is not None
    assert step.net == pytest.approx(0.5) and step.soc == pytest.approx(0.4)
    assert make_step(DAY, 1.0, {"sensor.grid": 0.1}, SRC) is None  # no price
    partial = make_step(DAY, 1.0, {"sensor.grid": 0.1, "sensor.price": 0.3}, SRC)
    assert partial is not None and partial.net is None and partial.soc is None
    no_pv = Sources(
        [("sensor.grid", 1.0)], ["sensor.out"], ["sensor.charge"], [], "sensor.price", None
    )
    step = make_step(DAY, 1.0, values, no_pv)
    assert step is not None and step.net == pytest.approx(0.7)


def test_build_steps_prefers_five_minute_values() -> None:
    """Hours with 5-minute values do not use the hourly mean as well."""
    hour = DAY - DAY % 3600
    fine = {
        "sensor.grid": [{"start": hour + i * 300, "mean": 0.1} for i in range(12)],
        "sensor.price": [{"start": hour + i * 300, "mean": 0.3} for i in range(12)],
    }
    hourly = {
        "sensor.grid": [{"start": hour - 3600, "mean": 0.2}, {"start": hour, "mean": 9.0}],
        "sensor.price": [
            {"start": datetime.fromtimestamp(hour - 3600, UTC), "mean": 0.3},
            {"start": hour, "mean": 0.3},
            {"start": hour + 3600, "mean": None},
        ],
    }
    steps = build_steps(periods(fine, hourly, SRC), SRC)
    assert len(steps) == 13
    assert steps[0].hours == 1.0 and steps[0].grid == pytest.approx(0.2)
    assert all(s.hours == pytest.approx(1 / 12) and s.grid == pytest.approx(0.1) for s in steps[1:])


def test_add_sums_and_month_bounds() -> None:
    """Monthly changes of the planner's sensors land in their local month."""
    rows: dict[str, dict] = {}
    start = dt_util.as_utc(datetime(2026, 11, 1, tzinfo=dt_util.get_default_time_zone()))
    changes = {"sensor.cg": [{"start": start, "change": 1.5}, {"start": start, "change": None}]}
    add_sums(rows, changes, {"charged_grid": "sensor.cg", "savings_pv": "sensor.none"})
    assert rows == {"2026-11": {"month": "2026-11", "import": 0, "export": 0, "charged_grid": 1.5}}
    assert month_result(Month("2026-11"), PARAMS) == {"month": "2026-11", "import": 0, "export": 0}
    first = first_month(datetime(2026, 3, 15, 10, tzinfo=UTC))
    assert (first.year, first.month, first.day, first.hour) == (2025, 4, 1, 0)


def test_sources_from_options() -> None:
    """Grid export counts negative; the comparison needs output and AC charging."""
    options = {
        CONF_GRID_POWER: "sensor.grid",
        CONF_GRID_EXPORT_POWER: "sensor.export",
        CONF_PV_POWER: ["sensor.out"],
        CONF_BATTERY_AC_CHARGE_POWER: "sensor.charge",
        CONF_PV_PRODUCTION: ["sensor.pv1", "sensor.pv2"],
        "soc_entity": "sensor.bat",
        "soc_fallback_entity": "sensor.ps",
    }
    src = balance.sources(options, "sensor.price", "sensor.soc", 0.5)
    assert src.reach == ["sensor.bat", "sensor.ps"]
    assert src.grid == [("sensor.grid", 1.0), ("sensor.export", -1.0)]
    assert src.comparable and src.share == 0.5
    assert src.ids == {
        "sensor.grid", "sensor.export", "sensor.out", "sensor.charge",
        "sensor.pv1", "sensor.pv2", "sensor.price", "sensor.soc", "sensor.bat", "sensor.ps",
    }  # fmt: skip
    assert not balance.sources({CONF_GRID_POWER: "sensor.grid"}, "p", None, 1.0).comparable


async def _call(client, entry_id: str) -> dict:
    await client.send_json_auto_id({"type": f"{DOMAIN}/balance", "entry_id": entry_id})
    return await client.receive_json()


async def test_websocket_balance(
    hass: HomeAssistant, hass_ws_client, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The panel gets the months (newest first), cached for a few minutes."""
    entry = await _setup(hass)
    calls = []

    def fake_stats(_hass, start, end, ids, period, units, types):
        calls.append(period)
        if period == "month":
            return {}
        now = dt_util.utcnow().replace(minute=0, second=0, microsecond=0)
        rows = {i: [{"start": now - timedelta(days=40), "mean": 0.3}] for i in ids}
        return rows if period == "hour" else {}

    monkeypatch.setattr(balance, "statistics_during_period", fake_stats)
    client = await hass_ws_client(hass)
    response = await _call(client, entry.entry_id)
    assert response["success"], response
    result = response["result"]
    assert result["comparable"] is False  # OPTIONS have no smart plugs
    assert len(result["months"]) == 1 and "planning_gain" not in result["months"][0]
    assert calls == ["hour", "5minute", "month"]
    assert (await _call(client, entry.entry_id))["result"] == result
    assert len(calls) == 3  # second answer from the cache
    coordinator = entry.runtime_data
    stored = coordinator.balance_months
    assert stored["key"] and len(stored["months"]) == 1 and stored["state"] == {}  # no comparison

    # Closed months come from the stored cache: only the running month is read.
    month = dt_util.now().strftime("%Y-%m")
    previous = balance.first_month(dt_util.now(), 1).strftime("%Y-%m")
    coordinator.balance_months = {
        **stored,
        "state": {"after": previous, "simple": 0.0, "rule": 0.0},
        "months": {previous: {"month": previous, "import": 9.0, "export": 0.0}},
    }
    starts = []

    def counting(_hass, start, end, ids, period, units, types):
        starts.append((period, start))
        return {}

    monkeypatch.setattr(balance, "statistics_during_period", counting)
    coordinator.balance_cache = None
    response = await _call(client, entry.entry_id)
    assert [m["month"] for m in response["result"]["months"]] == [previous]
    assert response["result"]["months"][0]["import"] == 9.0
    hour_start = dict(starts)["hour"]
    assert hour_start == dt_util.as_utc(balance.first_month(dt_util.now(), 0))  # this month
    assert month == dt_util.as_local(hour_start).strftime("%Y-%m")
    client2 = await hass_ws_client(hass)
    await client2.send_json_auto_id(
        {"type": f"{DOMAIN}/reset", "entry_id": entry.entry_id, "what": "balance"}
    )
    assert (await client2.receive_json())["success"]
    assert coordinator.balance_months == {} and coordinator.balance_cache is None

    def broken(*_args):
        raise RuntimeError("recorder gone")

    monkeypatch.setattr(balance, "statistics_during_period", broken)
    entry.runtime_data.balance_cache = None
    response = await _call(client, entry.entry_id)
    assert response["error"]["code"] == "unavailable"
    response = await _call(client, "does_not_exist")
    assert response["error"]["code"] == "not_found"


def test_rule_battery_charges_cheaply_holds_and_supplies() -> None:
    """Cheapest 10 %: charge up to what PV will not fill; cheapest 30 %: hold; else supply."""
    battery = RuleBattery(PARAMS, 0.0)
    # 2 kWh room, 0.5 kWh PV expected: charge 1 kW (limit) while the house runs on the grid
    assert battery.rule_step(0.3, 1.0, 0.0, 0.5) == pytest.approx(1.3)
    assert battery.content == pytest.approx(1.0)
    assert battery.rule_step(0.3, 1.0, 0.05, 0.5) == pytest.approx(0.8)  # tops up 0.5 kWh
    assert battery.rule_step(0.3, 1.0, 0.05, 0.5) == pytest.approx(0.3)  # target reached
    assert battery.rule_step(0.3, 1.0, 0.2, 0.0) == pytest.approx(0.3)  # hold: no discharge
    assert battery.rule_step(-0.4, 1.0, 0.2, 0.0) == pytest.approx(0.0)  # PV still stored
    assert battery.content == pytest.approx(1.9)
    assert battery.rule_step(0.3, 1.0, 0.5, 0.0) == pytest.approx(0.0)  # expensive: supply
    assert battery.rule_step(0.3, 0.0, 0.0, 0.0) == pytest.approx(0.3)  # no time


def test_price_ranks_and_coming_pv() -> None:
    """Ranks per local day by price; PV surplus summed over the next 24 hours."""
    steps = [
        _step(h, 0.0, net, price, None)
        for h, net, price in ((0, 0.5, 0.3), (1, -1.0, 0.1), (2, 0.2, 0.2), (3, None, 0.0))
    ]
    ranks = price_ranks(steps)
    assert ranks == {
        steps[1].start: 0.0,
        steps[2].start: pytest.approx(1 / 3),
        steps[0].start: pytest.approx(2 / 3),
    }
    assert coming_pv(steps) == pytest.approx([1.0, 1.0, 0.0, 0.0])
    late = [*steps[:2], _step(30, 0.0, -2.0, 0.3, None)]
    assert coming_pv(late) == pytest.approx([1.0, 1.0, 2.0])  # 30 h ahead is out of reach


def test_fixed_rule_is_priced_in_the_month() -> None:
    """The fixed rule charges at the cheapest hour and saves at the expensive ones."""
    steps = [_step(h, 0.5, 0.5, 0.10 if h == 0 else 0.40, 0.0) for h in range(10)]
    result = month_result(simulate(steps, PARAMS)["2026-12"], PARAMS)
    # charges 1 kWh at 0.10 and uses it at 0.40: 0.30 cheaper than without a battery
    assert result["saved_rule"] == pytest.approx(0.30)
    assert result["rule_gain"] == pytest.approx(result["cost_rule"] - result["cost_actual"])


def test_frozen_power_values_are_left_out() -> None:
    """A non-zero value that stands still for an hour is stuck; zero or short is not."""
    hour = DAY - DAY % 3600
    flat = [{"start": hour + i * 300, "min": 2.4, "max": 2.4, "mean": 2.4} for i in range(12)]
    assert frozen_starts(flat, 300) == {r["start"] for r in flat}
    assert frozen_starts(flat[:11], 300) == set()  # 55 minutes only
    zero = [{"start": hour + i * 300, "min": 0.0, "max": 0.0, "mean": 0.0} for i in range(12)]
    assert frozen_starts(zero, 300) == set()
    gap = flat[:6] + [{**r, "start": r["start"] + 600} for r in flat[6:]]
    assert frozen_starts(gap, 300) == set()  # interrupted run
    moving = [{"start": hour, "min": 2.0, "max": 2.5, "mean": 2.3}]
    assert frozen_starts(moving, 3600) == set()
    hourly = {
        "sensor.grid": [
            {"start": hour, "mean": 2.4, "min": 2.4, "max": 2.4},
            {"start": hour + 3600, "mean": 0.3, "min": 0.1, "max": 0.6},
        ],
        "sensor.price": [
            {"start": hour, "mean": 0.3, "min": 0.3, "max": 0.3},
            {"start": hour + 3600, "mean": 0.3, "min": 0.3, "max": 0.3},
        ],
    }
    steps = build_steps(periods({}, hourly, SRC), SRC)
    assert [s.start for s in steps] == [hour + 3600]  # the stuck hour is gone, price may stand


def test_standing_pv_sensor_in_both_fields_costs_no_hours() -> None:
    """Hybrid system: PV is output and production; 3 W all night must not matter."""
    options = {
        CONF_GRID_POWER: "sensor.grid",
        CONF_PV_POWER: ["sensor.pv1", "sensor.pv2"],
        CONF_PV_PRODUCTION: ["sensor.pv2", "sensor.pv1"],
        "battery_power_entity": ["sensor.battery"],
    }
    src = sources(options, "sensor.price", None, 1.0)
    assert src.comparable and not src.output and not src.pv
    assert src.ids == {"sensor.grid", "sensor.battery", "sensor.price"}
    # Only the shared sensor cancels out; with an AC battery the balance stays possible.
    mixed = {**options, CONF_PV_PRODUCTION: ["sensor.pv1", "sensor.roof"]}
    src_mixed = sources(mixed, "sensor.price", None, 1.0)
    assert (src_mixed.output, src_mixed.pv) == (["sensor.pv2"], ["sensor.roof"])
    ac = {**options, "battery_power_entity": [], CONF_BATTERY_AC_CHARGE_POWER: ["sensor.plug"]}
    assert sources(ac, "sensor.price", None, 1.0).comparable

    def row(start: float, value: float, stuck: bool = False) -> dict[str, float]:
        return {"start": start, "mean": value, "min": value, "max": value + (not stuck) * 0.1}

    hours = [DAY + i * 3600 for i in range(4)]
    hourly = {
        "sensor.grid": [row(h, 0.5) for h in hours[:3]],  # missing in the last hour
        "sensor.battery": [row(hours[0], 0.3), row(hours[1], 0.3), row(hours[2], 0.3, True)],
        "sensor.pv1": [row(h, 0.003, True) for h in hours],
        "sensor.price": [row(h, 0.3, True) for h in hours],
    }
    rows = periods({}, hourly, src)
    months = simulate(build_steps(rows, src), PARAMS)
    note_recorded(months, rows, src)
    result = month_result(months["2026-12"], PARAMS)
    assert result["hours"] == 2.0 and result["total_hours"] == 4.0
    assert result["cost_none"] == pytest.approx(2 * 0.8 * 0.3)


def test_wear_counts_in_every_scenario() -> None:
    """Each kWh a battery supplies costs the minimum price advantage."""
    worn = BatteryParams(2.0, 0.0, 1.0, 1.0, 0.5, round_trip_efficiency=1.0, cycle_cost=0.05)
    steps = [
        Step(DAY, 1.0, 1.5, 0.5, 0.10, 0.0, discharged=0.0),  # real charges 1 kWh
        Step(DAY + 3600, 1.0, 0.0, 0.5, 0.40, 0.5, discharged=0.5),
        Step(DAY + 7200, 1.0, 0.0, 0.5, 0.40, 0.25, discharged=0.5),
        Step(DAY + 10800, 1.0, 0.5, 0.5, 0.40, 0.0, discharged=0.0),
    ]
    plain = month_result(simulate(steps, PARAMS)["2026-12"], PARAMS)
    result = month_result(simulate(steps, worn)["2026-12"], worn)
    assert result["cost_actual"] == pytest.approx(plain["cost_actual"] + 0.05)  # 1 kWh out
    rule_out = plain["saved_rule"] - result["saved_rule"]
    assert rule_out == pytest.approx(0.05)  # the rule also supplied 1 kWh


def test_unreachable_battery_hours_are_not_compared() -> None:
    """Without a value from the battery's own SoC sensor an hour is only counted."""
    src = Sources(
        [("sensor.grid", 1.0)],
        ["sensor.out"],
        ["sensor.charge"],
        [],
        "sensor.price",
        None,
        reach=["sensor.bat_soc", "sensor.ps_soc"],
    )
    base = {"sensor.grid": 0.3, "sensor.out": 0.2, "sensor.charge": 0.0, "sensor.price": 0.3}
    offline = make_step(DAY, 1.0, {**base, "sensor.ps_soc": 0.0}, src)
    assert offline is not None and offline.offline and offline.net is None
    via_fallback = make_step(DAY, 1.0, {**base, "sensor.ps_soc": 40.0}, src)
    assert via_fallback is not None and via_fallback.net == pytest.approx(0.5)
    assert via_fallback.discharged == pytest.approx(0.2)
    online = make_step(DAY + 3600, 1.0, {**base, "sensor.bat_soc": 0.0}, src)
    assert online is not None and not online.offline
    months = simulate([offline, online], PARAMS)
    result = month_result(months["2026-12"], PARAMS)
    assert result["offline_hours"] == 1.0 and result["hours"] == 1.0
    assert result["import"] == pytest.approx(0.6)  # still counted as energy
    assert "sensor.bat_soc" in src.ids and "sensor.bat_soc" not in src.powers


def test_cache_resumes_after_closed_months() -> None:
    """Closed months are kept with the simulated contents after them; settings drop them."""
    now = datetime(2026, 12, 18, 12, tzinfo=dt_util.get_default_time_zone())
    key = balance.cache_key(PARAMS, SRC)
    assert key == balance.cache_key(PARAMS, SRC) and key != balance.cache_key(
        BatteryParams(3.0, 0.0, 1.0, 1.0, 0.5, 1.0), SRC
    )
    fresh = balance.resume_point(None, key, now)
    assert fresh.rows == {} and fresh.contents is None
    assert (fresh.start.year, fresh.start.month) == (2026, 1)
    cache = {
        "key": key,
        "months": {"2026-10": {"month": "2026-10"}, "2026-11": {"month": "2026-11"}},
        "state": {"after": "2026-11", "simple": 0.5, "rule": 1.5},
    }
    resume = balance.resume_point(cache, key, now)
    assert set(resume.rows) == {"2026-10", "2026-11"} and resume.contents == (0.5, 1.5)
    assert (resume.start.month, resume.start.day, resume.start.hour) == (12, 1, 0)
    assert balance.resume_point(cache, "other", now).rows == {}
    stale = {**cache, "state": {"after": "2026-12"}}
    assert balance.resume_point(stale, key, now).rows == {}  # running month is never cached
    january = datetime(2027, 1, 3, tzinfo=dt_util.get_default_time_zone())
    assert balance.month_after("2026-12", january).month == 1

    # The month that just closed joins the cache, the running one does not.
    steps = [
        Step(datetime(2026, 12, 31, 22, tzinfo=UTC).timestamp(), 1.0, 0.0, 0.5, 0.3, None),
        Step(datetime(2027, 1, 2, 12, tzinfo=UTC).timestamp(), 1.0, 0.0, 0.5, 0.3, None),
    ]
    months = simulate(steps, PARAMS, (1.0, 2.0))
    # the simple battery supplies the house, the rule holds in its cheapest hour of the day
    assert months["2026-12"].sim_end == (pytest.approx(0.5), pytest.approx(2.0))
    results = {m: month_result(month, PARAMS) for m, month in months.items()}
    resumed = balance.resume_point(
        {**cache, "state": {"after": "2026-11", "simple": 1.0, "rule": 2.0}}, key, january
    )
    updated = balance.new_cache(key, resumed, months, results, january)
    assert set(updated["months"]) == {"2026-10", "2026-11", "2026-12"}
    assert updated["state"]["after"] == "2026-12"
    assert updated["state"]["simple"] == pytest.approx(0.5)
    kept = balance.new_cache(key, resumed, {}, {}, january)
    assert kept["state"] == {"after": "2026-11", "simple": 1.0, "rule": 2.0}


def test_loss_while_holding() -> None:
    """Counted while the battery holds and is not empty; the costs stay as they are."""

    def values(**changes: float) -> dict[str, float]:
        base = {"grid": 0.4, "out": 0.0, "charge": 0.0, "pv": 0.0, "price": 0.30, "soc": 50.0}
        return {f"sensor.{key}": value for key, value in {**base, **changes}.items()}

    rows = [
        values(),
        values(out=0.2, pv=0.2),  # solar power passes through
        values(out=0.3),  # supplies the house
        values(charge=0.5),
        values(soc=1.0),  # empty
        {k: v for k, v in values().items() if k != "sensor.soc"},
    ]
    steps = [make_step(DAY + i * 3600, 1.0, row, SRC) for i, row in enumerate(rows)]
    assert [s.idle for s in steps if s] == [True, True, False, False, True, True]
    row = month_result(simulate([s for s in steps if s], PARAMS)["2026-12"], PARAMS)
    assert row["hold_hours"] == 2.0

    result = {"months": [dict(row), {"month": "2026-11"}]}
    balance.add_holding(result, None, PARAMS)
    assert result == {"months": [row, {"month": "2026-11"}], "standby_measured": False}
    balance.add_holding(result, 10.0, PARAMS)
    loss = result["months"][0].pop("hold_loss")
    assert loss == {"kwh": 0.02, "percent": 1.0, "cost": 0.006}
    assert result == {"months": [row, {"month": "2026-11"}], "standby_measured": True}

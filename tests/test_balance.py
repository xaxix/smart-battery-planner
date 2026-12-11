"""Monthly balance: simple battery, three scenarios, statistics, websocket."""

from datetime import UTC, datetime, timedelta

import pytest

from custom_components.smart_battery_planner import balance
from custom_components.smart_battery_planner.balance import (
    Month,
    SimpleBattery,
    Sources,
    Step,
    add_sums,
    build_steps,
    first_month,
    make_step,
    month_result,
    simulate,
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
    steps = build_steps(fine, hourly, SRC)
    assert len(steps) == 13
    assert steps[0].hours == 1.0 and steps[0].grid == pytest.approx(0.2)
    assert all(s.hours == pytest.approx(1 / 12) and s.grid == pytest.approx(0.1) for s in steps[1:])


def test_add_sums_and_month_bounds() -> None:
    """Monthly changes of the planner's sensors land in their local month."""
    months: dict[str, Month] = {}
    start = dt_util.as_utc(datetime(2026, 11, 1, tzinfo=dt_util.get_default_time_zone()))
    changes = {"sensor.cg": [{"start": start, "change": 1.5}, {"start": start, "change": None}]}
    add_sums(months, changes, {"charged_grid": "sensor.cg", "savings_pv": "sensor.none"})
    assert months["2026-11"].sums == {"charged_grid": 1.5}
    assert month_result(months["2026-11"], PARAMS) == {
        "month": "2026-11",
        "import": 0,
        "export": 0,
        "charged_grid": 1.5,
    }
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
    }
    src = balance.sources(options, "sensor.price", "sensor.soc", 0.5)
    assert src.grid == [("sensor.grid", 1.0), ("sensor.export", -1.0)]
    assert src.comparable and src.share == 0.5
    assert src.ids == {
        "sensor.grid", "sensor.export", "sensor.out", "sensor.charge",
        "sensor.pv1", "sensor.pv2", "sensor.price", "sensor.soc",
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

    def broken(*_args):
        raise RuntimeError("recorder gone")

    monkeypatch.setattr(balance, "statistics_during_period", broken)
    entry.runtime_data.balance_cache = None
    response = await _call(client, entry.entry_id)
    assert response["error"]["code"] == "unavailable"
    response = await _call(client, "does_not_exist")
    assert response["error"]["code"] == "not_found"

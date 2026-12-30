"""Planned blocks with reasons for the "History & plan" table."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from custom_components.smart_battery_planner.const import DOMAIN, Action
from custom_components.smart_battery_planner.diagnostics import (
    async_get_config_entry_diagnostics,
)
from custom_components.smart_battery_planner.planner import ApplianceRun, BatteryParams, PlannedSlot
from custom_components.smart_battery_planner.standby import StandbyMeter
from custom_components.smart_battery_planner.timeline import (
    Rules,
    holding_basis,
    mean_price,
    plan_blocks,
)
from custom_components.smart_battery_planner.tracker import SavingsTracker
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util

from .test_appliances import WASHER, _miele, _set, _setup as _appliance_setup
from .test_panel import _setup
from .test_soc_estimator import _flat_tibber

T0 = datetime(2026, 12, 2, tzinfo=UTC)
PARAMS = BatteryParams(4.0, 0.1, 1.0, 1.0, 0.8, 0.81)


def _slot(h: int, action: Action, price: float, soc: tuple[float, float], **energy) -> PlannedSlot:
    return PlannedSlot(
        start=T0 + timedelta(hours=h),
        end=T0 + timedelta(hours=h + 1),
        action=action,
        price=price,
        soc_start=soc[0],
        soc_end=soc[1],
        grid_import_kwh=0,
        grid_export_kwh=0,
        battery_in_kwh=energy.get("bin", 0.0),
        battery_out_kwh=energy.get("bout", 0.0),
        cost=0,
        load_kwh=energy.get("load", 0.2),
        pv_kwh=energy.get("pv", 0.0),
    )


SLOTS = [
    _slot(0, Action.HOLD, 0.30, (0.1, 0.1)),
    _slot(1, Action.CHARGE, 0.20, (0.1, 0.3), bin=0.8),
    _slot(2, Action.CHARGE, 0.21, (0.3, 0.5), bin=0.8),
    _slot(3, Action.HOLD, 0.30, (0.5, 0.5)),
    _slot(4, Action.DISCHARGE, 0.50, (0.5, 0.4), bout=0.4),
]


def test_blocks_merge_runs_and_carry_energy() -> None:
    rows = plan_blocks(SLOTS, PARAMS, SavingsTracker(), Rules())
    assert [r["code"] for r in rows] == ["h", "c", "h", "d"]
    charge = rows[1]
    assert charge["grid"] == 1.6 and charge["soc_start"] == 10.0 and charge["soc_end"] == 50.0
    assert charge["price"] == 0.205
    discharge = rows[3]
    assert discharge["out"] == 0.4 and discharge["savings"] > 0


def test_reasons() -> None:
    rows = plan_blocks(SLOTS, PARAMS, SavingsTracker(), Rules())
    assert rows[0]["reason"]["id"] == "hold_empty"
    assert rows[1]["reason"] == {
        "id": "charge_for",
        "params": {"at": SLOTS[4].start.isoformat(), "price": 0.5},
    }
    assert rows[2]["reason"]["id"] == "hold_for"
    assert rows[3]["reason"]["id"] == "discharge"
    threshold = plan_blocks(SLOTS, PARAMS, SavingsTracker(), Rules(always_charge_price=0.25))
    assert threshold[1]["reason"]["id"] == "charge_threshold"
    once = plan_blocks(SLOTS, PARAMS, SavingsTracker(), Rules(charge_once=True))
    assert once[1]["reason"]["id"] == "charge_once"
    assert plan_blocks([], PARAMS, SavingsTracker(), Rules()) == []


def test_mean_price_needs_the_whole_run() -> None:
    begin = T0 + timedelta(hours=1, minutes=30)
    assert mean_price(SLOTS, begin, begin + timedelta(hours=1)) == 0.205
    assert mean_price(SLOTS, begin, T0 + timedelta(hours=9)) is None  # beyond the plan
    assert mean_price([], begin, begin + timedelta(hours=1)) is None


async def test_timeline_websocket(hass: HomeAssistant, hass_ws_client) -> None:
    entry = await _setup(hass)
    entry.runtime_data.wake_log.append({"t": T0.isoformat(), "s": 20, "ok": True})
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": f"{DOMAIN}/timeline", "entry_id": entry.entry_id})
    result = (await client.receive_json())["result"]
    assert result["wakes"][0]["ok"] is True
    assert all("reason" in row for row in result["planned"])
    assert result["standby_measured"] is False and result["holding"] is None
    entry.runtime_data.tracker.standby = StandbyMeter(hours=20.0, drop_kwh=0.4, capacity_kwh=4.0)
    await client.send_json_auto_id({"type": f"{DOMAIN}/timeline", "entry_id": entry.entry_id})
    result = (await client.receive_json())["result"]
    assert result["standby_measured"] is True and result["holding"]["watts"] == 20.0


async def test_timeline_shows_appliances(hass: HomeAssistant, hass_ws_client, freezer) -> None:
    """Finished, running and planned runs, with the average price of a planned one."""
    client = await hass_ws_client(hass)  # signs in with the real time
    freezer.move_to("2026-12-22T10:02:00+00:00")
    _flat_tibber(hass, lambda i: 0.30)
    _miele(hass)
    _set(hass, "in_use", 0, 60)
    entry = await _appliance_setup(hass, WASHER)
    appliance = next(iter(entry.runtime_data.appliances.appliances.values()))

    async def rows() -> list[dict]:
        await client.send_json_auto_id({"type": f"{DOMAIN}/timeline", "entry_id": entry.entry_id})
        return (await client.receive_json())["result"]["appliances"]

    freezer.tick(timedelta(minutes=30))
    _set(hass, "in_use", 0.4, 30)
    await hass.async_block_till_done()
    now = dt_util.utcnow()
    assert await rows() == [
        {
            "id": appliance.id,
            "name": "Washer 0",
            "program_entity": "sensor.washer_program",
            "program": "cottons",
            "start": (now - timedelta(minutes=30)).isoformat(),
            "end": (now + timedelta(minutes=30)).isoformat(),
            "energy_kwh": 0.4,
            "state": "running",
        }
    ]
    _set(hass, "off", 0.6)
    await hass.async_block_till_done()
    start = now + timedelta(hours=2)
    appliance.planned = ApplianceRun(start, start + timedelta(hours=1), 0.8)
    done, planned = await rows()
    assert done["state"] == "done" and done["energy_kwh"] == 0.6 and done["end"] == now.isoformat()
    assert planned["state"] == "planned" and planned["price"] == 0.3
    assert planned["start"] == start.isoformat() and planned["program"] is None

    stored = appliance.as_dict()  # finished runs survive a restart
    appliance.log = []
    appliance.restore(stored)
    assert (await rows())[0] == done
    # The times of the runs are not part of the diagnostics file.
    data = await async_get_config_entry_diagnostics(hass, entry)
    assert "log" not in data["appliances"][appliance.id]


def test_planned_hold_shows_its_loss() -> None:
    """Only a hold with energy in the battery loses something, and never more than there is."""
    tracker = SavingsTracker()
    assert [r["loss"] for r in plan_blocks(SLOTS, PARAMS, tracker, Rules())] == [None] * 4
    tracker.standby = StandbyMeter(hours=20.0, drop_kwh=0.4, capacity_kwh=4.0)  # 20 W
    empty, charge, hold, discharge = plan_blocks(SLOTS, PARAMS, tracker, Rules())
    assert empty["loss"] is charge["loss"] is discharge["loss"] is None
    mean = sum(s.price for s in SLOTS) / len(SLOTS)
    assert hold["loss"] == {"kwh": 0.02, "percent": 0.5, "cost": round(0.02 * mean * 0.9, 4)}
    nearly_empty = [_slot(h, Action.HOLD, 0.30, (0.125, 0.125)) for h in range(10)]
    (row,) = plan_blocks(nearly_empty, PARAMS, tracker, Rules())
    assert row["loss"]["kwh"] == 0.1  # 200 Wh would be more than the battery holds


def test_past_hold_uses_the_same_basis() -> None:
    """Past rows are built in the panel: it gets the numbers behind the planned losses."""
    basis = holding_basis(SLOTS, PARAMS, 20.0)
    assert basis is not None
    tracker = SavingsTracker(standby=StandbyMeter(hours=20.0, drop_kwh=0.4, capacity_kwh=4.0))
    hold = plan_blocks(SLOTS, PARAMS, tracker, Rules())[2]
    assert round(basis["watts"] / 1000 * basis["value"], 4) == hold["loss"]["cost"]
    assert basis["capacity_kwh"] == PARAMS.capacity_kwh
    assert basis["min_soc"] == PARAMS.min_soc * 100 < basis["empty_soc"]
    assert holding_basis(SLOTS, PARAMS, None) is None  # not measured yet
    assert holding_basis([], PARAMS, 20.0) is None

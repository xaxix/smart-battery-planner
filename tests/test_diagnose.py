"""Diagnosis: explanation of the plan and setup checks."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
import json
from pathlib import Path
from unittest.mock import patch

from custom_components import smart_battery_planner as integration
from custom_components.smart_battery_planner.const import DOMAIN, Action
from custom_components.smart_battery_planner.diagnose import (
    charge_analysis,
    counter_check,
    efficiency_check,
    history_check,
    history_level,
    profile_check,
    savings_check,
    stored_check,
    wake_check,
)
from custom_components.smart_battery_planner.planner import BatteryParams, PlannedSlot
from custom_components.smart_battery_planner.tracker import SavingsTracker
from homeassistant.core import HomeAssistant

from .test_panel import _setup

T0 = datetime(2026, 12, 2, tzinfo=UTC)
PARAMS = BatteryParams(4.0, 0.0, 1.0, 1.0, 0.8, 0.85, cycle_cost=0.03)


def _slots(prices: list[float], load: float = 0.1, soc: float = 0.0) -> list[PlannedSlot]:
    return [
        PlannedSlot(
            start=T0 + timedelta(hours=i),
            end=T0 + timedelta(hours=i + 1),
            action=Action.HOLD,
            price=p,
            soc_start=soc,
            soc_end=soc,
            grid_import_kwh=load,
            grid_export_kwh=0,
            battery_in_kwh=0,
            battery_out_kwh=0,
            cost=0,
            load_kwh=load,
        )
        for i, p in enumerate(prices)
    ]


def test_planned_charge_is_reported() -> None:
    slots = _slots([0.30, 0.50])
    slots[0].action = Action.CHARGE
    slots[0].soc_end = 0.8
    check = charge_analysis(slots, PARAMS)
    assert check["id"] == "charge_planned"
    assert check["params"]["soc"] == 80


def test_spread_too_small() -> None:
    check = charge_analysis(_slots([0.40, 0.45, 0.48]), PARAMS)
    assert check["id"] == "charge_spread"
    assert check["params"]["cost"] == round(0.40 / 0.85 + 0.03, 4)
    assert check["params"]["peak_price"] == 0.48


def test_battery_already_covers_the_expensive_hours() -> None:
    check = charge_analysis(_slots([0.37, 0.56, 0.55], load=0.1, soc=0.5), PARAMS)
    assert check["id"] == "charge_covered"
    assert check["params"]["need"] == 0.2


def test_small_expected_need_is_flagged() -> None:
    check = charge_analysis(_slots([0.37, 0.56, 0.55], load=0.3), PARAMS)
    assert check["id"] == "charge_small"
    assert check["params"]["hours"] == 2.0


def test_almost_full_battery_is_no_warning() -> None:
    """More is needed than the battery holds, but hardly anything fits in."""
    prices = [0.17] + [0.30] * 6
    check = charge_analysis(_slots(prices, load=0.9, soc=0.97), PARAMS)
    assert (check["id"], check["level"]) == ("charge_full", "info")
    assert check["params"]["soc"] == 97 and check["params"]["max"] == round(PARAMS.max_soc * 100)
    assert check["params"]["need"] > check["params"]["stored"]
    # With room to charge it is still worth a look.
    room = charge_analysis(_slots(prices, load=0.9, soc=PARAMS.max_soc - 0.06), PARAMS)
    assert (room["id"], room["level"]) == ("charge_small", "warn")
    # A battery that may only be charged to 80 % is full at 80 %.
    limited = BatteryParams(4.0, 0.0, 0.8, 1.0, 0.8, 0.85)
    assert charge_analysis(_slots(prices, load=0.9, soc=0.78), limited)["id"] == "charge_full"


def test_standby_eats_a_thin_price_advantage() -> None:
    """Cheap at night, slightly dearer in the evening: holding costs more than it saves."""
    prices = [0.345] + [0.38] * 14 + [0.43, 0.434]
    standby = BatteryParams(4.0, 0.0, 1.0, 1.0, 0.8, 0.85, cycle_cost=0.01, standby_kw=0.008)
    check = charge_analysis(_slots(prices, load=0.25), standby)
    assert check["id"] == "charge_standby"
    assert check["params"]["watts"] == 8 and check["params"]["gain"] <= check["params"]["loss"]
    plain = BatteryParams(4.0, 0.0, 1.0, 1.0, 0.8, 0.85, cycle_cost=0.01)
    assert charge_analysis(_slots(prices, load=0.25), plain)["id"] == "charge_small"
    wide = [0.30] + [0.38] * 14 + [0.50, 0.52]
    assert charge_analysis(_slots(wide, load=0.25), standby)["id"] == "charge_small"


def test_history_and_profile_levels() -> None:
    assert history_level(0.9) == "ok"
    assert history_level(0.5) == "warn"
    assert history_level(0.0) == "error"
    assert profile_check(10, {}, 0.16)["id"] == "load_learning"
    assert profile_check(500, dict.fromkeys(range(24), 0.06), 0.16)["id"] == "load_low"
    assert profile_check(500, dict.fromkeys(range(24), 0.25), 0.16)["id"] == "load_ok"


async def test_diagnose_websocket(hass: HomeAssistant, hass_ws_client) -> None:
    """The panel gets all checks with the field labels."""
    entry = await _setup(hass)
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": f"{DOMAIN}/diagnose", "entry_id": entry.entry_id})
    result = (await client.receive_json())["result"]
    groups = {c["group"] for c in result["checks"]}
    assert {"charge", "state", "sensors", "load", "history", "pv"} <= groups
    assert result["labels"]["soc_entity"] == "config_subentries.battery.step.reconfigure"
    assert result["labels"]["base_load"] == "options.step.consumption.sections.advanced"
    manifest = json.loads((Path(integration.__file__).parent / "manifest.json").read_text())
    assert result["version"] == manifest["version"]


def test_efficiency_checks() -> None:
    assert efficiency_check([], 0.85, True, False, 4.0)["id"] == "eff_no_counters"
    learning = efficiency_check([0.9], 0.85, True, True, 4.0)
    assert learning["id"] == "eff_learning" and learning["params"]["kwh"] == 2.0
    ok = efficiency_check([0.86, 0.88, 0.84], 0.85, True, True, 4.0)
    assert ok["id"] == "eff_ok" and ok["params"]["value"] == 86.0
    assert efficiency_check([0.6, 0.62, 0.61], 0.85, False, True, 4.0)["id"] == "eff_low"
    # Two samples are not enough yet; the value is the median of the last five.
    two = efficiency_check([0.845, 0.648], 0.85, True, True, 4.09)
    assert two["id"] == "eff_learning" and two["params"]["needed"] == 3
    recent = efficiency_check([0.5, 0.5, 0.86, 0.88, 0.84, 0.65, 0.87], 0.85, True, True, 4.0)
    assert recent["params"]["value"] == 86.0 and recent["params"]["samples"] == 5
    assert (recent["params"]["low"], recent["params"]["high"]) == (65, 88)


def test_stored_energy_and_savings_checks() -> None:
    tracker = SavingsTracker(grid_pool_kwh=3.95, grid_pool_cost=1.62)
    assert stored_check(tracker, 0.1, 4.09)["id"] == "stored_mismatch"
    assert stored_check(tracker, 3.8, 4.09)["id"] == "stored_ok"
    assert stored_check(SavingsTracker(), 0.0, 4.09)["id"] == "stored_empty"
    negative = savings_check(SavingsTracker(savings_grid=-0.2, savings_pv=1.0), True)
    assert negative["id"] == "savings_grid_negative"
    assert negative["params"]["saved_grid"] == 0.2
    assert savings_check(SavingsTracker(savings_pv=1.0), False)["id"] == "savings"


def test_cost_pool_follows_state_of_charge() -> None:
    """Energy that left the battery unnoticed does not keep the old cost forever."""
    tracker = SavingsTracker(grid_pool_kwh=3.95, grid_pool_cost=1.62)
    tracker._limit_pools(4.09, 0.85, 0.12)  # noqa: SLF001 - SoC says ~0.1 kWh left
    assert tracker.grid_pool_kwh < 0.8
    assert round(tracker.stored_energy_cost, 4) == round(1.62 / 3.95, 4)


def test_history_tells_new_sensor_apart() -> None:
    """A sensor with complete values since it appeared is new, not broken."""
    end = 1_800_000_000.0
    since = end - 28 * 86400
    recent = [end - h * 3600 for h in range(1, 49)]  # complete for the last 2 days
    new = history_check("pv_power_entity", "sensor.inv", recent, since, end, 28)
    assert new["id"] == "history_new" and new["level"] == "info"
    gaps = [since + h * 7200 for h in range(28 * 12)]  # every other hour over 4 weeks
    broken = history_check("pv_power_entity", "sensor.inv", gaps, since, end, 28)
    assert broken["id"] == "history" and broken["level"] == "warn"
    assert history_check("x", "sensor.x", [], since, end, 28)["level"] == "error"


def test_old_failed_wake_is_no_current_warning() -> None:
    """A failed attempt from the past while values arrive again is only info."""
    past = wake_check(True, True, True, 0, "failed", T0)
    assert past["id"] == "wake_past_failed" and past["level"] == "info"
    assert wake_check(True, True, False, 3, "failed", T0)["id"] == "wake_failed"


def test_counter_stale() -> None:
    name = {"entity": "sensor.charge", "name": "Charge"}
    seen, late = (T0, 0.46), T0 + timedelta(hours=4)
    stale = counter_check(name, seen, 0.74, late, charge=True)
    assert stale["id"] == "counter_stale" and stale["params"]["soc_from"] == 46
    assert counter_check(name, seen, 0.50, late, charge=True) is None
    assert counter_check(name, seen, 0.74, T0 + timedelta(hours=1), charge=True) is None
    # Each counter only has to move in its own direction.
    assert counter_check(name, (T0, 1.0), 0.70, late, charge=True) is None
    assert counter_check(name, seen, 0.74, late, charge=False) is None
    out = counter_check(name, (T0, 1.0), 0.70, late, charge=False)
    assert (out["id"], out["level"]) == ("counter_stale_out", "info")


def test_lagging_battery_counter_books_grid_energy_once() -> None:
    """Grid energy counts at once; the late counter jump does not count it twice."""
    tracker = SavingsTracker()
    assert tracker._split_charge(0.0, None, False, 4.0) == (0.0, 0.0)  # noqa: SLF001
    assert tracker._split_charge(0.0, 1.2, True, 4.0) == (1.2, 0.0)  # noqa: SLF001
    assert tracker.ahead_kwh == 1.2
    grid, pv = tracker._split_charge(1.6, 0.0, False, 4.0)  # noqa: SLF001 - counter catches up
    assert grid == 0.0 and round(pv, 3) == 0.4 and tracker.ahead_kwh == 0.0


async def test_reset_savings_button(hass: HomeAssistant) -> None:
    entry = await _setup(hass)
    entry.runtime_data.tracker.savings_pv = 1.5
    button = next(
        s.entity_id for s in hass.states.async_all("button") if s.entity_id.endswith("savings")
    )
    await hass.services.async_call("button", "press", {"entity_id": button}, blocking=True)
    assert entry.runtime_data.tracker.savings_total == 0


async def test_reset_from_panel(hass: HomeAssistant, hass_ws_client) -> None:
    """The diagnosis resets savings, efficiency measurement and PV comparison."""
    entry = await _setup(hass)
    coordinator = entry.runtime_data
    coordinator.tracker.savings_grid = 0.5
    coordinator.tracker.efficiency.samples = [0.8, 0.82]
    coordinator.pv_correction.learning.record_forecast("2026-12-01", {11: 0.4})
    client = await hass_ws_client(hass)
    for what in ("savings", "efficiency", "pv_learning"):
        await client.send_json_auto_id(
            {"type": f"{DOMAIN}/reset", "entry_id": entry.entry_id, "what": what}
        )
        assert (await client.receive_json())["result"] == {"reset": what}
    assert coordinator.tracker.savings_total == 0
    assert coordinator.tracker.efficiency.samples == []
    assert coordinator.pv_correction.learning.forecast == {}
    buttons = [s.entity_id for s in hass.states.async_all("button")]
    assert len(buttons) == 3


async def test_changed_sensors_start_measurements_anew(hass: HomeAssistant) -> None:
    """Swapped counters or PV sensors: old measurements no longer apply."""
    entry = await _setup(hass)
    coordinator = entry.runtime_data
    coordinator.tracker.efficiency.samples = [0.8, 0.82]
    coordinator.pv_correction.learning.record_forecast("2026-12-01", {11: 0.4})
    keys = coordinator._setup_keys()  # noqa: SLF001
    coordinator._reset_changed_measurements(keys)  # noqa: SLF001 - unchanged: keep
    assert coordinator.tracker.efficiency.samples
    coordinator._reset_changed_measurements(  # noqa: SLF001
        {"efficiency": ["sensor.old"], "pv_learning": keys["pv_learning"]}
    )
    assert coordinator.tracker.efficiency.samples == []
    assert coordinator.pv_correction.learning.forecast
    coordinator._reset_changed_measurements({**keys, "pv_learning": ["sensor.old"]})  # noqa: SLF001
    assert coordinator.pv_correction.learning.forecast == {}


async def test_shifted_pv_learning_starts_anew_once(hass: HomeAssistant) -> None:
    """Hours recorded with Forecast.Solar an hour early are dropped, later ones are kept."""
    coordinator = (await _setup(hass)).runtime_data
    coordinator.pv_correction.learning.record_forecast("2026-12-01", {11: 0.4})
    stored = coordinator._serialize()  # noqa: SLF001
    old = {k: v for k, v in stored.items() if k != "pv_hours"}
    target = "custom_components.smart_battery_planner.coordinator.pv_learning_shifted"
    for data, shifted, kept in ((stored, True, True), (old, False, True), (old, True, False)):
        with patch(target, return_value=shifted):
            coordinator._restore(data)  # noqa: SLF001
        assert bool(coordinator.pv_correction.learning.forecast) is kept


async def test_savings_since(hass: HomeAssistant, hass_ws_client) -> None:
    """The savings totals carry since when they count (setup, then last reset)."""
    entry = await _setup(hass)
    total = next(
        s for s in hass.states.async_all("sensor") if s.entity_id.endswith("savings_total")
    )
    assert total.attributes["last_reset"] == entry.created_at.isoformat()
    client = await hass_ws_client(hass)
    await client.send_json_auto_id(
        {"type": f"{DOMAIN}/reset", "entry_id": entry.entry_id, "what": "savings"}
    )
    await client.receive_json()
    await hass.async_block_till_done()
    total = hass.states.get(total.entity_id)
    assert total.attributes["last_reset"] > entry.created_at.isoformat()


def test_stored_cost_is_shown_per_kwh_taken_out() -> None:
    """Losses and wear included: 34.6 ct charged at 85 % and 1 ct wear cost 41.7 ct out."""
    tracker = SavingsTracker(grid_pool_kwh=2.0, grid_pool_cost=0.692)
    battery = BatteryParams(4.0, 0.0, 1.0, 1.0, 0.8, 0.85, cycle_cost=0.01)
    check = stored_check(tracker, 2.0, 4.0, battery)
    assert check["id"] == "stored_ok" and check["params"]["cost"] == round(0.346 / 0.85 + 0.01, 4)
    assert stored_check(tracker, 2.0, 4.0)["params"]["cost"] == 0.346  # purchase price only

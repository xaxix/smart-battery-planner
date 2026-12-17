"""Strategy rules: fill up when cheap (three variants) and consumption margin."""

from datetime import UTC, datetime, timedelta

from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.smart_battery_planner.const import DOMAIN
from custom_components.smart_battery_planner.planner import (
    Slot,
    below_average_flags,
    cheapest_hours_flags,
    cheapest_window_flags,
)
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util

from .test_init import OPTIONS, _flat_tibber

START = datetime(2026, 11, 29, 0, 0, tzinfo=UTC)


def _slots(prices):
    return [
        Slot(START + timedelta(hours=h), START + timedelta(hours=h + 1), p, 0.3, 0.0)
        for h, p in enumerate(prices)
    ]


def test_cheapest_hours_per_day() -> None:
    """The x cheapest hours of every day are marked, per day."""
    day1 = [0.30] * 24
    day1[3], day1[4], day1[20] = 0.10, 0.12, 0.11
    day2 = [0.25] * 24
    day2[5] = 0.05
    flags = cheapest_hours_flags(_slots(day1 + day2), 2, lambda t: t.date())
    assert [i for i, f in enumerate(flags) if f] == [3, 20, 24, 29]  # ties: earliest first
    assert sum(flags[:24]) == 2 and sum(flags[24:]) == 2


def test_below_average() -> None:
    """Slots at least x % below the average of the next 24 hours are marked."""
    prices = [0.30] * 24
    prices[2] = 0.20  # clearly below
    prices[5] = 0.27  # only 10 % below
    flags = below_average_flags(_slots(prices), 20)
    assert flags[2] and not flags[5] and sum(flags) == 1


def _prices(now_index):
    """Cheap for one hour now, a one hour peak later, otherwise not worth charging."""

    def price(i):
        if now_index <= i < now_index + 4:
            return 0.10
        if now_index + 12 <= i < now_index + 16:
            return 0.45
        return 0.12

    return price


async def _max_planned_soc(hass: HomeAssistant, extra: dict) -> float:
    now_index = int((dt_util.now() - dt_util.start_of_local_day()).total_seconds() // 900)
    _flat_tibber(hass, _prices(now_index))
    hass.states.async_set("sensor.battery_soc", "10", {"unit_of_measurement": "%"})
    entry = MockConfigEntry(
        domain=DOMAIN, title="Battery", options={**OPTIONS, **extra}, unique_id="x"
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return max(hass.states.get("sensor.battery_action").attributes["forecast"]["s"])


async def test_plan_without_rules_charges_only_what_the_peak_needs(hass: HomeAssistant) -> None:
    """Reference for the rule tests below."""
    assert await _max_planned_soc(hass, {}) < 32


async def test_when_charging_fill_up(hass: HomeAssistant) -> None:
    """'When charging, fill up': the charging block charges as much as it can.

    The cheap hour (partly over already) limits it to roughly 38-47 % at 800 W.
    """
    assert await _max_planned_soc(hass, {"cheap_fill": "when_charging"}) > 35


async def test_cheapest_hours_fill_up(hass: HomeAssistant, freezer) -> None:
    """'Cheapest hours of the day' fills the battery in the cheapest hour.

    At a fixed evening time: the next day's cheapest hour is then within reach too.
    """
    freezer.move_to("2026-12-17T21:00:00+00:00")
    soc = await _max_planned_soc(hass, {"cheap_fill": "cheapest_hours", "cheap_fill_hours": 1})
    assert soc == 100.0


async def test_load_margin_charges_more(hass: HomeAssistant) -> None:
    """A consumption margin makes the plan charge more for the same peak."""
    assert await _max_planned_soc(hass, {"load_margin": 100}) > 40


def test_cheapest_window() -> None:
    """The cheapest contiguous window long enough to fill up is marked."""
    prices = [0.30, 0.20, 0.35, 0.15, 0.16, 0.30, 0.10]
    flags = cheapest_window_flags(_slots(prices), 2)
    assert [i for i, f in enumerate(flags) if f] == [3, 4]
    assert not any(cheapest_window_flags(_slots(prices), 0))


async def test_charge_once_fills_up_and_returns_to_auto(hass: HomeAssistant) -> None:
    """'Charge full once when cheapest' fills up, then the mode goes back to automatic."""
    await _max_planned_soc(hass, {})
    await hass.services.async_call(
        "select",
        "select_option",
        {"entity_id": "select.battery_mode", "option": "charge_once"},
        blocking=True,
    )
    await hass.async_block_till_done()
    assert hass.states.get("select.battery_mode").state == "charge_once"
    assert max(hass.states.get("sensor.battery_action").attributes["forecast"]["s"]) == 100.0

    hass.states.async_set("sensor.battery_soc", "100", {"unit_of_measurement": "%"})
    await hass.async_block_till_done()
    coordinator = hass.config_entries.async_entries(DOMAIN)[0].runtime_data
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert hass.states.get("select.battery_mode").state == "auto"

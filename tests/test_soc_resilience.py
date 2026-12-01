"""Brief state-of-charge outages (cloud devices, restart) do not stop planning."""

from datetime import timedelta
from unittest.mock import patch

from pytest_homeassistant_custom_component.common import MockConfigEntry, async_mock_service

from custom_components.smart_battery_planner.const import DOMAIN
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util

from .test_init import OPTIONS, _flat_tibber


def _cheap_now(now_index):
    return lambda i: 0.10 if i == now_index else 0.45


async def test_stale_soc_keeps_plan_but_blocks_grid_charging(hass: HomeAssistant) -> None:
    now_index = int((dt_util.now() - dt_util.start_of_local_day()).total_seconds() // 900)
    _flat_tibber(hass, _cheap_now(now_index))
    hass.states.async_set("sensor.battery_soc", "20", {"unit_of_measurement": "%"})
    hass.states.async_set("switch.ac_charging", "off")
    async_mock_service(hass, "switch", "turn_on")
    entry = MockConfigEntry(domain=DOMAIN, title="Battery", options=OPTIONS, unique_id="x")
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert hass.states.get("sensor.battery_action").state == "charge"

    # Cloud hiccup: SoC unknown -> plan continues with the last value, charging included
    hass.states.async_set("sensor.battery_soc", "unknown")
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()
    state = hass.states.get("sensor.battery_action")
    assert state.attributes["status"] == "soc_stale"
    assert state.state == "charge"
    assert state.attributes["forecast"] is not None

    # SoC is back -> immediate re-plan (no waiting for the next 5 minute cycle)
    with patch.object(entry.runtime_data, "async_request_refresh") as refresh:
        hass.states.async_set("sensor.battery_soc", "21", {"unit_of_measurement": "%"})
        await hass.async_block_till_done()
    assert refresh.called


async def test_last_soc_survives_restart(hass: HomeAssistant, hass_storage) -> None:
    """After a restart with the SoC still unknown, the stored value (if recent) is used."""
    _flat_tibber(hass, lambda i: 0.30)
    hass.states.async_set("sensor.battery_soc", "unknown")
    entry = MockConfigEntry(domain=DOMAIN, title="Battery", options=OPTIONS, unique_id="x")
    entry.add_to_hass(hass)
    hass_storage[f"{DOMAIN}.{entry.entry_id}"] = {
        "version": 1,
        "key": f"{DOMAIN}.{entry.entry_id}",
        "data": {
            "last_soc": {"v": 0.8, "t": (dt_util.utcnow() - timedelta(minutes=5)).isoformat()}
        },
    }
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    state = hass.states.get("sensor.battery_action")
    assert state.attributes["status"] == "soc_stale"
    assert state.attributes["forecast"]["s"][0] == 80.0
    # The planning SoC sensor carries the value the planner uses, so the card's
    # history line continues while the configured sensor is unknown.
    planning = hass.states.get(state.attributes["forecast"]["soc_entity"])
    assert float(planning.state) == 80.0
    assert planning.attributes["source"] == "stale"


async def test_old_soc_is_not_used(hass: HomeAssistant, hass_storage) -> None:
    """A stored value older than 30 minutes is ignored."""
    _flat_tibber(hass, lambda i: 0.30)
    hass.states.async_set("sensor.battery_soc", "unknown")
    entry = MockConfigEntry(domain=DOMAIN, title="Battery", options=OPTIONS, unique_id="x")
    entry.add_to_hass(hass)
    hass_storage[f"{DOMAIN}.{entry.entry_id}"] = {
        "version": 1,
        "key": f"{DOMAIN}.{entry.entry_id}",
        "data": {"last_soc": {"v": 0.8, "t": (dt_util.utcnow() - timedelta(hours=2)).isoformat()}},
    }
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    state = hass.states.get("sensor.battery_action")
    # No usable value: plan as if empty instead of not planning at all.
    assert state.attributes["status"] == "soc_assumed"
    assert state.attributes["forecast"]["s"][0] == 10.0  # min SoC of OPTIONS
    planning = hass.states.get(state.attributes["forecast"]["soc_entity"])
    assert planning.attributes["source"] == "assumed"


async def test_wake_pulse_after_restart_without_value(hass: HomeAssistant, freezer) -> None:
    """Option on: no state of charge since the start -> short pulse after 10 minutes."""
    _flat_tibber(hass, lambda i: 0.30)
    hass.states.async_set("sensor.battery_soc", "unknown")
    hass.states.async_set("switch.ac_charging", "off")
    calls = async_mock_service(hass, "switch", "turn_on")
    async_mock_service(hass, "switch", "turn_off")
    entry = MockConfigEntry(
        domain=DOMAIN, title="Battery", options={**OPTIONS, "wake_pulse": True}, unique_id="x"
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert not calls
    freezer.tick(timedelta(minutes=11))
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()
    assert len(calls) == 1

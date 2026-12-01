"""Wake-up pulse for batteries that drop off the network when empty."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from custom_components.smart_battery_planner.const import Action
from custom_components.smart_battery_planner.controller import BatteryController
from custom_components.smart_battery_planner.diagnose import wake_check
from custom_components.smart_battery_planner.wake import MAX_ATTEMPTS, WakeMonitor
from homeassistant.core import HomeAssistant

T0 = datetime(2026, 12, 1, 22, tzinfo=UTC)


def test_no_pulse_while_battery_is_not_needed() -> None:
    """Empty and offline overnight with nothing planned: let it sleep."""
    monitor = WakeMonitor()
    for minutes in range(0, 240, 5):
        assert not monitor.update(T0 + timedelta(minutes=minutes), False, 0.02, 0.0, needed=False)


def test_pulse_when_needed_with_limits() -> None:
    monitor = WakeMonitor()
    assert not monitor.update(T0, False, 0.02, 0.0, needed=True)  # wait 10 minutes first
    assert monitor.update(T0 + timedelta(minutes=10), False, 0.02, 0.0, needed=True)
    assert not monitor.update(
        T0 + timedelta(minutes=20), False, 0.02, 0.0, needed=True
    )  # retry gap
    times = [T0 + timedelta(minutes=m) for m in (40, 70, 100, 130)]
    sent = [monitor.update(t, False, 0.02, 0.0, needed=True) for t in times]
    assert sent == [True, True, False, False]
    assert monitor.attempts == MAX_ATTEMPTS and monitor.failed and monitor.result == "failed"
    assert not monitor.update(T0 + timedelta(minutes=140), True, 0.05, 0.0, needed=True)
    assert monitor.result == "woke" and monitor.attempts == 0 and not monitor.failed


def test_no_pulse_when_battery_was_not_empty() -> None:
    """Offline with charge left: rather a cloud outage - a pulse would not help."""
    monitor = WakeMonitor()
    monitor.update(T0, False, 0.6, 0.0, needed=True)
    assert not monitor.update(T0 + timedelta(minutes=15), False, 0.6, 0.0, needed=True)
    assert monitor.update(T0 + timedelta(minutes=20), False, None, 0.0, needed=True)


async def test_controller_pulse_and_end(hass: HomeAssistant) -> None:
    calls = []
    hass.services.async_register("switch", "turn_on", lambda call: calls.append("on"))
    hass.services.async_register("switch", "turn_off", lambda call: calls.append("off"))
    hass.states.async_set("switch.plug", "off")
    controller = BatteryController(hass, {"charge_switch": "switch.plug"})
    assert await controller.async_wake_pulse(20)
    await hass.async_block_till_done()
    assert controller.pulse_active and calls == ["on"]
    hass.states.async_set("switch.plug", "on")
    await controller.async_apply(Action.HOLD)  # the plan does not switch off mid-pulse
    await hass.async_block_till_done()
    assert calls == ["on"]
    await controller.async_end_pulse()
    await hass.async_block_till_done()
    assert calls == ["on", "off"] and not controller.pulse_active
    assert not await controller.async_wake_pulse(20)  # switch reported on: no pulse


def test_wake_diagnosis() -> None:
    assert wake_check(False, True, True, 0, None, None) is None
    assert wake_check(False, True, False, 0, None, None)["id"] == "wake_hint"
    assert wake_check(True, True, False, 3, "failed", T0)["id"] == "wake_failed"
    assert wake_check(True, True, True, 0, "woke", T0)["level"] == "ok"

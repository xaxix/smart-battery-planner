"""Charge power that cannot be set (device offline): plan with the measured rate."""

from types import SimpleNamespace

from custom_components.smart_battery_planner import diagnose
from custom_components.smart_battery_planner.const import (
    CONF_BATTERY_AC_CHARGE_POWER,
    CONF_CHARGE_POWER_NUMBER,
    CONF_MAX_CHARGE_W,
    Action,
)
from custom_components.smart_battery_planner.coordinator import SmartBatteryCoordinator
from homeassistant.core import HomeAssistant

C = SmartBatteryCoordinator
OPTIONS = {
    CONF_CHARGE_POWER_NUMBER: "number.ac_power",
    CONF_BATTERY_AC_CHARGE_POWER: ["sensor.plug_power"],
    CONF_MAX_CHARGE_W: 2400,
}


def _coordinator(hass: HomeAssistant, action=Action.CHARGE, options=OPTIONS) -> SimpleNamespace:
    c = SimpleNamespace(hass=hass, options=options, charge_limit_kw=None, limiter=None)
    c.controller = SimpleNamespace(last_action=action)
    c._float_state = lambda e: C._float_state(c, e)
    c._sum_states = lambda e: C._sum_states(c, e)
    c.battery_power_w = lambda: C.battery_power_w(c)
    c._with_battery = lambda key, sign: C._with_battery(c, key, sign)
    c.charging_w = lambda: C.charging_w(c)
    return c


def _observe(c: SimpleNamespace) -> None:
    c.charge_power_unavailable = C.charge_power_unavailable.fget(c)
    C._observe_charge_rate(c)


async def test_measured_rate_while_the_setting_is_unavailable(hass: HomeAssistant) -> None:
    """Offline device: the plug's 205 W become the charge limit until it is back."""
    hass.states.async_set("number.ac_power", "unavailable")
    hass.states.async_set("sensor.plug_power", "205.2", {"unit_of_measurement": "W"})
    c = _coordinator(hass)
    _observe(c)
    assert c.charge_limit_kw == 0.205
    assert C._max_charge_kw(c) == 0.205
    # Not charging: the last measured rate is kept for planning.
    c.controller.last_action = Action.HOLD
    hass.states.async_set("sensor.plug_power", "0", {"unit_of_measurement": "W"})
    _observe(c)
    assert c.charge_limit_kw == 0.205
    # Charging, but the plug sees standby only: no new measurement.
    c.controller.last_action = Action.CHARGE
    hass.states.async_set("sensor.plug_power", "3", {"unit_of_measurement": "W"})
    _observe(c)
    assert c.charge_limit_kw == 0.205
    # Back online: the configured power counts again.
    hass.states.async_set("number.ac_power", "2400")
    _observe(c)
    assert c.charge_limit_kw is None and C._max_charge_kw(c) == 2.4


async def test_no_setting_configured(hass: HomeAssistant) -> None:
    """Without a power setting there is nothing that could be offline."""
    c = _coordinator(hass, options={CONF_MAX_CHARGE_W: 800})
    assert not C.charge_power_unavailable.fget(c)
    _observe(c)
    assert c.charge_limit_kw is None and C._max_charge_kw(c) == 0.8


async def test_charge_power_check(hass: HomeAssistant) -> None:
    """The diagnosis warns and tells the measured rate."""
    c = SimpleNamespace(options=OPTIONS, charge_power_unavailable=False, charge_limit_kw=None)
    assert diagnose.charge_power_check(c) is None
    c.charge_power_unavailable = True
    check = diagnose.charge_power_check(c)
    assert check is not None and (check["id"], check["level"]) == (
        "charge_power_unavailable",
        "warn",
    )
    c.charge_limit_kw = 0.205
    check = diagnose.charge_power_check(c)
    assert check is not None and check["id"] == "charge_power_measured"
    assert check["params"] == {"entity": "number.ac_power", "measured": 205}

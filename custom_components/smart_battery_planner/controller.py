"""Apply planned actions to the battery through generic entities.

Works with any switch / input_boolean / number / input_number entities, so it
is independent of the battery brand. Writes are only issued when the target
differs from the current state and are rate limited, which protects cloud
APIs (e.g. EcoFlow) from being flooded.
"""

from __future__ import annotations

from datetime import datetime
import logging
import time
from typing import Any

from homeassistant.const import STATE_OFF, STATE_ON, STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.util import dt as dt_util

from .const import (
    CONF_BATTERY_POWER,
    CONF_CHARGE_POWER_NUMBER,
    CONF_CHARGE_SWITCH,
    CONF_DISCHARGE_FIXED_W,
    CONF_DISCHARGE_MODE,
    CONF_DISCHARGE_POWER_NUMBER,
    CONF_DISCHARGE_SWITCH,
    CONF_LAYOUT,
    CONF_MAX_CHARGE_W,
    CONF_MAX_DISCHARGE_W,
    CONF_MODE_SELECT,
    CONF_REGULATION_INTERVAL,
    CONF_SELECT_CHARGE,
    CONF_SELECT_DISCHARGE,
    CONF_SELECT_FEED_IN,
    CONF_SELECT_HOLD,
    DEFAULT_DISCHARGE_FIXED_W,
    DEFAULT_REGULATION_INTERVAL,
    Action,
    DischargeMode,
    Layout,
)
from .grid_limit import Wanted

_LOGGER = logging.getLogger(__name__)

REGULATION_DEADBAND_W = 20
REGULATION_IMPORT_BIAS_W = 10  # aim for a tiny grid import instead of export
MAX_RESPECTED_STEP = 10  # coarser number steps are treated as UI hints (see _async_number)
# An entity whose value is "unknown" is there, its integration just has no value yet (cloud
# devices report a setting only when it changes, e.g. after a restart). Writing the target is
# the only way out; it is retried at this interval at most.
UNKNOWN_RETRY_S = 300


def limits_battery_only(options: dict[str, Any]) -> bool:
    """The discharge power of a hybrid inverter limits the battery, PV reaches the house anyway.

    Elsewhere (e.g. a micro inverter behind a power station) it limits everything the
    inverter supplies, PV included. Settings from before 2.0 often do not name the
    installation; the battery power is only entered for hybrid inverters.
    """
    layout = options.get(CONF_LAYOUT) or Layout.OTHER
    if layout == Layout.HYBRID:
        return True
    return layout == Layout.OTHER and bool(options.get(CONF_BATTERY_POWER))


class BatteryController:
    """Translate an action into entity states."""

    def __init__(self, hass: HomeAssistant, options: dict[str, Any]) -> None:
        """Initialize."""
        self.hass = hass
        self.charge_switch: str | None = options.get(CONF_CHARGE_SWITCH)
        self.charge_number: str | None = options.get(CONF_CHARGE_POWER_NUMBER)
        self.discharge_switch: str | None = options.get(CONF_DISCHARGE_SWITCH)
        self.discharge_number: str | None = options.get(CONF_DISCHARGE_POWER_NUMBER)
        self.discharge_mode = options.get(CONF_DISCHARGE_MODE, DischargeMode.FIXED)
        self.battery_only = limits_battery_only(options)
        self.fixed_w = float(options.get(CONF_DISCHARGE_FIXED_W, DEFAULT_DISCHARGE_FIXED_W))
        self.max_charge_w = float(options.get(CONF_MAX_CHARGE_W, 0))
        self.max_discharge_w = float(options.get(CONF_MAX_DISCHARGE_W, 0))
        self.interval = float(options.get(CONF_REGULATION_INTERVAL, DEFAULT_REGULATION_INTERVAL))
        self.mode_select: str | None = options.get(CONF_MODE_SELECT)
        self.select_options: dict[Action, str | None] = {
            Action.CHARGE: options.get(CONF_SELECT_CHARGE),
            Action.HOLD: options.get(CONF_SELECT_HOLD),
            Action.DISCHARGE: options.get(CONF_SELECT_DISCHARGE),
            Action.FEED_IN: options.get(CONF_SELECT_FEED_IN) or options.get(CONF_SELECT_DISCHARGE),
        }
        self.last_action: Action | None = None
        self.charge_cap_w: float | None = None  # limit of the grid import (see grid_limit)
        self._pulse_until: float | None = None
        self._last_pv: float | None = None
        self._last_write: dict[str, float] = {}
        # Entities whose commands fail, with the time of the first failure in a row.
        self.failing: dict[str, datetime] = {}

    @property
    def has_controls(self) -> bool:
        """Return True if at least one control entity is configured."""
        return any(
            (
                self.charge_switch,
                self.charge_number,
                self.discharge_switch,
                self.discharge_number,
                self.mode_select,
            )
        )

    @property
    def follows_grid(self) -> bool:
        """Return True if discharge power follows the grid meter."""
        return self.discharge_mode == DischargeMode.FOLLOW_GRID and bool(self.discharge_number)

    @property
    def limits_output(self) -> bool:
        """The output can be set in watts, so the battery can leave out a charging car."""
        return bool(self.discharge_number)

    @property
    def controlled_entities(self) -> list[str]:
        """All configured control entities."""
        return [
            e
            for e in (
                self.charge_switch,
                self.charge_number,
                self.discharge_switch,
                self.discharge_number,
                self.mode_select,
            )
            if e
        ]

    async def async_apply(
        self,
        action: Action,
        grid_power_w: float | None = None,
        pv_production_w: float | None = None,
        force: bool = False,
        limited: bool = False,
    ) -> None:
        """Bring the battery into the state required for ``action``.

        ``limited``: a car charges that the battery must not supply. The grid power
        comes without it; a fixed output is then capped at what the house needs.

        ``force``: write even within the rate limit (e.g. a device that is back online).
        """
        changed = force or action != self.last_action
        self.last_action = action
        if pv_production_w is not None:
            self._last_pv = pv_production_w
        charging = action is Action.CHARGE
        feed_in = action is Action.FEED_IN
        discharging = action is Action.DISCHARGE or feed_in

        if charging or not self.pulse_active:
            await self._async_switch(self.charge_switch, charging, changed)
        if self.charge_number:
            await self._async_number(self.charge_number, self._charge_power(charging), changed)
        await self._async_switch(self.discharge_switch, discharging, changed)
        if option := self.select_options.get(action):
            await self._async_select(option, changed)
        else:
            await self._async_leave_charge_mode()
        if self.discharge_number:
            if feed_in:
                target = self._feed_in_target(pv_production_w)
            elif action is Action.HOLD:
                target = self._hold_target(grid_power_w)
            elif not discharging:
                target = 0.0
            elif self.follows_grid:
                target = self._regulated_target(grid_power_w)
            else:
                target = self._fixed_target(grid_power_w if limited else None)
            await self._async_number(self.discharge_number, target, changed)

    @property
    def keeps_charge_power(self) -> bool:
        """A switch starts and stops charging: the power setting stays at its maximum.

        The device keeps that value even when it goes offline - then it still charges
        at full power when the switch turns on, not at a minimum left from "off".
        """
        return bool(self.charge_switch and self.charge_number and self.max_charge_w > 0)

    def charge_ability(self) -> Wanted:
        """Full charging power and whether it can be set lower right now."""
        state = self.hass.states.get(self.charge_number) if self.charge_number else None
        usable = state is not None and state.state != STATE_UNAVAILABLE
        minimum = float(state.attributes.get("min", 0)) if state is not None else 0.0
        return Wanted(self.max_charge_w, usable, minimum)

    def _charge_power(self, charging: bool) -> float:
        """Target of the charge power setting."""
        if charging and self.charge_cap_w is not None:
            return min(self.max_charge_w, self.charge_cap_w)
        if charging or self.keeps_charge_power:
            return self.max_charge_w
        return 0.0  # the setting alone starts and stops charging

    async def async_regulate(self, grid_power_w: float) -> None:
        """Adjust the discharge power to the current grid exchange (zero export)."""
        if not self.follows_grid or not self.discharge_number:
            return
        if self.last_action is Action.DISCHARGE:
            target = self._regulated_target(grid_power_w)
        elif self.last_action is Action.HOLD and self._last_pv is not None:
            target = self._hold_target(grid_power_w)
        else:
            return
        await self._async_number(self.discharge_number, target, False)

    async def async_regulate_feed_in(self, pv_production_w: float) -> None:
        """Follow the PV production while feeding in or holding (battery not drained)."""
        self._last_pv = pv_production_w
        if not self.discharge_number:
            return
        if self.last_action is Action.FEED_IN:
            target = self._feed_in_target(pv_production_w)
        elif self.last_action is Action.HOLD:
            target = self._hold_target(None)
        else:
            return
        await self._async_number(self.discharge_number, target, False)

    def _hold_target(self, grid_power_w: float | None) -> float:
        """While holding, pass PV through to the house - never more than PV produces.

        Without a PV production sensor the output is 0 (battery fully held), and also if
        the setting limits the battery only: the battery would supply that power on top.
        """
        if self.battery_only or self._last_pv is None:
            return 0.0
        demand = self._regulated_target(grid_power_w) if self.follows_grid else self.fixed_w
        return max(0.0, min(self._last_pv, demand))

    def _fixed_target(self, grid_power_w: float | None) -> float:
        """The fixed output, at most the demand if a grid power is given."""
        if grid_power_w is None:
            return self.fixed_w
        demand = (self._number_value(self.discharge_number) or 0.0) + grid_power_w
        return max(0.0, min(self.fixed_w, demand))

    def _feed_in_target(self, pv_production_w: float | None) -> float:
        """Output = PV production (capped), so PV passes through and the battery is not drained."""
        if self.battery_only or pv_production_w is None:
            return 0.0
        target = max(0.0, pv_production_w)
        return min(self.max_discharge_w, target) if self.max_discharge_w else target

    @property
    def pulse_active(self) -> bool:
        """A wake-up pulse holds the charge switch on right now."""
        return self._pulse_until is not None and time.monotonic() < self._pulse_until

    async def async_wake_pulse(self, seconds: float) -> bool:
        """Switch grid charging on for a moment (wakes some batteries); True if sent."""
        entity_id = self.charge_switch
        state = self.hass.states.get(entity_id) if entity_id else None
        if entity_id is None or state is None or state.state != STATE_OFF:
            return False  # already on (charging) or switch not reachable
        self._pulse_until = time.monotonic() + seconds
        await self._async_call(
            entity_id, entity_id.split(".", 1)[0], "turn_on", {"entity_id": entity_id}
        )
        return True

    async def async_end_pulse(self) -> None:
        """Back to what the plan wants after the pulse."""
        self._pulse_until = None
        if self.last_action is not Action.CHARGE:
            await self._async_switch(self.charge_switch, False, True)

    async def async_release(self) -> None:
        """Leave the battery in a safe state (no grid charging) on unload."""
        await self._async_switch(self.charge_switch, False, True)
        if self.charge_number and not self.keeps_charge_power:
            await self._async_number(self.charge_number, 0, True)
        await self._async_leave_charge_mode()
        self.last_action = None

    async def _async_leave_charge_mode(self) -> None:
        """Without an option for the action, at least grid charging must not go on."""
        charge_option = self.select_options.get(Action.CHARGE)
        state = self.hass.states.get(self.mode_select) if self.mode_select else None
        if state is None or not charge_option or state.state != charge_option:
            return
        normal = self.select_options.get(Action.DISCHARGE) or self.select_options.get(Action.HOLD)
        await self._async_select(normal, True)

    def _regulated_target(self, grid_power_w: float | None) -> float:
        current = self._number_value(self.discharge_number) or 0.0
        if grid_power_w is None:
            return current or self.fixed_w
        target = current + grid_power_w - REGULATION_IMPORT_BIAS_W
        if abs(target - current) < REGULATION_DEADBAND_W:
            target = current
        return max(0.0, min(self.max_discharge_w or target, target))

    def _number_value(self, entity_id: str | None) -> float | None:
        if not entity_id or (state := self.hass.states.get(entity_id)) is None:
            return None
        try:
            return float(state.state)
        except ValueError:
            return None

    def _rate_limited(self, entity_id: str, force: bool, unknown: bool = False) -> bool:
        last = self._last_write.get(entity_id)
        if unknown:
            return last is not None and time.monotonic() - last < UNKNOWN_RETRY_S
        if force:
            return False
        return last is not None and time.monotonic() - last < self.interval

    async def _async_switch(self, entity_id: str | None, on: bool, force: bool) -> None:
        if not entity_id or (state := self.hass.states.get(entity_id)) is None:
            return
        if state.state == STATE_UNAVAILABLE:
            return
        unknown = state.state == STATE_UNKNOWN
        if not unknown and (state.state == STATE_ON) == on:
            return
        if self._rate_limited(entity_id, force, unknown):
            return
        domain = entity_id.split(".", 1)[0]
        await self._async_call(
            entity_id, domain, "turn_on" if on else "turn_off", {"entity_id": entity_id}
        )

    async def _async_select(self, option: str | None, force: bool) -> None:
        if not self.mode_select or not option:
            return
        state = self.hass.states.get(self.mode_select)
        if state is None or state.state == STATE_UNAVAILABLE:
            return
        if state.state == option or option not in state.attributes.get("options", []):
            return
        if self._rate_limited(self.mode_select, force, state.state == STATE_UNKNOWN):
            return
        domain = self.mode_select.split(".", 1)[0]
        await self._async_call(
            self.mode_select,
            domain,
            "select_option",
            {"entity_id": self.mode_select, "option": option},
        )

    async def _async_number(self, entity_id: str, value: float, force: bool) -> None:
        state = self.hass.states.get(entity_id)
        if state is None or state.state == STATE_UNAVAILABLE:
            return
        attrs = state.attributes
        minimum = float(attrs.get("min", 0))
        maximum = float(attrs.get("max", value if value > 0 else 0))
        step = float(attrs.get("step", 1) or 1)
        if step > MAX_RESPECTED_STEP:
            # A coarse step (e.g. 100 W on EcoFlow) is a slider hint; the devices accept
            # any value. Rounding to it would turn 45 W of PV pass-through into 0 W.
            step = 1.0
        target = max(minimum, min(maximum, value))
        target = round(round(target / step) * step, 6)
        current = self._number_value(entity_id)
        if current is not None and abs(current - target) < max(step / 2, 0.5):
            return
        if self._rate_limited(entity_id, force, state.state == STATE_UNKNOWN):
            return
        domain = entity_id.split(".", 1)[0]
        await self._async_call(
            entity_id, domain, "set_value", {"entity_id": entity_id, "value": target}
        )

    async def _async_call(
        self, entity_id: str, domain: str, service: str, data: dict[str, Any]
    ) -> None:
        self._last_write[entity_id] = time.monotonic()
        try:
            await self.hass.services.async_call(domain, service, data, blocking=True)
        except HomeAssistantError as err:
            if entity_id not in self.failing:
                _LOGGER.warning("Could not control %s: %s", entity_id, err)
                self.failing[entity_id] = dt_util.utcnow()
            return
        if entity_id in self.failing:
            _LOGGER.info("Control of %s works again", entity_id)
            del self.failing[entity_id]

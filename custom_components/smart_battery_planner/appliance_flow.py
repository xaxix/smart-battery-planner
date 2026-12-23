"""Add an appliance (config subentry): pick the device, check what was recognized."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigSubentryFlow, SubentryFlowResult
from homeassistant.const import CONF_NAME, PERCENTAGE, UnitOfEnergy, UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import section
from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.helpers.selector import (
    DeviceSelector,
    EntitySelector,
    EntitySelectorConfig,
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TextSelector,
)

from .appliance_profiles import PROFILES
from .const import (
    CONF_APPLIANCE_DEVICE,
    CONF_APPLIANCE_ENERGY,
    CONF_APPLIANCE_FOLLOW_UP,
    CONF_APPLIANCE_KWH,
    CONF_APPLIANCE_MINUTES,
    CONF_APPLIANCE_PROGRAM,
    CONF_APPLIANCE_REMAINING,
    CONF_APPLIANCE_STATUS,
    DEFAULT_APPLIANCE_KWH,
    DEFAULT_APPLIANCE_MINUTES,
    SUBENTRY_APPLIANCE,
)

SENSORS_SECTION = "sensors"
SENSOR_KEYS = (
    CONF_APPLIANCE_STATUS,
    CONF_APPLIANCE_PROGRAM,
    CONF_APPLIANCE_ENERGY,
    CONF_APPLIANCE_REMAINING,
)
ENERGY_UNITS = frozenset(
    {UnitOfEnergy.WATT_HOUR, UnitOfEnergy.KILO_WATT_HOUR, UnitOfEnergy.MEGA_WATT_HOUR}
)


def _number(minimum: float, maximum: float, step: float, unit: str) -> NumberSelector:
    return NumberSelector(
        NumberSelectorConfig(
            min=minimum,
            max=maximum,
            step=step,
            unit_of_measurement=unit,
            mode=NumberSelectorMode.BOX,
        )
    )


def device_schema() -> vol.Schema:
    """First step: which appliance."""
    return vol.Schema({vol.Required(CONF_APPLIANCE_DEVICE): DeviceSelector()})


def details_schema(
    *, show_sensors: bool = False, others: Mapping[str, str] | None = None
) -> vol.Schema:
    """Second step: name, values for the first run and the recognized entities.

    ``others``: names of the other appliances by id; one of them may run next.

    The section has no default - the frontend would use it as initial data and
    ignore the suggested values inside.
    """
    sensors = vol.Schema(
        {
            vol.Optional(CONF_APPLIANCE_STATUS): EntitySelector(
                EntitySelectorConfig(domain=["sensor", "binary_sensor"])
            ),
            vol.Optional(CONF_APPLIANCE_PROGRAM): EntitySelector(
                EntitySelectorConfig(domain=["sensor", "select"])
            ),
            vol.Optional(CONF_APPLIANCE_ENERGY): EntitySelector(
                EntitySelectorConfig(domain="sensor", device_class="energy")
            ),
            vol.Optional(CONF_APPLIANCE_REMAINING): EntitySelector(
                EntitySelectorConfig(domain="sensor", device_class=["duration", "timestamp"])
            ),
        }
    )
    follow_up = SelectSelector(
        SelectSelectorConfig(
            options=[SelectOptionDict(value=k, label=v) for k, v in (others or {}).items()],
            mode=SelectSelectorMode.DROPDOWN,
        )
    )
    optional: dict[vol.Marker, SelectSelector] = (
        {vol.Optional(CONF_APPLIANCE_FOLLOW_UP): follow_up} if others else {}
    )
    return vol.Schema(
        {
            vol.Required(CONF_NAME): TextSelector(),
            vol.Required(CONF_APPLIANCE_KWH, default=DEFAULT_APPLIANCE_KWH): _number(
                0.05, 15, 0.05, UnitOfEnergy.KILO_WATT_HOUR
            ),
            vol.Required(CONF_APPLIANCE_MINUTES, default=DEFAULT_APPLIANCE_MINUTES): _number(
                5, 720, 5, UnitOfTime.MINUTES
            ),
            **optional,
            vol.Optional(SENSORS_SECTION): section(sensors, {"collapsed": not show_sensors}),
        }
    )


def detect_entities(hass: HomeAssistant, device_id: str) -> dict[str, str]:
    """Entities of the device for status, program, energy and remaining time."""
    entries = [
        entry
        for entry in er.async_entries_for_device(er.async_get(hass), device_id)
        if entry.disabled_by is None
    ]
    found: dict[str, str] = {}
    for entry in entries:
        if (profile := PROFILES.get(entry.platform)) is None:
            continue
        for key, names in (
            (CONF_APPLIANCE_STATUS, profile.status),
            (CONF_APPLIANCE_PROGRAM, profile.program),
            (CONF_APPLIANCE_ENERGY, profile.energy),
            (CONF_APPLIANCE_REMAINING, profile.remaining),
        ):
            if entry.translation_key in names:
                found.setdefault(key, entry.entity_id)
    if CONF_APPLIANCE_ENERGY not in found:
        # E.g. the energy meter of a smart plug the appliance is connected to.
        meters = [
            entry.entity_id
            for entry in entries
            if entry.domain == "sensor"
            and (entry.device_class or entry.original_device_class) == "energy"
            and entry.unit_of_measurement != PERCENTAGE
        ]
        if len(meters) == 1:
            found[CONF_APPLIANCE_ENERGY] = meters[0]
    return found


def validate(hass: HomeAssistant, data: Mapping[str, Any]) -> dict[str, str]:
    """The energy entity must count energy."""
    entity_id = data.get(CONF_APPLIANCE_ENERGY)
    state = hass.states.get(entity_id) if entity_id else None
    unit = state.attributes.get("unit_of_measurement") if state else None
    # Attached to the form: the field may be inside the collapsed section.
    return {"base": "unit_energy"} if unit and unit not in ENERGY_UNITS else {}


class ApplianceFlow(ConfigSubentryFlow):
    """Add or change an appliance."""

    def __init__(self) -> None:
        """Initialize."""
        self._data: dict[str, Any] = {}

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> SubentryFlowResult:
        """Which appliance? Its entities are looked up."""
        if user_input is None:
            return self.async_show_form(step_id="user", data_schema=device_schema())
        device_id = user_input[CONF_APPLIANCE_DEVICE]
        for subentry in self._get_entry().subentries.values():
            if (
                subentry.subentry_type == SUBENTRY_APPLIANCE
                and subentry.data.get(CONF_APPLIANCE_DEVICE) == device_id
            ):
                return self.async_abort(reason="already_configured")
        device = dr.async_get(self.hass).async_get(device_id)
        name = (device.name_by_user or device.name) if device else None
        self._data = {
            CONF_APPLIANCE_DEVICE: device_id,
            CONF_NAME: name or "",
            **detect_entities(self.hass, device_id),
        }
        return await self.async_step_details()

    async def async_step_details(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """Name, values for the first run, recognized entities."""
        errors: dict[str, str] = {}
        if user_input is not None:
            errors = self._take(user_input)
            if not errors:
                title = self._data.pop(CONF_NAME)
                return self.async_create_entry(title=title, data=self._data)
        return self._details_form("details", errors)

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """Change the values of an appliance."""
        subentry = self._get_reconfigure_subentry()
        if not self._data:
            self._data = {**subentry.data, CONF_NAME: subentry.title}
        errors: dict[str, str] = {}
        if user_input is not None:
            errors = self._take(user_input)
            if not errors:
                title = self._data.pop(CONF_NAME)
                return self.async_update_and_abort(
                    self._get_entry(), subentry, title=title, data=self._data
                )
        return self._details_form("reconfigure", errors)

    def _others(self) -> dict[str, str]:
        """Names of the other appliances of this entry."""
        own = self._data.get(CONF_APPLIANCE_DEVICE)
        return {
            subentry.subentry_id: subentry.title
            for subentry in self._get_entry().subentries.values()
            if subentry.subentry_type == SUBENTRY_APPLIANCE
            and subentry.data.get(CONF_APPLIANCE_DEVICE) != own
        }

    def _take(self, user_input: dict[str, Any]) -> dict[str, str]:
        """Merge the form into the data; a section that was not sent keeps its values."""
        values = dict(user_input)
        self._data.pop(CONF_APPLIANCE_FOLLOW_UP, None)  # an emptied field is not sent
        sensors = values.pop(SENSORS_SECTION, None)
        if sensors is not None:
            for key in SENSOR_KEYS:
                self._data.pop(key, None)
            values |= {key: value for key, value in sensors.items() if value}
        self._data |= values
        return validate(self.hass, self._data)

    def _details_form(self, step_id: str, errors: dict[str, str]) -> SubentryFlowResult:
        # Open when something is left to choose, e.g. the smart plug of an appliance
        # that does not report its energy itself.
        complete = {CONF_APPLIANCE_STATUS, CONF_APPLIANCE_ENERGY} <= self._data.keys()
        others = self._others()
        if self._data.get(CONF_APPLIANCE_FOLLOW_UP) not in others:
            self._data.pop(CONF_APPLIANCE_FOLLOW_UP, None)  # has been removed
        schema = details_schema(show_sensors=bool(errors) or not complete, others=others)
        suggested = {
            CONF_APPLIANCE_KWH: DEFAULT_APPLIANCE_KWH,
            CONF_APPLIANCE_MINUTES: DEFAULT_APPLIANCE_MINUTES,
            **{key: value for key, value in self._data.items() if key not in SENSOR_KEYS},
            SENSORS_SECTION: {k: v for k, v in self._data.items() if k in SENSOR_KEYS},
        }
        return self.async_show_form(
            step_id=step_id,
            data_schema=self.add_suggested_values_to_schema(schema, suggested),
            errors=errors,
        )

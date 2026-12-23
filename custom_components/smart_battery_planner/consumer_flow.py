"""Add a large consumer (config subentry): kind and device, then its sensors."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import SOURCE_RECONFIGURE, ConfigSubentryFlow, SubentryFlowResult
from homeassistant.const import CONF_NAME, UnitOfPower
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.helpers.selector import (
    BooleanSelector,
    DeviceSelector,
    EntitySelector,
    EntitySelectorConfig,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TextSelector,
)

from .const import (
    CONF_BATTERY_AC_CHARGE_POWER,
    CONF_BATTERY_POWER,
    CONF_CONSUMER_DEVICE,
    CONF_CONSUMER_KIND,
    CONF_CONSUMER_OUTDOOR,
    CONF_CONSUMER_PLAN_END,
    CONF_CONSUMER_PLAN_START,
    CONF_CONSUMER_POWER,
    CONF_CONSUMER_PROTECT,
    CONF_CONSUMER_REMAINING,
    CONF_CONSUMER_WEATHER,
    CONF_GRID_EXPORT_POWER,
    CONF_GRID_POWER,
    CONF_PV_POWER,
    CONF_PV_PRODUCTION,
    SUBENTRY_CONSUMER,
    ConsumerKind,
)
from .consumers import EVCC_DOMAIN

POWER_UNITS = frozenset({UnitOfPower.WATT, UnitOfPower.KILO_WATT})
# Sensors of the system itself: none of them can be the consumer.
SYSTEM_POWERS = (
    CONF_GRID_POWER,
    CONF_GRID_EXPORT_POWER,
    CONF_PV_POWER,
    CONF_PV_PRODUCTION,
    CONF_BATTERY_AC_CHARGE_POWER,
    CONF_BATTERY_POWER,
)
# Loadpoint entities of ha-evcc by translation key.
EVCC_KEYS = {
    "chargepower": CONF_CONSUMER_POWER,
    "planprojectedstart": CONF_CONSUMER_PLAN_START,
    "planprojectedend": CONF_CONSUMER_PLAN_END,
    "chargeremainingenergy": CONF_CONSUMER_REMAINING,
}


def _sensor(device_class: str) -> EntitySelector:
    return EntitySelector(EntitySelectorConfig(domain="sensor", device_class=device_class))


def kind_schema() -> vol.Schema:
    """First step: what it is, and its device."""
    return vol.Schema(
        {
            vol.Required(CONF_CONSUMER_KIND): SelectSelector(
                SelectSelectorConfig(
                    options=[kind.value for kind in ConsumerKind],
                    translation_key="consumer_kind",
                    mode=SelectSelectorMode.LIST,
                )
            ),
            vol.Optional(CONF_CONSUMER_DEVICE): DeviceSelector(),
        }
    )


def details_schema(kind: ConsumerKind) -> vol.Schema:
    """Second step: only the fields this kind needs."""
    fields: dict[vol.Marker, Any] = {
        vol.Required(CONF_NAME): TextSelector(),
        vol.Required(CONF_CONSUMER_POWER): _sensor("power"),
    }
    if kind is ConsumerKind.HEAT_PUMP:
        fields |= {
            vol.Optional(CONF_CONSUMER_WEATHER): EntitySelector(
                EntitySelectorConfig(domain="weather")
            ),
            vol.Optional(CONF_CONSUMER_OUTDOOR): _sensor("temperature"),
        }
    if kind is ConsumerKind.WALLBOX:
        fields |= {
            vol.Required(CONF_CONSUMER_PROTECT, default=True): BooleanSelector(),
            vol.Optional(CONF_CONSUMER_PLAN_START): _sensor("timestamp"),
            vol.Optional(CONF_CONSUMER_PLAN_END): _sensor("timestamp"),
            vol.Optional(CONF_CONSUMER_REMAINING): _sensor("energy"),
        }
    return vol.Schema(fields)


def detect_entities(
    hass: HomeAssistant, kind: ConsumerKind, device_id: str | None
) -> dict[str, str]:
    """The power sensor of the device, the charging plan of evcc and the weather service."""
    found: dict[str, str] = {}
    weather = sorted(hass.states.async_entity_ids("weather"))
    if kind is ConsumerKind.HEAT_PUMP and weather:
        found[CONF_CONSUMER_WEATHER] = weather[0]
    if device_id is None:
        return found
    sensors = [
        entry
        for entry in er.async_entries_for_device(er.async_get(hass), device_id)
        if entry.domain == "sensor" and entry.disabled_by is None
    ]
    if kind is ConsumerKind.WALLBOX:
        found |= _evcc_entities(sensors)
    powers = [
        entry.entity_id
        for entry in sensors
        if (entry.device_class or entry.original_device_class) == "power"
    ]
    if len(powers) == 1:
        found.setdefault(CONF_CONSUMER_POWER, powers[0])
    return found


def _evcc_entities(sensors: list[er.RegistryEntry]) -> dict[str, str]:
    """Sensors of a loadpoint of ha-evcc."""
    return {
        key: entry.entity_id
        for entry in sensors
        if entry.platform == EVCC_DOMAIN
        and (key := EVCC_KEYS.get(entry.translation_key or "")) is not None
    }


def validate(
    hass: HomeAssistant, data: Mapping[str, Any], options: Mapping[str, Any], others: set[str]
) -> dict[str, str]:
    """The sensor measures this consumer only, and a plan has a start and an end."""
    power = data[CONF_CONSUMER_POWER]
    state = hass.states.get(power)
    unit = state.attributes.get("unit_of_measurement") if state else None
    if unit and unit not in POWER_UNITS:
        return {CONF_CONSUMER_POWER: "unit_power"}
    system: set[str] = set()
    for key in SYSTEM_POWERS:
        value = options.get(key) or []
        system |= {value} if isinstance(value, str) else set(value)
    if power in system | others:
        return {CONF_CONSUMER_POWER: "sensor_in_use"}
    if bool(data.get(CONF_CONSUMER_PLAN_START)) != bool(data.get(CONF_CONSUMER_PLAN_END)):
        return {"base": "plan_incomplete"}
    return {}


class ConsumerFlow(ConfigSubentryFlow):
    """Add or change a large consumer."""

    def __init__(self) -> None:
        """Initialize."""
        self._data: dict[str, Any] = {}

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> SubentryFlowResult:
        """What is it? The sensors of its device are looked up."""
        if user_input is None:
            return self.async_show_form(step_id="user", data_schema=kind_schema())
        kind = ConsumerKind(user_input[CONF_CONSUMER_KIND])
        device_id = user_input.get(CONF_CONSUMER_DEVICE)
        device = dr.async_get(self.hass).async_get(device_id) if device_id else None
        name = (device.name_by_user or device.name) if device else None
        self._data = {
            **user_input,
            **({CONF_NAME: name} if name else {}),
            **detect_entities(self.hass, kind, device_id),
        }
        return await self._async_details(None)

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """Change the sensors of a consumer."""
        subentry = self._get_reconfigure_subentry()
        self._data = {**subentry.data, CONF_NAME: subentry.title}
        return await self._async_details(None)

    async def async_step_heat_pump(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """Sensors of a heat pump."""
        return await self._async_details(user_input)

    async def async_step_wallbox(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """Sensors of a wallbox."""
        return await self._async_details(user_input)

    async def async_step_other(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """Sensor of any other consumer."""
        return await self._async_details(user_input)

    async def _async_details(self, user_input: dict[str, Any] | None) -> SubentryFlowResult:
        kind = ConsumerKind(self._data[CONF_CONSUMER_KIND])
        errors: dict[str, str] = {}
        if user_input is not None:
            # An emptied field is not sent, so nothing else of the old values is kept.
            fixed = {CONF_CONSUMER_KIND, CONF_CONSUMER_DEVICE}
            self._data = {k: v for k, v in self._data.items() if k in fixed} | user_input
            errors = validate(self.hass, self._data, self._get_entry().options, self._others())
            if not errors:
                return self._finish()
        return self.async_show_form(
            step_id=kind.value,
            data_schema=self.add_suggested_values_to_schema(details_schema(kind), self._data),
            errors=errors,
            last_step=True,
        )

    def _others(self) -> set[str]:
        """Power sensors of the other consumers."""
        own = (
            self._get_reconfigure_subentry().subentry_id
            if self.source == SOURCE_RECONFIGURE
            else None
        )
        return {
            subentry.data[CONF_CONSUMER_POWER]
            for key, subentry in self._get_entry().subentries.items()
            if subentry.subentry_type == SUBENTRY_CONSUMER and key != own
        }

    def _finish(self) -> SubentryFlowResult:
        title = self._data.pop(CONF_NAME)
        if self.source == SOURCE_RECONFIGURE:
            return self.async_update_and_abort(
                self._get_entry(), self._get_reconfigure_subentry(), title=title, data=self._data
            )
        return self.async_create_entry(title=title, data=self._data)

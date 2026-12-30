"""Add or change battery, inverter, PV system and grid meter (config subentries)."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import SOURCE_RECONFIGURE, ConfigSubentryFlow, SubentryFlowResult
from homeassistant.const import CONF_NAME
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.selector import DeviceSelector

from . import schemas, system_form as form
from .const import (
    CONF_SYSTEM_DEVICE,
    SUBENTRY_BATTERY,
    SUBENTRY_INVERTER,
    SUBENTRY_METER,
    SUBENTRY_PV,
)
from .detect import async_detect_device
from .devices import DEVICE_KEYS, FURTHER_KEYS, as_list, new_name, of_type


def device_schema(kind: str, further: bool = False) -> vol.Schema:
    """First step: where to look for the sensors, and the question of this type."""
    return vol.Schema(
        {
            vol.Optional(CONF_SYSTEM_DEVICE): DeviceSelector(),
            **({} if further else form.question(kind)),
        }
    )


class SystemFlow(ConfigSubentryFlow):
    """One device of the energy system."""

    kind: str

    def __init__(self) -> None:
        """Initialize."""
        self._data: dict[str, Any] = {}
        self._own_id: str | None = None

    @property
    def _further(self) -> bool:
        return form.is_further(self._get_entry(), self.kind, self._own_id)

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> SubentryFlowResult:
        """Which device? Its sensors are looked up."""
        if self.kind in form.SINGLE_TYPES and of_type(self._get_entry(), self.kind):
            return self.async_abort(reason="single_device")
        if user_input is None:
            return self.async_show_form(
                step_id="user", data_schema=device_schema(self.kind, self._further)
            )
        self._data = dict(user_input)
        device_id = self._data.pop(CONF_SYSTEM_DEVICE, None)
        device = dr.async_get(self.hass).async_get(device_id) if device_id else None
        name = (device.name_by_user or device.name) if device else None
        self._data |= await self._async_detect(device_id)
        self._data[CONF_NAME] = name or new_name(self.hass, self._get_entry(), self.kind)
        self._data = form.suggest_modes(self.hass, self._data)
        return await self.async_step_details()

    async def _async_detect(self, device_id: str | None) -> dict[str, Any]:
        """Suggestions: the chosen device first, for the leading device also others."""
        entry = self._get_entry()
        keys = (FURTHER_KEYS if self._further else DEVICE_KEYS)[self.kind]
        exclude = schemas.entities_of_other_entries(self.hass, schemas.EXCLUSIVE_KEYS, None)
        for group in DEVICE_KEYS.values():
            for key in group:
                exclude |= {v for v in as_list(entry.options.get(key)) if isinstance(v, str)}
        return await async_detect_device(
            self.hass, keys, device_id, exclude, only_device=self._further
        )

    async def async_step_details(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """Name, recognized entities and values."""
        return await self._async_form("details", user_input)

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """Change a device."""
        if self._own_id is None:
            subentry = self._get_reconfigure_subentry()
            self._own_id = subentry.subentry_id
            self._data = form.stored_values(subentry)
        return await self._async_form("reconfigure", user_input)

    async def _async_form(
        self, step_id: str, user_input: dict[str, Any] | None
    ) -> SubentryFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            before = form.shape(self.kind, self._data)
            schema = await form.form_schema(
                self.hass, self._get_entry(), self.kind, self._data, self._further
            )
            self._data = form.take(schema, self._data, user_input)
            if form.shape(self.kind, self._data) != before:
                # Other fields fit now: show them before anything is saved.
                self._data = form.suggest_modes(self.hass, self._data)
                errors = {"base": "fields_changed"}
            else:
                data = form.clean(self.kind, self._data, self._further)
                errors = form.visible_errors(
                    form.validate(self.hass, self._get_entry(), self.kind, data, self._own_id)
                )
                if not errors:
                    return self._save(data)
        schema = await form.form_schema(
            self.hass, self._get_entry(), self.kind, self._data, self._further
        )
        suggested = schemas.schema_defaults(schema) | self._data
        sections = form.sections(self.hass, self._get_entry(), self.kind, self._data, self._own_id)
        suggested[schemas.ADVANCED] = {k: v for k, v in suggested.items() if k in sections}
        return self.async_show_form(
            step_id=step_id,
            data_schema=self.add_suggested_values_to_schema(
                schemas.sectioned(schema, sections), suggested
            ),
            errors=errors,
        )

    def _save(self, data: dict[str, Any]) -> SubentryFlowResult:
        title = self._data[CONF_NAME]
        if self.source == SOURCE_RECONFIGURE:
            return self.async_update_and_abort(
                self._get_entry(), self._get_reconfigure_subentry(), title=title, data=data
            )
        return self.async_create_entry(title=title, data=data)


class BatteryFlow(SystemFlow):
    """The battery."""

    kind = SUBENTRY_BATTERY


class InverterFlow(SystemFlow):
    """An inverter; the first one is controlled."""

    kind = SUBENTRY_INVERTER


class PvFlow(SystemFlow):
    """A PV system with its own forecast."""

    kind = SUBENTRY_PV


class MeterFlow(SystemFlow):
    """The grid meter."""

    kind = SUBENTRY_METER

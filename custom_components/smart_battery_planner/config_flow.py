"""Config and options flow for Smart Battery Planner."""

from __future__ import annotations

from collections.abc import Awaitable, Callable, Mapping
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    ConfigSubentryFlow,
    OptionsFlowWithReload,
)
from homeassistant.const import (
    CONF_NAME,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.selector import (
    TextSelector,
)

from .appliance_flow import ApplianceFlow
from .const import (
    CONF_DISCHARGE_POWER_NUMBER,
    CONF_MODE_SELECT,
    CONF_PRESENCE_ENTITY,
    CONF_PRICE_SOURCE,
    CONF_SOC_ENTITY,
    DEFAULT_NAME,
    DOMAIN,
    SUBENTRY_APPLIANCE,
    SUBENTRY_BATTERY,
    SUBENTRY_CONSUMER,
    SUBENTRY_INVERTER,
    SUBENTRY_METER,
    SUBENTRY_PV,
    PriceSource,
)
from .consumer_flow import ConsumerFlow
from .detect import Installation, async_detect
from .schemas import (
    EXCLUSIVE_KEYS,
    FIELD_SECTIONS,
    INSTALLATION_KEYS,
    OPTIONAL_ENTITY_KEYS,
    SECTION_KEYS,
    SELECT_OPTION_KEYS,
    SETUP_SECTIONS,
    battery_schema,
    consumption_schema,
    control_select_schema,
    entities_of_other_entries,
    flatten,
    installation_from,
    installation_schema,
    normalize_away_states,
    prices_changed,
    prices_schema,
    schema_defaults,
    sectioned,
    setup_schema,
    strategy_schema,
    suggest_select_mapping,
    validate_battery,
    validate_control,
    validate_measurement,
    validate_prices,
    validate_strategy,
)
from .system_flow import BatteryFlow, InverterFlow, MeterFlow, PvFlow


class _FlowMixin:
    """Shared step logic of config and options flow."""

    hass: HomeAssistant
    _data: dict[str, Any]
    # Provided by the config and the options flow classes of Home Assistant.
    async_show_form: Callable[..., ConfigFlowResult]
    add_suggested_values_to_schema: Callable[[vol.Schema, Mapping[str, Any] | None], vol.Schema]

    def _merge(self, keys: vol.Schema, user_input: dict[str, Any]) -> None:
        for marker in keys.schema:
            key = str(marker)
            if key in user_input and user_input[key] not in (None, "", []):
                self._data[key] = user_input[key]
            elif key in OPTIONAL_ENTITY_KEYS:
                self._data.pop(key, None)

    def _flat_input(
        self,
        schema: vol.Schema,
        user_input: dict[str, Any],
        sections: dict[str, str] = FIELD_SECTIONS,
    ) -> dict[str, Any]:
        """Flatten the sections; a section that was not submitted keeps its values."""
        flat = flatten(user_input)
        fallback = schema_defaults(schema) | self._data
        for marker in schema.schema:
            key = str(marker)
            name = sections.get(key)
            if name and name not in user_input and key not in flat and key in fallback:
                flat[key] = fallback[key]
        return flat

    def _form(
        self,
        step_id: str,
        schema: vol.Schema,
        errors: dict[str, str] | None = None,
        placeholders: dict[str, str] | None = None,
        sections: dict[str, str] = FIELD_SECTIONS,
    ) -> ConfigFlowResult:
        errors = dict(errors or {})
        suggestions = schema_defaults(schema) | self._data
        schema = sectioned(schema, sections)
        for name in SECTION_KEYS:
            suggestions[name] = {
                key: value for key, value in suggestions.items() if sections.get(key) == name
            }
        visible = {str(marker) for marker in schema.schema if str(marker) not in SECTION_KEYS}
        for key in [k for k in errors if k != "base" and k not in visible]:
            # Never attach an error to a field the user can not see.
            errors["base"] = errors.pop(key)
        return self.async_show_form(
            step_id=step_id,
            data_schema=self.add_suggested_values_to_schema(schema, suggestions),
            errors=errors,
            description_placeholders=placeholders,
        )

    _own_entry_id: str | None = None

    # Provided by the config and the options flow: what follows a completed step (linear in
    # setup, menu in options) and what follows the installation step.
    _async_next: Callable[[str], Awaitable[ConfigFlowResult]]
    _async_installation_done: Callable[[Installation], Awaitable[ConfigFlowResult]]

    async def async_step_installation(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Assistant: kind of installation, integrations and smart plugs."""
        schema = await installation_schema(self.hass)
        if user_input is None:
            return self._form("installation", schema)
        user_input = self._flat_input(schema, user_input)
        for key in INSTALLATION_KEYS:
            if user_input.get(key):
                self._data[key] = user_input[key]
            else:
                self._data.pop(key, None)
        return await self._async_installation_done(installation_from(self._data))

    async def async_step_prices(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Price source."""
        errors: dict[str, str] = {}
        if user_input is not None:
            before = dict(self._data)
            schema = prices_schema(self.hass, before)
            user_input = self._flat_input(schema, user_input)
            errors = validate_prices(self.hass, before | user_input)
            self._merge(schema, user_input)
            if not errors and prices_changed(before, self._data):
                # Show the fields of the new source before going on.
                errors = {"base": "fields_changed"}
            if not errors:
                return await self._async_next("prices")
        return self._form("prices", prices_schema(self.hass, self._data), errors)

    async def async_step_strategy(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Charging strategy and grid friendly operation."""
        errors: dict[str, str] = {}
        if user_input is not None:
            user_input = self._flat_input(strategy_schema(), user_input)
            errors = validate_strategy(self.hass, user_input)
            self._merge(strategy_schema(), user_input)
            if not errors:
                return await self._async_next("strategy")
        return self._form("strategy", strategy_schema(), errors)


class SmartBatteryConfigFlow(_FlowMixin, ConfigFlow, domain=DOMAIN):
    """Initial setup."""

    VERSION = 1

    def __init__(self) -> None:
        """Initialize."""
        self._data: dict[str, Any] = {}
        self._detected: str | None = None
        self._installation: Installation | None = None

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> SmartBatteryOptionsFlow:
        """Return the options flow."""
        return SmartBatteryOptionsFlow()

    @classmethod
    @callback
    def async_get_supported_subentry_types(
        cls, config_entry: ConfigEntry
    ) -> dict[str, type[ConfigSubentryFlow]]:
        """The energy system, household appliances and large consumers."""
        return {
            SUBENTRY_BATTERY: BatteryFlow,
            SUBENTRY_INVERTER: InverterFlow,
            SUBENTRY_PV: PvFlow,
            SUBENTRY_METER: MeterFlow,
            SUBENTRY_APPLIANCE: ApplianceFlow,
            SUBENTRY_CONSUMER: ConsumerFlow,
        }

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Battery settings (after the assistant's questions about the installation)."""
        if self._installation is None:
            return await self.async_step_installation()
        existing = len(self.hass.config_entries.async_entries(DOMAIN))
        default_name = f"{DEFAULT_NAME} {existing + 1}" if existing else DEFAULT_NAME
        schema = vol.Schema({vol.Required(CONF_NAME, default=default_name): TextSelector()}).extend(
            battery_schema().schema
        )
        if self._detected is None:
            # Pre-fill every step with entities found in this installation.
            # Skip entities that already belong to another battery instance.
            detection = await async_detect(
                self.hass,
                exclude=entities_of_other_entries(self.hass, EXCLUSIVE_KEYS, None),
                installation=self._installation,
            )
            self._data.setdefault(CONF_PRICE_SOURCE, PriceSource.SENSOR.value)
            self._data.update(detection.suggestions)
            self._detected = detection.summary("–")
        errors: dict[str, str] = {}
        if user_input is not None:
            user_input = self._flat_input(schema, user_input)
            errors = validate_battery(self.hass, user_input)
            if not errors:
                await self.async_set_unique_id(user_input[CONF_SOC_ENTITY])
                self._abort_if_unique_id_configured()
                self._merge(schema, user_input)
                return await self.async_step_prices()
            self._data.update(user_input)
        return self._form("user", schema, errors, {"detected": self._detected})

    async def _async_installation_done(self, installation: Installation) -> ConfigFlowResult:
        self._installation = installation
        return await self.async_step_user()

    async def _async_next(self, done_step: str) -> ConfigFlowResult:
        # Consumption and strategy start with defaults; they are changed later.
        return await self.async_step_system()

    async def async_step_system(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Measuring and control: what was detected, to check."""
        schema = await setup_schema(self.hass, self._data)
        errors: dict[str, str] = {}
        if user_input is not None:
            user_input = self._flat_input(schema, user_input, SETUP_SECTIONS)
            errors = validate_control(self.hass, user_input) | validate_measurement(
                self.hass, user_input, self._data
            )
            self._merge(schema, user_input)
            if not errors:
                if self._data.get(CONF_MODE_SELECT):
                    return await self.async_step_control_select()
                for key in SELECT_OPTION_KEYS:
                    self._data.pop(key, None)
                return self._async_finish()
        return self._form("system", schema, errors, sections=SETUP_SECTIONS)

    async def async_step_control_select(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Assign options of the mode select to the planned actions."""
        entity_id = self._data[CONF_MODE_SELECT]
        state = self.hass.states.get(entity_id)
        options = list(state.attributes.get("options", [])) if state else []
        schema = control_select_schema(options)
        errors: dict[str, str] = {}
        if user_input is not None:
            if not any(user_input.get(key) for key in SELECT_OPTION_KEYS):
                errors["base"] = "select_mapping_required"
            else:
                self._merge(schema, user_input)
                return self._async_finish()
        elif not any(self._data.get(key) for key in SELECT_OPTION_KEYS):
            self._data.update(
                suggest_select_mapping(options, bool(self._data.get(CONF_DISCHARGE_POWER_NUMBER)))
            )
        return self._form(
            "control_select",
            schema,
            errors,
            {"entity": state.name if state else entity_id, "options": ", ".join(options) or "–"},
        )

    def _async_finish(self) -> ConfigFlowResult:
        """Create the entry; its devices follow from the options."""
        name = self._data.pop(CONF_NAME, DEFAULT_NAME)
        options = schema_defaults(consumption_schema(self.hass)) | self._data
        return self.async_create_entry(title=name, data={}, options=options)


class SmartBatteryOptionsFlow(_FlowMixin, OptionsFlowWithReload):
    """Change the settings of the house: pick a section in the menu, then save.

    Battery, inverter, PV system and meter are changed at their device; only the
    assistant changes them here, the devices follow when the entry starts again.
    """

    def __init__(self) -> None:
        """Initialize."""
        self._data: dict[str, Any] = {}

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Menu of all sections."""
        if not self._data:
            self._own_entry_id = self.config_entry.entry_id
            self._data = dict(self.config_entry.options)
        return self.async_show_menu(
            step_id="init",
            menu_options=["installation", "consumption", "prices", "strategy", "save"],
        )

    async def async_step_consumption(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Consumption of the house and presence."""
        self._data = normalize_away_states(self._data)
        schema = consumption_schema(self.hass, self._data.get(CONF_PRESENCE_ENTITY))
        if user_input is not None:
            self._merge(schema, self._flat_input(schema, user_input))
            return await self.async_step_init()
        return self._form("consumption", schema)

    async def async_step_save(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Store the options (the entry reloads automatically)."""
        new_soc = self._data.get(CONF_SOC_ENTITY)
        if new_soc and new_soc != self.config_entry.unique_id:
            self.hass.config_entries.async_update_entry(self.config_entry, unique_id=new_soc)
        return self.async_create_entry(data=self._data)

    async def _async_installation_done(self, installation: Installation) -> ConfigFlowResult:
        """Re-run the detection with the answers; the devices take the values over after saving."""
        detection = await async_detect(
            self.hass,
            exclude=entities_of_other_entries(self.hass, EXCLUSIVE_KEYS, self._own_entry_id),
            installation=installation,
        )
        self._data.update(detection.suggestions)
        return await self.async_step_init()

    async def _async_next(self, done_step: str) -> ConfigFlowResult:
        return await self.async_step_init()

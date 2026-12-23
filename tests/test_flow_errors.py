"""Every error of the setup assistant and the options is shown and can be fixed."""

from typing import Any

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.smart_battery_planner.const import DOMAIN
from custom_components.smart_battery_planner.schemas import FIELD_SECTIONS
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType

from .device_helpers import change_device, submit, suggested
from .test_options import BATTERY, OPTS, _go, _open


def _sectioned(data: dict[str, Any]) -> dict[str, Any]:
    """Put fields into their sections, as the frontend submits them."""
    result: dict[str, Any] = {}
    for key, value in data.items():
        if name := FIELD_SECTIONS.get(key):
            result.setdefault(name, {})[key] = value
        else:
            result[key] = value
    return result


def _errors(result) -> dict[str, str]:
    """Errors by field; a field in a section reports its error at the top of the form."""
    assert result["type"] is FlowResultType.FORM
    return {key: value for key, value in result["errors"].items()}


def _messages(result) -> set[str]:
    return set(_errors(result).values())


async def _submit(hass: HomeAssistant, result, data: dict[str, Any]):
    return await hass.config_entries.options.async_configure(result["flow_id"], _sectioned(data))


@pytest.fixture
async def entry(hass: HomeAssistant) -> MockConfigEntry:
    hass.states.async_set("sensor.soc", "55", {"unit_of_measurement": "%"})
    entry = MockConfigEntry(domain=DOMAIN, options=OPTS, unique_id="sensor.soc")
    entry.add_to_hass(hass)
    return entry


async def _step(hass: HomeAssistant, entry: MockConfigEntry, step: str):
    result = await _go(hass, await _open(hass, entry), step)
    assert result["step_id"] == step
    return result


@pytest.mark.parametrize(
    ("change", "field", "error"),
    [
        ({"soc_entity": "sensor.missing"}, "soc_entity", "entity_not_found"),
        ({"soc_entity": "sensor.text"}, "soc_entity", "not_numeric"),
        ({"soc_fallback_entity": "sensor.power"}, "soc_fallback_entity", "unit_percent"),
        ({"min_soc": 90, "max_soc": 80}, "max_soc", "soc_range"),
    ],
)
async def test_battery_errors(
    hass: HomeAssistant, entry: MockConfigEntry, change: dict, field: str, error: str
) -> None:
    """Battery: wrong input is reported, a correction is accepted."""
    hass.states.async_set("sensor.text", "full", {"unit_of_measurement": "%"})
    hass.states.async_set("sensor.power", "100", {"unit_of_measurement": "W"})
    result = await change_device(hass, entry, "battery")
    result = await submit(hass, result, {**BATTERY, **change})
    assert _errors(result).get(field, _errors(result).get("base")) == error
    result = await submit(hass, result, BATTERY)
    assert result["reason"] == "reconfigure_successful"


async def test_control_entity_of_other_battery(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    """A switch that already controls another battery is refused."""
    MockConfigEntry(
        domain=DOMAIN,
        options={
            **OPTS,
            "soc_entity": "sensor.soc2",
            "charge_switch": "switch.charge",
            "charge_energy_entity": ["sensor.charged2"],
        },
        unique_id="sensor.soc2",
    ).add_to_hass(hass)
    hass.states.async_set("switch.charge", "off")
    result = await change_device(hass, entry, "battery")
    result = await submit(hass, result, {**BATTERY, "charge_switch": "switch.charge"})
    assert _messages(result) == {"entity_in_use"}
    result = await submit(hass, result, BATTERY)
    assert result["reason"] == "reconfigure_successful"
    # The detection in the installation step skips the counters of the other battery.
    result = await _step(hass, entry, "installation")
    result = await hass.config_entries.options.async_configure(result["flow_id"], {})
    assert result["type"] is FlowResultType.MENU
    result = await _go(hass, result, "save")
    assert "sensor.charged2" not in (entry.options.get("charge_energy_entity") or [])


async def test_grid_signal_needs_sensor(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    """Grid friendly with an own signal: the sensor is required."""
    result = await _step(hass, entry, "strategy")
    data = {"grid_friendly": True, "grid_signal": "sensor"}
    result = await _submit(hass, result, data)
    assert _messages(result) == {"signal_entity_required"}
    hass.states.async_set("sensor.signal", "1")
    result = await _submit(hass, result, {**data, "grid_signal_entity": "sensor.signal"})
    assert result["type"] is FlowResultType.MENU


async def test_measurement_errors(hass: HomeAssistant) -> None:
    """Grid friendly needs the PV production; counters need energy units."""
    hass.states.async_set("sensor.soc", "55", {"unit_of_measurement": "%"})
    hass.states.async_set("sensor.watts", "5", {"unit_of_measurement": "W"})
    hass.states.async_set("sensor.pv", "5", {"unit_of_measurement": "W"})
    options = {
        **OPTS,
        "grid_friendly": True,
        "discharge_power_number": "number.out",
        "pv_forecast_entry": ["fc"],
    }
    MockConfigEntry(domain="forecast_solar", entry_id="fc", title="Dach").add_to_hass(hass)
    entry = MockConfigEntry(domain=DOMAIN, options=options, unique_id="sensor.soc")
    entry.add_to_hass(hass)
    result = await change_device(hass, entry, "battery")
    result = await submit(hass, result, {**BATTERY, "charge_energy_entity": ["sensor.watts"]})
    assert _messages(result) == {"unit_energy"}
    pv = {"name": "Dach", "pv_production_entity": ["sensor.pv"], "pv_forecast_entry": ["fc"]}
    result = await change_device(hass, entry, "pv")
    result = await submit(hass, result, {"name": "Dach"})
    assert _messages(result) == {"pv_incomplete"}
    result = await submit(hass, result, {"name": "Dach", "pv_forecast_entry": ["fc"]})
    assert _messages(result) == {"required_for_grid_friendly"}
    result = await submit(hass, result, {"name": "Dach", "pv_production_entity": ["sensor.pv"]})
    assert _messages(result) == {"grid_friendly_needs_forecast"}
    result = await submit(hass, result, pv)
    assert result["reason"] == "reconfigure_successful"


async def test_price_errors(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    """Missing Nord Pool integration and a price sensor in the wrong unit."""
    hass.states.async_set("sensor.price_w", "0.3", {"unit_of_measurement": "W"})
    hass.states.async_set("sensor.price", "0.3", {"unit_of_measurement": "EUR/kWh"})
    result = await _step(hass, entry, "prices")
    result = await _submit(hass, result, {"price_source": "nordpool"})
    assert _messages(result) == {"nordpool_missing"}
    result = await _submit(hass, result, {"price_source": "sensor"})
    assert _messages(result) == {"price_entity_required"}
    data = {"price_source": "sensor", "price_entity": "sensor.price_w"}
    result = await _submit(hass, result, data)
    assert _messages(result) == {"unit_price"}
    result = await _submit(hass, result, {**data, "price_entity": "sensor.price"})
    assert result["type"] is FlowResultType.MENU


async def test_price_fields_follow_the_source(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    """Nord Pool needs surcharges, so they are shown before going on; Tibber does not."""
    MockConfigEntry(domain="nordpool").add_to_hass(hass)
    MockConfigEntry(domain="tibber").add_to_hass(hass)
    result = await _step(hass, entry, "prices")
    assert "price_entity" in result["data_schema"].schema
    result = await _submit(hass, result, {"price_source": "nordpool"})
    assert _messages(result) == {"fields_changed"}
    fields = suggested(result)
    assert "price_markup" in fields and "tibber_home" not in fields
    assert "nordpool_entry" not in fields  # there is only one
    result = await _submit(hass, result, {"price_source": "tibber"})
    assert result["type"] is FlowResultType.MENU
    result = await _go(hass, result, "prices")
    assert set(suggested(result)) >= {"price_source", "tibber_home", "feed_in_price"}
    assert not {"price_entity", "price_markup", "price_vat"} & set(suggested(result))


async def test_wake_pulse_needs_switch(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    """The wake-up pulse switches the charging on, so it needs the charge switch."""
    hass.states.async_set("switch.charge", "off")
    result = await change_device(hass, entry, "battery")
    result = await submit(hass, result, {**BATTERY, "wake_pulse": True})
    assert _messages(result) == {"wake_needs_switch"}
    data = {**BATTERY, "wake_pulse": True, "charge_switch": "switch.charge"}
    result = await submit(hass, result, data)
    assert result["reason"] == "reconfigure_successful"

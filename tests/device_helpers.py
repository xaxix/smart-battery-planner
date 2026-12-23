"""Open and submit the dialog of a battery, inverter, PV system or meter."""

from typing import Any

from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.smart_battery_planner import devices
from custom_components.smart_battery_planner.system_form import SECTIONS
from homeassistant.config_entries import SOURCE_RECONFIGURE, SOURCE_USER
from homeassistant.core import HomeAssistant


async def choose_price_sensor(hass: HomeAssistant, flow, result, entity: str = "sensor.price"):
    """Price step of setup or options: the source first, then its own fields."""
    result = await flow.async_configure(result["flow_id"], {"price_source": "sensor"})
    assert result["errors"] == {"price_entity": "price_entity_required"}
    data = {"price_source": "sensor", "price_entity": entity}
    return await flow.async_configure(result["flow_id"], data)


async def change_device(hass: HomeAssistant, entry: MockConfigEntry, kind: str, index: int = 0):
    """Dialog of an existing device (created from the options if necessary)."""
    if not devices.of_type(entry, kind):
        assert devices.sync(hass, entry)
    sub = devices.of_type(entry, kind)[index]
    return await hass.config_entries.subentries.async_init(
        (entry.entry_id, kind),
        context={"source": SOURCE_RECONFIGURE, "subentry_id": sub.subentry_id},
    )


async def add_device(hass: HomeAssistant, entry: MockConfigEntry, kind: str, **answers: Any):
    """Dialog of a new device after its first step."""
    flows = hass.config_entries.subentries
    result = await flows.async_init((entry.entry_id, kind), context={"source": SOURCE_USER})
    if result["type"] == "form":
        result = await flows.async_configure(result["flow_id"], answers)
    return result


async def submit(hass: HomeAssistant, result, data: dict[str, Any]):
    """Submit flat values, nested like the frontend does it."""
    nested: dict[str, Any] = {}
    for key, value in data.items():
        if name := SECTIONS.get(key):
            nested.setdefault(name, {})[key] = value
        else:
            nested[key] = value
    return await hass.config_entries.subentries.async_configure(result["flow_id"], nested)


def suggested(result) -> dict[str, Any]:
    """What the form shows, with the fields of the section."""
    values: dict[str, Any] = {}
    for marker, validator in result["data_schema"].schema.items():
        fields = validator.schema.schema if hasattr(validator, "schema") else {marker: None}
        for field in fields:
            values[str(field)] = (field.description or {}).get("suggested_value")
    return values


def frontend_initial_data(fields: list[dict]) -> dict:
    """Port of the frontend's computeInitialHaFormData (relevant branches)."""
    data: dict = {}
    for field in fields:
        suggested = (field.get("description") or {}).get("suggested_value")
        if suggested is not None:
            data[field["name"]] = suggested
        elif "default" in field:
            data[field["name"]] = field["default"]
        elif field.get("type") == "expandable":
            inner = frontend_initial_data(field["schema"])
            if field.get("required") or inner:
                data[field["name"]] = inner
    return data

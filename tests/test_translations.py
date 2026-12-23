"""Every field, option, error, entity and state must be translated (de + en)."""

import json
from pathlib import Path
import re

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.smart_battery_planner import config_flow as cf
from custom_components.smart_battery_planner.actions import SCHEMA as ACTION_SCHEMA
from custom_components.smart_battery_planner.appliance_flow import details_schema, device_schema
from custom_components.smart_battery_planner.const import Action, Mode
from custom_components.smart_battery_planner.sensor import SENSORS
from homeassistant.const import CONF_NAME
from homeassistant.core import HomeAssistant
from homeassistant.helpers.selector import SelectSelector

BASE = Path(cf.__file__).parent
LANGS = ("de", "en")


def _load(lang: str) -> dict:
    return json.loads((BASE / "translations" / f"{lang}.json").read_text(encoding="utf-8"))


async def _steps(hass: HomeAssistant) -> dict[str, dict[str, object]]:
    MockConfigEntry(domain="forecast_solar", title="PV").add_to_hass(hass)
    measurement = await cf.measurement_schema(hass)
    battery = cf.battery_schema()
    user = battery.extend({cf.vol.Required(CONF_NAME): str})
    shared = {
        "installation": await cf.installation_schema(hass),
        "prices": cf.prices_schema(),
        "control": cf.control_schema(),
        "control_select": cf.control_select_schema(["Mode A", "Mode B"]),
        "measurement": measurement,
    }
    # The strategy is configured in the options menu only.
    return {
        "config": {"user": user, **shared},
        "options": {"battery": battery, "strategy": cf.strategy_schema(), **shared},
    }


def _step_fields(schema, step: dict, where: str, missing: list[str]) -> list[tuple]:
    """Flatten a step schema into (marker, validator, translation place, key prefix)."""
    fields = []
    for marker, validator in cf.sectioned(schema).schema.items():
        if not isinstance(validator, cf.section):
            fields.append((marker, validator, step, ""))
            continue
        sec = step.get("sections", {}).get(str(marker), {})
        if not sec.get("name"):
            missing.append(f"{where}.sections.{marker}.name")
        fields += [(m, v, sec, f"sections.{marker}.") for m, v in validator.schema.schema.items()]
    return fields


def _check_select_options(validator, tr: dict, missing: list[str]) -> None:
    """Every option of a translated select selector has a label."""
    if not isinstance(validator, SelectSelector):
        return
    tkey = validator.config.get("translation_key")
    if not tkey:
        return
    options = tr.get("selector", {}).get(tkey, {}).get("options", {})
    for option in validator.config["options"]:
        value = option if isinstance(option, str) else option["value"]
        if not options.get(value):
            missing.append(f"selector.{tkey}.options.{value}")


def _check_step(tr: dict, flow: str, step_id: str, schema, missing: list[str]) -> None:
    """Title, description, label and help text of one step."""
    where = f"{flow}.step.{step_id}"
    step = tr[flow]["step"].get(step_id)
    if step is None:
        missing.append(where)
        return
    missing += [f"{where}.{part}" for part in ("title", "description") if not step.get(part)]
    for marker, validator, place, prefix in _step_fields(schema, step, where, missing):
        key = str(marker)
        for part in ("data", "data_description"):
            if not place.get(part, {}).get(key):
                missing.append(f"{where}.{prefix}{part}.{key}")
        _check_select_options(validator, tr, missing)


@pytest.mark.parametrize("lang", LANGS)
async def test_flow_fields_translated(hass: HomeAssistant, lang: str) -> None:
    """Title, description, label and help text for every field of every step."""
    tr = _load(lang)
    missing: list[str] = []
    for flow, steps in (await _steps(hass)).items():
        for step_id, schema in steps.items():
            _check_step(tr, flow, step_id, schema, missing)
    menu = tr["options"]["step"].get("init", {}).get("menu_options", {})
    for option in (
        "installation",
        "battery",
        "prices",
        "strategy",
        "control",
        "measurement",
        "save",
    ):
        if not menu.get(option):
            missing.append(f"options.step.init.menu_options.{option}")
    assert not missing, missing


@pytest.mark.parametrize("lang", LANGS)
def test_errors_translated(lang: str) -> None:
    """Every error code used in the flow exists for config and options."""
    source = (BASE / "config_flow.py").read_text(encoding="utf-8")
    codes = set(re.findall(r'errors\[[^\]]+\] = "([a-z_]+)"', source))
    codes |= set(re.findall(r'return \{[A-Z_]+: "([a-z_]+)"\}', source))
    codes |= set(re.findall(r'"(unit_[a-z]+)"', source))
    assert codes, "no error codes found - regex outdated?"
    tr = _load(lang)
    missing = [
        f"{flow}.error.{code}"
        for flow in ("config", "options")
        for code in sorted(codes)
        if not tr[flow].get("error", {}).get(code)
    ]
    assert not missing, missing
    assert tr["config"]["abort"]["already_configured"]


@pytest.mark.parametrize("lang", LANGS)
def test_entities_and_states_translated(lang: str) -> None:
    """Names of all entities, enum/select states and repair issues."""
    tr = _load(lang)
    entity = tr["entity"]
    missing = [
        f"sensor.{d.key}" for d in SENSORS if not entity["sensor"].get(d.key, {}).get("name")
    ]
    missing += [
        f"binary_sensor.{key}"
        for key in ("grid_charging", "discharge_allowed")
        if not entity["binary_sensor"].get(key, {}).get("name")
    ]
    missing += [
        f"sensor.action.state.{a.value}"
        for a in Action
        if not entity["sensor"]["action"]["state"].get(a.value)
    ]
    missing += [
        f"select.mode.state.{m.value}"
        for m in Mode
        if not entity["select"]["mode"]["state"].get(m.value)
    ]
    if not entity["select"]["mode"].get("name"):
        missing.append("select.mode.name")
    issue = tr["issues"]["prices_unavailable"]
    if not issue.get("title") or not issue.get("description"):
        missing.append("issues.prices_unavailable")
    assert not missing, missing


def test_strings_match_english() -> None:
    """strings.json (source for hassfest) equals the English translation."""
    strings = json.loads((BASE / "strings.json").read_text(encoding="utf-8"))
    assert strings == _load("en")


def _missing_fields(place: dict, fields, where: str) -> list[str]:
    return [
        f"{where}.{part}.{field}"
        for field in fields
        for part in ("data", "data_description")
        if not place.get(part, {}).get(str(field))
    ]


@pytest.mark.parametrize("lang", LANGS)
def test_appliances_translated(lang: str) -> None:
    """Steps of the appliance subentry: labels and help texts, also in the section."""
    steps = _load(lang)["config_subentries"]["appliance"]["step"]
    missing = _missing_fields(steps["user"], device_schema().schema, "user")
    for step in ("details", "reconfigure"):
        for marker, validator in details_schema(others={"1": "Dryer"}).schema.items():
            if isinstance(validator, cf.section):
                place = steps[step]["sections"][str(marker)]
                missing += _missing_fields(place, validator.schema.schema, f"{step}.{marker}")
            else:
                missing += _missing_fields(steps[step], [marker], step)
    assert not missing, missing


@pytest.mark.parametrize("lang", LANGS)
def test_action_translated(lang: str) -> None:
    """Fields and error messages of the action."""
    tr = _load(lang)
    fields = tr["services"]["best_start"]["fields"]
    missing = [str(f) for f in ACTION_SCHEMA.schema if not fields.get(str(f), {}).get("name")]
    source = (BASE / "actions.py").read_text(encoding="utf-8")
    keys = set(re.findall(r'"((?:entry|appliance|run)_[a-z_]+)"', source)) - {"entry_id"}
    keys.discard("config_entry_id")
    missing += [k for k in keys | {"no_start_found"} if not tr["exceptions"].get(k)]
    assert len(keys) == 5 and not missing, (keys, missing)

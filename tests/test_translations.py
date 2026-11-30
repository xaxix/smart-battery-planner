"""Every field, option, error, entity and state must be translated (de + en)."""

import json
from pathlib import Path
import re

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.smart_battery_planner import config_flow as cf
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


@pytest.mark.parametrize("lang", LANGS)
async def test_flow_fields_translated(hass: HomeAssistant, lang: str) -> None:
    """Title, description, label and help text for every field of every step."""
    tr = _load(lang)
    missing = []
    for flow, steps in (await _steps(hass)).items():
        for step_id, schema in steps.items():
            step = tr[flow]["step"].get(step_id)
            if step is None:
                missing.append(f"{flow}.step.{step_id}")
                continue
            for part in ("title", "description"):
                if not step.get(part):
                    missing.append(f"{flow}.step.{step_id}.{part}")
            fields = []
            for marker, validator in cf.sectioned(schema).schema.items():
                if isinstance(validator, cf.section):
                    sec = step.get("sections", {}).get(str(marker), {})
                    if not sec.get("name"):
                        missing.append(f"{flow}.step.{step_id}.sections.{marker}.name")
                    fields += [
                        (m, v, sec, f"sections.{marker}.")
                        for m, v in validator.schema.schema.items()
                    ]
                else:
                    fields.append((marker, validator, step, ""))
            for marker, validator, place, prefix in fields:
                key = str(marker)
                if not place.get("data", {}).get(key):
                    missing.append(f"{flow}.step.{step_id}.{prefix}data.{key}")
                if not place.get("data_description", {}).get(key):
                    missing.append(f"{flow}.step.{step_id}.{prefix}data_description.{key}")
                if isinstance(validator, SelectSelector) and (
                    tkey := validator.config.get("translation_key")
                ):
                    options = tr.get("selector", {}).get(tkey, {}).get("options", {})
                    for option in validator.config["options"]:
                        value = option if isinstance(option, str) else option["value"]
                        if not options.get(value):
                            missing.append(f"selector.{tkey}.options.{value}")
    menu = tr["options"]["step"].get("init", {})
    for option in ("battery", "prices", "strategy", "control", "measurement", "save"):
        if not menu.get("menu_options", {}).get(option):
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

"""Long absence: base load for planning, left out of the learning."""

from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.smart_battery_planner import diagnose, schemas as cf, sources
from custom_components.smart_battery_planner.const import (
    CONF_AWAY_HOURS,
    CONF_AWAY_STATES,
    CONF_PRESENCE_ENTITY,
    CONF_RETURN_ENTITY,
    DOMAIN,
)
from custom_components.smart_battery_planner.coordinator import SmartBatteryCoordinator
from custom_components.smart_battery_planner.presence import (
    PresenceConfig,
    hours_in,
    is_away,
    long_absences,
    long_away,
    parse_states,
    presence_config,
    return_time,
)
from custom_components.smart_battery_planner.sources import LoadProfile
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util

from .test_init import OPTIONS, _flat_tibber

NOW = datetime(2026, 12, 13, 12, tzinfo=UTC)
SELECT = PresenceConfig("input_select.presence", frozenset({"lange abwesenheit"}), 24)
PERSONS = PresenceConfig("group.family", frozenset(), 24)


def test_config_and_states() -> None:
    """States are parsed case-insensitively; without an entity there is nothing to do."""
    assert presence_config({}) is None
    cfg = presence_config(
        {CONF_PRESENCE_ENTITY: "input_select.x", CONF_AWAY_STATES: "Lange Abwesenheit, Urlaub"}
    )
    assert cfg is not None and cfg.away_states == {"lange abwesenheit", "urlaub"}
    assert cfg.min_hours == 24 and cfg.state_based
    assert presence_config({CONF_PRESENCE_ENTITY: "zone.home", CONF_AWAY_HOURS: 6}).min_hours == 6
    assert parse_states(["a", " ", "B"]) == {"a", "b"} and parse_states(None) == frozenset()


@pytest.mark.parametrize(
    ("entity", "state", "device_class", "away"),
    [
        ("input_select.presence", "lange Abwesenheit", None, True),
        ("input_select.presence", "kurze Abwesenheit", None, False),
        ("input_select.presence", "unavailable", None, False),
    ],
)
def test_state_based(entity, state, device_class, away) -> None:
    assert is_away(state, entity, device_class, SELECT) is away


@pytest.mark.parametrize(
    ("entity", "state", "device_class", "away"),
    [
        ("person.a", "not_home", None, True),
        ("person.a", "home", None, False),
        ("group.family", "off", None, True),
        ("zone.home", "0", None, True),
        ("zone.home", "2", None, False),
        ("binary_sensor.wz", "off", "occupancy", True),
        ("binary_sensor.vacation", "on", None, True),
        ("input_boolean.urlaub", "on", None, True),
        ("sensor.x", "anything", None, False),
        ("person.a", "unknown", None, False),
    ],
)
def test_domain_meaning(entity, state, device_class, away) -> None:
    assert is_away(state, entity, device_class, PERSONS) is away


def test_long_away_needs_the_minimum_duration_unless_state_based() -> None:
    assert long_away(True, NOW, NOW, SELECT)
    assert not long_away(True, NOW - timedelta(hours=5), NOW, PERSONS)
    assert long_away(True, NOW - timedelta(hours=25), NOW, PERSONS)
    assert not long_away(False, NOW - timedelta(days=3), NOW, PERSONS)


def test_return_time() -> None:
    """input_datetime (local, naive) and timestamp sensors; past or missing: unknown."""
    tz = dt_util.get_default_time_zone()
    assert return_time("2026-12-20 18:00:00", NOW) == datetime(2026, 12, 20, 18, tzinfo=tz)
    assert return_time("2026-12-20T17:00:00+00:00", NOW) == datetime(2026, 12, 20, 17, tzinfo=UTC)
    assert return_time("2026-12-01 18:00:00", NOW) is None
    assert return_time("unknown", NOW) is None and return_time(None, NOW) is None
    assert return_time("not a date", NOW) is None


def test_long_absences_and_hours() -> None:
    """From the history: state-based right away, otherwise after the minimum duration."""
    t0 = NOW - timedelta(days=5)
    states = [(t0, "Anwesend"), (t0 + timedelta(hours=10), "lange Abwesenheit")]
    states += [(t0 + timedelta(hours=13, minutes=30), "Anwesend")]
    periods = long_absences(states, "input_select.presence", None, SELECT, NOW)
    assert periods == [(t0 + timedelta(hours=10), t0 + timedelta(hours=13, minutes=30))]
    assert len(hours_in(periods)) == 4
    away = [(t0, "not_home"), (t0 + timedelta(hours=30), "home")]
    periods = long_absences(away, "person.a", None, PERSONS, NOW)
    assert periods == [(t0 + timedelta(hours=24), t0 + timedelta(hours=30))]
    short = [(t0, "not_home"), (t0 + timedelta(hours=3), "home")]
    assert long_absences(short, "person.a", None, PERSONS, NOW) == []


def test_profile_leaves_out_absent_hours() -> None:
    """Hours of a long absence do not lower the learned consumption."""
    end = NOW.replace(minute=0, second=0, microsecond=0)
    hours = [end - timedelta(hours=h) for h in range(1, 49)]
    stats = {
        "sensor.grid": [
            {"start": t.timestamp(), "mean": 0.05 if h < 24 else 0.5} for h, t in enumerate(hours)
        ]
    }
    excluded = {t.timestamp() for t in hours[:24]}
    profile = sources.build_profile(
        LoadProfile(0.1), stats, {"sensor.grid": 1.0}, "sensor.grid", end, excluded
    )
    assert profile.hours_learned == 24
    assert all(v == pytest.approx(0.5) for v in profile.by_hour.values())


async def test_absence_hours_from_history(hass: HomeAssistant, monkeypatch) -> None:
    """The recorder history of the presence entity gives the hours to leave out."""
    t0 = NOW - timedelta(days=2)
    states = [
        SimpleNamespace(last_changed=t0, state="lange Abwesenheit"),
        SimpleNamespace(last_changed=t0 + timedelta(hours=2), state="Anwesend"),
    ]
    calls = []

    def fake(_hass, start, end, entity_id, include_start_time_state=False):
        calls.append((entity_id, include_start_time_state))
        return {entity_id: states}

    monkeypatch.setattr(sources, "state_changes_during_period", fake)
    options = {CONF_PRESENCE_ENTITY: "input_select.presence", CONF_AWAY_STATES: "lange Abwesenheit"}
    hours = await sources.async_absence_hours(hass, options, NOW - timedelta(days=3), NOW)
    assert len(hours) == 2 and calls == [("input_select.presence", True)]
    assert await sources.async_absence_hours(hass, {}, NOW, NOW) == set()

    def broken(*_args, **_kwargs):
        raise RuntimeError("no recorder")

    monkeypatch.setattr(sources, "state_changes_during_period", broken)
    assert await sources.async_absence_hours(hass, options, NOW - timedelta(days=3), NOW) == set()


def _coordinator(hass: HomeAssistant, options: dict) -> SimpleNamespace:
    c = SimpleNamespace(hass=hass, options=options, load_share=1.0, _away=(False, None))
    c.profile = LoadProfile(0.15)
    c.profile.by_hour = {h: 0.6 for h in range(24)}
    c.presence_config = presence_config(options)
    c.consumers = SimpleNamespace(kwh_per_hour=lambda *_a, **_k: 0.0)
    c.appliances = SimpleNamespace(usual_kwh=lambda *_a: 0.0)
    c._busy = {}
    return c


async def test_coordinator_plans_with_base_load_until_return(hass: HomeAssistant) -> None:
    """During a long absence the load forecast is the base load until the return time."""
    options = {
        CONF_PRESENCE_ENTITY: "input_select.presence",
        CONF_AWAY_STATES: "lange Abwesenheit",
        CONF_RETURN_ENTITY: "input_datetime.back",
    }
    hass.states.async_set("input_select.presence", "lange Abwesenheit")
    back = dt_util.now() + timedelta(days=2)
    hass.states.async_set("input_datetime.back", back.strftime("%Y-%m-%d %H:%M:%S"))
    c = _coordinator(hass, options)
    away, until = SmartBatteryCoordinator._read_absence(c, dt_util.utcnow())
    assert away and until is not None and abs((until - back).total_seconds()) < 1
    c._away = (away, until)
    load = SmartBatteryCoordinator._load_kwh_per_hour
    assert load(c, dt_util.utcnow()) == pytest.approx(0.15)
    assert load(c, until + timedelta(hours=1)) == pytest.approx(0.6)
    hass.states.async_set("input_select.presence", "kurze Abwesenheit")
    assert SmartBatteryCoordinator._read_absence(c, dt_util.utcnow()) == (False, None)
    assert SmartBatteryCoordinator._read_absence(_coordinator(hass, {}), NOW) == (False, None)


async def test_presence_check(hass: HomeAssistant) -> None:
    """The diagnosis tells whether the plan uses the base load and until when."""
    hass.states.async_set("input_select.presence", "lange Abwesenheit")
    options = {CONF_PRESENCE_ENTITY: "input_select.presence", CONF_AWAY_STATES: "lange Abwesenheit"}
    c = _coordinator(hass, options)
    c.data = SimpleNamespace(away=False, away_until=None)
    assert diagnose.presence_check(c)["id"] == "presence_home"
    c.data = SimpleNamespace(away=True, away_until=None)
    check = diagnose.presence_check(c)
    assert check["id"] == "presence_away" and check["params"]["base"] == 150
    c.data = SimpleNamespace(away=True, away_until=NOW)
    assert diagnose.presence_check(c)["id"] == "presence_away_until"
    assert diagnose.presence_check(_coordinator(hass, {})) is None


async def test_away_states_offer_the_helper_states(hass: HomeAssistant) -> None:
    """The states of the presence helper are offered; text from older versions becomes a list."""
    hass.states.async_set(
        "input_select.presence",
        "Anwesend",
        {"options": ["Anwesend", "kurze Abwesenheit", "lange Abwesenheit"]},
    )
    selector = cf.away_states_selector(hass, "input_select.presence")
    assert [o["value"] if isinstance(o, dict) else o for o in selector.config["options"]] == [
        "Anwesend",
        "kurze Abwesenheit",
        "lange Abwesenheit",
    ]
    assert selector.config["multiple"] and selector.config["custom_value"]
    assert cf.away_states_selector(hass, None).config["options"] == []
    schema = cf.consumption_schema(hass, "input_select.presence")
    assert CONF_AWAY_STATES in {str(m) for m in schema.schema}
    assert cf.normalize_away_states({CONF_AWAY_STATES: "lange Abwesenheit, Urlaub"}) == {
        CONF_AWAY_STATES: ["lange Abwesenheit", "Urlaub"]
    }
    assert cf.normalize_away_states({CONF_AWAY_STATES: ["x"]}) == {CONF_AWAY_STATES: ["x"]}


async def test_long_absence_sensor(hass: HomeAssistant) -> None:
    """On during a long absence only; it goes away together with the presence setting."""
    _flat_tibber(hass, lambda i: 0.30)
    hass.states.async_set("sensor.battery_soc", "50", {"unit_of_measurement": "%"})
    hass.states.async_set("input_select.presence", "short")
    presence = {CONF_PRESENCE_ENTITY: "input_select.presence", CONF_AWAY_STATES: ["long"]}
    entry = MockConfigEntry(domain=DOMAIN, title="B", options=OPTIONS | presence, unique_id="x")
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    async def shown(state: str) -> str:
        hass.states.async_set("input_select.presence", state)
        await entry.runtime_data.async_refresh()
        await hass.async_block_till_done()
        sensor = hass.states.get("binary_sensor.b_long_absence")
        assert sensor is not None
        return sensor.state

    assert [await shown(state) for state in ("short", "long", "home")] == ["off", "on", "off"]
    options = {k: v for k, v in entry.options.items() if k not in presence}
    hass.config_entries.async_update_entry(entry, options=options)
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert hass.states.get("binary_sensor.b_long_absence") is None
    assert hass.states.get("binary_sensor.b_discharge_allowed") is not None

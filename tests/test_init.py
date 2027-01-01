"""Integration tests: setup, planning, control, flow."""

from datetime import timedelta
import logging
from unittest.mock import patch

import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_mock_service,
)

from custom_components.smart_battery_planner.const import (
    CONF_CAPACITY_KWH,
    CONF_CHARGE_SWITCH,
    CONF_DISCHARGE_POWER_NUMBER,
    CONF_MAX_CHARGE_W,
    CONF_MAX_DISCHARGE_W,
    CONF_PRICE_SOURCE,
    CONF_SOC_ENTITY,
    DOMAIN,
)
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant, SupportsResponse
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.util import dt as dt_util

from .device_helpers import choose_price_sensor

OPTIONS = {
    CONF_SOC_ENTITY: "sensor.battery_soc",
    CONF_CAPACITY_KWH: 2.0,
    CONF_MAX_CHARGE_W: 800,
    CONF_MAX_DISCHARGE_W: 800,
    CONF_PRICE_SOURCE: "tibber",
    CONF_CHARGE_SWITCH: "switch.ac_charging",
    CONF_DISCHARGE_POWER_NUMBER: "number.output_power",
}


@pytest.fixture
async def tibber(hass: HomeAssistant):
    """Fake Tibber get_prices action: cheap now, expensive in 3 hours."""
    MockConfigEntry(domain="tibber").add_to_hass(hass)
    calls = []

    async def get_prices(call):
        calls.append(call.data)
        start = dt_util.start_of_local_day()
        now = dt_util.now()
        prices = []
        for i in range(48 * 4):
            ts = start + timedelta(minutes=15 * i)
            hours_from_now = (ts - now).total_seconds() / 3600
            price = 0.15 if -0.5 < hours_from_now < 1 else 0.45 if 3 < hours_from_now < 6 else 0.30
            prices.append({"start_time": ts, "price": price})
        return {"prices": {"Home": prices}}

    hass.services.async_register(
        "tibber", "get_prices", get_prices, supports_response=SupportsResponse.ONLY
    )
    return calls


async def test_expected_solar_power_per_day(hass: HomeAssistant, tibber) -> None:
    """The energy flow card shows the forecast of today and tomorrow, whole days."""
    hass.states.async_set("sensor.battery_soc", "20", {"unit_of_measurement": "%"})
    entry = MockConfigEntry(domain=DOMAIN, title="Battery", options=OPTIONS, unique_id="x")
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    day = dt_util.start_of_local_day()
    noon, late = day + timedelta(hours=12), day + timedelta(hours=23)
    series = [(noon, noon + timedelta(hours=1), 1.5), (late, late + timedelta(hours=2), 1.0)]
    entry.runtime_data._pv = series[:1]
    assert entry.runtime_data.pv_expected_days() == [1.5, None]
    entry.runtime_data._pv = series  # the second one reaches into tomorrow
    assert entry.runtime_data.pv_expected_days() == [2.0, 0.5]


async def test_setup_plans_and_controls(hass: HomeAssistant, tibber) -> None:
    """Cheap now + expensive later -> charge from grid, battery output 0."""
    hass.states.async_set("sensor.battery_soc", "20", {"unit_of_measurement": "%"})
    hass.states.async_set("switch.ac_charging", "off")
    hass.states.async_set("number.output_power", "300", {"min": 0, "max": 800, "step": 1})
    turn_on = async_mock_service(hass, "switch", "turn_on")
    set_value = async_mock_service(hass, "number", "set_value")

    entry = MockConfigEntry(domain=DOMAIN, title="Battery", options=OPTIONS, unique_id="x")
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.LOADED
    assert tibber

    assert hass.states.get("sensor.battery_action").state == "charge"
    assert hass.states.get("binary_sensor.battery_charge_from_grid").state == "on"
    assert hass.states.get("select.battery_mode").state == "auto"
    assert float(hass.states.get("sensor.battery_current_price").state) == 0.15
    assert float(hass.states.get("sensor.battery_target_state_of_charge").state) > 20
    assert len(turn_on) == 1 and turn_on[0].data["entity_id"] == "switch.ac_charging"

    # Compact per-slot plan for the dashboard card
    fc = hass.states.get("sensor.battery_action").attributes["forecast"]
    n = len(fc["t"])
    assert n > 0 and len(fc["a"]) == n and len(fc["p"]) == n
    assert len(fc["pv"]) == n and len(fc["l"]) == n and len(fc["s"]) == n + 1
    assert len(fc["sc"]) == n + 1  # planned cost of the stored energy
    assert len(fc["ex"]) == n and min(fc["ex"]) >= 0  # PV surplus to the grid ("cheap times")
    assert fc["fi"] == 0.0  # feed-in price (default)
    live = fc["live"]  # power sensors for the energy flow card
    assert live["grid"] == [] and live["out"] == [] and live["charge"] == [] and live["pv"] == []
    assert live["battery"] == [] and live["battery_sign"] == 1
    assert live["pv_days"] == [None, None]  # no solar forecast configured
    assert live["price"].startswith("sensor.") and live["savings"].startswith("sensor.")
    assert hasattr(hass.states.get(fc["sc_entity"]), "state")  # its history for the card
    assert fc["a"][0] == "c" and set(fc["a"]) <= set("chdf")
    assert fc["t"] == sorted(fc["t"]) and fc["end"] > fc["t"][-1]
    assert fc["soc_raw"] == "sensor.battery_soc"
    planning_soc = hass.states.get(fc["soc_entity"])  # SoC the planner uses (own sensor)
    assert fc["soc_entity"] != "sensor.battery_soc"
    assert planning_soc.attributes["source"] == "sensor"
    assert planning_soc.attributes["unit_of_measurement"] == "%"
    assert fc["day_start"] <= fc["t"][0]
    assert len(fc["past"]["t"]) == len(fc["past"]["p"])
    assert all(t < fc["t"][0] for t in fc["past"]["t"])
    assert set_value[-1].data["value"] == 0

    # Switching to "recommend only" releases the battery (stops grid charging).
    hass.states.async_set("switch.ac_charging", "on")
    turn_off = async_mock_service(hass, "switch", "turn_off")
    await hass.services.async_call(
        "select",
        "select_option",
        {"entity_id": "select.battery_mode", "option": "recommend_only"},
        blocking=True,
    )
    assert len(turn_off) == 1

    assert await hass.config_entries.async_unload(entry.entry_id)
    assert entry.state is ConfigEntryState.NOT_LOADED


async def test_no_prices_never_charges(hass: HomeAssistant) -> None:
    """Without a price source the battery is only used for self consumption."""
    MockConfigEntry(domain="tibber").add_to_hass(hass)  # but action not available
    hass.states.async_set("sensor.battery_soc", "50")
    hass.states.async_set("switch.ac_charging", "off")
    turn_on = async_mock_service(hass, "switch", "turn_on")
    entry = MockConfigEntry(domain=DOMAIN, title="Battery", options=OPTIONS, unique_id="x")
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    state = hass.states.get("sensor.battery_action")
    assert state.state == "discharge"
    assert state.attributes["status"] == "no_prices"
    assert not turn_on


async def test_config_flow(hass: HomeAssistant) -> None:
    """Full config flow with a price sensor."""
    hass.states.async_set("sensor.battery_soc", "55")
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})  # assistant
    assert result["type"] is FlowResultType.FORM
    assert result["description_placeholders"] == {"detected": "–"}
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {
            "name": "Balkon",
            CONF_SOC_ENTITY: "sensor.battery_soc",
            CONF_CAPACITY_KWH: 2.0,
            "min_soc": 10,
            "max_soc": 100,
            CONF_MAX_CHARGE_W: 800,
            CONF_MAX_DISCHARGE_W: 800,
            "round_trip_efficiency": 85,
            "use_measured_efficiency": True,
        },
    )
    assert result["step_id"] == "prices"
    result = await choose_price_sensor(hass, hass.config_entries.flow, result)
    assert result["step_id"] == "system"
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Balkon"
    assert result["options"]["price_entity"] == "sensor.price"
    assert "name" not in result["options"]


async def test_config_flow_tibber_missing(hass: HomeAssistant) -> None:
    """Tibber selected but not installed."""
    hass.states.async_set("sensor.battery_soc", "55")
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})  # assistant
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {
            "name": "x",
            CONF_SOC_ENTITY: "sensor.battery_soc",
            CONF_CAPACITY_KWH: 2,
            "min_soc": 10,
            "max_soc": 100,
            CONF_MAX_CHARGE_W: 800,
            CONF_MAX_DISCHARGE_W: 800,
            "round_trip_efficiency": 85,
            "use_measured_efficiency": True,
        },
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_PRICE_SOURCE: "tibber"}
    )
    assert result["errors"] == {"price_source": "tibber_missing"}


async def test_config_flow_unit_validation(hass: HomeAssistant) -> None:
    """Wrong units are reported with the expected unit."""
    hass.states.async_set("sensor.battery_soc", "55", {"unit_of_measurement": "%"})
    hass.states.async_set("sensor.voltage", "230", {"unit_of_measurement": "V"})
    hass.states.async_set("sensor.grid_energy", "1234", {"unit_of_measurement": "kWh"})
    hass.states.async_set("sensor.grid_power", "300", {"unit_of_measurement": "W"})
    hass.states.async_set("number.output_kw", "0.3", {"unit_of_measurement": "kW"})
    hass.states.async_set("sensor.price", "21", {"unit_of_measurement": "ct/kWh"})
    battery = {
        "name": "x",
        CONF_CAPACITY_KWH: 2,
        "min_soc": 10,
        "max_soc": 100,
        CONF_MAX_CHARGE_W: 800,
        CONF_MAX_DISCHARGE_W: 800,
        "round_trip_efficiency": 85,
        "use_measured_efficiency": True,
    }
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})  # assistant
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {**battery, CONF_SOC_ENTITY: "sensor.voltage"}
    )
    assert result["errors"] == {CONF_SOC_ENTITY: "unit_percent"}
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {**battery, CONF_SOC_ENTITY: "sensor.battery_soc"}
    )
    result = await choose_price_sensor(hass, hass.config_entries.flow, result)
    assert result["step_id"] == "system"
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_DISCHARGE_POWER_NUMBER: "number.output_kw"}
    )
    assert result["errors"] == {CONF_DISCHARGE_POWER_NUMBER: "unit_watt"}
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {
            "grid_power_entity": "sensor.grid_energy",
            "advanced": {"charge_energy_entity": ["sensor.grid_power"]},
        },
    )
    assert result["errors"] == {"grid_power_entity": "unit_power", "base": "unit_energy"}
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"grid_power_entity": "sensor.grid_power", "advanced": {}}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY


def _flat_tibber(hass: HomeAssistant, price_fn) -> None:
    MockConfigEntry(domain="tibber").add_to_hass(hass)

    async def get_prices(call):
        start = dt_util.start_of_local_day()
        return {
            "prices": {
                "Home": [
                    {"start_time": start + timedelta(minutes=15 * i), "price": price_fn(i)}
                    for i in range(48 * 4)
                ]
            }
        }

    hass.services.async_register(
        "tibber", "get_prices", get_prices, supports_response=SupportsResponse.ONLY
    )


async def test_negative_price_forces_charging(hass: HomeAssistant) -> None:
    """Flat prices, but negative right now -> charge although no later benefit."""
    now_index = int((dt_util.now() - dt_util.start_of_local_day()).total_seconds() // 900)
    _flat_tibber(hass, lambda i: -0.02 if i == now_index else 0.30)
    hass.states.async_set("sensor.battery_soc", "50", {"unit_of_measurement": "%"})
    hass.states.async_set("switch.ac_charging", "off")
    turn_on = async_mock_service(hass, "switch", "turn_on")
    entry = MockConfigEntry(domain=DOMAIN, title="Battery", options=OPTIONS, unique_id="x")
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert hass.states.get("sensor.battery_action").state == "charge"
    assert turn_on


async def test_grid_friendly_feed_in_morning(hass: HomeAssistant, freezer) -> None:
    """Little morning sun: PV is fed in (output follows PV), battery charges at the peak."""
    freezer.move_to("2026-06-15T16:02:00+00:00")  # 09:02 local (US/Pacific in tests)
    _flat_tibber(hass, lambda i: 0.30)
    hass.states.async_set("sensor.battery_soc", "20", {"unit_of_measurement": "%"})
    hass.states.async_set("sensor.pv1", "600", {"unit_of_measurement": "W"})
    hass.states.async_set("number.output_power", "0", {"min": 0, "max": 800, "step": 1})
    set_value = async_mock_service(hass, "number", "set_value")

    day = dt_util.start_of_local_day()
    forecast = [
        (
            dt_util.as_utc(day + timedelta(hours=h)),
            dt_util.as_utc(day + timedelta(hours=h + 1)),
            kwh,
        )
        for h, kwh in ((9, 0.6), (10, 1.0), (11, 1.0), (12, 1.0), (13, 1.0))
    ]
    options = {
        **OPTIONS,
        "grid_friendly": True,
        "pv_production_entity": ["sensor.pv1"],
        "pv_forecast_entry": "dummy",
    }
    entry = MockConfigEntry(domain=DOMAIN, title="Battery", options=options, unique_id="x")
    entry.add_to_hass(hass)
    with patch(
        "custom_components.smart_battery_planner.coordinator.async_fetch_pv_forecast",
        return_value=forecast,
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
    state = hass.states.get("sensor.battery_action")
    assert state.state == "feed_in"
    assert any(b["action"] in ("hold", "discharge") for b in state.attributes["plan"])
    assert set_value[-1].data == {"entity_id": "number.output_power", "value": 600}

    # PV rises -> output follows (rate limit applies, so allow the interval to pass)
    hass.states.async_set("number.output_power", "600", {"min": 0, "max": 800, "step": 1})
    freezer.tick(60)
    hass.states.async_set("sensor.pv1", "700", {"unit_of_measurement": "W"})
    await hass.async_block_till_done()
    assert set_value[-1].data["value"] == 700


async def test_remove_deletes_stored_data(hass: HomeAssistant, hass_storage) -> None:
    """Removing the integration leaves no stored data behind."""
    hass.states.async_set("sensor.battery_soc", "50")
    entry = MockConfigEntry(domain=DOMAIN, title="Battery", options=OPTIONS, unique_id="x")
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    key = f"{DOMAIN}.{entry.entry_id}"
    await hass.config_entries.async_unload(entry.entry_id)
    assert key in hass_storage  # saved on unload
    await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done()
    assert key not in hass_storage


class _Lines(logging.Handler):
    def __init__(self) -> None:
        super().__init__(logging.INFO)
        self.lines: list[str] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.lines.append(record.getMessage())

    def count(self, text: str) -> int:
        return sum(text in line for line in self.lines)


async def test_missing_sources_logged_once(hass: HomeAssistant, freezer) -> None:
    """A missing price source or state of charge is logged once, and once when it is back."""
    log = _Lines()
    logger = logging.getLogger("custom_components.smart_battery_planner")
    logger.addHandler(log)
    logger.setLevel(logging.INFO)
    MockConfigEntry(domain="tibber").add_to_hass(hass)  # but the action is missing
    hass.states.async_set("sensor.battery_soc", "unavailable")
    entry = MockConfigEntry(domain=DOMAIN, title="Battery", options=OPTIONS, unique_id="x")
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    coordinator = entry.runtime_data
    for _ in range(3):
        freezer.tick(timedelta(minutes=20))
        await coordinator.async_refresh()
    assert log.count("price source unavailable") == 1
    assert log.count("state of charge unavailable") == 1
    hass.states.async_set("sensor.battery_soc", "50")
    await coordinator.async_refresh()
    await coordinator.async_refresh()
    assert log.count("state of charge available again") == 1
    logger.removeHandler(log)
    logger.setLevel(logging.NOTSET)

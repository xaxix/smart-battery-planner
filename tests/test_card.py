"""The dashboard card is served by Home Assistant's web server."""

import re

from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.smart_battery_planner import (
    CARD_URL,
    DEVICES_CARD_URL,
    FLOW_CARD_URL,
    FLOW_DESIGNS_FILE,
    FLOW_DESIGNS_URL,
    HOUSE_VIEW_DIR,
    HOUSE_VIEW_URL,
    LANGUAGES_URL,
    PRICE_CARD_URL,
    TEXTS_URL,
)
from custom_components.smart_battery_planner.const import DOMAIN
from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component


async def test_card_is_served(hass: HomeAssistant, hass_client) -> None:
    """After setup the card JS is available at its URL."""
    assert await async_setup_component(hass, "http", {})
    hass.states.async_set("sensor.soc", "50", {"unit_of_measurement": "%"})
    entry = MockConfigEntry(
        domain=DOMAIN,
        unique_id="sensor.soc",
        options={
            "soc_entity": "sensor.soc",
            "capacity_kwh": 2.0,
            "max_charge_power": 800,
            "max_discharge_power": 800,
            "price_source": "sensor",
            "price_entity": "sensor.price",
        },
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    client = await hass_client()
    response = await client.get(CARD_URL)
    assert response.status == 200
    body = await response.text()
    assert "customElements.define" in body
    assert "smart-battery-planner-card" in body

    response = await client.get(PRICE_CARD_URL)
    assert response.status == 200
    body = await response.text()
    assert "smart-battery-planner-price-card" in body

    response = await client.get(FLOW_CARD_URL)
    assert response.status == 200
    assert "smart-battery-planner-flow-card" in await response.text()

    response = await client.get(DEVICES_CARD_URL)
    assert response.status == 200
    assert "smart-battery-planner-devices-card" in await response.text()

    response = await client.get(FLOW_DESIGNS_URL)  # loaded by the flow card on demand
    assert response.status == 200
    assert "export const DESIGNS" in await response.text()

    response = await client.get(TEXTS_URL)  # loaded by every card and the sidebar
    assert response.status == 200 and "export const texts" in await response.text()
    response = await client.get(f"{LANGUAGES_URL}/en.json")
    assert (await response.json())["plan_card"]["name"]
    assert (await client.get(f"{LANGUAGES_URL}/xx.json")).status == 404

    response = await client.get(f"{HOUSE_VIEW_URL}/house-summer-sun.webp")
    assert response.status == 200
    assert (await response.read())[8:12] == b"WEBP"


def test_house_view_pictures_complete() -> None:
    """Every building, season and light has its picture and a cut-out per device."""
    source = FLOW_DESIGNS_FILE.read_text(encoding="utf-8")
    expected = set()
    for building in ("house", "flat"):
        view = source.split(f"  {building}: {{", 1)[1].split("\n  },", 1)[0]
        devices = re.findall(r"(\w+): \[", view.split("devices: {", 1)[1])
        for season in ("spring", "summer", "autumn", "winter"):
            for light in ("sun", "overcast", "dawn", "night"):
                name = f"{building}-{season}-{light}"
                expected |= {name, *(f"{name}-{device}" for device in devices)}
    assert len(expected) == 112
    assert {path.stem for path in HOUSE_VIEW_DIR.iterdir()} == expected

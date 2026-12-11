"""Smart Battery Planner: price, PV and load aware home battery scheduling."""

from __future__ import annotations

import logging
from pathlib import Path

from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store
from homeassistant.loader import async_get_integration

from . import settings
from .const import DOMAIN, STORAGE_VERSION
from .coordinator import SmartBatteryConfigEntry, SmartBatteryCoordinator

_LOGGER = logging.getLogger(__name__)

CARD_URL = f"/{DOMAIN}/smart-battery-planner-card.js"
CARD_FILE = Path(__file__).parent / "frontend" / "smart-battery-planner-card.js"
PRICE_CARD_URL = f"/{DOMAIN}/smart-battery-planner-price-card.js"
PRICE_CARD_FILE = Path(__file__).parent / "frontend" / "smart-battery-planner-price-card.js"
FLOW_CARD_URL = f"/{DOMAIN}/smart-battery-planner-flow-card.js"
FLOW_CARD_FILE = Path(__file__).parent / "frontend" / "smart-battery-planner-flow-card.js"
PANEL_URL = f"/{DOMAIN}/smart-battery-planner-panel.js"
PANEL_FILE = Path(__file__).parent / "frontend" / "smart-battery-planner-panel.js"
PANEL_PATH = "smart-battery-planner"

PLATFORMS: list[Platform] = [
    Platform.BINARY_SENSOR,
    Platform.BUTTON,
    Platform.SELECT,
    Platform.SENSOR,
]


async def async_setup_entry(hass: HomeAssistant, entry: SmartBatteryConfigEntry) -> bool:
    """Set up Smart Battery Planner from a config entry."""
    await _async_register_card(hass)
    await _async_register_panel(hass)
    coordinator = SmartBatteryCoordinator(hass, entry)
    await coordinator.async_load()
    entry.runtime_data = coordinator
    entry.async_on_unload(coordinator.async_shutdown)
    await coordinator.async_config_entry_first_refresh()
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: SmartBatteryConfigEntry) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_remove_entry(hass: HomeAssistant, entry: SmartBatteryConfigEntry) -> None:
    """Delete the stored data; remove the sidebar entry together with the last instance."""
    await Store(hass, STORAGE_VERSION, f"{DOMAIN}.{entry.entry_id}").async_remove()
    if hass.config_entries.async_entries(DOMAIN) or not hass.data.pop(f"{DOMAIN}_panel", False):
        return
    from homeassistant.components.frontend import async_remove_panel  # noqa: PLC0415

    async_remove_panel(hass, PANEL_PATH)


def _sidebar_title(hass: HomeAssistant) -> str:
    """Sidebar entry in the server language (custom panels have no translations)."""
    language = str(hass.config.language or "en").lower()
    return "Batterieplaner" if language.startswith("de") else "Battery planner"


async def _async_register_panel(hass: HomeAssistant) -> None:
    """Sidebar page with overview and settings (admins only), plus its websocket API."""
    if not hass.data.get(f"{DOMAIN}_ws"):
        try:
            settings.async_register(hass)
        except (AttributeError, KeyError, TypeError, ValueError) as err:
            _LOGGER.warning("Panel API could not be registered: %s", err)
            return
        hass.data[f"{DOMAIN}_ws"] = True
    if (
        hass.data.get(f"{DOMAIN}_panel")
        or hass.http is None
        or "frontend" not in hass.config.components
    ):
        return
    try:
        from homeassistant.components import panel_custom  # noqa: PLC0415

        version = (await async_get_integration(hass, DOMAIN)).version
        await panel_custom.async_register_panel(
            hass,
            frontend_url_path=PANEL_PATH,
            webcomponent_name="smart-battery-planner-panel",
            module_url=f"{PANEL_URL}?v={version}",
            sidebar_title=_sidebar_title(hass),
            sidebar_icon="mdi:home-battery",
            require_admin=True,
        )
    except (ImportError, AttributeError, KeyError, RuntimeError, TypeError, ValueError) as err:
        # The planner works without the panel; never fail the setup because of it.
        _LOGGER.warning("Sidebar panel could not be registered: %s", err)
        return
    hass.data[f"{DOMAIN}_panel"] = True


async def _async_register_card(hass: HomeAssistant) -> None:
    """Serve the dashboard card and load it in the frontend (once per start)."""
    if hass.data.get(f"{DOMAIN}_card") or hass.http is None:
        return
    try:
        from homeassistant.components.frontend import add_extra_js_url  # noqa: PLC0415
        from homeassistant.components.http import StaticPathConfig  # noqa: PLC0415

        version = (await async_get_integration(hass, DOMAIN)).version
        await hass.http.async_register_static_paths(
            [
                StaticPathConfig(CARD_URL, str(CARD_FILE), cache_headers=False),
                StaticPathConfig(PRICE_CARD_URL, str(PRICE_CARD_FILE), cache_headers=False),
                StaticPathConfig(FLOW_CARD_URL, str(FLOW_CARD_FILE), cache_headers=False),
                StaticPathConfig(PANEL_URL, str(PANEL_FILE), cache_headers=False),
            ]
        )
        # Version in the URL so browsers pick up a new card after an update.
        add_extra_js_url(hass, f"{CARD_URL}?v={version}")
        add_extra_js_url(hass, f"{PRICE_CARD_URL}?v={version}")
        add_extra_js_url(hass, f"{FLOW_CARD_URL}?v={version}")
    except (ImportError, KeyError, RuntimeError) as err:
        _LOGGER.warning("Dashboard card could not be registered: %s", err)
        return
    hass.data[f"{DOMAIN}_card"] = True

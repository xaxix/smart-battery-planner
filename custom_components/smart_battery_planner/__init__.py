"""Smart Battery Planner: price, PV and load aware home battery scheduling."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from homeassistant.config_entries import (
    SIGNAL_CONFIG_ENTRY_CHANGED,
    ConfigEntry,
    ConfigEntryChange,
    ConfigEntryState,
)
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import ConfigEntryError
from homeassistant.helpers import config_validation as cv, issue_registry as ir
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.storage import Store
from homeassistant.helpers.typing import ConfigType
from homeassistant.loader import async_get_integration

from . import actions, designs, devices, languages, settings
from .const import DOMAIN, STORAGE_VERSION
from .coordinator import SmartBatteryConfigEntry, SmartBatteryCoordinator

_LOGGER = logging.getLogger(__name__)

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

CARD_URL = f"/{DOMAIN}/smart-battery-planner-card.js"
CARD_FILE = Path(__file__).parent / "frontend" / "smart-battery-planner-card.js"
PRICE_CARD_URL = f"/{DOMAIN}/smart-battery-planner-price-card.js"
PRICE_CARD_FILE = Path(__file__).parent / "frontend" / "smart-battery-planner-price-card.js"
DEVICES_CARD_URL = f"/{DOMAIN}/smart-battery-planner-devices-card.js"
DEVICES_CARD_FILE = Path(__file__).parent / "frontend" / "smart-battery-planner-devices-card.js"
FLOW_CARD_URL = f"/{DOMAIN}/smart-battery-planner-flow-card.js"
FLOW_CARD_FILE = Path(__file__).parent / "frontend" / "smart-battery-planner-flow-card.js"
# Loaded by the flow card only if another design than "Standard" is chosen.
FLOW_DESIGNS_URL = f"/{DOMAIN}/smart-battery-planner-flow-designs.js"
FLOW_DESIGNS_FILE = Path(__file__).parent / "frontend" / "smart-battery-planner-flow-designs.js"
HOUSE_VIEW_URL = f"/{DOMAIN}/house-view"
HOUSE_VIEW_DIR = Path(__file__).parent / "frontend" / "house-view"
TEXTS_URL = f"/{DOMAIN}/smart-battery-planner-texts.js"
TEXTS_FILE = Path(__file__).parent / "frontend" / "smart-battery-planner-texts.js"
LANGUAGES_URL = f"/{DOMAIN}/texts"
LANGUAGES_DIR = Path(__file__).parent / "frontend" / "texts"
PANEL_URL = f"/{DOMAIN}/smart-battery-planner-panel.js"
PANEL_FILE = Path(__file__).parent / "frontend" / "smart-battery-planner-panel.js"
PANEL_PATH = "smart-battery-planner"

SUBENTRIES = f"{DOMAIN}_subentries"  # hass.data: devices of every instance as it was started
# States in which a changed device needs a restart of the instance.
RELOAD_STATES = (
    ConfigEntryState.LOADED,
    ConfigEntryState.SETUP_ERROR,
    ConfigEntryState.SETUP_RETRY,
)

PLATFORMS: list[Platform] = [
    Platform.BINARY_SENSOR,
    Platform.BUTTON,
    Platform.SELECT,
    Platform.SENSOR,
]


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Register the action and the device listener, also while no instance is loaded."""
    actions.async_register(hass)
    await languages.async_load(hass)
    hass.data[SUBENTRIES] = {}
    own_designs = Path(hass.config.path(*designs.OWN_DIR))
    await hass.async_add_executor_job(designs.create_own_folder, own_designs)
    _async_reload_on_device_change(hass)
    return True


def _subentry_data(entry: ConfigEntry) -> dict[str, tuple[str, dict[str, Any]]]:
    """Snapshot of the subentries (Home Assistant changes them in place)."""
    return {key: (sub.title, dict(sub.data)) for key, sub in entry.subentries.items()}


@callback
def _async_reload_on_device_change(hass: HomeAssistant) -> None:
    """Reload an instance when one of its devices was added, changed or removed.

    Registered once for all instances: an instance that could not start because a device
    is missing has to start as soon as it was added. The options flow reloads by itself,
    which rules out an update listener.
    """

    @callback
    def changed(change: ConfigEntryChange, entry: ConfigEntry) -> None:
        if (
            change is ConfigEntryChange.UPDATED
            and entry.domain == DOMAIN
            and entry.state in RELOAD_STATES
            and _subentry_data(entry) != hass.data[SUBENTRIES].get(entry.entry_id)
        ):
            hass.config_entries.async_schedule_reload(entry.entry_id)

    async_dispatcher_connect(hass, SIGNAL_CONFIG_ENTRY_CHANGED, changed)


@callback
def _async_sync_devices(hass: HomeAssistant, entry: SmartBatteryConfigEntry) -> None:
    """Bring devices and options together, report what does not work."""
    first = entry.entry_id not in hass.data[SUBENTRIES]
    synced = devices.sync(hass, entry, first)
    hass.data[SUBENTRIES][entry.entry_id] = _subentry_data(entry)
    _async_issue(hass, entry, "devices_not_created", not synced)
    missing = devices.missing_devices(entry.options)
    for kind in devices.REQUIRED:
        _async_issue(hass, entry, f"{kind}_missing", kind in missing)
    if missing:
        raise ConfigEntryError(
            translation_domain=DOMAIN,
            translation_key=f"{missing[0]}_missing",
            translation_placeholders={"title": entry.title},
        )


@callback
def _async_issue(hass: HomeAssistant, entry: ConfigEntry, key: str, active: bool) -> None:
    issue_id = f"{key}_{entry.entry_id}"
    if not active:
        ir.async_delete_issue(hass, DOMAIN, issue_id)
        return
    ir.async_create_issue(
        hass,
        DOMAIN,
        issue_id,
        is_fixable=False,
        severity=ir.IssueSeverity.ERROR,
        translation_key=key,
        translation_placeholders={"title": entry.title},
    )


async def async_setup_entry(hass: HomeAssistant, entry: SmartBatteryConfigEntry) -> bool:
    """Set up Smart Battery Planner from a config entry."""
    await _async_register_card(hass)
    await _async_register_panel(hass)
    _async_sync_devices(hass, entry)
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
    hass.data[SUBENTRIES].pop(entry.entry_id, None)
    for key in ("devices_not_created", *(f"{kind}_missing" for kind in devices.REQUIRED)):
        ir.async_delete_issue(hass, DOMAIN, f"{key}_{entry.entry_id}")
    await Store(hass, STORAGE_VERSION, f"{DOMAIN}.{entry.entry_id}").async_remove()
    if hass.config_entries.async_entries(DOMAIN) or not hass.data.pop(f"{DOMAIN}_panel", False):
        return
    from homeassistant.components.frontend import async_remove_panel  # noqa: PLC0415

    async_remove_panel(hass, PANEL_PATH)
    own_designs = Path(hass.config.path(*designs.OWN_DIR))
    await hass.async_add_executor_job(designs.remove_own_folder, own_designs)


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
            sidebar_title=languages.names(hass).sidebar,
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
                StaticPathConfig(DEVICES_CARD_URL, str(DEVICES_CARD_FILE), cache_headers=False),
                StaticPathConfig(FLOW_CARD_URL, str(FLOW_CARD_FILE), cache_headers=False),
                StaticPathConfig(FLOW_DESIGNS_URL, str(FLOW_DESIGNS_FILE), cache_headers=False),
                StaticPathConfig(HOUSE_VIEW_URL, str(HOUSE_VIEW_DIR), cache_headers=True),
                StaticPathConfig(TEXTS_URL, str(TEXTS_FILE), cache_headers=False),
                StaticPathConfig(LANGUAGES_URL, str(LANGUAGES_DIR), cache_headers=False),
                StaticPathConfig(PANEL_URL, str(PANEL_FILE), cache_headers=False),
            ]
        )
        # Version in the URL so browsers pick up a new card after an update.
        add_extra_js_url(hass, f"{CARD_URL}?v={version}")
        add_extra_js_url(hass, f"{PRICE_CARD_URL}?v={version}")
        add_extra_js_url(hass, f"{DEVICES_CARD_URL}?v={version}")
        add_extra_js_url(hass, f"{FLOW_CARD_URL}?v={version}")
    except (ImportError, KeyError, RuntimeError) as err:
        _LOGGER.warning("Dashboard card could not be registered: %s", err)
        return
    hass.data[f"{DOMAIN}_card"] = True

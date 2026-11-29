"""Operating mode selector."""

from __future__ import annotations

from homeassistant.components.select import SelectEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import Mode
from .coordinator import SmartBatteryConfigEntry
from .entity import SmartBatteryEntity

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SmartBatteryConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the mode select."""
    async_add_entities([ModeSelect(entry.runtime_data, "mode")])


class ModeSelect(SmartBatteryEntity, SelectEntity):
    """Select how the planner acts."""

    _attr_options = [mode.value for mode in Mode]

    @property
    def current_option(self) -> str:
        """Return the active mode."""
        return self.coordinator.mode.value

    async def async_select_option(self, option: str) -> None:
        """Change the mode."""
        await self.coordinator.async_set_mode(Mode(option))

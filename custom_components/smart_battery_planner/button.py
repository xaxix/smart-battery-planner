"""Button: start counting the savings from zero."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import SmartBatteryConfigEntry
from .entity import SmartBatteryEntity

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SmartBatteryConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the reset button."""
    async_add_entities([ResetSavingsButton(entry.runtime_data, "reset_savings")])


class ResetSavingsButton(SmartBatteryEntity, ButtonEntity):
    """Reset the savings counters (e.g. after a setup change)."""

    _attr_entity_category = EntityCategory.CONFIG

    async def async_press(self) -> None:
        """Reset and save."""
        await self.coordinator.async_reset_savings()

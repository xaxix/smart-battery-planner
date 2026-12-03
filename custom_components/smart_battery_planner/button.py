"""Buttons: start savings, efficiency measurement or PV comparison from scratch."""

from __future__ import annotations

from collections.abc import Awaitable, Callable

from homeassistant.components.button import ButtonEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import SmartBatteryConfigEntry, SmartBatteryCoordinator
from .entity import SmartBatteryEntity

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SmartBatteryConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the reset button."""
    coordinator = entry.runtime_data
    async_add_entities(
        [
            ResetButton(coordinator, "reset_savings", coordinator.async_reset_savings),
            ResetButton(coordinator, "reset_efficiency", coordinator.async_reset_efficiency),
            ResetButton(coordinator, "reset_pv_learning", coordinator.async_reset_pv_learning),
        ]
    )


class ResetButton(SmartBatteryEntity, ButtonEntity):
    """Start a measurement from scratch (savings, efficiency, PV comparison)."""

    _attr_entity_category = EntityCategory.CONFIG

    def __init__(
        self,
        coordinator: SmartBatteryCoordinator,
        key: str,
        action: Callable[[], Awaitable[None]],
    ) -> None:
        """Initialize."""
        super().__init__(coordinator, key)
        self._action = action

    async def async_press(self) -> None:
        """Reset and save."""
        await self._action()

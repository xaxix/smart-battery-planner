"""Binary sensors: what the battery should do right now."""

from __future__ import annotations

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import Action
from .coordinator import SmartBatteryConfigEntry, SmartBatteryCoordinator
from .entity import SmartBatteryEntity

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SmartBatteryConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up binary sensors."""
    coordinator = entry.runtime_data
    async_add_entities(
        [
            ActionBinarySensor(coordinator, "grid_charging", Action.CHARGE),
            ActionBinarySensor(coordinator, "discharge_allowed", Action.DISCHARGE),
        ]
    )


class ActionBinarySensor(SmartBatteryEntity, BinarySensorEntity):
    """On while the given action is active."""

    def __init__(self, coordinator: SmartBatteryCoordinator, key: str, action: Action) -> None:
        """Initialize."""
        super().__init__(coordinator, key)
        self._action = action

    @property
    def is_on(self) -> bool:
        """Return True if the action is active."""
        return self.coordinator.data.action is self._action

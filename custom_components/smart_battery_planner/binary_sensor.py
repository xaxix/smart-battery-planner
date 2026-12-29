"""Binary sensors: what the battery should do right now."""

from __future__ import annotations

from homeassistant.components.binary_sensor import (
    DOMAIN as BINARY_SENSOR_DOMAIN,
    BinarySensorEntity,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import DOMAIN, Action
from .coordinator import SmartBatteryConfigEntry, SmartBatteryCoordinator
from .entity import SmartBatteryEntity

PARALLEL_UPDATES = 0
LONG_ABSENCE = "long_absence"


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SmartBatteryConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up binary sensors."""
    coordinator = entry.runtime_data
    entities: list[BinarySensorEntity] = [
        ActionBinarySensor(coordinator, "grid_charging", Action.CHARGE),
        ActionBinarySensor(coordinator, "discharge_allowed", Action.DISCHARGE),
    ]
    if coordinator.presence_config is not None:
        entities.append(LongAbsenceSensor(coordinator, LONG_ABSENCE))
    else:
        _remove_long_absence(hass, entry)
    async_add_entities(entities)


def _remove_long_absence(hass: HomeAssistant, entry: SmartBatteryConfigEntry) -> None:
    """Without a presence entity in the settings there is no absence to show."""
    registry = er.async_get(hass)
    unique_id = f"{entry.entry_id}_{LONG_ABSENCE}"
    if entity_id := registry.async_get_entity_id(BINARY_SENSOR_DOMAIN, DOMAIN, unique_id):
        registry.async_remove(entity_id)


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


class LongAbsenceSensor(SmartBatteryEntity, BinarySensorEntity):
    """On while the plan uses the base load because of a long absence."""

    @property
    def is_on(self) -> bool:
        """Return True during a long absence."""
        return self.coordinator.data.away

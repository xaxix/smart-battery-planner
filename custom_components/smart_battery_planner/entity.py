"""Base entity."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .appliances import Appliance
from .const import DOMAIN
from .coordinator import SmartBatteryCoordinator


class SmartBatteryEntity(CoordinatorEntity[SmartBatteryCoordinator]):
    """Common entity for all platforms."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: SmartBatteryCoordinator, key: str) -> None:
        """Initialize."""
        super().__init__(coordinator)
        entry = coordinator.config_entry
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_translation_key = key
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=entry.title,
            manufacturer="Smart Battery Planner",
            model="Battery optimizer",
            entry_type=DeviceEntryType.SERVICE,
        )


class ApplianceEntity(CoordinatorEntity[SmartBatteryCoordinator]):
    """Entity of a household appliance (config subentry), a device of its own."""

    _attr_has_entity_name = True

    def __init__(
        self, coordinator: SmartBatteryCoordinator, appliance: Appliance, key: str
    ) -> None:
        """Initialize."""
        super().__init__(coordinator)
        self.appliance = appliance
        self._attr_unique_id = f"{appliance.id}_{key}"
        self._attr_translation_key = key
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, appliance.id)},
            name=appliance.name,
            manufacturer="Smart Battery Planner",
            model="Appliance",
            entry_type=DeviceEntryType.SERVICE,
            via_device=(DOMAIN, coordinator.config_entry.entry_id),
        )

"""Entité de base Biathlon Live."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import ATTRIBUTION, CALENDAR_URL, DOMAIN
from .coordinator import BiathlonCoordinator


class BiathlonEntity(CoordinatorEntity[BiathlonCoordinator]):
    _attr_has_entity_name = True
    _attr_attribution = ATTRIBUTION

    def __init__(self, coordinator: BiathlonCoordinator, platform: str, key: str) -> None:
        super().__init__(coordinator)
        entry = coordinator.config_entry
        self.entity_id = f"{platform}.biathlon_{key}"
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name="Biathlon",
            manufacturer="IBU Datacenter",
            entry_type=DeviceEntryType.SERVICE,
            configuration_url=CALENDAR_URL,
        )

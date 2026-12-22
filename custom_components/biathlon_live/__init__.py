"""Intégration Biathlon Live : calendrier et classements de la Coupe du monde (IBU)."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant

from .coordinator import BiathlonCoordinator

PLATFORMS: list[Platform] = [Platform.SENSOR, Platform.CALENDAR, Platform.SELECT]

type BiathlonConfigEntry = ConfigEntry[BiathlonCoordinator]


async def async_setup_entry(hass: HomeAssistant, entry: BiathlonConfigEntry) -> bool:
    coordinator = BiathlonCoordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: BiathlonConfigEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)

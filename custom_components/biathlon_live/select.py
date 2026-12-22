"""Listes déroulantes pour choisir les athlètes à ajouter à la carte du classement."""

from __future__ import annotations

from homeassistant.components.select import SelectEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import EntityCategory
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity

from . import BiathlonConfigEntry
from .coordinator import BiathlonCoordinator
from .entity import BiathlonEntity

NONE_OPTION = "Aucun"
FOLLOWED_SLOTS = 3


async def async_setup_entry(
    hass: HomeAssistant,
    entry: BiathlonConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    async_add_entities(
        FollowedAthleteSelect(entry.runtime_data, category, slot)
        for category in ("hommes", "femmes")
        for slot in range(1, FOLLOWED_SLOTS + 1)
    )


class FollowedAthleteSelect(BiathlonEntity, SelectEntity, RestoreEntity):
    _attr_icon = "mdi:account-star"
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, coordinator: BiathlonCoordinator, category: str, slot: int) -> None:
        super().__init__(coordinator, "select", f"suivi_{category}_{slot}")
        self._attr_name = f"Suivi {category} {slot}"
        self._category = category
        self._current = NONE_OPTION

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        if (last := await self.async_get_last_state()) and last.state not in (
            "unknown",
            "unavailable",
        ):
            self._current = last.state

    @property
    def options(self) -> list[str]:
        names = {r["nom"] for r in self.coordinator.data.classements[self._category]}
        if self._current != NONE_OPTION:
            names.add(self._current)  # garde le choix même si l'athlète n'est plus classé
        return [NONE_OPTION, *sorted(names)]

    @property
    def current_option(self) -> str:
        return self._current

    async def async_select_option(self, option: str) -> None:
        self._current = option
        self.async_write_ha_state()

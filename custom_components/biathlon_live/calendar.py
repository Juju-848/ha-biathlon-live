"""Calendriers Biathlon Live : étapes et courses."""

from __future__ import annotations

from datetime import datetime, timedelta

from homeassistant.components.calendar import CalendarEntity, CalendarEvent
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from . import BiathlonConfigEntry
from .coordinator import BiathlonCoordinator
from .entity import BiathlonEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: BiathlonConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data
    async_add_entities([StageCalendar(coordinator), RaceCalendar(coordinator)])


class _BiathlonCalendar(BiathlonEntity, CalendarEntity):
    def _events(self) -> list[CalendarEvent]:
        raise NotImplementedError

    @property
    def event(self) -> CalendarEvent | None:
        now = dt_util.now()
        return next((e for e in self._events() if e.end_datetime_local > now), None)

    async def async_get_events(
        self, hass: HomeAssistant, start_date: datetime, end_date: datetime
    ) -> list[CalendarEvent]:
        return [
            e
            for e in self._events()
            if e.end_datetime_local > start_date and e.start_datetime_local < end_date
        ]


class StageCalendar(_BiathlonCalendar):
    """Une étape = un évènement sur la journée entière, de la 1re à la dernière course."""

    _attr_name = "Étapes"
    _attr_icon = "mdi:ski-cross-country"

    def __init__(self, coordinator: BiathlonCoordinator) -> None:
        super().__init__(coordinator, "calendar", "etapes")

    def _events(self) -> list[CalendarEvent]:
        return [
            CalendarEvent(
                start=dt_util.as_local(e["debut"]).date(),
                end=dt_util.as_local(e["fin"]).date() + timedelta(days=1),
                summary=f"Biathlon – {e['nom']}",
                location=", ".join(x for x in (e["lieu"], e["pays"]) if x),
                uid=e["id"],
            )
            for e in self.coordinator.data.etapes
        ]


class RaceCalendar(_BiathlonCalendar):
    _attr_name = "Courses"
    _attr_icon = "mdi:timer-outline"

    def __init__(self, coordinator: BiathlonCoordinator) -> None:
        super().__init__(coordinator, "calendar", "courses")

    def _events(self) -> list[CalendarEvent]:
        return [
            CalendarEvent(
                start=c["debut"],
                end=c["fin"],
                summary=f"Biathlon {c['nom']} – {e['nom']}",
                location=", ".join(x for x in (e["lieu"], e["pays"]) if x),
                uid=c["id"],
            )
            for e in self.coordinator.data.etapes
            for c in e["courses"]
        ]

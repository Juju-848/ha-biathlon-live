"""Capteurs Biathlon Live."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from . import BiathlonConfigEntry
from .coordinator import BiathlonCoordinator
from .entity import BiathlonEntity


def _iso(value: datetime) -> str:
    return dt_util.as_local(value).isoformat()


def _races_attr(stage: dict[str, Any]) -> list[dict[str, Any]]:
    return [
        {
            "code": c["code"],
            "categorie": c["categorie"],
            "nom": c["nom"],
            "debut": _iso(c["debut"]),
            "fin": _iso(c["fin"]),
        }
        for c in stage["courses"]
    ]


def _stage_attr(stage: dict[str, Any]) -> dict[str, Any]:
    return {
        "type": stage["type"],
        "manche": stage["manche"],
        "nom": stage["nom"],
        "lieu": stage["lieu"],
        "pays": stage["pays"],
        "pays_iso": stage["pays_iso"],
        "debut": _iso(stage["debut"]),
        "fin": _iso(stage["fin"]),
    }


async def async_setup_entry(
    hass: HomeAssistant,
    entry: BiathlonConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    c = entry.runtime_data
    async_add_entities(
        [
            NextStageSensor(c),
            NextRaceSensor(c),
            RemainingStagesSensor(c),
            StandingsSensor(c, "hommes", "Classement hommes"),
            StandingsSensor(c, "femmes", "Classement femmes"),
            StandingsSensor(c, "nations_hommes", "Classement nations hommes"),
            StandingsSensor(c, "nations_femmes", "Classement nations femmes"),
        ]
    )


class NextStageSensor(BiathlonEntity, SensorEntity):
    _attr_icon = "mdi:ski-cross-country"
    _attr_name = "Prochaine étape"
    _unrecorded_attributes = frozenset({"courses"})

    def __init__(self, coordinator: BiathlonCoordinator) -> None:
        super().__init__(coordinator, "sensor", "prochaine_etape")

    @property
    def native_value(self) -> str | None:
        stage = self.coordinator.data.next_stage(dt_util.utcnow())
        return stage["nom"] if stage else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        now = dt_util.utcnow()
        attrs: dict[str, Any] = {"saison": self.coordinator.data.saison}
        if stage := self.coordinator.data.next_stage(now):
            attrs |= _stage_attr(stage)
            attrs["en_cours"] = stage["debut"] <= now
            attrs["courses"] = _races_attr(stage)
        return attrs


class NextRaceSensor(BiathlonEntity, SensorEntity):
    _attr_device_class = SensorDeviceClass.TIMESTAMP
    _attr_icon = "mdi:timer-outline"
    _attr_name = "Prochaine course"

    def __init__(self, coordinator: BiathlonCoordinator) -> None:
        super().__init__(coordinator, "sensor", "prochaine_course")

    @property
    def native_value(self) -> datetime | None:
        found = self.coordinator.data.next_race(dt_util.utcnow())
        return found[1]["debut"] if found else None

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        found = self.coordinator.data.next_race(dt_util.utcnow())
        if not found:
            return None
        stage, race = found
        return {
            "course": race["nom"],
            "code": race["code"],
            "categorie": race["categorie"],
            "fin": _iso(race["fin"]),
            "etape": stage["nom"],
        }


class RemainingStagesSensor(BiathlonEntity, SensorEntity):
    _attr_icon = "mdi:calendar-range"
    _attr_name = "Étapes restantes"
    _unrecorded_attributes = frozenset({"calendrier"})

    def __init__(self, coordinator: BiathlonCoordinator) -> None:
        super().__init__(coordinator, "sensor", "etapes_restantes")

    @property
    def native_value(self) -> int:
        now = dt_util.utcnow()
        return sum(e["fin"] > now for e in self.coordinator.data.etapes)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        data = self.coordinator.data
        return {
            "saison": data.saison,
            "donnees_du": data.donnees_du,
            "total_etapes": len(data.etapes),
            "calendrier": [
                {**_stage_attr(e), "courses": _races_attr(e)} for e in data.etapes
            ],
        }


class StandingsSensor(BiathlonEntity, SensorEntity):
    """État = leader ; le classement complet est en attribut."""

    _attr_icon = "mdi:podium"
    _unrecorded_attributes = frozenset({"classement"})

    def __init__(self, coordinator: BiathlonCoordinator, key: str, name: str) -> None:
        super().__init__(coordinator, "sensor", f"classement_{key}")
        self._attr_name = name
        self._key = key

    @property
    def native_value(self) -> str | None:
        rows = self.coordinator.data.classements[self._key]
        return rows[0]["nom"] if rows else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        data = self.coordinator.data
        return {
            "saison": data.saison_classement,
            "donnees_du": data.donnees_du,
            "saison_precedente": data.saison_classement is not None
            and data.saison_classement != data.saison,
            "classement": data.classements[self._key],
        }

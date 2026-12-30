"""Coordinateur de mise à jour Biathlon Live."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta
import json
import logging
from pathlib import Path
from typing import Any

import aiohttp

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_API_KEY
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .const import (
    API_BASE,
    API_KEY_HEADER,
    DISCIPLINE_STANDINGS,
    DOMAIN,
    LEVEL_WORLD_CUP,
    PHOTO_URL,
    SNAPSHOT_FILE,
    STANDINGS,
    UPDATE_INTERVAL,
    UPDATE_INTERVAL_RACE,
)
from .parse import parse_discipline, parse_photo_url, parse_stage, parse_standings

_LOGGER = logging.getLogger(__name__)


class AccessDenied(UpdateFailed):
    """L'IBU refuse l'accès à ses données."""


async def fetch_json(
    session: aiohttp.ClientSession, path: str, params: dict[str, Any] | None, key: str | None
) -> Any:
    """Interroge l'IBU. La clé ne voyage que dans l'en-tête, jamais dans l'adresse."""
    try:
        async with session.get(
            f"{API_BASE}/{path}",
            params=params,
            headers={API_KEY_HEADER: key} if key else None,
            # Avec une clé, pas de redirection : elle pourrait partir vers un autre site
            allow_redirects=not key,
            timeout=aiohttp.ClientTimeout(total=30),
        ) as resp:
            if resp.status in (401, 403):
                raise AccessDenied(
                    f"L'IBU refuse l'accès à ses données ({path}, HTTP {resp.status}) : "
                    + ("la clé n'est pas acceptée" if key else "le service exige une clé")
                )
            resp.raise_for_status()
            return await resp.json(content_type=None)
    except (aiohttp.ClientError, TimeoutError, ValueError) as err:
        raise UpdateFailed(f"Erreur API IBU ({path}) : {err}") from err


def _load_snapshot() -> dict[str, Any]:
    return json.loads((Path(__file__).parent / "data" / SNAPSHOT_FILE).read_text("utf-8"))


@dataclass
class BiathlonData:
    """Données consolidées."""

    saison: str
    saison_classement: str | None
    etapes: list[dict[str, Any]] = field(default_factory=list)
    classements: dict[str, list[dict[str, Any]]] = field(default_factory=dict)
    # Date du relevé quand les données viennent de la copie, None si elles sont en direct
    donnees_du: str | None = None

    def next_stage(self, now: datetime) -> dict[str, Any] | None:
        return next((e for e in self.etapes if e["fin"] > now), None)

    def next_race(self, now: datetime) -> tuple[dict[str, Any], dict[str, Any]] | None:
        races = [(e, c) for e in self.etapes for c in e["courses"] if c["fin"] > now]
        return min(races, key=lambda x: x[1]["debut"], default=None)


class BiathlonCoordinator(DataUpdateCoordinator[BiathlonData]):
    """Récupère calendrier et classements depuis biathlonresults.com."""

    config_entry: ConfigEntry

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=UPDATE_INTERVAL,
        )
        self._session = async_get_clientsession(hass)
        self._key: str | None = entry.data.get(CONF_API_KEY)
        # Épreuves des étapes terminées : elles ne changent plus
        self._past_races: dict[str, list[dict[str, Any]]] = {}
        self._photo_url = PHOTO_URL
        self._snapshot: dict[str, Any] | None = None
        self._denied_logged = False

    def _from_snapshot(self, path: str, params: dict[str, Any]) -> Any:
        snap = self._snapshot
        if path == "Seasons":
            return [snap["saison"]]
        if path == "Events":
            return snap["events"]
        if path == "Competitions":
            return snap["competitions"].get(params["EventId"])
        if path == "CupResults":
            return snap["cups"].get(params["CupId"])
        return None

    async def _get(self, path: str, params: dict[str, Any] | None = None) -> Any:
        if self._snapshot is not None:
            return self._from_snapshot(path, params or {})
        return await fetch_json(self._session, path, params, self._key)

    async def _races(self, event_id: str, end: datetime | None) -> list[dict[str, Any]]:
        if event_id in self._past_races:
            return self._past_races[event_id]
        races = await self._get("Competitions", {"EventId": event_id}) or []
        if races and end and end + timedelta(days=2) < dt_util.utcnow():
            self._past_races[event_id] = races
        return races

    async def _update_photo_url(self, rows: list[dict[str, Any]]) -> None:
        """Suit l'adresse des photos : l'IBU l'a déjà changée en cours de saison."""
        try:
            athlete = await self._get("CISBios", {"IBUId": rows[0]["IBUId"]})
        except UpdateFailed as err:
            _LOGGER.debug("Adresse des photos non vérifiée : %s", err)
            return
        self._photo_url = parse_photo_url(athlete) or self._photo_url

    async def _standings(self, season_id: str) -> dict[str, list[dict[str, Any]]]:
        async def cup(code: str) -> Any:
            return await self._get("CupResults", {"CupId": f"BT{season_id}SWRLCP__{code}"})

        standings: dict[str, list[dict[str, Any]]] = {}
        for key, code in STANDINGS.items():
            raw = await cup(code)
            nations = key.startswith("nations")
            disciplines = {}
            if not nations and (raw or {}).get("Rows"):
                if key == "hommes":
                    await self._update_photo_url(raw["Rows"])
                # code[:2] : catégorie (SM ou SW)
                disciplines = {
                    d: parse_discipline(await cup(f"{code[:2]}{d}")) for d in DISCIPLINE_STANDINGS
                }
            standings[key] = parse_standings(raw, nations, disciplines, self._photo_url)
        return standings

    async def _async_update_data(self) -> BiathlonData:
        """Données en direct, sinon copie datée si l'IBU refuse l'accès."""
        self._snapshot = None
        try:
            data = await self._fetch()
        except AccessDenied as err:
            if not self._denied_logged:
                _LOGGER.warning("%s. Utilisation des dernières données relevées", err)
                self._denied_logged = True
            if self._key:
                # Clé expirée ou révoquée : Home Assistant propose d'en saisir une autre
                self.config_entry.async_start_reauth(self.hass)
            self._snapshot = await self.hass.async_add_executor_job(_load_snapshot)
            data = await self._fetch()
            data.donnees_du = self._snapshot["releve"]
        else:
            self._denied_logged = False
        return data

    async def _fetch(self) -> BiathlonData:
        seasons = sorted(
            await self._get("Seasons") or [], key=lambda s: s["SortOrder"], reverse=True
        )
        idx = next((i for i, s in enumerate(seasons) if s.get("IsCurrent")), None)
        if idx is None:
            raise UpdateFailed("Aucune saison en cours renvoyée par l'IBU")
        season = seasons[idx]

        events = await self._get(
            "Events", {"SeasonId": season["SeasonId"], "Level": LEVEL_WORLD_CUP}
        )
        stages = []
        for event in events or []:
            end = dt_util.parse_datetime(event.get("EndDate") or "")
            stage = parse_stage(event, await self._races(event["EventId"], end))
            if stage:
                stages.append(stage)
        stages.sort(key=lambda e: e["debut"])

        # Avant la 1re course, le classement affiché est celui de la saison précédente
        standings: dict[str, list[dict[str, Any]]] = {}
        standings_season: str | None = None
        for candidate in seasons[idx : idx + 2]:
            standings = await self._standings(candidate["SeasonId"])
            if standings["hommes"] or standings["femmes"]:
                standings_season = candidate["Description"]
                break

        now = dt_util.utcnow()
        racing = any(
            c["debut"] - timedelta(minutes=30) <= now <= c["fin"] + timedelta(hours=2)
            for e in stages
            for c in e["courses"]
        )
        self.update_interval = UPDATE_INTERVAL_RACE if racing else UPDATE_INTERVAL
        return BiathlonData(season["Description"], standings_season, stages, standings)

"""Coordinateur de mise à jour Biathlon Live."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta
import logging
from typing import Any

import aiohttp

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .const import (
    AFTER_RACE,
    CALENDAR_URL,
    DOMAIN,
    FETCH_INTERVAL,
    HOME_URL,
    PAGE_STANDINGS,
    STANDINGS,
    UPDATE_INTERVAL,
    UPDATE_INTERVAL_RACE,
)
from .parse import parse_home, parse_page, parse_stage, parse_standings

_LOGGER = logging.getLogger(__name__)


@dataclass
class BiathlonData:
    """Données consolidées."""

    saison: str
    # Seuls les premiers du général sont dans les pages de l'IBU, sans les nations
    saison_classement: str | None = None
    etapes: list[dict[str, Any]] = field(default_factory=list)
    classements: dict[str, list[dict[str, Any]]] = field(
        default_factory=lambda: {key: [] for key in STANDINGS}
    )

    def next_stage(self, now: datetime) -> dict[str, Any] | None:
        return next((e for e in self.etapes if e["fin"] > now), None)

    def next_race(self, now: datetime) -> tuple[dict[str, Any], dict[str, Any]] | None:
        races = [(e, c) for e in self.etapes for c in e["courses"] if c["fin"] > now]
        return min(races, key=lambda x: x[1]["debut"], default=None)


class BiathlonCoordinator(DataUpdateCoordinator[BiathlonData]):
    """Lit deux pages publiques de l'IBU, quelques fois par jour."""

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
        # La page ne donne que les horaires d'une étape : ceux déjà lus sont gardés
        self._store: Store[dict[str, Any]] = Store(hass, 1, f"{DOMAIN}.{entry.entry_id}")
        self._page: dict[str, Any] | None = None
        self._fetched: datetime | None = None
        self._failing = False
        self._standings_failing = False

    async def _async_setup(self) -> None:
        self._page = await self._store.async_load()

    async def async_remove_store(self) -> None:
        await self._store.async_remove()

    async def _read[T](self, url: str, parse: Callable[[str], T]) -> T:
        try:
            async with self._session.get(url, timeout=aiohttp.ClientTimeout(total=30)) as resp:
                resp.raise_for_status()
                return parse(await resp.text())
        except (aiohttp.ClientError, TimeoutError, UnicodeDecodeError) as err:
            raise UpdateFailed(f"Page de l'IBU inaccessible ({url}) : {err}") from err
        except (ValueError, KeyError, TypeError, AttributeError) as err:
            raise UpdateFailed(
                f"Page de l'IBU illisible, son format a changé ({url}) : {err!r}"
            ) from err

    async def _fetch(self) -> dict[str, Any]:
        page = await self._read(CALENDAR_URL, parse_page)
        old = self._page or {}
        ids = {event["EventId"] for event in page["events"]}
        known = {k: v for k, v in old.get("races", {}).items() if k in ids}
        page["races"] = known | page["races"]
        try:
            page["standings"] = await self._read(HOME_URL, parse_home)
        except UpdateFailed as err:
            # Le calendrier ne dépend pas du classement
            if not self._standings_failing:
                _LOGGER.warning("%s. Le dernier classement lu est gardé", err)
            self._standings_failing = True
            page["standings"] = old.get("standings")
        else:
            self._standings_failing = False
        return page

    def _due(self, now: datetime) -> bool:
        """Toutes les 6 heures, et une fois après chaque course."""
        if (last := self._fetched) is None or now - last >= FETCH_INTERVAL:
            return True
        return any(
            last < c["fin"] + AFTER_RACE <= now for e in self.data.etapes for c in e["courses"]
        )

    async def _async_update_data(self) -> BiathlonData:
        now = dt_util.utcnow()
        if self._due(now):
            try:
                self._page = await self._fetch()
            except UpdateFailed as err:
                if self._page is None:
                    raise
                if not self._failing:
                    _LOGGER.warning("%s. Le dernier calendrier lu est gardé", err)
                self._failing = True
            else:
                self._failing = False
                self._fetched = now
                await self._store.async_save(self._page)

        page = self._page
        stages = [
            stage
            for event in page["events"]
            if (stage := parse_stage(event, page["races"].get(event["EventId"], [])))
        ]
        stages.sort(key=lambda e: e["debut"])
        racing = any(
            c["debut"] - timedelta(minutes=30) <= now <= c["fin"] + timedelta(minutes=30)
            for e in stages
            for c in e["courses"]
        )
        self.update_interval = UPDATE_INTERVAL_RACE if racing else UPDATE_INTERVAL
        data = BiathlonData(page["season"], etapes=stages)
        if top := page.get("standings"):
            data.saison_classement = top["season"]
            for key in PAGE_STANDINGS:
                data.classements[key] = parse_standings(top[key])
        return data

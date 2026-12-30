"""Lecture de la page calendrier de l'IBU (sans dépendance à Home Assistant)."""

from __future__ import annotations

from datetime import datetime, timedelta
import json
import re
from typing import Any

from .const import (
    CATEGORIES,
    COUNTRIES,
    DEFAULT_DURATION,
    DISCIPLINES,
    DURATIONS,
    ISO2,
    PLACES,
)


def parse_dt(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value)
    except ValueError:
        return None


def _int(value: Any) -> int | None:
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


_PAGE_DATA = re.compile(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', re.DOTALL)


def parse_page(html: str) -> dict[str, Any]:
    """Saison, étapes et horaires de l'étape affichée, inclus dans la page."""
    if not (found := _PAGE_DATA.search(html)):
        raise ValueError("données absentes de la page")
    props = json.loads(found[1])["props"]["pageProps"]
    events = props["eventInitialState"]["events"]
    if not events:
        raise ValueError("aucune étape dans la page")
    shown = (props["eventInitialState"].get("selectedEvent") or {}).get("EventId")
    races = props.get("competitionsInitialState")
    # Vérifie que les courses sont bien celles de l'étape affichée
    races = [
        r
        for r in (races if isinstance(races, list) else [])
        if shown and str(r.get("RaceId") or "").startswith(shown)
    ]
    return {
        "season": props["seasonInitialState"]["currentSeason"]["Description"],
        "events": events,
        "races": {shown: races} if races else {},
    }


def parse_race(raw: dict[str, Any]) -> dict[str, Any] | None:
    """Transforme une épreuve de l'IBU en course."""
    start = parse_dt(raw.get("StartTime"))
    if start is None:
        return None
    code = raw.get("DisciplineId") or ""
    category = CATEGORIES.get(raw.get("catId") or "")
    name = DISCIPLINES.get(code)
    if name is None:
        name = raw.get("ShortDescription") or code
    elif category and not (code == "SR" and category == "mixte"):
        name = f"{name} {category}"
    return {
        "id": raw.get("RaceId"),
        "code": code,
        "categorie": category,
        "nom": name,
        "debut": start,
        "fin": start + timedelta(minutes=DURATIONS.get(code, DEFAULT_DURATION)),
        "statut": raw.get("StatusText"),
    }


def parse_stage(raw: dict[str, Any], races_raw: list[dict[str, Any]]) -> dict[str, Any] | None:
    """Transforme un événement de l'IBU et ses épreuves en étape."""
    races = sorted(
        (r for x in races_raw or [] if (r := parse_race(x))), key=lambda r: r["debut"]
    )
    if races:
        start, end = races[0]["debut"], max(r["fin"] for r in races)
    else:
        # StartDate est le jour d'arrivée des équipes : on préfère la 1re course si connue
        start = parse_dt(raw.get("FirstCompetitionDate")) or parse_dt(raw.get("StartDate"))
        end = parse_dt(raw.get("EndDate"))
        if end:
            # L'IBU indique midi : l'étape dure jusqu'au soir du dernier jour
            end = end.replace(hour=20)
        if start is None:
            return None
        if end is None or end <= start:
            end = start + timedelta(days=1)

    place = (raw.get("ShortDescription") or raw.get("Organizer") or "").strip()
    place = PLACES.get(place, place)
    classification = raw.get("EventClassificationId") or ""
    if classification.endswith("CH"):
        kind, name = "mondiaux", f"Championnats du monde – {place}"
    elif classification.endswith("OG"):
        kind, name = "jeux", f"Jeux olympiques – {place}"
    else:
        kind, name = "coupe_du_monde", place
    nat = raw.get("Nat") or ""
    return {
        "id": raw.get("EventId"),
        "type": kind,
        "manche": _int(raw.get("EventSeriesNr")),
        "nom": name,
        "lieu": place,
        "pays": COUNTRIES.get(nat) or raw.get("NatLong"),
        "pays_iso": ISO2.get(nat),
        "debut": start,
        "fin": end,
        "courses": races,
    }

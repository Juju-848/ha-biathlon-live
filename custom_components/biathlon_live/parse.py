"""Transformation des réponses de l'API IBU (sans dépendance à Home Assistant)."""

from __future__ import annotations

from datetime import datetime, timedelta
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


def parse_race(raw: dict[str, Any]) -> dict[str, Any] | None:
    """Transforme une épreuve de /Competitions en course."""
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
    """Transforme un événement de /Events et ses épreuves en étape."""
    races = sorted(
        (r for x in races_raw or [] if (r := parse_race(x))), key=lambda r: r["debut"]
    )
    if races:
        start, end = races[0]["debut"], max(r["fin"] for r in races)
    else:
        # StartDate est le jour d'arrivée des équipes : on préfère la 1re course si connue
        start = parse_dt(raw.get("FirstCompetitionDate")) or parse_dt(raw.get("StartDate"))
        end = parse_dt(raw.get("EndDate"))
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


def parse_discipline(raw: dict[str, Any] | None) -> dict[str, dict[str, int | None]]:
    """Position et points par athlète dans un classement de discipline."""
    return {
        x["IBUId"]: {"position": _int(x.get("Rank")), "points": _int(x.get("Score")) or 0}
        for x in (raw or {}).get("Rows") or []
        if x.get("IBUId")
    }


def parse_photo_url(raw: dict[str, Any] | None) -> str | None:
    """Modèle d'adresse des photos, d'après la fiche d'un athlète (/CISBios)."""
    ibu_id, url = (raw or {}).get("IBUId"), (raw or {}).get("PhotoURI")
    if not ibu_id or not url or ibu_id not in url:
        return None
    return url.replace(ibu_id, "{}")


def parse_standings(
    raw: dict[str, Any] | None,
    nations: bool = False,
    disciplines: dict[str, dict[str, dict[str, int | None]]] | None = None,
    photo_url: str | None = None,
) -> list[dict[str, Any]]:
    """Lignes d'un classement de /CupResults."""
    out: list[dict[str, Any]] = []
    disciplines = disciplines or {}
    for x in (raw or {}).get("Rows") or []:
        ibu_id = x.get("IBUId")
        nat = x.get("Nat") or ""
        row: dict[str, Any] = {
            "position": _int(x.get("Rank")),
            "pays": nat,
            "pays_iso": ISO2.get(nat),
            "points": _int(x.get("Score")) or 0,
        }
        if nations:
            row["nom"] = x.get("Name")
        else:
            given = (x.get("GivenName") or "").strip()
            family = (x.get("FamilyName") or "").strip().title()
            row["nom"] = f"{given} {family}".strip() or x.get("Name")
            row["prenom"] = given
            row["nom_famille"] = family
            row["photo"] = photo_url.replace("{}", ibu_id) if photo_url and ibu_id else None
            row["disciplines"] = {
                code: ranks[ibu_id] for code, ranks in disciplines.items() if ibu_id in ranks
            }
        out.append(row)
    out.sort(key=lambda r: r["position"] or 999)
    leader = out[0]["points"] if out else 0
    for row in out:
        row["ecart_leader"] = leader - row["points"]
    return out

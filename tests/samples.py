"""Saison fictive au format de l'IBU : lieux et horaires inventés."""

from datetime import datetime, timedelta
import json


def _race(event: str, cat: str, disc: str, start: str) -> dict:
    return {"RaceId": f"{event}{cat}{disc}", "catId": cat, "DisciplineId": disc,
            "StartTime": start, "StatusText": "Scheduled", "ShortDescription": f"{cat} {disc}"}


def _event(event: str, nr: str, place: str, nat: str, country: str, races: list) -> tuple:
    races = [_race(event, *r) for r in races]
    first = datetime.fromisoformat(races[0]["StartTime"])
    return {
        "SeasonId": "2627", "EventId": event, "EventSeriesNr": nr, "ShortDescription": place,
        "Nat": nat, "NatLong": country, "EventClassificationId": event[:2] + event[6:12],
        "StartDate": (first - timedelta(days=2)).isoformat(),
        "EndDate": races[-1]["StartTime"][:10] + "T12:00:00Z", "FirstCompetitionDate": races[0]["StartTime"],
    }, races


_STAGES = [
    _event("BT2627SWRLCP01", "1 ", "Nordheim", "NOR", "Norway", [
        ("SM", "SP", "2026-11-28T12:00:00Z"), ("SW", "SP", "2026-11-28T15:00:00Z"),
        ("SM", "PU", "2026-11-29T12:00:00Z"), ("SW", "PU", "2026-11-29T15:00:00Z")]),
    _event("BT2627SWRLCP02", "2 ", "Valbrune", "FRA", "France", [
        ("SM", "SP", "2027-01-02T10:25:00Z"), ("SW", "SP", "2027-01-02T13:10:00Z"),
        ("SM", "MS", "2027-01-03T10:30:00Z"), ("SW", "MS", "2027-01-03T13:15:00Z")]),
    _event("BT2627SWRLCH__", "", "Otepaa", "EST", "Estonia", [
        ("MX", "RL", "2027-02-10T14:00:00Z"), ("SM", "SP", "2027-02-12T14:00:00Z"),
        ("SW", "SP", "2027-02-13T14:00:00Z"), ("SM", "RL", "2027-02-20T14:00:00Z"),
        ("SW", "MS", "2027-02-21T14:00:00Z")]),
    _event("BT2627SWRLCP03", "3 ", "Sonnberg", "AUT", "Austria", [
        ("SM", "IN", "2027-03-18T12:00:00Z"), ("SW", "IN", "2027-03-19T12:00:00Z"),
        ("MX", "SR", "2027-03-21T12:00:00Z")]),
]


SEASON = {"SeasonId": "2627", "Description": "2026/2027"}
EVENTS = [event for event, _ in _STAGES]


def _rows(*rows: tuple) -> list[dict]:
    return [{"Rank": rank, "ResultOrder": i, "GivenName": given, "FamilyName": family.upper(),
             "Nat": nat, "Score": str(score), "IBUId": f"BTTEST{family.upper()}"}
            for i, (rank, given, family, nat, score) in enumerate(rows, 1)]


def home(season: str = "2627") -> str:
    """Page d'accueil de l'IBU, avec les trois premiers de chaque classement."""
    men = _rows(("1", "Nils", "Fjellstad", "NOR", 451), ("2", "Luc", "Moreau", "FRA", 425),
                ("=2", "Karl", "Steinbach", "GER", 425))
    women = _rows(("1", "Anna", "Lindmark", "SWE", 440), ("2", "Clara", "Fontaine", "FRA", 410),
                  ("3", "Ingrid", "Solheim", "NOR", 380))
    data = {"props": {"pageProps": {"fallbackSeasonState": {"standings": {
        "men": {"CupId": f"BT{season}SWRLCP__SMTS", "Rows": men},
        "women": {"CupId": f"BT{season}SWRLCP__SWTS", "Rows": women}}}}}}
    return f'<html><script id="__NEXT_DATA__" type="application/json">{json.dumps(data)}</script></html>'


def page(shown: int = 1, races_of: int | None = None) -> str:
    """Page calendrier de l'IBU, avec les horaires d'une seule étape."""
    data = {"props": {"pageProps": {
        "eventInitialState": {"events": EVENTS, "selectedEvent": EVENTS[shown]},
        "seasonInitialState": {"currentSeason": SEASON},
        "competitionsInitialState": _STAGES[shown if races_of is None else races_of][1],
    }}}
    return f'<html><script id="__NEXT_DATA__" type="application/json">{json.dumps(data)}</script></html>'

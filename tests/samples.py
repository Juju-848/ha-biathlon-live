"""Saison fictive au format de l'IBU : athlètes, lieux et points inventés."""

from datetime import datetime, timedelta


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
        "EndDate": races[-1]["StartTime"], "FirstCompetitionDate": races[0]["StartTime"],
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


def _cup(rows: list[tuple]) -> dict:
    out = []
    for rank, (given, family, nat, score) in enumerate(rows, 1):
        ident = f"BTTEST{family.upper()}" if given else nat
        out.append({"Rank": str(rank), "IBUId": ident, "Name": f"{family.upper()} {given}".strip()
                    if given else family, "FamilyName": family.upper(), "GivenName": given,
                    "Nat": nat, "Score": str(score)})
    return {"Rows": out}


_MEN = [("Nils", "Fjellstad", "NOR", 451), ("Luc", "Moreau", "FRA", 425),
        ("Karl", "Steinbach", "GER", 390), ("Lars", "Bergqvist", "SWE", 350),
        ("Theo", "Garnier", "FRA", 300), ("Paul", "Lacroix", "FRA", 210)]
_WOMEN = [("Anna", "Lindmark", "SWE", 440), ("Clara", "Fontaine", "FRA", 410),
          ("Ingrid", "Solheim", "NOR", 380), ("Eva", "Kofler", "ITA", 320),
          ("Lea", "Rousset", "FRA", 280)]


def _discipline(rows: list[tuple], points: int) -> dict:
    # Les deux premiers du général sont inversés
    order = [rows[1], rows[0], *rows[2:]]
    return _cup([(g, f, n, points - 20 * i) for i, (g, f, n, _) in enumerate(order)])


SEASON = {"SeasonId": "2627", "Description": "2026/2027", "SortOrder": 149, "IsCurrent": True}
EVENTS = [event for event, _ in _STAGES]
COMPETITIONS = {event["EventId"]: races for event, races in _STAGES}
CUPS = {
    "BT2627SWRLCP__SMTS": _cup(_MEN),
    "BT2627SWRLCP__SWTS": _cup(_WOMEN),
    "BT2627SWRLCP__SMNC": _cup([("", "Norway", "NOR", 2400), ("", "France", "FRA", 2300)]),
    "BT2627SWRLCP__SWNC": _cup([("", "France", "FRA", 2350), ("", "Sweden", "SWE", 2200)]),
    **{f"BT2627SWRLCP__SM{d}": _discipline(_MEN, 200) for d in ("SP", "PU", "IN", "MS")},
    **{f"BT2627SWRLCP__SW{d}": _discipline(_WOMEN, 200) for d in ("SP", "PU", "IN", "MS")},
}
LEADER = CUPS["BT2627SWRLCP__SMTS"]["Rows"][0]["IBUId"]
SECOND = CUPS["BT2627SWRLCP__SMTS"]["Rows"][1]["IBUId"]

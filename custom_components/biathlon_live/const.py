"""Constantes de l'intégration Biathlon Live."""

from datetime import timedelta

DOMAIN = "biathlon_live"

# Pages publiques lues par l'intégration, et citées comme source
CALENDAR_URL = "https://www.biathlonworld.com/calendar"
# L'accueil contient les trois premiers du classement général
HOME_URL = "https://www.biathlonworld.com/"
# Photo publique d'un athlète, chargée par le navigateur ({} = identifiant IBU)
PHOTO_URL = "https://bthreports.blob.core.windows.net/pub/athletes/{}.png"
ATTRIBUTION = "Source: IBU Datacenter"

# clé -> nom dans la page d'accueil ; les nations n'y sont pas
PAGE_STANDINGS: dict[str, str] = {"hommes": "men", "femmes": "women"}
STANDINGS: tuple[str, ...] = ("hommes", "femmes", "nations_hommes", "nations_femmes")

DISCIPLINES: dict[str, str] = {
    "SP": "Sprint",
    "PU": "Poursuite",
    "IN": "Individuel",
    "SI": "Individuel court",
    "MS": "Mass start",
    "RL": "Relais",
    "SR": "Relais mixte simple",
}
CATEGORIES: dict[str, str] = {"SM": "hommes", "SW": "femmes", "MX": "mixte"}

# L'API ne donne pas d'heure de fin : durées estimées, en minutes
DURATIONS: dict[str, int] = {
    "SP": 80,
    "PU": 45,
    "IN": 100,
    "SI": 90,
    "MS": 45,
    "RL": 85,
    "SR": 45,
}
DEFAULT_DURATION = 90

# Codes pays de l'IBU (CIO) -> ISO 3166 alpha-2, pour les drapeaux
ISO2: dict[str, str] = {
    "ARG": "AR", "ARM": "AM", "AUS": "AU", "AUT": "AT", "BEL": "BE", "BIH": "BA",
    "BLR": "BY", "BRA": "BR", "BUL": "BG", "CAN": "CA", "CHI": "CL", "CHN": "CN",
    "CRO": "HR", "CZE": "CZ", "DEN": "DK", "ESP": "ES", "EST": "EE", "FIN": "FI",
    "FRA": "FR", "GBR": "GB", "GEO": "GE", "GER": "DE", "GRE": "GR", "GRL": "GL",
    "HUN": "HU", "IRL": "IE", "ISL": "IS", "ITA": "IT", "JPN": "JP", "KAZ": "KZ",
    "KGZ": "KG", "KOR": "KR", "LAT": "LV", "LIE": "LI", "LTU": "LT", "MDA": "MD",
    "MGL": "MN", "MKD": "MK", "NED": "NL", "NOR": "NO", "NZL": "NZ", "POL": "PL",
    "ROU": "RO", "RUS": "RU", "SLO": "SI", "SRB": "RS", "SUI": "CH", "SVK": "SK",
    "SWE": "SE", "TUR": "TR", "UKR": "UA", "USA": "US",
}  # fmt: skip

# Pays hôtes en français ; à défaut, le nom anglais de l'IBU est gardé
COUNTRIES: dict[str, str] = {
    "AUT": "Autriche", "CAN": "Canada", "CHN": "Chine", "CZE": "Tchéquie",
    "EST": "Estonie", "FIN": "Finlande", "FRA": "France", "GER": "Allemagne",
    "ITA": "Italie", "KOR": "Corée du Sud", "NOR": "Norvège", "SLO": "Slovénie",
    "SUI": "Suisse", "SWE": "Suède", "USA": "États-Unis",
}  # fmt: skip
# Lieux que l'IBU publie sans leurs accents
PLACES: dict[str, str] = {"Oestersund": "Östersund", "Otepaa": "Otepää"}

# Lecture des pages de l'IBU, et une fois de plus après chaque course
FETCH_INTERVAL = timedelta(hours=6)
AFTER_RACE = timedelta(minutes=45)
# Calcul local de l'étape et de la course suivantes, sans requête
UPDATE_INTERVAL = timedelta(minutes=30)
UPDATE_INTERVAL_RACE = timedelta(minutes=5)

"""Constantes de l'intégration Biathlon Live."""

from datetime import timedelta

DOMAIN = "biathlon_live"

API_BASE = "https://biathlonresults.com/modules/sportapi/api"
# En-tête attendu par l'IBU ; la clé est saisie par l'utilisateur, jamais livrée avec le code
API_KEY_HEADER = "apikey"
# Adresse des photos si l'IBU ne la donne pas ({} = identifiant de l'athlète)
PHOTO_URL = "https://bthreports.blob.core.windows.net/pub/athletes/{}.png"

# Copie des réponses de l'IBU, utilisée quand le service refuse l'accès
SNAPSHOT_FILE = "saison_2627.json"

# Niveau 1 = Coupe du monde, Championnats du monde et Jeux olympiques
LEVEL_WORLD_CUP = 1

# clé -> code du classement dans l'identifiant IBU (BT<saison>SWRLCP__<code>)
STANDINGS: dict[str, str] = {
    "hommes": "SMTS",
    "femmes": "SWTS",
    "nations_hommes": "SMNC",
    "nations_femmes": "SWNC",
}

# Classements par discipline, joints au général de chaque athlète
DISCIPLINE_STANDINGS: tuple[str, ...] = ("SP", "PU", "IN", "MS")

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

UPDATE_INTERVAL = timedelta(hours=1)
# Rafraîchissement plus fréquent autour d'une course
UPDATE_INTERVAL_RACE = timedelta(minutes=10)

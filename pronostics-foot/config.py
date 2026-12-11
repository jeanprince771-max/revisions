"""Configuration générale : championnats, identifiants par source, durées de cache."""
import os
from pathlib import Path

from dotenv import load_dotenv

RACINE = Path(__file__).resolve().parent
load_dotenv(RACINE / ".env")

DOSSIER_DATA = RACINE / "data"
DOSSIER_DATA.mkdir(exist_ok=True)
BASE_SQLITE = DOSSIER_DATA / "pronos.sqlite"

API_FOOTBALL_KEY = os.getenv("API_FOOTBALL_KEY", "").strip()
FOOTBALL_DATA_ORG_KEY = os.getenv("FOOTBALL_DATA_ORG_KEY", "").strip()
ODDS_API_KEY = os.getenv("ODDS_API_KEY", "").strip()
SAISON_EN_COURS = int(os.getenv("SAISON_EN_COURS", "2026"))
UNDERSTAT_ACTIF = os.getenv("UNDERSTAT_ACTIF", "0") == "1"

# Un championnat = ses identifiants dans chaque source.
CHAMPIONNATS = {
    "PL": {"nom": "Premier League", "pays": "Angleterre", "fdcouk": "E0", "api_football": 39,
           "fdorg": "PL", "odds_api": "soccer_epl"},
    "LIGA": {"nom": "Liga", "pays": "Espagne", "fdcouk": "SP1", "api_football": 140,
             "fdorg": "PD", "odds_api": "soccer_spain_la_liga"},
    "SA": {"nom": "Serie A", "pays": "Italie", "fdcouk": "I1", "api_football": 135,
           "fdorg": "SA", "odds_api": "soccer_italy_serie_a"},
    "BL": {"nom": "Bundesliga", "pays": "Allemagne", "fdcouk": "D1", "api_football": 78,
           "fdorg": "BL1", "odds_api": "soccer_germany_bundesliga"},
    "L1": {"nom": "Ligue 1", "pays": "France", "fdcouk": "F1", "api_football": 61,
           "fdorg": "FL1", "odds_api": "soccer_france_ligue_one"},
}

# Coupes d'Europe (API-Football) pour la fatigue de milieu de semaine.
COUPES_EUROPE = {2: "Ligue des champions", 3: "Europa League", 848: "Conference League"}

# Durée de validité du cache, en secondes, par type de donnée.
TTL = {
    "calendrier": 12 * 3600,
    "resultats": 12 * 3600,
    "cotes": 6 * 3600,
    "blessures": 6 * 3600,
    "compositions": 15 * 60,
    "joueurs": 6 * 24 * 3600,
    "stats_match": 30 * 24 * 3600,
    "entraineurs": 7 * 24 * 3600,
    "historique": 24 * 3600,
}

# Quotas gratuits (limites basses pour garder une marge).
QUOTAS = {
    "api_football": {"par_jour": 95, "par_minute": 9},
    "football_data_org": {"par_jour": 10_000, "par_minute": 9},
    "odds_api": {"par_mois": 480},
}

# Derbys : paires de clubs (noms normalisés football-data.co.uk). Liste à compléter librement.
DERBYS = {
    ("Arsenal", "Tottenham"), ("Liverpool", "Everton"), ("Man United", "Man City"),
    ("Chelsea", "Tottenham"), ("Arsenal", "Chelsea"), ("Newcastle", "Sunderland"),
    ("Real Madrid", "Ath Madrid"), ("Barcelona", "Espanol"), ("Barcelona", "Real Madrid"),
    ("Sevilla", "Betis"), ("Ath Bilbao", "Sociedad"), ("Valencia", "Levante"),
    ("Inter", "Milan"), ("Roma", "Lazio"), ("Juventus", "Torino"), ("Genoa", "Sampdoria"),
    ("Napoli", "Roma"), ("Juventus", "Inter"),
    ("Dortmund", "Schalke 04"), ("Bayern Munich", "Dortmund"), ("Hamburg", "Werder Bremen"),
    ("FC Koln", "M'gladbach"), ("Hertha", "Union Berlin"),
    ("Paris SG", "Marseille"), ("Lyon", "St Etienne"), ("Nice", "Monaco"), ("Lens", "Lille"),
    ("Marseille", "Nice"), ("Rennes", "Nantes"),
}

AVERTISSEMENT = (
    "Les probabilités affichées sont des estimations statistiques, pas des certitudes. "
    "Elles peuvent se tromper et ne constituent pas un conseil de pari. "
    "Les paris sportifs comportent des risques : jouez de façon responsable."
)

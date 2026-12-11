"""Rapprochement des noms d'équipes entre les sources (chaque source écrit les noms à sa façon).
La référence est l'orthographe de football-data.co.uk."""
import difflib
import re
import unicodedata

ALIAS = {
    "manchester united": "Man United", "manchester city": "Man City", "nottingham forest": "Nott'm Forest",
    "wolverhampton wanderers": "Wolves", "wolverhampton": "Wolves", "tottenham hotspur": "Tottenham",
    "brighton hove albion": "Brighton", "newcastle united": "Newcastle", "west ham united": "West Ham",
    "leeds united": "Leeds", "leicester city": "Leicester", "ipswich town": "Ipswich",
    "sheffield united": "Sheffield United", "luton town": "Luton", "afc bournemouth": "Bournemouth",
    "sunderland afc": "Sunderland", "burnley fc": "Burnley",
    "paris saint germain": "Paris SG", "paris sg": "Paris SG", "psg": "Paris SG",
    "olympique lyonnais": "Lyon", "olympique de marseille": "Marseille", "olympique marseille": "Marseille",
    "saint etienne": "St Etienne", "as saint etienne": "St Etienne", "stade rennais": "Rennes",
    "stade brestois": "Brest", "stade brestois 29": "Brest", "losc lille": "Lille", "lille osc": "Lille",
    "as monaco": "Monaco", "ogc nice": "Nice", "rc lens": "Lens", "rc strasbourg alsace": "Strasbourg",
    "stade de reims": "Reims", "fc nantes": "Nantes", "montpellier hsc": "Montpellier",
    "toulouse fc": "Toulouse", "le havre ac": "Le Havre", "aj auxerre": "Auxerre", "angers sco": "Angers",
    "fc lorient": "Lorient", "fc metz": "Metz", "paris fc": "Paris FC",
    "atletico madrid": "Ath Madrid", "atletico de madrid": "Ath Madrid", "club atletico de madrid": "Ath Madrid",
    "athletic club": "Ath Bilbao", "athletic bilbao": "Ath Bilbao", "real sociedad": "Sociedad",
    "real betis": "Betis", "celta vigo": "Celta", "rc celta": "Celta", "espanyol": "Espanol",
    "rcd espanyol": "Espanol", "rayo vallecano": "Vallecano", "deportivo alaves": "Alaves",
    "ca osasuna": "Osasuna", "rcd mallorca": "Mallorca", "ud las palmas": "Las Palmas",
    "real valladolid": "Valladolid", "cd leganes": "Leganes", "girona fc": "Girona",
    "sevilla fc": "Sevilla", "valencia cf": "Valencia", "villarreal cf": "Villarreal",
    "getafe cf": "Getafe", "real oviedo": "Oviedo", "elche cf": "Elche", "levante ud": "Levante",
    "fc barcelona": "Barcelona", "real madrid cf": "Real Madrid",
    "internazionale": "Inter", "inter milan": "Inter", "fc internazionale milano": "Inter",
    "ac milan": "Milan", "as roma": "Roma", "ssc napoli": "Napoli", "ss lazio": "Lazio",
    "hellas verona": "Verona", "juventus fc": "Juventus", "atalanta bc": "Atalanta",
    "acf fiorentina": "Fiorentina", "torino fc": "Torino", "bologna fc 1909": "Bologna",
    "us lecce": "Lecce", "cagliari calcio": "Cagliari", "genoa cfc": "Genoa", "parma calcio 1913": "Parma",
    "como 1907": "Como", "udinese calcio": "Udinese", "us sassuolo calcio": "Sassuolo",
    "us cremonese": "Cremonese", "pisa sc": "Pisa", "venezia fc": "Venezia", "empoli fc": "Empoli",
    "ac monza": "Monza",
    "bayern munchen": "Bayern Munich", "fc bayern munchen": "Bayern Munich", "bayern munich": "Bayern Munich",
    "borussia dortmund": "Dortmund", "borussia monchengladbach": "M'gladbach", "monchengladbach": "M'gladbach",
    "eintracht frankfurt": "Ein Frankfurt", "bayer leverkusen": "Leverkusen", "bayer 04 leverkusen": "Leverkusen",
    "vfb stuttgart": "Stuttgart", "vfl wolfsburg": "Wolfsburg", "sc freiburg": "Freiburg",
    "fsv mainz 05": "Mainz", "1 fsv mainz 05": "Mainz", "mainz 05": "Mainz",
    "tsg hoffenheim": "Hoffenheim", "1899 hoffenheim": "Hoffenheim", "tsg 1899 hoffenheim": "Hoffenheim",
    "fc augsburg": "Augsburg", "vfl bochum": "Bochum", "1 fc heidenheim": "Heidenheim",
    "fc st pauli": "St Pauli", "st pauli": "St Pauli", "1 fc union berlin": "Union Berlin",
    "union berlin": "Union Berlin", "1 fc koln": "FC Koln", "fc koln": "FC Koln", "koln": "FC Koln",
    "hamburger sv": "Hamburg", "fc schalke 04": "Schalke 04", "sv werder bremen": "Werder Bremen",
    "werder bremen": "Werder Bremen", "rb leipzig": "RB Leipzig", "holstein kiel": "Holstein Kiel",
    "sv darmstadt 98": "Darmstadt", "hertha bsc": "Hertha", "sc paderborn 07": "Paderborn",
    "sv elversberg": "Elversberg",
}

_MOTS_VIDES = {"fc", "cf", "ac", "as", "sc", "afc", "ss", "us", "ssc", "rc", "cd", "ud", "sd", "club", "calcio"}


def normaliser(nom):
    s = unicodedata.normalize("NFKD", str(nom)).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"[^a-z0-9 ]", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def _cle(nom):
    mots = [m for m in normaliser(nom).split() if m not in _MOTS_VIDES]
    return " ".join(mots)


def vers_reference(nom, candidats):
    """Renvoie le nom de référence (parmi `candidats`) correspondant à `nom`, ou None."""
    if not nom:
        return None
    candidats = list(candidats)
    if nom in candidats:
        return nom
    n = normaliser(nom)
    alias = ALIAS.get(n)
    if alias and alias in candidats:
        return alias
    table = {_cle(c): c for c in candidats}
    k = _cle(nom)
    if k in table:
        return table[k]
    proches = difflib.get_close_matches(k, list(table), n=1, cutoff=0.72)
    return table[proches[0]] if proches else None

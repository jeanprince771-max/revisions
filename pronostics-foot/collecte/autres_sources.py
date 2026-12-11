"""football-data.org (secours calendrier/résultats) et The Odds API (cotes de plusieurs bookmakers)."""
import config
from collecte import cache
from collecte.http import CleManquante, appeler

# ---------- football-data.org ----------
URL_FDORG = "https://api.football-data.org/v4"


def fdorg_disponible():
    return bool(config.FOOTBALL_DATA_ORG_KEY)


def fdorg_matchs(con, championnat, depuis, jusqua):
    if not fdorg_disponible():
        raise CleManquante("Clé FOOTBALL_DATA_ORG_KEY absente du fichier .env")
    code = config.CHAMPIONNATS[championnat]["fdorg"]
    cle = f"fdorg:{code}:{depuis}:{jusqua}"
    contenu, quand, _ = appeler(con, "football_data_org", cle, config.TTL["calendrier"],
                                f"{URL_FDORG}/competitions/{code}/matches",
                                params={"dateFrom": depuis, "dateTo": jusqua},
                                headers={"X-Auth-Token": config.FOOTBALL_DATA_ORG_KEY},
                                quota_max=config.QUOTAS["football_data_org"]["par_jour"],
                                par_minute=config.QUOTAS["football_data_org"]["par_minute"])
    res = []
    for m in contenu.get("matches", []):
        res.append({"id": m["id"], "date": m["utcDate"], "statut": m["status"], "journee": m.get("matchday"),
                    "domicile": m["homeTeam"]["name"], "exterieur": m["awayTeam"]["name"],
                    "buts_dom": (m.get("score") or {}).get("fullTime", {}).get("home"),
                    "buts_ext": (m.get("score") or {}).get("fullTime", {}).get("away")})
    return res, quand


# ---------- The Odds API ----------
URL_ODDS = "https://api.the-odds-api.com/v4"


def odds_disponible():
    return bool(config.ODDS_API_KEY)


def _quota_odds(con, headers):
    utilise = headers.get("x-requests-used")
    if utilise is not None:
        try:
            cache.fixer_quota(con, "odds_api", int(float(utilise)), "mois")
        except ValueError:
            pass


def cotes(con, championnat):
    """Cotes 1N2 (h2h) et plus/moins de buts (totals) des bookmakers européens.
    Coût : 2 crédits par championnat (2 marchés x 1 région)."""
    if not odds_disponible():
        raise CleManquante("Clé ODDS_API_KEY absente du fichier .env")
    sport = config.CHAMPIONNATS[championnat]["odds_api"]
    contenu, quand, _ = appeler(con, "odds_api", f"odds:{sport}", config.TTL["cotes"],
                                f"{URL_ODDS}/sports/{sport}/odds",
                                params={"apiKey": config.ODDS_API_KEY, "regions": "eu", "markets": "h2h,totals",
                                        "oddsFormat": "decimal"},
                                quota_max=config.QUOTAS["odds_api"]["par_mois"], type_periode="mois", cout=2,
                                lire_quota=_quota_odds)
    res = []
    for ev in contenu if isinstance(contenu, list) else []:
        match = {"domicile": ev["home_team"], "exterieur": ev["away_team"], "date": ev["commence_time"],
                 "bookmakers": {}}
        for bk in ev.get("bookmakers", []):
            c = {}
            for mk in bk.get("markets", []):
                if mk["key"] == "h2h":
                    for o in mk["outcomes"]:
                        k = "1" if o["name"] == ev["home_team"] else ("2" if o["name"] == ev["away_team"] else "N")
                        c[k] = o["price"]
                elif mk["key"] == "totals":
                    for o in mk["outcomes"]:
                        if o.get("point") in (1.5, 2.5, 3.5):
                            c[f"{'plus' if o['name'] == 'Over' else 'moins'}{o['point']}"] = o["price"]
            match["bookmakers"][bk["title"]] = c
        res.append(match)
    return res, quand

"""Client API-Football (api-sports.io), version 3.

Offre gratuite : 100 requêtes par jour, 10 par minute, saisons accessibles limitées.
Chaque fonction lit d'abord le cache SQLite et ne consomme le quota que si la donnée est périmée."""
from datetime import datetime, timedelta, timezone

import config
from collecte import cache
from collecte.http import CleManquante, appeler

URL = "https://v3.football.api-sports.io"
SOURCE = "api_football"


class AccesRefuse(Exception):
    """L'API répond mais refuse la donnée (souvent : saison non incluse dans l'offre gratuite)."""


def disponible():
    return bool(config.API_FOOTBALL_KEY)


def _lire_quota(con, headers):
    restant = headers.get("x-ratelimit-requests-remaining")
    limite = headers.get("x-ratelimit-requests-limit")
    if restant is not None and limite is not None:
        try:
            cache.fixer_quota(con, SOURCE, int(limite) - int(restant))
        except ValueError:
            pass


def _get(con, chemin, params, ttl):
    if not disponible():
        raise CleManquante("Clé API_FOOTBALL_KEY absente du fichier .env")
    cle = f"{SOURCE}:{chemin}:" + "&".join(f"{k}={v}" for k, v in sorted(params.items()))
    contenu, quand, _ = appeler(
        con, SOURCE, cle, ttl, URL + chemin, params=params,
        headers={"x-apisports-key": config.API_FOOTBALL_KEY},
        quota_max=config.QUOTAS[SOURCE]["par_jour"], par_minute=config.QUOTAS[SOURCE]["par_minute"],
        lire_quota=_lire_quota)
    erreurs = contenu.get("errors")
    if erreurs:
        message = "; ".join(f"{k} : {v}" for k, v in erreurs.items()) if isinstance(erreurs, dict) else str(erreurs)
        raise AccesRefuse(message)
    return contenu.get("response", []), quand, contenu.get("paging", {})


def quota_restant(con):
    return max(0, config.QUOTAS[SOURCE]["par_jour"] - cache.quota_utilise(con, SOURCE))


# ---------- calendrier, classement, coupes d'Europe ----------
def calendrier(con, championnat, depuis, jusqua, saison=None):
    lg = config.CHAMPIONNATS[championnat]["api_football"]
    rep, quand, _ = _get(con, "/fixtures", {"league": lg, "season": saison or config.SAISON_EN_COURS,
                                            "from": depuis, "to": jusqua}, config.TTL["calendrier"])
    return [_match(m) for m in rep], quand


def _match(m):
    f, t, g = m["fixture"], m["teams"], m.get("goals") or {}
    return {"id": f["id"], "date": f["date"], "statut": f["status"]["short"], "journee": m["league"].get("round"),
            "ligue_id": m["league"]["id"], "domicile": t["home"]["name"], "dom_id": t["home"]["id"],
            "exterieur": t["away"]["name"], "ext_id": t["away"]["id"], "buts_dom": g.get("home"),
            "buts_ext": g.get("away")}


def classement(con, championnat, saison=None):
    lg = config.CHAMPIONNATS[championnat]["api_football"]
    rep, quand, _ = _get(con, "/standings", {"league": lg, "season": saison or config.SAISON_EN_COURS},
                         config.TTL["resultats"])
    lignes = []
    for bloc in rep:
        for groupe in bloc["league"]["standings"]:
            for e in groupe:
                lignes.append({"rang": e["rank"], "equipe": e["team"]["name"], "equipe_id": e["team"]["id"],
                               "points": e["points"], "joues": e["all"]["played"]})
    return lignes, quand


def matchs_europe(con, depuis, jusqua, saison=None):
    """Matchs de Ligue des champions, Europa League et Conference League sur la période."""
    tous, quand = [], None
    for lg in config.COUPES_EUROPE:
        rep, quand, _ = _get(con, "/fixtures", {"league": lg, "season": saison or config.SAISON_EN_COURS,
                                                "from": depuis, "to": jusqua}, config.TTL["calendrier"])
        tous += [_match(m) for m in rep]
    return tous, quand


# ---------- absences, compositions ----------
def blessures(con, championnat, saison=None):
    """Blessés et suspendus déclarés pour la saison (« Missing Fixture » = absent, « Questionable » = incertain)."""
    lg = config.CHAMPIONNATS[championnat]["api_football"]
    rep, quand, _ = _get(con, "/injuries", {"league": lg, "season": saison or config.SAISON_EN_COURS},
                         config.TTL["blessures"])
    return [{"joueur_id": b["player"]["id"], "joueur": b["player"]["name"], "type": b["player"].get("type"),
             "raison": b["player"].get("reason"), "equipe": b["team"]["name"], "equipe_id": b["team"]["id"],
             "match_id": b["fixture"]["id"], "date": b["fixture"]["date"]} for b in rep], quand


def compositions(con, match_id):
    rep, quand, _ = _get(con, "/fixtures/lineups", {"fixture": match_id}, config.TTL["compositions"])
    res = {}
    for eq in rep:
        res[eq["team"]["name"]] = {
            "equipe_id": eq["team"]["id"], "schema": eq.get("formation"),
            "titulaires": [{"id": p["player"]["id"], "nom": p["player"]["name"], "poste": p["player"].get("pos")}
                           for p in eq.get("startXI", [])],
            "remplacants": [{"id": p["player"]["id"], "nom": p["player"]["name"], "poste": p["player"].get("pos")}
                            for p in eq.get("substitutes", [])]}
    return res, quand


# ---------- joueurs, xG des matchs, entraîneurs ----------
def joueurs_equipe(con, equipe_id, saison=None):
    """Statistiques de saison des joueurs d'une équipe (toutes pages)."""
    joueurs, page, quand = [], 1, None
    while True:
        rep, quand, paging = _get(con, "/players", {"team": equipe_id, "season": saison or config.SAISON_EN_COURS,
                                                    "page": page}, config.TTL["joueurs"])
        for j in rep:
            p = j["player"]
            st = [s for s in j.get("statistics", []) if s.get("team", {}).get("id") == equipe_id] or j.get("statistics", [])
            minutes = sum((s["games"].get("minutes") or 0) for s in st)
            buts = sum((s["goals"].get("total") or 0) for s in st)
            passes = sum((s["goals"].get("assists") or 0) for s in st)
            titul = sum((s["games"].get("lineups") or 0) for s in st)
            notes = [float(s["games"]["rating"]) for s in st if s["games"].get("rating")]
            poste = next((s["games"].get("position") for s in st if s["games"].get("position")), None)
            joueurs.append({"id": p["id"], "nom": p["name"], "poste": poste, "minutes": minutes, "buts": buts,
                            "passes_d": passes, "titularisations": titul,
                            "note": round(sum(notes) / len(notes), 2) if notes else None})
        if page >= (paging or {}).get("total", 1):
            break
        page += 1
    return joueurs, quand


def xg_match(con, match_id):
    """xG des deux équipes pour un match terminé (statistique « expected_goals »), si fournie."""
    rep, quand, _ = _get(con, "/fixtures/statistics", {"fixture": match_id}, config.TTL["stats_match"])
    res = {}
    for eq in rep:
        for s in eq.get("statistics", []):
            if s.get("type") == "expected_goals" and s.get("value") not in (None, ""):
                try:
                    res[eq["team"]["name"]] = float(s["value"])
                except (TypeError, ValueError):
                    pass
    return res, quand


def derniers_matchs_equipe(con, equipe_id, n=10, saison=None):
    rep, quand, _ = _get(con, "/fixtures", {"team": equipe_id, "season": saison or config.SAISON_EN_COURS,
                                            "last": n}, config.TTL["resultats"])
    return [_match(m) for m in rep], quand


def entraineur_actuel(con, equipe_id):
    """Renvoie (nom, date de début) de l'entraîneur en poste, si connue."""
    rep, quand, _ = _get(con, "/coachs", {"team": equipe_id}, config.TTL["entraineurs"])
    for c in rep:
        for poste in c.get("career", []):
            if poste.get("team", {}).get("id") == equipe_id and not poste.get("end"):
                return {"nom": c.get("name"), "debut": poste.get("start")}, quand
    return None, quand


def periode(jours_avant=0, jours_apres=10):
    d = datetime.now(timezone.utc).date()
    return (d - timedelta(days=jours_avant)).isoformat(), (d + timedelta(days=jours_apres)).isoformat()

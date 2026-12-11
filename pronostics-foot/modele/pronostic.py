"""Assemble toutes les données disponibles pour chaque match à venir et calcule le pronostic.

Ne consomme aucun quota : lit uniquement le cache SQLite (les appels se font dans collecte/mise_a_jour.py)."""
import json
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

import config
from collecte import api_football as af
from collecte import autres_sources as autres
from collecte import cache, historique, http, noms
from modele import ajustements as aj
from modele import dixon_coles as dc
from modele import fusion, marches as mk

RESUME_BACKTEST = Path(__file__).resolve().parents[1] / "backtest" / "resume_backtest.json"
NB_JOURNEES = {"PL": 38, "LIGA": 38, "SA": 38, "BL": 34, "L1": 34}


def resume_backtest():
    try:
        return json.loads(RESUME_BACKTEST.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _saison_code():
    return historique.code_saison(config.SAISON_EN_COURS)


def _lire(fonction, *args):
    """Appel en lecture seule : (résultat, horodatage) ou (None, None) si absent du cache."""
    http.LECTURE_SEULE = True
    try:
        return fonction(*args)
    except Exception:  # noqa: BLE001
        return None, None
    finally:
        http.LECTURE_SEULE = False


class Donnees:
    """Toutes les données chargées une fois pour l'ensemble des matchs."""

    def __init__(self, con):
        self.con = con
        self.historique = historique.charger_matchs(con)
        self.a_venir = pd.read_sql_query("SELECT * FROM a_venir", con)
        self.maj = cache.dernieres_maj(con)
        self.params = {}
        self.cotes_api = {}
        self.cotes_quand = {}
        self.calendrier_api = {}
        self.blessures = {}
        self.europe, _ = _lire(af.matchs_europe, con, *af.periode(10, 0))
        for ch in config.CHAMPIONNATS:
            r, q = _lire(autres.cotes, con, ch)
            self.cotes_api[ch], self.cotes_quand[ch] = r or [], q
            depuis, jusqua = af.periode(0, 10)
            r, _ = _lire(af.calendrier, con, ch, depuis, jusqua)
            self.calendrier_api[ch] = r or []
            r, q = _lire(af.blessures, con, ch)
            self.blessures[ch] = (r or [], q)

    def equipes_ligue(self, ch):
        h = self.historique[self.historique["championnat"] == ch]
        return set(h["domicile"]) | set(h["exterieur"])

    def modele_ligue(self, ch, xi):
        cle = (ch, xi)
        if cle not in self.params:
            h = self.historique[self.historique["championnat"] == ch]
            saison = _saison_code()
            promus = set()
            if saison in set(h["saison"]):
                s = h[h["saison"] == saison]
                saisons = sorted(h["saison"].unique())
                prec = saisons[saisons.index(saison) - 1] if saisons.index(saison) > 0 else None
                if prec:
                    p = h[h["saison"] == prec]
                    promus = (set(s["domicile"]) | set(s["exterieur"])) - (set(p["domicile"]) | set(p["exterieur"]))
            self.params[cle] = dc.ajuster(h, pd.Timestamp.now().normalize() + pd.Timedelta(days=1), xi=xi,
                                          promus=promus)
        return self.params[cle]


def lister_matchs(d):
    """Matchs à venir (football-data.co.uk), complétés par le calendrier API-Football si disponible."""
    matchs = []
    vus = set()
    for _, r in d.a_venir.iterrows():
        cle = (r["championnat"], r["date"], r["domicile"], r["exterieur"])
        vus.add(cle)
        matchs.append({"championnat": r["championnat"], "date": r["date"], "heure": r["heure"],
                       "domicile": r["domicile"], "exterieur": r["exterieur"],
                       "cotes_fd": [r["cote_moy_1"], r["cote_moy_n"], r["cote_moy_2"]],
                       "cotes_fd_plus25": [r["cote_moy_plus25"], r["cote_moy_moins25"]],
                       "cotes_fd_quand": r["mis_a_jour"]})
    for ch, cal in d.calendrier_api.items():
        ref = d.equipes_ligue(ch)
        for m in cal:
            if m["statut"] not in ("NS", "TBD"):
                continue
            dom, ext = noms.vers_reference(m["domicile"], ref), noms.vers_reference(m["exterieur"], ref)
            date = m["date"][:10]
            existant = next((x for x in matchs if x["championnat"] == ch and x["domicile"] == (dom or m["domicile"])
                             and x["exterieur"] == (ext or m["exterieur"])), None)
            if existant:
                existant.update({"api_id": m["id"], "journee": m["journee"], "dom_id": m["dom_id"], "ext_id": m["ext_id"],
                                 "nom_api_dom": m["domicile"], "nom_api_ext": m["exterieur"]})
            else:
                matchs.append({"championnat": ch, "date": date, "heure": m["date"][11:16],
                               "domicile": dom or m["domicile"], "exterieur": ext or m["exterieur"],
                               "api_id": m["id"], "journee": m["journee"], "dom_id": m["dom_id"],
                               "ext_id": m["ext_id"], "nom_api_dom": m["domicile"], "nom_api_ext": m["exterieur"]})
    return sorted(matchs, key=lambda m: (m["date"], m.get("heure") or "", m["championnat"]))


def _cotes_marche(d, m):
    """Consensus des bookmakers (moyenne des cotes) et meilleure cote, pour chaque marché disponible."""
    ref_noms = [m["domicile"], m["exterieur"]]
    res, quand = {"source": None, "bookmakers": 0}, None
    for ev in d.cotes_api.get(m["championnat"], []):
        if noms.vers_reference(ev["domicile"], ref_noms) == m["domicile"] and \
                noms.vers_reference(ev["exterieur"], ref_noms) == m["exterieur"]:
            bks = ev["bookmakers"].values()
            for k in ("1", "N", "2", "plus1.5", "moins1.5", "plus2.5", "moins2.5", "plus3.5", "moins3.5"):
                v = [b[k] for b in bks if b.get(k)]
                if v:
                    res[k] = float(np.mean(v))
                    res["max_" + k] = float(np.max(v))
            res["source"], res["bookmakers"] = "The Odds API", len(ev["bookmakers"])
            quand = d.cotes_quand.get(m["championnat"])
            break
    if "1" not in res and m.get("cotes_fd") and all(c and c == c for c in m["cotes_fd"]):
        res.update(dict(zip(("1", "N", "2"), m["cotes_fd"])))
        if all(c and c == c for c in m["cotes_fd_plus25"]):
            res.update(dict(zip(("plus2.5", "moins2.5"), m["cotes_fd_plus25"])))
        res["source"], quand = "football-data.co.uk (moyenne)", m.get("cotes_fd_quand")
    return res, quand


def _absences(d, m):
    """Absents (blessés/suspendus API-Football, puis composition officielle si publiée) et joueurs clés."""
    sortie = {"dom": [], "ext": [], "composition": None, "source": None, "joueurs_dispo": False}
    if not m.get("api_id"):
        return sortie
    blessures, _ = d.blessures.get(m["championnat"], ([], None))
    compo, _ = _lire(af.compositions, d.con, m["api_id"])
    for cote, eq_id in (("dom", m.get("dom_id")), ("ext", m.get("ext_id"))):
        joueurs, _ = _lire(af.joueurs_equipe, d.con, eq_id)
        imp = aj.importance_joueurs(joueurs or [])
        sortie["joueurs_dispo"] = sortie["joueurs_dispo"] or bool(imp)
        par_id = {j["id"]: j for j in imp}
        absents = []
        if compo:
            bloc = next((v for v in compo.values() if v["equipe_id"] == eq_id), None)
            if bloc and bloc["titulaires"]:
                sortie["composition"] = compo
                absents = aj.absents_depuis_composition(imp, {p["id"] for p in bloc["titulaires"]},
                                                        {p["id"] for p in bloc["remplacants"]})
        if not absents and not sortie["composition"]:
            for b in blessures:
                if b["equipe_id"] == eq_id and b["match_id"] == m["api_id"]:
                    j = dict(par_id.get(b["joueur_id"], {"id": b["joueur_id"], "nom": b["joueur"], "buts": 0,
                                                         "passes_d": 0, "part_off": 0, "temps_jeu": 0,
                                                         "poste_c": "M"}))
                    j["incertain"] = (b.get("type") or "").lower().startswith("question")
                    j["raison"] = b.get("raison")
                    absents.append(j)
        sortie[cote] = absents
        sortie["source"] = "composition officielle" if sortie["composition"] else ("blessures API-Football" if blessures else None)
    return sortie


def confiance(params, m, marche, quand_cotes, abs_info, xg_ok):
    pts, raisons = 0, []
    for e in (m["domicile"], m["exterieur"]):
        i = params.index.get(e)
        n = params.poids_equipe[i] if i is not None else 0
        if n >= 20:
            pts += 1
        elif n < 6:
            pts -= 1
            raisons.append(f"peu de matchs récents connus pour {e}")
    if marche.get("1"):
        age = (time.time() - quand_cotes) / 3600 if quand_cotes else 99
        pts += 2 if age < 12 else 1
        if age >= 12:
            raisons.append("cotes de plus de 12 h")
    else:
        raisons.append("pas de cotes du marché")
    if abs_info["source"]:
        pts += 1
    else:
        raisons.append("absences inconnues")
    if abs_info["composition"]:
        pts += 1
    if xg_ok:
        pts += 1
    niveau = "élevé" if pts >= 5 else "moyen" if pts >= 3 else "faible"
    return niveau, raisons


def pronostiquer(d, m, poids_modele=0.0, xi=0.0019, options=None):
    options = options or {}
    ch = m["championnat"]
    params = d.modele_ligue(ch, xi)
    date_ref = pd.Timestamp(m["date"])
    hist = d.historique[d.historique["championnat"] == ch]
    lam0, mu0 = params.buts_attendus(m["domicile"], m["exterieur"])
    adj = aj.Ajustement()
    f_dom, f_ext = aj.forme(hist, m["domicile"], date_ref), aj.forme(hist, m["exterieur"], date_ref)
    if options.get("forme"):
        aj.ajustement_forme(adj, f_dom, f_ext, lam0, mu0)
    abs_info = _absences(d, m)
    if options.get("absences", True):
        aj.ajustement_absences(adj, abs_info["dom"], abs_info["ext"])
    europe = d.europe or []
    noms_europe = []
    for x in europe:
        ref = [m["domicile"], m["exterieur"]]
        noms_europe.append({**x, "domicile": noms.vers_reference(x["domicile"], ref) or x["domicile"],
                            "exterieur": noms.vers_reference(x["exterieur"], ref) or x["exterieur"]})
    repos = (aj.jours_repos(hist, m["domicile"], date_ref, noms_europe),
             aj.jours_repos(hist, m["exterieur"], date_ref, noms_europe))
    if options.get("fatigue", True):
        aj.ajustement_fatigue(adj, *repos)
    classement = aj.classement_depuis_historique(d.historique, ch, _saison_code(), date_ref)
    enjeux = (aj.enjeu(classement, m["domicile"], NB_JOURNEES[ch]), aj.enjeu(classement, m["exterieur"], NB_JOURNEES[ch]))
    nouveaux = [False, False]
    for k, eq in enumerate((m.get("dom_id"), m.get("ext_id"))):
        if eq:
            c, _ = _lire(af.entraineur_actuel, d.con, eq)
            if c and c.get("debut"):
                nouveaux[k] = (date_ref - pd.Timestamp(c["debut"])).days < 30
    diffs, h2h = aj.confrontations(hist, m["domicile"], m["exterieur"], date_ref)
    aj.ajustement_contexte(adj, m["domicile"], m["exterieur"], *(enjeux if options.get("contexte", True) else (None, None)),
                           nouvel_entraineur=tuple(nouveaux),
                           h2h=diffs if options.get("h2h") else None, attendu=(lam0, mu0))
    lam, mu = adj.appliquer(lam0, mu0)
    m_modele = dc.matrice_scores(lam, mu, params.rho)
    r_modele = mk.marches(m_modele)

    marche, quand_cotes = _cotes_marche(d, m)
    p_1n2 = mk.probas_marche([marche.get("1"), marche.get("N"), marche.get("2")])
    p_ou = mk.probas_marche([marche.get("plus2.5"), marche.get("moins2.5")], "proportionnelle")
    m_marche, r_marche = None, None
    if p_1n2 is not None:
        lm, mm = fusion.buts_implicites_marche(p_1n2, p_ou[0] if p_ou is not None else None, params.rho, (lam, mu))
        m_marche = dc.matrice_scores(lm, mm, params.rho)
        r_marche = mk.marches(m_marche)
        r_marche.update({"1": p_1n2[0], "N": p_1n2[1], "2": p_1n2[2]})
        if p_ou is not None:
            r_marche.update({"plus2.5": p_ou[0], "moins2.5": p_ou[1]})
    r_final = mk.marches(fusion.fusionner(m_modele, m_marche, poids_modele))
    if r_marche:
        for k in ("1", "N", "2", "plus2.5", "moins2.5"):
            if k in r_marche:
                r_final[k] = poids_modele * r_modele[k] + (1 - poids_modele) * r_marche[k]
        r_final["1N"], r_final["12"], r_final["N2"] = (r_final["1"] + r_final["N"], r_final["1"] + r_final["2"],
                                                      r_final["N"] + r_final["2"])

    lignes = []
    for k, libelle in (("1", f"Victoire {m['domicile']}"), ("N", "Match nul"), ("2", f"Victoire {m['exterieur']}"),
                       ("1N", "Double chance 1N"), ("12", "Double chance 12"), ("N2", "Double chance N2"),
                       ("plus1.5", "Plus de 1,5 but"), ("moins1.5", "Moins de 1,5 but"),
                       ("plus2.5", "Plus de 2,5 buts"), ("moins2.5", "Moins de 2,5 buts"),
                       ("plus3.5", "Plus de 3,5 buts"), ("moins3.5", "Moins de 3,5 buts"),
                       ("btts_oui", "Les deux équipes marquent : oui"), ("btts_non", "Les deux équipes marquent : non")):
        cote_m = marche.get("max_" + k) or marche.get(k)
        lignes.append({"cle": k, "marche_libelle": libelle, "modele": r_modele.get(k),
                       "marche": (r_marche or {}).get(k) if k in ("1", "N", "2", "plus2.5", "moins2.5") or
                       (r_marche and marche.get(k)) else None,
                       "final": r_final.get(k), "cote_juste": mk.cote_juste(r_final.get(k)),
                       "cote_marche": cote_m, "ecart": mk.ecart(r_final.get(k), cote_m)})
    xg_ok = bool(f_dom and "xg_moy" in f_dom)
    niveau, raisons = confiance(params, m, marche, quand_cotes, abs_info, xg_ok)
    return {"match": m, "lam0": lam0, "mu0": mu0, "lam": lam, "mu": mu, "modele": r_modele, "marche": r_marche,
            "final": r_final, "lignes": lignes, "explications": adj.explications, "cotes": marche,
            "cotes_quand": quand_cotes, "forme": (f_dom, f_ext), "absences": abs_info, "repos": repos,
            "enjeux": enjeux, "nouveaux_entraineurs": nouveaux, "h2h": h2h, "confiance": niveau,
            "raisons_confiance": raisons, "classement": classement, "inconnues": [e for e in (m["domicile"], m["exterieur"])
                                                                                   if not params.connait(e)]}


def horodatage(ts):
    if not ts:
        return "jamais"
    return datetime.fromtimestamp(ts, tz=timezone.utc).astimezone().strftime("%d/%m/%Y à %H:%M")

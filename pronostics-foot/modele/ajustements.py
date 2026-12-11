"""Ajustements des buts attendus : forme, absences, fatigue, contexte.

Chaque ajustement est un coefficient multiplicateur, plafonné, accompagné d'une phrase d'explication.
Les coefficients marqués « estimation prudente » ne peuvent pas être calibrés sur l'historique gratuit
(absences, compositions, entraîneur) : leurs effets sont volontairement modestes."""
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

import config

# Effets prudents (pourcentage de buts attendus par unité d'importance).
K_ATTAQUE_ABSENCE = 0.55     # part offensive perdue x 0,55 (le remplaçant compense une partie)
PLAFOND_ATTAQUE = 0.25
POIDS_POSTE_DEF = {"G": 0.12, "D": 0.05, "M": 0.025, "F": 0.0}
PLAFOND_DEFENSE = 0.15


@dataclass
class Ajustement:
    mult_dom: float = 1.0
    mult_ext: float = 1.0
    explications: list = field(default_factory=list)

    def appliquer(self, lam, mu):
        return lam * self.mult_dom, mu * self.mult_ext

    def ajouter(self, facteur_dom, facteur_ext, texte, impact=None):
        self.mult_dom *= facteur_dom
        self.mult_ext *= facteur_ext
        if texte:
            self.explications.append({"texte": texte, "impact": impact})


def _poste(p):
    p = (p or "").upper()[:1]
    return {"G": "G", "D": "D", "M": "M", "A": "F", "F": "F"}.get(p, "M")


# ---------- 1. Forme récente (calculable sur l'historique, donc testable) ----------
def forme(historique, equipe, date_ref, n=10, demi_vie=4):
    """Résumé des n derniers matchs : points, buts pour/contre, pondérés vers le plus récent."""
    h = historique[(historique["date"] < date_ref) &
                   ((historique["domicile"] == equipe) | (historique["exterieur"] == equipe))].tail(n)
    if h.empty:
        return None
    dom = h["domicile"] == equipe
    bp = np.where(dom, h["buts_dom"], h["buts_ext"]).astype(float)
    bc = np.where(dom, h["buts_ext"], h["buts_dom"]).astype(float)
    pts = np.where(bp > bc, 3, np.where(bp == bc, 1, 0))
    w = 0.5 ** (np.arange(len(h))[::-1] / demi_vie)
    res = {"n": len(h), "points_moy": float(np.average(pts, weights=w)),
           "bp_moy": float(np.average(bp, weights=w)), "bc_moy": float(np.average(bc, weights=w)),
           "suite": "".join("V" if p == 3 else "N" if p == 1 else "D" for p in pts[-5:]),
           "lieux": list(np.where(dom, "dom", "ext"))}
    if "xg_dom" in h and h["xg_dom"].notna().any():
        xgp = np.where(dom, h["xg_dom"], h["xg_ext"]).astype(float)
        xgc = np.where(dom, h["xg_ext"], h["xg_dom"]).astype(float)
        ok = ~np.isnan(xgp)
        if ok.any():
            res["xg_moy"] = float(np.average(xgp[ok], weights=w[ok]))
            res["xga_moy"] = float(np.average(xgc[ok], weights=w[ok]))
    return res


def ajustement_forme(adj, f_dom, f_ext, lam, mu, poids=0.15, plafond=0.06):
    """Petit ajustement si la forme récente s'écarte nettement du niveau estimé par le modèle."""
    for cote, f, attendu, nom in (("dom", f_dom, lam, "domicile"), ("ext", f_ext, mu, "extérieur")):
        if not f or f["n"] < 5:
            continue
        observe = f.get("xg_moy", f["bp_moy"])
        ratio = np.clip(1 + poids * (observe / max(attendu, 0.2) - 1), 1 - plafond, 1 + plafond)
        if abs(ratio - 1) >= 0.01:
            texte = (f"Forme récente de l'équipe à {nom} ({f['suite']}) : "
                     f"{'au-dessus' if ratio > 1 else 'en dessous'} de son niveau moyen")
            adj.ajouter(ratio if cote == "dom" else 1, ratio if cote == "ext" else 1, texte, ratio - 1)


# ---------- 2. Absences et compositions (API-Football, estimation prudente) ----------
def importance_joueurs(joueurs):
    """Ajoute à chaque joueur sa part offensive et son temps de jeu relatif dans l'équipe."""
    if not joueurs:
        return []
    tot_off = sum(j["buts"] + 0.7 * j["passes_d"] for j in joueurs) or 1
    max_min = max(j["minutes"] for j in joueurs) or 1
    gardiens = sorted([j for j in joueurs if _poste(j.get("poste")) == "G"], key=lambda j: -j["minutes"])
    titulaire_gb = gardiens[0]["id"] if gardiens else None
    res = []
    for j in joueurs:
        r = dict(j)
        r["part_off"] = (j["buts"] + 0.7 * j["passes_d"]) / tot_off
        r["temps_jeu"] = j["minutes"] / max_min
        r["poste_c"] = _poste(j.get("poste"))
        r["gardien_titulaire"] = j["id"] == titulaire_gb
        res.append(r)
    return res


def effet_absences(absents):
    """Renvoie (baisse de l'attaque de l'équipe, hausse de l'attaque adverse, lignes d'explication)."""
    perte_att, gain_adv, lignes = 0.0, 0.0, []
    for j in absents:
        coef = 0.5 if j.get("incertain") else 1.0
        att = K_ATTAQUE_ABSENCE * j.get("part_off", 0) * coef
        poids_def = POIDS_POSTE_DEF[j.get("poste_c", "M")]
        if j.get("gardien_titulaire"):
            poids_def = POIDS_POSTE_DEF["G"]
        elif j.get("poste_c") == "G":
            poids_def = 0.0          # gardien remplaçant : sans effet
        df = poids_def * j.get("temps_jeu", 0) * coef
        perte_att += att
        gain_adv += df
        if att >= 0.02 or df >= 0.02:
            role = "gardien titulaire" if j.get("gardien_titulaire") else {"G": "gardien", "D": "défenseur",
                                                                          "M": "milieu", "F": "attaquant"}[j.get("poste_c", "M")]
            lignes.append(f"{j['nom']} ({role}{', incertain' if j.get('incertain') else ''}) : "
                          f"{j.get('buts', 0)} buts, {j.get('passes_d', 0)} passes décisives, "
                          f"{int(100 * j.get('temps_jeu', 0))} % du temps de jeu")
    return min(perte_att, PLAFOND_ATTAQUE), min(gain_adv, PLAFOND_DEFENSE), lignes


def ajustement_absences(adj, absents_dom, absents_ext):
    p_d, g_d, l_d = effet_absences(absents_dom)
    p_e, g_e, l_e = effet_absences(absents_ext)
    if p_d or g_e:
        adj.ajouter(1 - p_d, 1, "Absences à domicile : " + "; ".join(l_d) if l_d else "", -p_d)
    if p_e or g_d:
        adj.ajouter(1, 1 - p_e, "Absences à l'extérieur : " + "; ".join(l_e) if l_e else "", -p_e)
    # Les absences défensives d'une équipe augmentent les buts attendus de l'adversaire.
    if g_d:
        adj.ajouter(1, 1 + g_d, None)
    if g_e:
        adj.ajouter(1 + g_e, 1, None)


def absents_depuis_composition(joueurs_importance, titulaires_ids, remplacants_ids, seuil_temps=0.45):
    """Avec la composition officielle : un joueur important ni titulaire ni sur le banc = absent,
    sur le banc = moitié de l'effet."""
    absents = []
    for j in joueurs_importance:
        if j["temps_jeu"] < seuil_temps or j["id"] in titulaires_ids:
            continue
        r = dict(j)
        r["incertain"] = j["id"] in remplacants_ids
        absents.append(r)
    return absents


# ---------- 3. Fatigue (repos et coupes d'Europe) ----------
def jours_repos(historique, equipe, date_ref, matchs_europe=None):
    dates = list(historique[((historique["domicile"] == equipe) | (historique["exterieur"] == equipe)) &
                            (historique["date"] < date_ref)]["date"].tail(1))
    europe = False
    for m in (matchs_europe or []):
        if equipe in (m["domicile"], m["exterieur"]) and pd.Timestamp(m["date"][:10]) < pd.Timestamp(date_ref):
            dates.append(pd.Timestamp(m["date"][:10]))
    if not dates:
        return None, False
    dernier = max(dates)
    for m in (matchs_europe or []):
        if equipe in (m["domicile"], m["exterieur"]) and pd.Timestamp(m["date"][:10]) == dernier:
            europe = True
    return (pd.Timestamp(date_ref) - dernier).days, europe


def ajustement_fatigue(adj, repos_dom, repos_ext):
    def effet(j):
        if j is None or j >= 6:
            return 0.0
        return {0: 0.06, 1: 0.06, 2: 0.05, 3: 0.04, 4: 0.02, 5: 0.01}.get(j, 0.0)
    for (jours, europe), cote, nom in ((repos_dom, "dom", "domicile"), (repos_ext, "ext", "extérieur")):
        e = effet(jours)
        if e:
            texte = (f"Fatigue de l'équipe à {nom} : {jours} jours de repos"
                     f"{' après un match de coupe d’Europe' if europe else ''}")
            if cote == "dom":
                adj.ajouter(1 - e, 1 + e / 2, texte, -e)
            else:
                adj.ajouter(1 + e / 2, 1 - e, texte, -e)


# ---------- 4. Contexte : derby, enjeu, entraîneur, confrontations directes ----------
def est_derby(dom, ext):
    return (dom, ext) in config.DERBYS or (ext, dom) in config.DERBYS


def classement_depuis_historique(historique, championnat, saison, date_ref):
    s = historique[(historique["championnat"] == championnat) & (historique["saison"] == saison) &
                   (historique["date"] < date_ref)]
    pts = {}
    for _, r in s.iterrows():
        for e in (r["domicile"], r["exterieur"]):
            pts.setdefault(e, [0, 0, 0])
        bd, be = r["buts_dom"], r["buts_ext"]
        pts[r["domicile"]][0] += 3 if bd > be else 1 if bd == be else 0
        pts[r["exterieur"]][0] += 3 if be > bd else 1 if bd == be else 0
        pts[r["domicile"]][1] += 1
        pts[r["exterieur"]][1] += 1
        pts[r["domicile"]][2] += bd - be
        pts[r["exterieur"]][2] += be - bd
    t = sorted(pts.items(), key=lambda kv: (-kv[1][0], -kv[1][2]))
    return [{"rang": i + 1, "equipe": e, "points": v[0], "joues": v[1]} for i, (e, v) in enumerate(t)]


def enjeu(classement, equipe, nb_journees):
    """'titre', 'europe', 'maintien', 'rien' ou None (trop tôt dans la saison)."""
    ligne = next((l for l in classement if l["equipe"] == equipe), None)
    if not ligne or not classement:
        return None
    restant = nb_journees - ligne["joues"]
    if restant > nb_journees * 0.35:
        return None
    n = len(classement)
    pts = ligne["points"]
    p_premier = classement[0]["points"]
    p_euro = classement[min(5, n - 1)]["points"]
    p_relegation = classement[max(n - 3, 0)]["points"]
    if p_premier - pts <= 3 * restant and ligne["rang"] <= 3:
        return "titre"
    if pts - p_relegation <= 3 and ligne["rang"] >= n - 5:
        return "maintien"
    if abs(pts - p_euro) <= 6:
        return "europe"
    if pts - p_relegation > 3 * restant and p_euro - pts > 3 * restant:
        return "rien"
    return None


def ajustement_contexte(adj, dom, ext, enjeu_dom=None, enjeu_ext=None, nouvel_entraineur=(False, False),
                        h2h=None, attendu=None):
    if est_derby(dom, ext):
        adj.ajouter(0.96, 0.96, "Derby : les matchs de derby sont en moyenne un peu plus fermés", -0.04)
    for e, nom, cote in ((enjeu_dom, dom, "dom"), (enjeu_ext, ext, "ext")):
        if e == "rien":
            adj.ajouter(0.97 if cote == "dom" else 1, 0.97 if cote == "ext" else 1,
                        f"{nom} n'a plus grand-chose à jouer au classement (estimation prudente)", -0.03)
        elif e in ("titre", "maintien"):
            adj.ajouter(1.02 if cote == "dom" else 1, 1.02 if cote == "ext" else 1,
                        f"{nom} joue {'le titre' if e == 'titre' else 'le maintien'} (estimation prudente)", 0.02)
    for nouveau, nom, cote in ((nouvel_entraineur[0], dom, "dom"), (nouvel_entraineur[1], ext, "ext")):
        if nouveau:
            adj.ajouter(1.03 if cote == "dom" else 1, 1.03 if cote == "ext" else 1,
                        f"{nom} a changé d'entraîneur il y a moins de 30 jours (estimation prudente)", 0.03)
    if h2h is not None and len(h2h) >= 3 and attendu:
        diff_obs = float(np.mean(h2h))
        diff_att = attendu[0] - attendu[1]
        r = float(np.clip(1 + 0.03 * np.sign(diff_obs - diff_att) * min(abs(diff_obs - diff_att), 1), 0.97, 1.03))
        if abs(r - 1) >= 0.01:
            adj.ajouter(r, 2 - r, f"Confrontations directes récentes ({len(h2h)} matchs) : léger avantage "
                                  f"{dom if r > 1 else ext} (poids faible)", r - 1)


def confrontations(historique, dom, ext, date_ref, n=6):
    """Différences de buts du point de vue de `dom` sur les n dernières confrontations."""
    h = historique[(historique["date"] < date_ref) &
                   (((historique["domicile"] == dom) & (historique["exterieur"] == ext)) |
                    ((historique["domicile"] == ext) & (historique["exterieur"] == dom)))].tail(n)
    diffs = [(r["buts_dom"] - r["buts_ext"]) * (1 if r["domicile"] == dom else -1) for _, r in h.iterrows()]
    return diffs, h

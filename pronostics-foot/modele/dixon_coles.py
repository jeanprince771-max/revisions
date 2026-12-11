"""Modèle de Dixon-Coles avec pondération temporelle, par championnat.

log(buts attendus domicile)  = mu + avantage_domicile + attaque[dom] + defense[ext] + bonus_domicile[dom]
log(buts attendus extérieur) = mu + attaque[ext] + defense[dom]

- les matchs récents pèsent plus : poids = exp(-xi x ancienneté en jours) ;
- « bonus_domicile » mesure qu'une équipe est plus ou moins forte chez elle que la moyenne (fortement régularisé) ;
- une pénalité douce (ridge) tire les équipes peu observées vers une valeur a priori
  (moyenne pour les équipes connues, plus faible pour les promus) ;
- rho corrige les petits scores (0-0, 1-0, 0-1, 1-1), comme dans l'article de Dixon et Coles (1997).
Les cibles peuvent mélanger buts réels et xG (alpha_xg), quand les xG sont disponibles.
"""
from dataclasses import dataclass, field

import numpy as np
import pandas as pd
from scipy.optimize import minimize, minimize_scalar
from scipy.special import gammaln

MAX_BUTS = 10


@dataclass
class ParametresDC:
    equipes: list
    mu: float
    domicile: float
    attaque: np.ndarray
    defense: np.ndarray
    bonus_dom: np.ndarray
    rho: float
    poids_equipe: np.ndarray            # nombre de matchs (pondérés) observés par équipe
    date_fin: object = None
    index: dict = field(default_factory=dict)

    def __post_init__(self):
        self.index = {e: i for i, e in enumerate(self.equipes)}

    def connait(self, equipe):
        return equipe in self.index

    def buts_attendus(self, dom, ext, prior_inconnu=(-0.2, 0.2)):
        """Renvoie (lambda_dom, lambda_ext). Une équipe inconnue reçoit l'a priori d'un promu."""
        def ad(e):
            i = self.index.get(e)
            if i is None:
                return prior_inconnu[0], prior_inconnu[1], 0.0
            return self.attaque[i], self.defense[i], self.bonus_dom[i]
        a_d, d_d, b_d = ad(dom)
        a_e, d_e, _ = ad(ext)
        lam = np.exp(self.mu + self.domicile + a_d + d_e + b_d)
        mu_ = np.exp(self.mu + a_e + d_d)
        return float(lam), float(mu_)


def poids_temporels(dates, date_ref, xi):
    jours = (pd.Timestamp(date_ref) - pd.to_datetime(dates)).dt.total_seconds().values / 86400.0
    return np.exp(-xi * np.clip(jours, 0, None))


def ajuster(df, date_ref, xi=0.0019, alpha_xg=0.0, ridge=2.0, ridge_bonus=25.0, promus=None,
            init=None):
    """Ajuste le modèle sur les matchs de `df` joués avant `date_ref`.

    df : colonnes date, domicile, exterieur, buts_dom, buts_ext (+ xg_dom, xg_ext facultatives).
    promus : ensemble d'équipes à traiter comme promues (a priori plus faible)."""
    d = df[df["date"] < date_ref]
    if len(d) < 30:
        raise ValueError("Pas assez de matchs pour ajuster le modèle.")
    equipes = sorted(set(d["domicile"]) | set(d["exterieur"]))
    idx = {e: i for i, e in enumerate(equipes)}
    n = len(equipes)
    h = d["domicile"].map(idx).values
    a = d["exterieur"].map(idx).values
    yh = d["buts_dom"].values.astype(float)
    ya = d["buts_ext"].values.astype(float)
    if alpha_xg > 0 and "xg_dom" in d:
        xg_ok = d["xg_dom"].notna().values & d["xg_ext"].notna().values
        yh = np.where(xg_ok, (1 - alpha_xg) * yh + alpha_xg * d["xg_dom"].fillna(0).values, yh)
        ya = np.where(xg_ok, (1 - alpha_xg) * ya + alpha_xg * d["xg_ext"].fillna(0).values, ya)
    w = poids_temporels(d["date"], date_ref, xi)

    cible_att = np.zeros(n)
    cible_def = np.zeros(n)
    for e in (promus or []):
        if e in idx:
            cible_att[idx[e]], cible_def[idx[e]] = -0.2, 0.2

    def f(theta):
        mu, dom = theta[0], theta[1]
        att, dfn, bon = theta[2:2 + n], theta[2 + n:2 + 2 * n], theta[2 + 2 * n:]
        eh = mu + dom + att[h] + dfn[a] + bon[h]
        ea = mu + att[a] + dfn[h]
        lh, la = np.exp(eh), np.exp(ea)
        ll = np.sum(w * (yh * eh - lh)) + np.sum(w * (ya * ea - la))
        pen = ridge * (np.sum((att - cible_att) ** 2) + np.sum((dfn - cible_def) ** 2)) + ridge_bonus * np.sum(bon ** 2)
        rh, ra = w * (yh - lh), w * (ya - la)
        g = np.zeros_like(theta)
        g[0] = rh.sum() + ra.sum()
        g[1] = rh.sum()
        g_att = np.bincount(h, rh, n) + np.bincount(a, ra, n)
        g_def = np.bincount(a, rh, n) + np.bincount(h, ra, n)
        g_bon = np.bincount(h, rh, n)
        g[2:2 + n] = g_att - 2 * ridge * (att - cible_att)
        g[2 + n:2 + 2 * n] = g_def - 2 * ridge * (dfn - cible_def)
        g[2 + 2 * n:] = g_bon - 2 * ridge_bonus * bon
        return -(ll - pen), -g

    theta0 = np.zeros(2 + 3 * n)
    theta0[0], theta0[1] = np.log(max(ya.mean(), 0.3)), 0.25
    if init is not None:
        for e, i in idx.items():
            j = init.index.get(e)
            if j is not None:
                theta0[2 + i], theta0[2 + n + i], theta0[2 + 2 * n + i] = init.attaque[j], init.defense[j], init.bonus_dom[j]
        theta0[0], theta0[1] = init.mu, init.domicile
    res = minimize(f, theta0, jac=True, method="L-BFGS-B", options={"maxiter": 500})
    th = res.x
    mu, dom = th[0], th[1]
    att, dfn, bon = th[2:2 + n], th[2 + n:2 + 2 * n], th[2 + 2 * n:]
    # Identifiabilité : moyenne des attaques et des défenses à zéro, absorbée par mu.
    ma, md, mb = att.mean(), dfn.mean(), bon.mean()
    att, dfn, mu = att - ma, dfn - md, mu + ma + md
    bon, dom = bon - mb, dom + mb

    lh = np.exp(mu + dom + att[h] + dfn[a] + bon[h])
    la = np.exp(mu + att[a] + dfn[h])
    xi_ent = d["buts_dom"].values.astype(int)
    yi_ent = d["buts_ext"].values.astype(int)

    def nll_rho(r):
        t = np.log(np.clip(_tau(xi_ent, yi_ent, lh, la, r), 1e-10, None))
        return -np.sum(w * t)
    rho = minimize_scalar(nll_rho, bounds=(-0.25, 0.25), method="bounded").x

    poids_eq = np.bincount(h, w, n) + np.bincount(a, w, n)
    return ParametresDC(equipes, float(mu), float(dom), att, dfn, bon, float(rho), poids_eq, date_ref)


def _tau(x, y, lam, mu, rho):
    t = np.ones_like(lam, dtype=float)
    t = np.where((x == 0) & (y == 0), 1 - lam * mu * rho, t)
    t = np.where((x == 0) & (y == 1), 1 + lam * rho, t)
    t = np.where((x == 1) & (y == 0), 1 + mu * rho, t)
    t = np.where((x == 1) & (y == 1), 1 - rho, t)
    return t


def matrice_scores(lam, mu, rho=0.0, max_buts=MAX_BUTS):
    """Matrice P[i, j] = probabilité du score i (domicile) - j (extérieur)."""
    k = np.arange(max_buts + 1)
    ph = np.exp(k * np.log(lam) - lam - gammaln(k + 1))
    pa = np.exp(k * np.log(mu) - mu - gammaln(k + 1))
    m = np.outer(ph, pa)
    m[0, 0] *= max(1 - lam * mu * rho, 0)
    m[0, 1] *= max(1 + lam * rho, 0)
    m[1, 0] *= max(1 + mu * rho, 0)
    m[1, 1] *= max(1 - rho, 0)
    return m / m.sum()

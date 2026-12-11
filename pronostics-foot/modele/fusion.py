"""Fusion du modèle et du marché.

On ne dispose du marché que sur quelques issues (1N2, plus/moins de 2,5 buts). Pour obtenir une
matrice de scores « du marché », on cherche les buts attendus (domicile, extérieur) qui reproduisent
au mieux ces probabilités. La matrice finale est la moyenne pondérée des deux matrices :
    matrice = w x modèle + (1 - w) x marché
ce qui revient exactement à une moyenne pondérée des probabilités, pour tous les marchés à la fois."""
import numpy as np
from scipy.optimize import minimize

from modele.dixon_coles import matrice_scores
from modele.marches import marches


def buts_implicites_marche(p1n2, p_plus25=None, rho=0.0, depart=(1.4, 1.1)):
    cibles = list(p1n2) + ([p_plus25] if p_plus25 is not None else [])

    def erreur(x):
        lam, mu = np.exp(x)
        mk = marches(matrice_scores(lam, mu, rho))
        pred = [mk["1"], mk["N"], mk["2"]] + ([mk["plus2.5"]] if p_plus25 is not None else [])
        return float(np.sum((np.array(pred) - np.array(cibles)) ** 2))

    res = minimize(erreur, np.log(depart), method="Nelder-Mead", options={"xatol": 1e-5, "fatol": 1e-10})
    lam, mu = np.exp(res.x)
    return float(lam), float(mu)


def fusionner(m_modele, m_marche, poids_modele):
    if m_marche is None:
        return m_modele
    w = float(np.clip(poids_modele, 0, 1))
    return w * m_modele + (1 - w) * m_marche

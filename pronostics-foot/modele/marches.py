"""Tous les marchés déduits d'une matrice de scores, et conversion des cotes du marché."""
import numpy as np


def marches(m):
    """m[i, j] = P(domicile i - extérieur j). Renvoie un dictionnaire de probabilités."""
    i, j = np.indices(m.shape)
    total = i + j
    p1, pn, p2 = m[i > j].sum(), m[i == j].sum(), m[i < j].sum()
    res = {"1": p1, "N": pn, "2": p2, "1N": p1 + pn, "12": p1 + p2, "N2": pn + p2,
           "btts_oui": m[(i > 0) & (j > 0)].sum()}
    res["btts_non"] = 1 - res["btts_oui"]
    for seuil in (1.5, 2.5, 3.5):
        res[f"plus{seuil}"] = m[total > seuil].sum()
        res[f"moins{seuil}"] = 1 - res[f"plus{seuil}"]
    ordre = np.argsort(m, axis=None)[::-1][:5]
    res["scores"] = [(f"{a}-{b}", float(m[a, b])) for a, b in zip(*np.unravel_index(ordre, m.shape))]
    res["buts_attendus"] = (float((m.sum(1) * np.arange(m.shape[0])).sum()),
                            float((m.sum(0) * np.arange(m.shape[1])).sum()))
    return {k: (float(v) if isinstance(v, (float, np.floating)) else v) for k, v in res.items()}


# ---------- retirer la marge du bookmaker ----------
def proportionnelle(cotes):
    inv = np.array([1 / c for c in cotes], dtype=float)
    return inv / inv.sum()


def shin(cotes, iterations=100):
    """Méthode de Shin (1993) : la marge est répartie en supposant une part de parieurs initiés,
    ce qui corrige le biais favori / outsider. Repli sur la méthode proportionnelle si besoin."""
    pi = np.array([1 / c for c in cotes], dtype=float)
    somme = pi.sum()
    if somme <= 1 or len(pi) < 2:
        return pi / somme

    def probs(z):
        return (np.sqrt(z ** 2 + 4 * (1 - z) * pi ** 2 / somme) - z) / (2 * (1 - z))

    # On cherche z (part de parieurs initiés) tel que les probabilités somment à 1 (bissection).
    bas, haut = 0.0, 0.5
    if probs(haut).sum() > 1:            # cas extrême : repli proportionnel
        return pi / somme
    for _ in range(iterations):
        z = (bas + haut) / 2
        if probs(z).sum() > 1:
            bas = z
        else:
            haut = z
    p = probs((bas + haut) / 2)
    if not np.all(np.isfinite(p)) or p.min() <= 0:
        return pi / somme
    return p / p.sum()


def probas_marche(cotes, methode="shin"):
    """cotes : liste de cotes décimales (ex. [1, N, 2] ou [plus, moins]). None si incomplet."""
    if not cotes or any(c is None or c <= 1 for c in cotes):
        return None
    return (shin if methode == "shin" and len(cotes) > 2 else proportionnelle)(cotes)


def cote_juste(p):
    return round(1 / p, 2) if p and p > 0 else None


def ecart(p_modele, cote_marche):
    """Espérance de gain pour 1 € misé : p x cote - 1 (positif = le modèle voit de la valeur)."""
    if not p_modele or not cote_marche:
        return None
    return p_modele * cote_marche - 1

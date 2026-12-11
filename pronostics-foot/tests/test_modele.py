import numpy as np
import pandas as pd
import pytest

from modele import ajustements, dixon_coles as dc, fusion, marches as mk


def _ligue_simulee(n_saisons=3, graine=2):
    rng = np.random.default_rng(graine)
    equipes = [f"E{i}" for i in range(16)]
    att = rng.normal(0, 0.3, 16); att -= att.mean()
    dfn = rng.normal(0, 0.25, 16); dfn -= dfn.mean()
    mu, home = 0.15, 0.27
    lignes, jour = [], pd.Timestamp("2020-08-01")
    for _ in range(n_saisons):
        for i in range(16):
            for j in range(16):
                if i == j:
                    continue
                lignes.append({"date": jour, "domicile": equipes[i], "exterieur": equipes[j],
                               "buts_dom": rng.poisson(np.exp(mu + home + att[i] + dfn[j])),
                               "buts_ext": rng.poisson(np.exp(mu + att[j] + dfn[i]))})
                jour += pd.Timedelta(hours=10)
    return pd.DataFrame(lignes), att, dfn, home


def test_retrouve_les_parametres_simules():
    df, att, dfn, home = _ligue_simulee()
    p = dc.ajuster(df, df["date"].max() + pd.Timedelta(days=1), xi=0.0, ridge=0.1, ridge_bonus=50)
    a = np.array([p.attaque[p.index[f"E{i}"]] for i in range(16)])
    d = np.array([p.defense[p.index[f"E{i}"]] for i in range(16)])
    assert np.corrcoef(a, att)[0, 1] > 0.9
    assert np.corrcoef(d, dfn)[0, 1] > 0.85
    assert abs(p.domicile - home) < 0.08


def test_matrice_et_marches_coherents():
    m = dc.matrice_scores(1.6, 1.1, rho=-0.05)
    assert m.sum() == pytest.approx(1)
    r = mk.marches(m)
    assert r["1"] + r["N"] + r["2"] == pytest.approx(1)
    assert r["1N"] == pytest.approx(r["1"] + r["N"])
    assert r["plus1.5"] > r["plus2.5"] > r["plus3.5"]
    assert r["plus2.5"] + r["moins2.5"] == pytest.approx(1)
    assert 0 < r["btts_oui"] < 1
    assert len(r["scores"]) == 5 and r["scores"][0][1] >= r["scores"][-1][1]
    assert r["buts_attendus"][0] == pytest.approx(1.6, abs=0.02)


def test_marge_shin_et_proportionnelle():
    cotes = [1.30, 6.00, 11.0]
    for f in (mk.proportionnelle, mk.shin):
        p = f(cotes)
        assert p.sum() == pytest.approx(1)
    # Shin retire plus de marge aux outsiders : la probabilité du favori monte.
    assert mk.shin(cotes)[0] > mk.proportionnelle(cotes)[0]
    assert mk.probas_marche([1.9, None, 3.0]) is None


def test_buts_implicites_du_marche():
    m = dc.matrice_scores(1.8, 0.9)
    r = mk.marches(m)
    lam, mu = fusion.buts_implicites_marche([r["1"], r["N"], r["2"]], r["plus2.5"])
    assert lam == pytest.approx(1.8, abs=0.05) and mu == pytest.approx(0.9, abs=0.05)


def test_fusion_est_une_moyenne_ponderee():
    m1, m2 = dc.matrice_scores(1.5, 1.0), dc.matrice_scores(1.0, 1.5)
    f = fusion.fusionner(m1, m2, 0.3)
    r, r1, r2 = mk.marches(f), mk.marches(m1), mk.marches(m2)
    assert r["1"] == pytest.approx(0.3 * r1["1"] + 0.7 * r2["1"])
    assert r["plus2.5"] == pytest.approx(0.3 * r1["plus2.5"] + 0.7 * r2["plus2.5"])


def test_absence_du_gardien_titulaire_pese_plus_que_celle_d_un_remplacant():
    joueurs = ajustements.importance_joueurs([
        {"id": 1, "nom": "Gardien A", "poste": "Goalkeeper", "minutes": 1800, "buts": 0, "passes_d": 0},
        {"id": 2, "nom": "Gardien B", "poste": "Goalkeeper", "minutes": 90, "buts": 0, "passes_d": 0},
        {"id": 3, "nom": "Buteur", "poste": "Attacker", "minutes": 1700, "buts": 12, "passes_d": 3},
        {"id": 4, "nom": "Remplaçant", "poste": "Attacker", "minutes": 200, "buts": 1, "passes_d": 0},
        {"id": 5, "nom": "Milieu", "poste": "Midfielder", "minutes": 1600, "buts": 3, "passes_d": 6},
    ])
    j = {x["id"]: x for x in joueurs}
    _, g_titulaire, _ = ajustements.effet_absences([j[1]])
    _, g_remplacant, _ = ajustements.effet_absences([j[2]])
    p_buteur, _, _ = ajustements.effet_absences([j[3]])
    p_remp, _, _ = ajustements.effet_absences([j[4]])
    assert g_titulaire > 0.1 and g_remplacant == 0
    assert p_buteur > 4 * p_remp


def test_fatigue_et_plafonds():
    a = ajustements.Ajustement()
    ajustements.ajustement_fatigue(a, (3, True), (7, False))
    assert a.mult_dom < 1 and a.mult_ext > 1 and a.explications
    perte, gain, _ = ajustements.effet_absences([{"nom": "x", "part_off": 0.9, "temps_jeu": 1, "poste_c": "F"}] * 5)
    assert perte == ajustements.PLAFOND_ATTAQUE

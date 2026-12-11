"""Backtest « walk-forward » : le modèle est réentraîné chaque semaine avec uniquement les matchs
déjà joués, puis il prédit la semaine suivante. Comparaison honnête avec les cotes de clôture.

Utilisation :  python -m backtest.backtest
Résultat : backtest/rapport_backtest.md et data/backtest_predictions.csv"""
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import config  # noqa: E402
from collecte import cache, historique  # noqa: E402
from modele import ajustements as aj, dixon_coles as dc, marches as mk  # noqa: E402

SAISON_VALIDATION = "2324"
SAISONS_TEST = ["2425", "2526", "2627"]
XI_CANDIDATS = [0.0010, 0.0019, 0.0035]
POIDS_FUSION = [0.0, 0.1, 0.2, 0.3, 0.5, 0.7, 1.0]
EPS = 1e-12


# ---------- mesures ----------
def log_loss(p, y):
    return float(-np.mean(np.log(np.clip(p[np.arange(len(y)), y], EPS, 1))))


def brier(p, y):
    o = np.zeros_like(p)
    o[np.arange(len(y)), y] = 1
    return float(np.mean(np.sum((p - o) ** 2, axis=1)))


def rps(p, y):
    o = np.zeros_like(p)
    o[np.arange(len(y)), y] = 1
    return float(np.mean(np.sum((np.cumsum(p, 1) - np.cumsum(o, 1))[:, :-1] ** 2, axis=1) / (p.shape[1] - 1)))


# ---------- prédictions ----------
def promus_de(df, championnat, saison):
    saisons = sorted(df["saison"].unique())
    if saison not in saisons or saisons.index(saison) == 0:
        return set()
    prec = saisons[saisons.index(saison) - 1]
    s = df[(df["championnat"] == championnat)]
    eq = lambda sa: set(s[s["saison"] == sa]["domicile"]) | set(s[s["saison"] == sa]["exterieur"])  # noqa: E731
    return eq(saison) - eq(prec)


def predire_saison(df_ligue, championnat, saison, xi, avec_ajustements=True):
    """Prédit tous les matchs d'une saison, réentraînement chaque lundi."""
    test = df_ligue[df_ligue["saison"] == saison].sort_values("date")
    if test.empty:
        return pd.DataFrame()
    promus = promus_de(df_ligue, championnat, saison)
    lignes, params, prochaine_maj = [], None, None
    for _, r in test.iterrows():
        if prochaine_maj is None or r["date"] >= prochaine_maj:
            ref = r["date"].normalize()
            params = dc.ajuster(df_ligue, ref, xi=xi, promus=promus, init=params)
            prochaine_maj = ref + pd.Timedelta(days=7 - ref.dayofweek)
        lam, mu = params.buts_attendus(r["domicile"], r["exterieur"])
        base = mk.marches(dc.matrice_scores(lam, mu, params.rho))
        ligne = {"championnat": championnat, "saison": saison, "date": r["date"], "domicile": r["domicile"],
                 "exterieur": r["exterieur"], "buts_dom": r["buts_dom"], "buts_ext": r["buts_ext"],
                 "lam": lam, "mu": mu, "p1": base["1"], "pn": base["N"], "p2": base["2"], "pplus": base["plus2.5"]}
        if avec_ajustements:
            a = aj.Ajustement()
            hist = df_ligue[df_ligue["date"] < r["date"]]
            aj.ajustement_forme(a, aj.forme(hist, r["domicile"], r["date"]), aj.forme(hist, r["exterieur"], r["date"]),
                                lam, mu)
            aj.ajustement_fatigue(a, aj.jours_repos(hist, r["domicile"], r["date"]),
                                  aj.jours_repos(hist, r["exterieur"], r["date"]))
            diffs, _ = aj.confrontations(hist, r["domicile"], r["exterieur"], r["date"])
            aj.ajustement_contexte(a, r["domicile"], r["exterieur"], h2h=diffs, attendu=(lam, mu))
            l2, m2 = a.appliquer(lam, mu)
            adj = mk.marches(dc.matrice_scores(l2, m2, params.rho))
            ligne.update({"a1": adj["1"], "an": adj["N"], "a2": adj["2"], "aplus": adj["plus2.5"]})
        for pref, cols in (("moy", ("cote_moy_1", "cote_moy_n", "cote_moy_2")),
                           ("ps", ("cote_ps_1", "cote_ps_n", "cote_ps_2"))):
            p = mk.probas_marche([r[c] for c in cols])
            ligne.update({f"{pref}1": p[0], f"{pref}n": p[1], f"{pref}2": p[2]} if p is not None else {})
            ligne.update({f"{pref}_cote1": r[cols[0]], f"{pref}_coten": r[cols[1]], f"{pref}_cote2": r[cols[2]]})
        po = mk.probas_marche([r["cote_moy_plus25"], r["cote_moy_moins25"]], "proportionnelle")
        ligne["moy_plus"] = po[0] if po is not None else None
        pp = mk.probas_marche([r["cote_ps_plus25"], r["cote_ps_moins25"]], "proportionnelle")
        ligne["ps_plus"] = pp[0] if pp is not None else None
        lignes.append(ligne)
    return pd.DataFrame(lignes)


def issue(df):
    return np.where(df["buts_dom"] > df["buts_ext"], 0, np.where(df["buts_dom"] == df["buts_ext"], 1, 2))


def evaluer_1n2(df, cols):
    ok = df[list(cols)].notna().all(axis=1)
    p = df.loc[ok, list(cols)].values.astype(float)
    p = p / p.sum(1, keepdims=True)
    y = issue(df[ok])
    return {"n": int(ok.sum()), "log_loss": log_loss(p, y), "brier": brier(p, y), "rps": rps(p, y)}


def evaluer_plus25(df, col):
    ok = df[col].notna()
    p1 = df.loc[ok, col].values.astype(float)
    p = np.column_stack([p1, 1 - p1])
    y = np.where((df.loc[ok, "buts_dom"] + df.loc[ok, "buts_ext"]) > 2.5, 0, 1)
    return {"n": int(ok.sum()), "log_loss": log_loss(p, y), "brier": brier(p, y)}


def roi_simule(df, cols_modele, seuil=0.05):
    """Mise fixe de 1 € quand p_modèle x cote_moyenne - 1 > seuil. Information, pas une promesse."""
    gains, mises = 0.0, 0
    y = issue(df)
    for k, (cm, cc) in enumerate(zip(cols_modele, ("moy_cote1", "moy_coten", "moy_cote2"))):
        ok = df[cm].notna() & df[cc].notna()
        e = df.loc[ok, cm] * df.loc[ok, cc] - 1
        pari = e > seuil
        mises += int(pari.sum())
        gagne = (y[ok.values] == k) & pari.values
        gains += float((df.loc[ok, cc].values * gagne).sum() - pari.sum())
    return {"paris": mises, "roi": gains / mises if mises else None}


def executer(journal=print):
    t0 = time.time()
    con = cache.connexion()
    historique.mettre_a_jour_historique([2021, 2022, 2023, 2024, 2025, 2026], con, journal=journal)
    df = historique.charger_matchs(con)
    con.close()

    # 1) Choix du paramètre de décroissance temporelle sur la saison de validation (jamais sur le test).
    journal("Validation du paramètre xi sur 2023-24 :")
    scores_xi = {}
    for xi in XI_CANDIDATS:
        preds = pd.concat([predire_saison(df[df["championnat"] == ch], ch, SAISON_VALIDATION, xi, False)
                           for ch in config.CHAMPIONNATS], ignore_index=True)
        scores_xi[xi] = evaluer_1n2(preds, ("p1", "pn", "p2"))["log_loss"]
        journal(f"  xi={xi} : log loss {scores_xi[xi]:.4f}")
    xi = min(scores_xi, key=scores_xi.get)

    # 2) Choix du poids de fusion sur la validation aussi.
    val = pd.concat([predire_saison(df[df["championnat"] == ch], ch, SAISON_VALIDATION, xi, True)
                     for ch in config.CHAMPIONNATS], ignore_index=True)
    meilleur_w, meilleur_ll = None, 9
    for w in POIDS_FUSION:
        for k, c in (("f1", ("a1", "moy1")), ("fn", ("an", "moyn")), ("f2", ("a2", "moy2"))):
            val[k] = w * val[c[0]] + (1 - w) * val[c[1]]
        ll = evaluer_1n2(val, ("f1", "fn", "f2"))["log_loss"]
        if ll < meilleur_ll:
            meilleur_w, meilleur_ll = w, ll

    # 3) Test sur les saisons suivantes.
    journal(f"Test (xi={xi}, poids modèle={meilleur_w}) :")
    tests = []
    for saison in SAISONS_TEST:
        for ch in config.CHAMPIONNATS:
            p = predire_saison(df[df["championnat"] == ch], ch, saison, xi, True)
            tests.append(p)
            journal(f"  {config.CHAMPIONNATS[ch]['nom']} {saison} : {len(p)} matchs")
    test = pd.concat(tests, ignore_index=True)
    for w in POIDS_FUSION:
        for k, c in (("1", ("a1", "moy1")), ("n", ("an", "moyn")), ("2", ("a2", "moy2"))):
            test[f"w{w}_{k}"] = w * test[c[0]] + (1 - w) * test[c[1]]
        test[f"w{w}_plus"] = w * test["aplus"] + (1 - w) * test["moy_plus"]
    sortie = config.DOSSIER_DATA / "backtest_predictions.csv"
    test.to_csv(sortie, index=False)
    rapport = rediger_rapport(test, xi, scores_xi, meilleur_w, time.time() - t0)
    (Path(__file__).parent / "rapport_backtest.md").write_text(rapport, encoding="utf-8")
    import json
    resume = {"xi": xi, "poids_modele_recommande": w_opt, "date": pd.Timestamp.now().isoformat(),
              "log_loss_modele": evaluer_1n2(test, ("a1", "an", "a2"))["log_loss"],
              "log_loss_marche": evaluer_1n2(test, ("moy1", "moyn", "moy2"))["log_loss"], "matchs": len(test)}
    (Path(__file__).parent / "resume_backtest.json").write_text(json.dumps(resume, indent=2), encoding="utf-8")
    journal(rapport)
    return test, rapport


def rediger_rapport(test, xi, scores_xi, w_opt, duree):
    def ligne(nom, r):
        return f"| {nom} | {r['n']} | {r['log_loss']:.4f} | {r['brier']:.4f} | {r.get('rps', float('nan')):.4f} |"

    ps_ok = test["ps1"].notna()
    out = [f"# Backtest du modèle (généré automatiquement, {pd.Timestamp.now():%d/%m/%Y %H:%M})", "",
           f"- Matchs testés : {len(test)} ({', '.join(SAISONS_TEST)}), 5 championnats, réentraînement hebdomadaire.",
           f"- Paramètre de décroissance choisi sur 2023-24 : xi = {xi} "
           f"(log loss validation : {', '.join(f'{k}: {v:.4f}' for k, v in scores_xi.items())}).",
           f"- Poids du modèle dans la fusion choisi sur 2023-24 : **{w_opt}**.",
           "- Marché = cotes de clôture, marge retirée par la méthode de Shin. Plus le chiffre est bas, mieux c'est.",
           f"- Durée du calcul : {duree:.0f} s.", "",
           "## 1N2 : tous les matchs testés", "",
           "| Probabilités | Matchs | Log loss | Brier | RPS |", "|---|---|---|---|---|",
           ligne("Modèle Dixon-Coles seul", evaluer_1n2(test, ("p1", "pn", "p2"))),
           ligne("Modèle + ajustements (forme, repos, derby, confrontations)", evaluer_1n2(test, ("a1", "an", "a2"))),
           ligne("Marché : moyenne des bookmakers (clôture)", evaluer_1n2(test, ("moy1", "moyn", "moy2"))),
           ligne(f"Fusion (poids modèle {w_opt})", evaluer_1n2(test, (f"w{w_opt}_1", f"w{w_opt}_n", f"w{w_opt}_2"))),
           ]
    for w in (0.2, 0.5):
        if w != w_opt:
            out.append(ligne(f"Fusion (poids modèle {w})", evaluer_1n2(test, (f"w{w}_1", f"w{w}_n", f"w{w}_2"))))
    if ps_ok.sum() > 100:
        sous = test[ps_ok]
        out += ["", f"## 1N2 : matchs avec cotes Pinnacle ({int(ps_ok.sum())} matchs)", "",
                "| Probabilités | Matchs | Log loss | Brier | RPS |", "|---|---|---|---|---|",
                ligne("Modèle + ajustements", evaluer_1n2(sous, ("a1", "an", "a2"))),
                ligne("Pinnacle (clôture)", evaluer_1n2(sous, ("ps1", "psn", "ps2"))),
                ligne("Moyenne des bookmakers (clôture)", evaluer_1n2(sous, ("moy1", "moyn", "moy2"))),
                ligne(f"Fusion (poids modèle {w_opt}) avec la moyenne",
                      evaluer_1n2(sous, (f"w{w_opt}_1", f"w{w_opt}_n", f"w{w_opt}_2")))]
    out += ["", "## Plus / moins de 2,5 buts", "", "| Probabilités | Matchs | Log loss | Brier |", "|---|---|---|---|"]
    for nom, col in (("Modèle + ajustements", "aplus"), ("Marché (moyenne, clôture)", "moy_plus"),
                     (f"Fusion (poids modèle {w_opt})", f"w{w_opt}_plus")):
        r = evaluer_plus25(test[test["moy_plus"].notna()], col)
        out.append(f"| {nom} | {r['n']} | {r['log_loss']:.4f} | {r['brier']:.4f} |")
    out += ["", "## Par championnat (1N2, log loss)", "", "| Championnat | Matchs | Modèle | Marché | Fusion |",
            "|---|---|---|---|---|"]
    for ch, nom in ((k, v["nom"]) for k, v in config.CHAMPIONNATS.items()):
        s = test[test["championnat"] == ch]
        out.append(f"| {nom} | {len(s)} | {evaluer_1n2(s, ('a1', 'an', 'a2'))['log_loss']:.4f} | "
                   f"{evaluer_1n2(s, ('moy1', 'moyn', 'moy2'))['log_loss']:.4f} | "
                   f"{evaluer_1n2(s, (f'w{w_opt}_1', f'w{w_opt}_n', f'w{w_opt}_2'))['log_loss']:.4f} |")
    roi = roi_simule(test, ("a1", "an", "a2"))
    roi_f = roi_simule(test, (f"w{w_opt}_1", f"w{w_opt}_n", f"w{w_opt}_2"))
    out += ["", "## Paris simulés (information seulement)", "",
            "Mise fixe de 1 € chaque fois que le modèle estime un avantage de plus de 5 % face à la cote moyenne de clôture.",
            f"- Modèle + ajustements : {roi['paris']} paris, rendement {_pct(roi['roi'])}",
            f"- Fusion : {roi_f['paris']} paris, rendement {_pct(roi_f['roi'])}",
            "", "## Calibration du modèle (1N2, par tranches de probabilité)", "",
            "| Probabilité annoncée | Nombre | Fréquence réelle |", "|---|---|---|"]
    p = np.concatenate([test["a1"], test["an"], test["a2"]])
    y = issue(test)
    o = np.concatenate([(y == 0), (y == 1), (y == 2)]).astype(float)
    for lo in np.arange(0, 1, 0.1):
        m = (p >= lo) & (p < lo + 0.1)
        if m.sum() >= 30:
            out.append(f"| {int(lo * 100)}-{int(lo * 100 + 10)} % | {int(m.sum())} | {100 * o[m].mean():.1f} % |")
    out += ["", "## Ce que ce backtest ne mesure pas", "",
            "- Les absences, compositions, xG et changements d'entraîneur : pas d'historique gratuit. "
            "Leurs effets restent des estimations prudentes.",
            "- La cote moyenne de clôture n'est pas la meilleure cote disponible : un rendement simulé n'est pas un gain réel."]
    return "\n".join(out)


def _pct(x):
    return "n/a" if x is None else f"{100 * x:+.1f} %"


if __name__ == "__main__":
    executer()

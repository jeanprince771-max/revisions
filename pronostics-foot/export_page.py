"""Exporte les matchs à venir et les paramètres du modèle en JSON pour la page HTML."""
import json
import sys
import time
from pathlib import Path

import numpy as np

import config
from collecte import cache, http
from modele import ajustements as aj
from modele import fusion, marches as mk
from modele import pronostic as pr

http.LECTURE_SEULE = True


def num(x, n=3):
    return None if x is None or (isinstance(x, float) and np.isnan(x)) else round(float(x), n)


def main(sortie):
    d = pr.Donnees(cache.connexion())
    resume = pr.resume_backtest() or {}
    xi = float(resume.get("xi", 0.0019))
    out = []
    for m in pr.lister_matchs(d):
        r = pr.pronostiquer(d, m, 0.0, xi, {"forme": False, "absences": False, "fatigue": False,
                                             "contexte": False, "h2h": False})
        params = d.modele_ligue(m["championnat"], xi)
        params = params[0] if isinstance(params, tuple) else params
        c = r["cotes"]
        lm = mm = None
        if c.get("1"):
            p = mk.shin([c["1"], c["N"], c["2"]])
            pou = mk.shin([c["plus2.5"], c["moins2.5"]])[0] if c.get("plus2.5") else None
            lm, mm = fusion.buts_implicites_marche(p, pou, params.rho, (r["lam0"], r["mu0"]))
        cl = {l["equipe"]: l for l in r["classement"]}
        h2h = [] if r["h2h"] is None else [
            {"date": f"{x.date:%d/%m/%Y}", "dom": x.domicile, "ext": x.exterieur, "bd": int(x.buts_dom), "be": int(x.buts_ext)}
            for x in r["h2h"].tail(5).itertuples()]
        fo = [{"suite": f["suite"], "bp": num(f["bp_moy"], 2), "bc": num(f["bc_moy"], 2), "pts": num(f["points_moy"], 2)}
              if f else None for f in r["forme"]]
        out.append({
            "ch": m["championnat"], "date": m["date"], "heure": m.get("heure") or "", "dom": m["domicile"],
            "ext": m["exterieur"], "lam": num(r["lam0"]), "mu": num(r["mu0"]), "rho": num(params.rho),
            "lamM": num(lm), "muM": num(mm),
            "cotes": {k: num(c.get(k), 2) for k in ("1", "N", "2", "plus2.5", "moins2.5")} if c.get("1") else None,
            "sourceCotes": c.get("source"), "forme": fo,
            "repos": [x[0] for x in r["repos"]], "europe": [bool(x[1]) for x in r["repos"]],
            "derby": aj.est_derby(m["domicile"], m["exterieur"]), "enjeux": list(r["enjeux"]),
            "rang": [cl.get(m["domicile"], {}).get("rang"), cl.get(m["exterieur"], {}).get("rang")],
            "points": [cl.get(m["domicile"], {}).get("points"), cl.get(m["exterieur"], {}).get("points")],
            "h2h": h2h, "promus": r["inconnues"],
        })
    maj = cache.dernieres_maj(d.con) if hasattr(d, "con") else {}
    data = {"genere": time.strftime("%d/%m/%Y à %H:%M"), "backtest": resume,
            "championnats": {k: v["nom"] for k, v in config.CHAMPIONNATS.items()},
            "maj_resultats": pr.horodatage(maj.get("historique", (None,))[0]) if maj else None,
            "matchs": out}
    Path(sortie).write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(len(out), "matchs exportés vers", sortie)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "page/donnees.json")

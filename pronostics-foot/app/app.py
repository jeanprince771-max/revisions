"""Interface Streamlit.  Lancement :  streamlit run app/app.py"""
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import config  # noqa: E402
from collecte import api_football as af, cache  # noqa: E402
from collecte import mise_a_jour  # noqa: E402
from modele import pronostic as pr  # noqa: E402

st.set_page_config(page_title="Pronostics foot", page_icon="⚽", layout="wide")

st.markdown("""
<style>
.conf {display:inline-block;padding:2px 10px;border-radius:99px;font-size:0.8rem;font-weight:700}
.conf-élevé {background:#dcfce7;color:#166534} .conf-moyen {background:#fef9c3;color:#854d0e}
.conf-faible {background:#fee2e2;color:#991b1b}
.avert {background:#fff7ed;border:1px solid #fdba74;color:#9a3412;padding:10px 14px;border-radius:10px;font-weight:600}
</style>""", unsafe_allow_html=True)

st.title("⚽ Pronostics des 5 grands championnats")
st.markdown(f'<div class="avert">⚠️ {config.AVERTISSEMENT}</div>', unsafe_allow_html=True)

resume = pr.resume_backtest()
w_defaut = float(resume["poids_modele_recommande"]) if resume else 0.2
xi = float(resume["xi"]) if resume else 0.0019

# ---------------- barre latérale ----------------
with st.sidebar:
    st.header("Réglages")
    choix = st.multiselect("Championnats", list(config.CHAMPIONNATS),
                           default=list(config.CHAMPIONNATS), format_func=lambda k: config.CHAMPIONNATS[k]["nom"])
    poids = st.slider("Poids du modèle face au marché", 0.0, 1.0, w_defaut, 0.05,
                      help="0 = uniquement les probabilités du marché, 1 = uniquement le modèle. "
                           f"Le backtest recommande {w_defaut}.")
    seuil = st.slider("Écart signalé à partir de (espérance de gain)", 0.0, 0.20, 0.05, 0.01,
                      help="Un écart de +5 % signifie : probabilité finale x cote du marché - 1 = 0,05.")
    st.subheader("Ajustements")
    opt = {"absences": st.checkbox("Absences et compositions", True),
           "fatigue": st.checkbox("Fatigue (repos, coupes d'Europe)", True),
           "contexte": st.checkbox("Contexte (derby, enjeu, entraîneur)", True),
           "forme": st.checkbox("Correction de forme récente", False,
                                help="Désactivée par défaut : le backtest ne montre pas de gain."),
           "h2h": st.checkbox("Confrontations directes", False,
                              help="Poids faible. Désactivée par défaut : le backtest ne montre pas de gain.")}
    st.divider()
    con = cache.connexion()
    st.caption(f"Quota API-Football restant aujourd'hui : **{af.quota_restant(con)}**" if af.disponible()
               else "API-Football : clé absente (absences, joueurs, compositions indisponibles)")
    st.caption(f"Crédits The Odds API utilisés ce mois-ci : **{cache.quota_utilise(con, 'odds_api', 'mois')}** / 500"
               if config.ODDS_API_KEY else "The Odds API : clé absente (cotes moyennes de football-data.co.uk utilisées)")
    if st.button("🔄 Mettre à jour les données", width="stretch"):
        journal = st.empty()
        lignes = []

        def j(t):
            lignes.append(t)
            journal.code("\n".join(lignes[-12:]))
        with st.spinner("Mise à jour en cours…"):
            mise_a_jour.tout_mettre_a_jour(j)
        st.cache_resource.clear()
        st.success("Données mises à jour.")
    maj = cache.dernieres_maj(con)
    st.caption("**Dernières mises à jour**")
    for cle, nom in (("historique", "Résultats"), ("a_venir", "Matchs à venir"), ("cotes", "Cotes"),
                     ("api_football", "API-Football")):
        st.caption(f"{nom} : {pr.horodatage(maj.get(cle, (None,))[0])}")
    con.close()


@st.cache_resource(ttl=600, show_spinner="Calcul des modèles…")
def charger():
    c = cache.connexion()
    d = pr.Donnees(c)
    return d, pr.lister_matchs(d)


d, matchs = charger()
if not matchs:
    st.info("Aucun match à venir en mémoire. Cliquez sur « Mettre à jour les données » dans la barre latérale.")
    st.stop()


def journee(m):
    if m.get("journee"):
        return m["journee"].replace("Regular Season - ", "Journée ")
    lundi = pd.Timestamp(m["date"]) - pd.Timedelta(days=pd.Timestamp(m["date"]).dayofweek)
    return f"Semaine du {lundi:%d/%m}"


matchs = [m for m in matchs if m["championnat"] in choix]
journees = list(dict.fromkeys(journee(m) for m in matchs))
choix_j = st.selectbox("Journée", ["Toutes"] + journees)
if choix_j != "Toutes":
    matchs = [m for m in matchs if journee(m) == choix_j]

with st.expander("📊 Le modèle fait-il mieux que le marché ? (backtest)"):
    if resume:
        st.markdown(f"Sur **{resume['matchs']} matchs** testés (saisons 2024-25 à aujourd'hui), log loss 1N2 : "
                    f"modèle **{resume['log_loss_modele']:.4f}**, marché **{resume['log_loss_marche']:.4f}** "
                    "(plus bas = meilleur). **Le modèle seul fait moins bien que les cotes de clôture.** "
                    f"Le poids du modèle qui minimisait l'erreur sur 2023-24 est **{resume['poids_modele_recommande']}**.")
        rapport = Path(__file__).resolve().parents[1] / "backtest" / "rapport_backtest.md"
        if rapport.exists():
            st.markdown(rapport.read_text(encoding="utf-8"))
    else:
        st.write("Lancez `python -m backtest.backtest` pour générer le rapport.")


def pct(x):
    return "–" if x is None else f"{100 * x:.1f} %"


def tableau(r, cles):
    lignes = [l for l in r["lignes"] if l["cle"] in cles]
    df = pd.DataFrame([{"Marché": l["marche_libelle"], "Modèle": pct(l["modele"]), "Marché (sans marge)": pct(l["marche"]),
                        "Final": pct(l["final"]), "Cote juste": f"{l['cote_juste']:.2f}" if l["cote_juste"] else "–",
                        "Cote du marché": f"{l['cote_marche']:.2f}" if l["cote_marche"] else "–",
                        "Écart": float("nan") if l["ecart"] is None else l["ecart"]} for l in lignes])

    def couleur(v):
        if isinstance(v, float) and v == v and v >= seuil:
            return "background-color:#dcfce7;color:#166534;font-weight:700"
        return ""
    return df.style.map(couleur, subset=["Écart"]).format({"Écart": lambda v: "–" if v is None or v != v
                                                           else f"{100 * v:+.1f} %"})


def explication(r):
    m, f, md, mk_ = r["match"], r["final"], r["modele"], r["marche"]
    t = [f"Buts attendus par le modèle : **{r['lam']:.2f}** pour {m['domicile']} et **{r['mu']:.2f}** pour "
         f"{m['exterieur']} (avant ajustements : {r['lam0']:.2f} / {r['mu0']:.2f}). Ce niveau tient compte de "
         "l'attaque et de la défense de chaque équipe, de l'avantage du terrain dans ce championnat, et donne plus "
         "de poids aux matchs récents."]
    if mk_:
        e = md["1"] - mk_["1"]
        if abs(e) >= 0.05:
            t.append(f"Le modèle donne {pct(md['1'])} à {m['domicile']}, contre {pct(mk_['1'])} pour le marché : "
                     f"il est {'plus' if e > 0 else 'moins'} optimiste que les bookmakers. Avec le poids choisi, "
                     f"la probabilité finale est {pct(f['1'])}.")
    for e in r["explications"]:
        if e["texte"]:
            t.append(e["texte"] + (f" (effet {100 * e['impact']:+.0f} % sur les buts attendus)" if e["impact"] else ""))
    if r["inconnues"]:
        t.append("Peu d'historique pour : " + ", ".join(r["inconnues"]) + " (estimation d'un promu).")
    return t


for m in matchs:
    r = pr.pronostiquer(d, m, poids, xi, opt)
    with st.container(border=True):
        c1, c2 = st.columns([3, 1])
        c1.subheader(f"{m['domicile']} – {m['exterieur']}")
        c1.caption(f"{config.CHAMPIONNATS[m['championnat']]['nom']} · {pd.Timestamp(m['date']):%d/%m/%Y} "
                   f"{m.get('heure') or ''} · {journee(m)}")
        c2.markdown(f'<span class="conf conf-{r["confiance"]}">Confiance {r["confiance"]}</span>',
                    unsafe_allow_html=True)
        if r["raisons_confiance"]:
            c2.caption(", ".join(r["raisons_confiance"]))
        f = r["final"]
        k1, k2, k3, k4, k5 = st.columns(5)
        k1.metric(f"1 · {m['domicile']}", pct(f["1"]))
        k2.metric("N · nul", pct(f["N"]))
        k3.metric(f"2 · {m['exterieur']}", pct(f["2"]))
        k4.metric("Plus de 2,5 buts", pct(f["plus2.5"]))
        k5.metric("Les deux marquent", pct(f["btts_oui"]))
        st.dataframe(tableau(r, {"1", "N", "2"}), hide_index=True, width="stretch")
        st.caption(f"Cotes : {r['cotes'].get('source') or 'aucune'}"
                   + (f" ({r['cotes']['bookmakers']} bookmakers, meilleure cote utilisée)" if r['cotes'].get('bookmakers') else "")
                   + f" · mises à jour le {pr.horodatage(r['cotes_quand'])}")
        with st.expander("Fiche détaillée"):
            st.markdown("**Pourquoi ce pronostic**")
            for ligne in explication(r):
                st.markdown("- " + ligne)
            st.markdown("**Tous les marchés**")
            st.dataframe(tableau(r, {"1N", "12", "N2", "plus1.5", "moins1.5", "plus2.5", "moins2.5", "plus3.5",
                                     "moins3.5", "btts_oui", "btts_non"}), hide_index=True, width="stretch")
            st.markdown("**Scores exacts les plus probables** : " +
                        " · ".join(f"{s} ({100 * p:.1f} %)" for s, p in f["scores"]))
            a, b = st.columns(2)
            for col, fo, nom, (jours, europe) in ((a, r["forme"][0], m["domicile"], r["repos"][0]),
                                                  (b, r["forme"][1], m["exterieur"], r["repos"][1])):
                col.markdown(f"**{nom}**")
                if fo:
                    col.write(f"Forme (5 derniers) : {fo['suite']} · buts pour {fo['bp_moy']:.2f} / contre "
                              f"{fo['bc_moy']:.2f} par match (10 derniers, pondérés)")
                    col.write(f"xG / xGA : {fo['xg_moy']:.2f} / {fo['xga_moy']:.2f}" if "xg_moy" in fo
                              else "xG : non disponibles (API-Football requis)")
                col.write(f"Repos : {jours if jours is not None else '?'} jours" + (" (match européen)" if europe else ""))
            ab = r["absences"]
            st.markdown(f"**Absences importantes** ({ab['source'] or 'données indisponibles sans clé API-Football'})")
            for cote, nom in (("dom", m["domicile"]), ("ext", m["exterieur"])):
                if ab[cote]:
                    st.write(f"{nom} : " + ", ".join(f"{j['nom']}{' (incertain)' if j.get('incertain') else ''}"
                                                     for j in ab[cote]))
            st.markdown("**Groupe convoqué** : non fourni par les API gratuites. "
                        + ("**Composition officielle publiée** et prise en compte." if ab["composition"]
                           else "Composition officielle pas encore publiée (environ 1 h avant le match)."))
            if ab["composition"]:
                for eq, bloc in ab["composition"].items():
                    st.write(f"{eq} ({bloc['schema']}) : " + ", ".join(p["nom"] for p in bloc["titulaires"]))
            if r["h2h"] is not None and len(r["h2h"]):
                st.markdown("**Confrontations directes récentes**")
                st.dataframe(r["h2h"][["date", "domicile", "buts_dom", "buts_ext", "exterieur"]]
                             .assign(date=lambda x: x["date"].dt.strftime("%d/%m/%Y")), hide_index=True)

st.caption(f"Page calculée le {datetime.now():%d/%m/%Y à %H:%M}.")


# Recalcul automatique quand une composition officielle est attendue (matchs dans moins de 90 minutes).
@st.fragment(run_every=900)
def surveiller_compositions():
    if not af.disponible():
        return
    proches = [m for m in matchs if m.get("api_id") and timedelta(0) <= (
        pd.Timestamp(f"{m['date']} {m.get('heure') or '00:00'}", tz="UTC").to_pydatetime() - datetime.now(timezone.utc))
        <= timedelta(minutes=90)]
    if not proches:
        return
    c = cache.connexion()
    nouveau = False
    for m in proches:
        try:
            compo, _ = af.compositions(c, m["api_id"])
            nouveau = nouveau or bool(compo)
        except Exception:  # noqa: BLE001
            pass
    c.close()
    if nouveau:
        st.cache_resource.clear()
        st.rerun()


surveiller_compositions()

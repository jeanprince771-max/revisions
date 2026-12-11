"""Résultats et cotes de clôture historiques (football-data.co.uk, fichiers CSV gratuits),
plus le fichier des matchs à venir avec les cotes moyennes du marché."""
import io
import time

import pandas as pd
import requests

import config
from collecte import cache

URL_SAISON = "https://www.football-data.co.uk/mmz4281/{saison}/{code}.csv"
URL_A_VENIR = "https://www.football-data.co.uk/fixtures.csv"
ENTETE = {"User-Agent": "pronostics-foot (usage personnel)"}


def code_saison(annee_debut):
    """2025 -> '2526'."""
    return f"{annee_debut % 100:02d}{(annee_debut + 1) % 100:02d}"


def _f(v):
    try:
        x = float(v)
        return x if x > 1.0 else None
    except (TypeError, ValueError):
        return None


def _date(s):
    for fmt in ("%d/%m/%Y", "%d/%m/%y"):
        try:
            return pd.to_datetime(s, format=fmt).strftime("%Y-%m-%d")
        except (ValueError, TypeError):
            continue
    return None


def lire_csv(texte):
    return pd.read_csv(io.StringIO(texte), encoding_errors="ignore")


def telecharger(url):
    r = requests.get(url, headers=ENTETE, timeout=60)
    r.raise_for_status()
    return r.content.decode("utf-8-sig", errors="ignore")


def lignes_matchs(df, championnat, saison):
    """Convertit un CSV football-data.co.uk en lignes de la table `matchs`."""
    lignes = []
    for _, r in df.iterrows():
        if pd.isna(r.get("FTHG")) or pd.isna(r.get("HomeTeam")):
            continue
        d = _date(r.get("Date"))
        if not d:
            continue
        g = r.get
        lignes.append((
            championnat, saison, d, str(g("Time") or ""), str(g("HomeTeam")).strip(), str(g("AwayTeam")).strip(),
            int(g("FTHG")), int(g("FTAG")), _num(g("HST")), _num(g("AST")),
            _f(g("PSCH")) or _f(g("PSH")), _f(g("PSCD")) or _f(g("PSD")), _f(g("PSCA")) or _f(g("PSA")),
            _f(g("AvgCH")) or _f(g("AvgH")), _f(g("AvgCD")) or _f(g("AvgD")), _f(g("AvgCA")) or _f(g("AvgA")),
            _f(g("PC>2.5")) or _f(g("P>2.5")), _f(g("PC<2.5")) or _f(g("P<2.5")),
            _f(g("AvgC>2.5")) or _f(g("Avg>2.5")), _f(g("AvgC<2.5")) or _f(g("Avg<2.5")),
        ))
    return lignes


def _num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def mettre_a_jour_historique(saisons, con=None, forcer=False, journal=print):
    """Télécharge les saisons demandées (années de début, ex. [2023, 2024, 2025, 2026])."""
    proprio = con is None
    con = con or cache.connexion()
    total = 0
    try:
        for saison in saisons:
            cs = code_saison(saison)
            for cle_ch, ch in config.CHAMPIONNATS.items():
                cle = f"fdcouk:{cs}:{ch['fdcouk']}"
                # Saisons terminées : téléchargées une seule fois. Saison en cours : une fois par jour.
                ttl = config.TTL["historique"] if saison >= config.SAISON_EN_COURS else 10 ** 9
                if not forcer and cache.lire_cache(con, cle, ttl) is not None:
                    continue
                try:
                    texte = telecharger(URL_SAISON.format(saison=cs, code=ch["fdcouk"]))
                except requests.RequestException as e:
                    journal(f"  {ch['nom']} {cs} : téléchargement impossible ({e})")
                    continue
                lignes = lignes_matchs(lire_csv(texte), cle_ch, cs)
                con.executemany("INSERT OR REPLACE INTO matchs VALUES (" + ",".join("?" * 20) + ")", lignes)
                cache.ecrire_cache(con, cle, "fdcouk", {"n": len(lignes)})
                total += len(lignes)
                journal(f"  {ch['nom']} {cs} : {len(lignes)} matchs")
                time.sleep(1)
        cache.noter_maj(con, "historique", f"{total} matchs ajoutés ou mis à jour")
        con.commit()
    finally:
        if proprio:
            con.close()
    return total


def mettre_a_jour_a_venir(con=None, journal=print):
    """Matchs à venir des 5 championnats, avec les cotes moyennes (1N2 et plus/moins de 2,5 buts)."""
    proprio = con is None
    con = con or cache.connexion()
    try:
        texte = telecharger(URL_A_VENIR)
        df = lire_csv(texte)
        codes = {ch["fdcouk"]: k for k, ch in config.CHAMPIONNATS.items()}
        maintenant = time.time()
        lignes = []
        for _, r in df.iterrows():
            div = str(r.get("Div") or "").strip()
            if div not in codes:
                continue
            d = _date(r.get("Date"))
            if not d:
                continue
            g = r.get
            lignes.append((codes[div], d, str(g("Time") or ""), str(g("HomeTeam")).strip(), str(g("AwayTeam")).strip(),
                           _f(g("AvgH")), _f(g("AvgD")), _f(g("AvgA")), _f(g("Avg>2.5")), _f(g("Avg<2.5")),
                           "football-data.co.uk", maintenant))
        con.execute("DELETE FROM a_venir WHERE source='football-data.co.uk'")
        con.executemany("INSERT OR REPLACE INTO a_venir VALUES (?,?,?,?,?,?,?,?,?,?,?,?)", lignes)
        cache.noter_maj(con, "a_venir", f"{len(lignes)} matchs à venir")
        con.commit()
        journal(f"  Matchs à venir : {len(lignes)}")
        return len(lignes)
    finally:
        if proprio:
            con.close()


def charger_matchs(con, championnats=None):
    q = "SELECT * FROM matchs"
    if championnats:
        q += " WHERE championnat IN (%s)" % ",".join("?" * len(championnats))
    df = pd.read_sql_query(q, con, params=list(championnats or []))
    df["date"] = pd.to_datetime(df["date"])
    return df.sort_values("date").reset_index(drop=True)

"""Cache SQLite : réponses HTTP datées, compteur de quotas et tables de données."""
import json
import sqlite3
import time
from contextlib import contextmanager
from datetime import datetime, timezone

import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS http_cache (
    cle TEXT PRIMARY KEY, source TEXT, recupere_le REAL, contenu TEXT
);
CREATE TABLE IF NOT EXISTS quota (
    source TEXT, periode TEXT, utilise INTEGER, PRIMARY KEY (source, periode)
);
CREATE TABLE IF NOT EXISTS appels_minute (source TEXT, horodatage REAL);
CREATE TABLE IF NOT EXISTS matchs (
    championnat TEXT, saison TEXT, date TEXT, heure TEXT, domicile TEXT, exterieur TEXT,
    buts_dom INTEGER, buts_ext INTEGER,
    tirs_cadres_dom REAL, tirs_cadres_ext REAL,
    cote_ps_1 REAL, cote_ps_n REAL, cote_ps_2 REAL,
    cote_moy_1 REAL, cote_moy_n REAL, cote_moy_2 REAL,
    cote_ps_plus25 REAL, cote_ps_moins25 REAL, cote_moy_plus25 REAL, cote_moy_moins25 REAL,
    PRIMARY KEY (championnat, date, domicile, exterieur)
);
CREATE TABLE IF NOT EXISTS a_venir (
    championnat TEXT, date TEXT, heure TEXT, domicile TEXT, exterieur TEXT,
    cote_moy_1 REAL, cote_moy_n REAL, cote_moy_2 REAL, cote_moy_plus25 REAL, cote_moy_moins25 REAL,
    source TEXT, mis_a_jour REAL, PRIMARY KEY (championnat, date, domicile, exterieur)
);
CREATE TABLE IF NOT EXISTS xg_matchs (
    championnat TEXT, date TEXT, domicile TEXT, exterieur TEXT, xg_dom REAL, xg_ext REAL, source TEXT,
    PRIMARY KEY (championnat, date, domicile, exterieur)
);
CREATE TABLE IF NOT EXISTS maj (source TEXT PRIMARY KEY, horodatage REAL, detail TEXT);
"""


def connexion(chemin=None):
    con = sqlite3.connect(str(chemin or config.BASE_SQLITE), timeout=30)
    con.row_factory = sqlite3.Row
    con.executescript(SCHEMA)
    return con


@contextmanager
def base(chemin=None):
    con = connexion(chemin)
    try:
        yield con
        con.commit()
    finally:
        con.close()


# ---------- cache HTTP ----------
def lire_cache(con, cle, ttl):
    """Renvoie le contenu en cache s'il a moins de `ttl` secondes, sinon None."""
    r = con.execute("SELECT recupere_le, contenu FROM http_cache WHERE cle=?", (cle,)).fetchone()
    if r and (time.time() - r["recupere_le"]) < ttl:
        return json.loads(r["contenu"])
    return None


def lire_cache_perime(con, cle):
    """Renvoie le contenu en cache même périmé (utile quand le quota est épuisé)."""
    r = con.execute("SELECT recupere_le, contenu FROM http_cache WHERE cle=?", (cle,)).fetchone()
    return (json.loads(r["contenu"]), r["recupere_le"]) if r else (None, None)


def ecrire_cache(con, cle, source, contenu):
    con.execute("INSERT OR REPLACE INTO http_cache VALUES (?,?,?,?)",
                (cle, source, time.time(), json.dumps(contenu)))


# ---------- quotas ----------
def _periode(type_periode):
    now = datetime.now(timezone.utc)
    return now.strftime("%Y-%m-%d") if type_periode == "jour" else now.strftime("%Y-%m")


def quota_utilise(con, source, type_periode="jour"):
    r = con.execute("SELECT utilise FROM quota WHERE source=? AND periode=?",
                    (source, _periode(type_periode))).fetchone()
    return r["utilise"] if r else 0


def compter_appel(con, source, type_periode="jour", cout=1):
    p = _periode(type_periode)
    con.execute("INSERT INTO quota VALUES (?,?,?) ON CONFLICT(source,periode) "
                "DO UPDATE SET utilise=utilise+?", (source, p, cout, cout))
    con.execute("INSERT INTO appels_minute VALUES (?,?)", (source, time.time()))
    con.execute("DELETE FROM appels_minute WHERE horodatage < ?", (time.time() - 120,))
    con.commit()


def fixer_quota(con, source, utilise, type_periode="jour"):
    """Recale le compteur sur la valeur renvoyée par l'API (en-têtes de quota)."""
    con.execute("INSERT OR REPLACE INTO quota VALUES (?,?,?)", (source, _periode(type_periode), int(utilise)))
    con.commit()


def attendre_limite_minute(con, source, par_minute):
    """Bloque le temps nécessaire pour ne pas dépasser `par_minute` appels."""
    while True:
        n = con.execute("SELECT COUNT(*) AS n FROM appels_minute WHERE source=? AND horodatage>?",
                        (source, time.time() - 60)).fetchone()["n"]
        if n < par_minute:
            return
        time.sleep(3)


def noter_maj(con, source, detail=""):
    con.execute("INSERT OR REPLACE INTO maj VALUES (?,?,?)", (source, time.time(), detail))


def dernieres_maj(con):
    return {r["source"]: (r["horodatage"], r["detail"]) for r in con.execute("SELECT * FROM maj")}

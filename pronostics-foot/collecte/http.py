"""Appel HTTP commun : cache SQLite d'abord, quota ensuite, ancien cache en dernier recours."""
import requests

from collecte import cache


LECTURE_SEULE = False   # True pendant l'affichage : on lit le cache sans jamais consommer de quota


class QuotaEpuise(Exception):
    pass


class CleManquante(Exception):
    pass


def appeler(con, source, cle_cache, ttl, url, params=None, headers=None, quota_max=None,
            type_periode="jour", par_minute=None, cout=1, lire_quota=None):
    """Renvoie (contenu, horodatage, depuis_cache).

    - Si le cache a moins de `ttl` secondes : renvoie le cache, aucun appel.
    - Sinon, si le quota le permet : appelle l'API et met en cache.
    - Sinon : renvoie l'ancien cache s'il existe (périmé), ou lève QuotaEpuise.
    """
    import time
    if LECTURE_SEULE:
        ancien, quand = cache.lire_cache_perime(con, cle_cache)
        if ancien is None:
            raise QuotaEpuise("donnée absente du cache (lancez une mise à jour)")
        return ancien, quand, True
    frais = cache.lire_cache(con, cle_cache, ttl)
    if frais is not None:
        r = con.execute("SELECT recupere_le FROM http_cache WHERE cle=?", (cle_cache,)).fetchone()
        return frais, r["recupere_le"], True
    if quota_max is not None and cache.quota_utilise(con, source, type_periode) + cout > quota_max:
        ancien, quand = cache.lire_cache_perime(con, cle_cache)
        if ancien is not None:
            return ancien, quand, True
        raise QuotaEpuise(f"Quota {source} atteint pour la période en cours.")
    if par_minute:
        cache.attendre_limite_minute(con, source, par_minute)
    rep = requests.get(url, params=params, headers=headers, timeout=45)
    cache.compter_appel(con, source, type_periode, cout)
    if lire_quota:
        lire_quota(con, rep.headers)
    if rep.status_code == 429:
        ancien, quand = cache.lire_cache_perime(con, cle_cache)
        if ancien is not None:
            return ancien, quand, True
        raise QuotaEpuise(f"{source} : trop de requêtes (429).")
    rep.raise_for_status()
    contenu = rep.json()
    cache.ecrire_cache(con, cle_cache, source, contenu)
    con.commit()
    return contenu, time.time(), False

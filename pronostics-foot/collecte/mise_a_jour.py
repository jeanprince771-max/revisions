"""Orchestration des mises à jour, dans l'ordre des priorités, sans dépasser les quotas.

1. Historique + matchs à venir (football-data.co.uk, gratuit, sans clé)
2. Cotes de plusieurs bookmakers (The Odds API)
3. API-Football : calendrier, coupes d'Europe, blessures, joueurs, xG récents, entraîneurs, compositions
Chaque étape est indépendante : si une clé manque ou si un quota est atteint, on passe à la suivante."""
import time
from datetime import datetime, timedelta, timezone

import config
from collecte import api_football as af
from collecte import autres_sources as autres
from collecte import cache, historique
from collecte.http import CleManquante, QuotaEpuise


def _essayer(journal, nom, fonction, *args):
    try:
        return fonction(*args)
    except CleManquante as e:
        journal(f"⏭ {nom} : {e}")
    except QuotaEpuise as e:
        journal(f"⛔ {nom} : {e}")
    except af.AccesRefuse as e:
        journal(f"🚫 {nom} : accès refusé par l'API ({e})")
    except Exception as e:  # noqa: BLE001 - une source en panne ne doit pas bloquer les autres
        journal(f"⚠ {nom} : {type(e).__name__} {e}")
    return None


def tout_mettre_a_jour(journal=print, joueurs_max_equipes=12):
    con = cache.connexion()
    try:
        journal("1. Résultats et matchs à venir (football-data.co.uk)")
        _essayer(journal, "Historique", historique.mettre_a_jour_historique,
                 list(range(config.SAISON_EN_COURS - 5, config.SAISON_EN_COURS + 1)), con, False, journal)
        _essayer(journal, "Matchs à venir", historique.mettre_a_jour_a_venir, con, journal)

        journal("2. Cotes des bookmakers (The Odds API)")
        ok = False
        for ch in config.CHAMPIONNATS:
            r = _essayer(journal, f"Cotes {ch}", autres.cotes, con, ch)
            if r is not None:
                ok = True
                journal(f"   {config.CHAMPIONNATS[ch]['nom']} : {len(r[0])} matchs cotés")
        if ok:
            cache.noter_maj(con, "cotes", "The Odds API")

        if not af.disponible():
            journal("3. API-Football : clé absente, étape ignorée (absences, joueurs, compositions indisponibles)")
            return
        journal(f"3. API-Football (quota restant aujourd'hui : {af.quota_restant(con)})")
        depuis, jusqua = af.periode(0, 10)
        calendriers = {}
        for ch in config.CHAMPIONNATS:
            r = _essayer(journal, f"Calendrier {ch}", af.calendrier, con, ch, depuis, jusqua)
            if r:
                calendriers[ch] = r[0]
        _essayer(journal, "Coupes d'Europe", af.matchs_europe, con, *af.periode(10, 0))
        for ch in config.CHAMPIONNATS:
            _essayer(journal, f"Blessés et suspendus {ch}", af.blessures, con, ch)
        # Compositions : seulement pour les matchs qui commencent dans moins de 90 minutes.
        maintenant = datetime.now(timezone.utc)
        for ch, matchs in calendriers.items():
            for m in matchs:
                debut = datetime.fromisoformat(m["date"])
                if timedelta(0) <= debut - maintenant <= timedelta(minutes=90):
                    _essayer(journal, f"Composition {m['domicile']}-{m['exterieur']}", af.compositions, con, m["id"])
        # Joueurs : les équipes des prochains matchs, dans la limite du quota (cache de 6 jours).
        equipes = []
        for matchs in calendriers.values():
            for m in sorted(matchs, key=lambda x: x["date"]):
                equipes += [m["dom_id"], m["ext_id"]]
        vues = 0
        for eq in dict.fromkeys(equipes):
            if af.quota_restant(con) < 15 or vues >= joueurs_max_equipes:
                break
            if _essayer(journal, f"Joueurs équipe {eq}", af.joueurs_equipe, con, eq) is not None:
                vues += 1
            _essayer(journal, f"Entraîneur équipe {eq}", af.entraineur_actuel, con, eq)
        cache.noter_maj(con, "api_football", f"quota restant {af.quota_restant(con)}")
        journal(f"Terminé. Quota API-Football restant aujourd'hui : {af.quota_restant(con)}")
    finally:
        con.commit()
        con.close()


if __name__ == "__main__":
    t = time.time()
    tout_mettre_a_jour()
    print(f"({time.time() - t:.0f} s)")

import json
import time
from unittest import mock

import pytest

from collecte import cache, historique, noms
from collecte.http import QuotaEpuise, appeler


@pytest.fixture
def con(tmp_path):
    c = cache.connexion(tmp_path / "t.sqlite")
    yield c
    c.close()


def test_noms_alias_et_approximation():
    ref = ["Man United", "Man City", "Paris SG", "Ath Madrid", "M'gladbach", "Bayern Munich", "Inter", "Milan"]
    assert noms.vers_reference("Manchester United", ref) == "Man United"
    assert noms.vers_reference("Paris Saint Germain", ref) == "Paris SG"
    assert noms.vers_reference("Atlético Madrid", ref) == "Ath Madrid"
    assert noms.vers_reference("Borussia Mönchengladbach", ref) == "M'gladbach"
    assert noms.vers_reference("FC Bayern München", ref) == "Bayern Munich"
    assert noms.vers_reference("AC Milan", ref) == "Milan"
    assert noms.vers_reference("Équipe inconnue XYZ", ref) is None


def test_quota_et_cache(con):
    assert cache.quota_utilise(con, "x") == 0
    cache.compter_appel(con, "x")
    cache.compter_appel(con, "x", cout=2)
    assert cache.quota_utilise(con, "x") == 3
    cache.ecrire_cache(con, "k", "x", {"a": 1})
    assert cache.lire_cache(con, "k", 60) == {"a": 1}
    con.execute("UPDATE http_cache SET recupere_le=? WHERE cle='k'", (time.time() - 120,))
    assert cache.lire_cache(con, "k", 60) is None
    assert cache.lire_cache_perime(con, "k")[0] == {"a": 1}


def _rep(contenu, code=200):
    r = mock.Mock(status_code=code, headers={})
    r.json.return_value = contenu
    r.raise_for_status = mock.Mock()
    return r


def test_appel_utilise_le_cache_puis_respecte_le_quota(con):
    with mock.patch("collecte.http.requests.get", return_value=_rep({"ok": 1})) as g:
        c1, _, depuis_cache = appeler(con, "s", "cle1", 3600, "http://x", quota_max=1)
        assert c1 == {"ok": 1} and not depuis_cache
        c2, _, depuis_cache = appeler(con, "s", "cle1", 3600, "http://x", quota_max=1)
        assert depuis_cache and g.call_count == 1          # 2e appel servi par le cache
        with pytest.raises(QuotaEpuise):                    # quota atteint, rien en cache pour cle2
            appeler(con, "s", "cle2", 3600, "http://x", quota_max=1)
        con.execute("UPDATE http_cache SET recupere_le=0")  # cache périmé + quota atteint -> ancien cache
        c3, _, depuis_cache = appeler(con, "s", "cle1", 3600, "http://x", quota_max=1)
        assert c3 == {"ok": 1} and depuis_cache and g.call_count == 1


def test_lecture_csv_football_data():
    texte = ("Div,Date,Time,HomeTeam,AwayTeam,FTHG,FTAG,HST,AST,PSCH,PSCD,PSCA,AvgCH,AvgCD,AvgCA,PC>2.5,PC<2.5\n"
             "E0,15/08/2025,20:00,Liverpool,Bournemouth,4,2,10,3,1.29,6.55,9.75,1.29,6.02,8.68,1.4,3.0\n"
             "E0,16/08/2025,15:00,A,B,,,,,,,,,,,,\n")
    lignes = historique.lignes_matchs(historique.lire_csv(texte), "PL", "2526")
    assert len(lignes) == 1
    l = lignes[0]
    assert l[2] == "2025-08-15" and l[4] == "Liverpool" and l[6] == 4 and l[10] == 1.29 and l[16] == 1.4


def test_cles_absentes(monkeypatch, con):
    import config
    from collecte import api_football, autres_sources
    from collecte.http import CleManquante
    monkeypatch.setattr(config, "API_FOOTBALL_KEY", "")
    monkeypatch.setattr(config, "ODDS_API_KEY", "")
    with pytest.raises(CleManquante):
        api_football.calendrier(con, "PL", "2026-12-01", "2026-12-10")
    with pytest.raises(CleManquante):
        autres_sources.cotes(con, "PL")

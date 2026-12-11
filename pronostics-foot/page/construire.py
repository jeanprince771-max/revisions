"""Assemble page/pronostics.html à partir de page/modele.html et page/donnees.json."""
from pathlib import Path

ici = Path(__file__).resolve().parent
donnees = (ici / "donnees.json").read_text(encoding="utf-8").replace("<", "\\u003c")
page = (ici / "modele.html").read_text(encoding="utf-8").replace("__DONNEES__", donnees)
(ici / "pronostics.html").write_text(page, encoding="utf-8")
print("page/pronostics.html écrite")

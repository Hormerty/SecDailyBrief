"""Intégrité du pilote de sociétés cotées et de son évaluation sur les titres."""
import json
from pathlib import Path

from secdailybrief import engine, suggestions_stack

RACINE = Path(__file__).resolve().parents[1]


def _pilote():
    return json.loads((RACINE / "docs" / "pilote-societes-cotees.json").read_text(encoding="utf-8"))


def test_le_pilote_contient_50_societes_et_246_mots_cles_distincts():
    societes = _pilote()["societes"]
    mots = [mot for societe in societes for mot in societe["mots_cles"]]

    assert len(societes) == 50
    assert len({s["nom"] for s in societes}) == 50
    assert len(mots) == 246 == len({m.casefold() for m in mots})
    for societe in societes:
        assert societe["site"].startswith("https://")
        assert societe["ticker"] and societe["place"]
        assert len(societe["mots_cles"]) >= 2
        assert all(m == m.casefold() and m.isascii() for m in societe["mots_cles"])
        assert all(m == m.strip() and "  " not in m for m in societe["mots_cles"])
        assert not any(m in suggestions_stack._GENERIQUES for m in societe["mots_cles"])


def test_trois_candidats_sont_deja_dans_le_catalogue_produits():
    deja = {mot for mots in suggestions_stack.CATALOGUE.values() for mot in mots}
    trouves = {mot for societe in _pilote()["societes"] for mot in societe["mots_cles"]
               if mot in deja}

    assert trouves == {"cisco webex", "webex", "palo alto networks"}


def test_l_evaluation_mesuree_est_celle_qui_est_documentee():
    resultat = json.loads((RACINE / "docs" / "pilote-societes-cotees-resultats.json")
                          .read_text(encoding="utf-8"))
    nouveaux = [d for societe in resultat["resultats"]
                for d in societe["mots_cles"].values()
                if not d["deja_dans_catalogue"]]

    assert resultat["societes"] == 50
    assert resultat["corpus_titres_bruts"] == 6899
    assert resultat["mots_cles_distincts"] == 246
    assert resultat["deja_dans_catalogue"] == 3
    assert len(nouveaux) == 243
    assert sum(bool(d["titres"]) for d in nouveaux) == 23
    assert sum(d["titres"] for d in nouveaux) == 69
    assert sum(bool(s["nouveaux_hits"]) for s in resultat["resultats"]) == 16


def test_seuls_les_mots_cles_de_securite_touches_sont_promus_dans_le_catalogue():
    resultat = json.loads((RACINE / "docs" / "pilote-societes-cotees-resultats.json")
                          .read_text(encoding="utf-8"))
    attendus = {}
    for societe in resultat["resultats"]:
        mots = tuple(mot for mot, d in societe["mots_cles"].items()
                     if d["titres"] and not d["deja_dans_catalogue"]
                     and mot not in {"opentext", "tsmc"})
        if mots:
            attendus[societe["nom"]] = mots

    assert attendus == suggestions_stack.SOCIETES_COTEES_VALIDEES
    assert sum(len(mots) for mots in attendus.values()) == 21


def test_le_mot_cle_est_cherche_avec_les_frontieres_du_moteur():
    # Même expression que `_pattern` dans le moteur : `zia` ne prend pas « ziad ».
    motif = engine.module()._pattern(["zia"])
    assert motif.search("ZIA gateway")
    assert not motif.search("ziad")

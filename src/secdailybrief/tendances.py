"""La vue « tendances » : la série hebdomadaire du moteur épinglé, rendue localement.

Les chiffres ne sont pas redéfinis ici : `weekly_stats`, `trend_line` et `sources_line` du
moteur restent la seule définition de la tendance. La série quotidienne des sept jours
complets précédant aujourd'hui est lue dans la même table `articles` et avec le même seuil
de criticité que `weekly_stats` — c'est le même fenêtrage [J-7, aujourd'hui).
"""
from __future__ import annotations

import sqlite3
from datetime import date, timedelta
from pathlib import Path

JOURS = 7


def _bornes(jour: date) -> tuple[str, str]:
    """La fenêtre de `weekly_stats` : de J-7 (inclus) à aujourd'hui (exclu)."""
    return (jour - timedelta(days=JOURS)).isoformat(), jour.isoformat()


def serie(connexion: sqlite3.Connection, jour: date,
          seuil_critique: int) -> list[dict]:
    """Les sept jours de la fenêtre, avec volume et nombre de critiques par jour.

    Un jour sans article reste dans la liste (volume zéro) : la barre vide est une
    information, et la médiane du moteur compte de la même façon.
    """
    debut, fin = _bornes(jour)
    lignes = connexion.execute(
        "SELECT vu_le, COUNT(*), COALESCE(SUM(score >= ?), 0) FROM articles "
        "WHERE vu_le >= ? AND vu_le < ? GROUP BY vu_le",
        (seuil_critique, debut, fin)).fetchall()
    par_jour = {str(ligne[0]): (int(ligne[1]), int(ligne[2])) for ligne in lignes}
    sortie = []
    premier = jour - timedelta(days=JOURS)
    for indice in range(JOURS):
        cle = (premier + timedelta(days=indice)).isoformat()
        articles, critiques = par_jour.get(cle, (0, 0))
        sortie.append({"date": cle, "articles": articles, "critiques": critiques})
    return sortie


def charger(dossier: Path | str, aujourd_hui: date | None = None) -> dict | None:
    """Les données de la vue tendances, ou None si la base ou le moteur manque.

    Rend un dictionnaire : `jour`, `statistiques` (le retour brut de `weekly_stats`),
    `serie` (une entrée par jour), `tendance` (`trend_line`) et `sources`
    (`sources_line`).
    """
    base = Path(dossier)
    if not (base / "stats.db").is_file():
        return None
    from . import engine

    try:
        module = engine.module(base)
    except Exception:              # noqa: BLE001 - un moteur absent ne vaut pas une trace UI
        return None
    connexion = None
    try:
        connexion = sqlite3.connect(str(base / "stats.db"))
        jour = aujourd_hui or date.today()
        statistiques = module.weekly_stats(connexion, jour.isoformat())
        if not statistiques:
            return None
        return {
            "jour": jour.isoformat(),
            "statistiques": statistiques,
            "serie": serie(connexion, jour, module.CRITICAL_THRESHOLD),
            "tendance": module.trend_line(statistiques),
            "sources": module.sources_line(statistiques),
        }
    except (sqlite3.Error, OSError, ValueError, KeyError, TypeError):
        return None
    finally:
        if connexion is not None:
            connexion.close()

"""Historique des exécutions, borné et lisible.

Le journal dit tout, ligne par ligne, mais personne ne l'ouvre pour savoir si le rapport est
parti hier. Ce fichier garde une ligne par exécution — date, mode, statut, durée — et
n'enregistre rien d'autre : c'est un résumé, pas une seconde source de vérité.
"""
from __future__ import annotations

import contextlib
import json
import os
import time
from datetime import datetime, timedelta
from pathlib import Path

from . import paths

NOM = "historique.json"
#: Sept jours à neuf passages quotidiens (le rapport et huit alertes) font 63 entrées : la borne
#: précédente, 60, en tronquait une, donc la fenêtre de sept jours affichait six jours et demi.
MAX_ENTREES = 200
JOURS_AFFICHES = 7
#: Temps maximal d'attente du verrou d'écriture : au-delà, le verrou est considéré orphelin.
ATTENTE_VERROU = 2.0


@contextlib.contextmanager
def _verrou(destination: Path, attente: float = ATTENTE_VERROU):
    """Verrou d'écriture de l'historique, par création exclusive d'un fichier voisin.

    Le verrou d'instance protège déjà l'application, mais il est propre à une session : deux
    sessions du même compte, ou un binaire figé et un `python -m` lancés ensemble, pouvaient
    relire le même fichier et perdre une entrée. Le verrou orphelin — processus tué — est repris
    après `attente`, sinon une seule mort laisserait l'historique en écriture bloquée.
    """
    chemin_verrou = destination.with_suffix(".verrou")
    chemin_verrou.parent.mkdir(parents=True, exist_ok=True)
    limite = time.monotonic() + attente
    descripteur = None
    while descripteur is None:
        try:
            descripteur = os.open(chemin_verrou, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        except FileExistsError:
            if time.monotonic() >= limite:
                with contextlib.suppress(OSError):
                    chemin_verrou.unlink()      # orphelin : on le reprend
                continue
            time.sleep(0.02)
    try:
        os.write(descripteur, str(os.getpid()).encode("ascii"))
        yield
    finally:
        os.close(descripteur)
        with contextlib.suppress(OSError):
            chemin_verrou.unlink()


def chemin() -> Path:
    return paths.chemin_etat(NOM)


def charger() -> list[dict]:
    """Les entrées enregistrées, ou une liste vide si le fichier manque ou est abîmé."""
    try:
        donnees = json.loads(chemin().read_text(encoding="utf-8-sig"))
    except (OSError, json.JSONDecodeError):
        return []
    if not isinstance(donnees, list):
        return []
    return [entree for entree in donnees if isinstance(entree, dict)]


def enregistrer(statut: str, duree: float, mode: str,
                maintenant: datetime | None = None, origine: str = "") -> None:
    """Ajoute une exécution. Écriture atomique et relue sous verrou.

    Deux processus peuvent lancer une exécution dans la même seconde (le planificateur et
    l'interface, par exemple). Sans fusion, l'historique affichait alors deux lignes au même
    horodatage et de statuts opposés, ce qui était illisible. Une ligne identique est donc
    fusionnée avec la plus grave, et l'origine dit qui a lancé quoi.

    La lecture et l'écriture se font sous le verrou d'écriture : relire hors verrou faisait
    perdre une entrée quand deux écrivains se croisaient.
    """
    moment = maintenant or datetime.now()
    horodatage = moment.isoformat(timespec="seconds")
    entree = {"date": horodatage, "statut": statut, "duree": round(duree, 1), "mode": mode,
              "origine": origine}

    destination = chemin()
    destination.parent.mkdir(parents=True, exist_ok=True)
    with _verrou(destination):
        entrees = charger()
        precedente = entrees[-1] if entrees else None
        if (precedente and precedente.get("date") == horodatage
                and precedente.get("mode") == mode):
            # Même seconde, même mode : on garde le statut le plus grave et la durée la plus
            # longue.
            if statut != "ok" or not precedente.get("statut"):
                precedente["statut"] = statut
                precedente["duree"] = max(float(precedente.get("duree") or 0),
                                          round(duree, 1))
            if origine:
                precedente["origine"] = origine
        else:
            entrees.append(entree)
        entrees = entrees[-MAX_ENTREES:]

        provisoire = destination.with_suffix(".tmp")
        provisoire.write_text(json.dumps(entrees, indent=2, ensure_ascii=False),
                              encoding="utf-8")
        os.replace(provisoire, destination)


def recentes(jours: int = JOURS_AFFICHES, maintenant: datetime | None = None) -> list[dict]:
    """Les entrées des derniers jours, de la plus récente à la plus ancienne."""
    moment = maintenant or datetime.now()
    limite = moment - timedelta(days=jours)
    retenues: list[dict] = []
    for entree in charger():
        try:
            date = datetime.fromisoformat(str(entree["date"]))
        except (KeyError, TypeError, ValueError):
            continue
        if date >= limite:
            retenues.append(entree)
    return list(reversed(retenues))

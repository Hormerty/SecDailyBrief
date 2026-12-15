"""Noms des taches planifiees : un seul controle pour les deux planificateurs.

Le nom part dans une commande PowerShell sous Windows et dans des noms de fichiers
`nom.timer` / `nom.service` sous Linux. Un appelant qui passerait autre chose qu'un nom
court et simple pourrait injecter du code ou ecrire hors du dossier des unites.
"""
from __future__ import annotations

import re

NOM_VALIDE = re.compile(r"[A-Za-z0-9_-]{1,64}")


def verifier_nom(nom: str) -> None:
    """Refuse un nom qui ne correspond pas a `NOM_VALIDE`."""
    if not NOM_VALIDE.fullmatch(nom):
        raise ValueError(f"nom de tache inattendu : {nom!r}")

"""État lu au démarrage : réglages, secrets, périmètre, langue du système.

Ces fonctions ne touchent pas à Tk : elles préparent ce que l'interface affiche. Les garder
hors d'app.py permet de les tester sans fenêtre, et laisse à `app` son seul rôle de contrôleur.
"""
from __future__ import annotations

import binascii
import locale
import re
from pathlib import Path

from . import config as configuration
from . import engine, fuseau, logging_setup, paths, secrets


def domaines_contactes() -> list[str]:
    """Domaines réellement présents dans le moteur épinglé, lus depuis le fichier.

    Lire le source plutôt qu'importer le module : c'est instantané, et l'écran de
    consentement s'ouvre même si une dépendance du moteur manque.
    """
    source = engine.dossier() / "veille.py"
    if not source.exists():
        return []
    texte = source.read_text(encoding="utf-8", errors="replace")
    trouves = re.findall(r"https?://([^/\"'\s:]+)", texte)
    return sorted({domaine.lower() for domaine in trouves})

def langue_du_systeme() -> str | None:
    try:
        return locale.getlocale()[0]
    except (TypeError, ValueError):     # environnement sans locale configurée
        return None

def reglages_initiaux(dossier: Path) -> dict:
    """Réglages de départ : ceux du fichier, ou les défauts avec l'heure de cette machine.

    La détection ne s'applique qu'à une première exécution : une fois l'utilisateur passé par
    l'assistant, son choix de fuseau lui appartient et n'est jamais écrasé.
    """
    # Un config.json tronqué levait ValueError ici, donc avant que la fenêtre existe :
    # l'application ne s'ouvrait pas, et l'utilisateur n'avait aucun moyen de corriger depuis
    # l'interface. On repart des défauts, ce qui ramène l'assistant, et on dit pourquoi.
    try:
        reglages = configuration.charger(dossier)
    except ValueError as exc:
        logging_setup.journaliser(paths.chemin_journal()).warning(
            "Réglages illisibles, retour aux défauts : %s", exc)
        reglages = dict(configuration.DEFAUTS)
    if not configuration.chemin_config(dossier).exists():
        reglages["timezone"] = fuseau.zone_iana()
    return reglages

def jetons_surs(chemin: Path) -> dict[str, str]:
    """Les secrets relus, ou {} si le fichier est abime.

    Un fichier tronque, copie d'une autre machine ou ecrit par un autre compte leve dans
    secrets.charger : binascii.Error sur le base64, UnicodeDecodeError sur le clair, OSError
    quand DPAPI refuse. Non rattrape, cela fermait la porte de l'application.
    """
    try:
        return secrets.charger_jetons(chemin)
    except (ValueError, OSError, binascii.Error) as exc:
        logging_setup.journaliser(paths.chemin_journal()).warning(
            "Secret illisible, mot de passe a ressaisir : %s", exc)
        return {}

def perimetre_sur(dossier: Path) -> dict:
    """Le perimetre relu, ou {} s'il est abime : la page qui le controle le signalera."""
    try:
        return configuration.charger_perimetre(dossier)
    except ValueError as exc:
        logging_setup.journaliser(paths.chemin_journal()).warning(
            "Perimetre illisible : %s", exc)
        return {}

def journaliser_sans_lever(message: str, *arguments) -> None:
    """Journalise sans jamais lever.

    Appele depuis un `except` : si le journal lui-meme echoue (disque plein, dossier en lecture
    seule), la panne du journal ne doit pas remplacer l'erreur d'origine par la sienne.
    """
    try:
        logging_setup.journaliser(paths.chemin_journal()).warning(message, *arguments)
    except Exception:            # noqa: BLE001 - journaliser ne doit jamais lever
        pass

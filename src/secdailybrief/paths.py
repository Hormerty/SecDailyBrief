"""Où vivent les fichiers de l'application.

Deux modes, une seule règle : rien n'est écrit dans le dossier du programme, sauf si
l'utilisateur a explicitement choisi le mode portable (un fichier `portable.flag` posé à
côté de l'exécutable). Dans ce cas les données voyagent avec le programme, sur la clé USB
ou le disque, et non dans le profil Windows.

L'ordre de résolution est volontairement explicite, et l'environnement passe en premier :
c'est ce qui permet aux tests de travailler dans un dossier temporaire sans jamais toucher
au profil réel.
"""
from __future__ import annotations

import contextlib
import os
import stat
import sys
from pathlib import Path

from . import plateforme

NOM_APPLICATION = "SecDailyBrief"
VARIABLE_DONNEES = "SECDailyBrief_DATA"
MARQUEUR_PORTABLE = "portable.flag"
#: Deux noms que le moteur cree dans le dossier de travail et que la remise a zero doit
#: nommer explicitement : le marqueur anti-doublon des rapports et le verrou d'etat.
NOM_MARQUEUR_DERNIERE_VEILLE = "derniere_veille.json"
NOM_VERROU_MOTEUR = ".moteur.verrou"


def dossier_executable() -> Path:
    """Dossier de l'exécutable (PyInstaller) ou racine du dépôt en développement."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent.parent


def dossier_ressources() -> Path:
    """Dossier des ressources embarquées (icône, logo).

    Dans un binaire figé, elles sont décompressées hors du dossier de l'exécutable :
    `dossier_executable()` ne les voit pas.
    """
    if getattr(sys, "frozen", False):
        return Path(getattr(sys, "_MEIPASS", dossier_executable())) / "assets"
    return Path(__file__).resolve().parent.parent.parent / "assets"


def est_portable() -> bool:
    return (dossier_executable() / MARQUEUR_PORTABLE).exists()


def dossier_donnees() -> Path:
    """Dossier de travail : imposé par l'environnement, portable, ou celui du système."""
    impose = os.environ.get(VARIABLE_DONNEES)
    if impose:
        return Path(impose).expanduser()
    if est_portable():
        return dossier_executable() / "data"
    # Linux et macOS : XDG. Windows : le profil itinérant, comme historiquement.
    systeme = plateforme.dossier_donnees()
    if systeme is not None:
        return systeme
    appdata = os.environ.get("APPDATA")
    base = Path(appdata) if appdata else Path.home() / "AppData" / "Roaming"
    return base / NOM_APPLICATION


def _verifier_dossier_prive(dossier: Path) -> None:
    """Refuse un dossier qui n'appartient pas à ce compte, ou qui est un lien symbolique.

    Le dossier porte le secret, le journal et la configuration. `chmod` ne corrige pas un
    dossier appartenant à quelqu'un d'autre : il échoue, et l'ancienne version l'ignorait -
    un dossier 0777 d'un autre compte acceptait alors la configuration et le journal.
    Le mode, lui, reste corrigé au mieux : sur une clé USB formatée en FAT, `chmod` n'existe
    pas, et refuser le mode portable pour cette raison serait une régression.
    """
    if os.name != "posix":
        return
    try:
        info = dossier.lstat()
    except OSError as exc:
        raise OSError(f"dossier de données illisible : {dossier}") from exc
    if stat.S_ISLNK(info.st_mode):
        raise OSError(f"dossier de données symbolique : {dossier}")
    if info.st_uid != os.getuid():
        # Le cas se voit surtout sous WSL : /mnt/c appartient à root tant que l'option
        # `metadata` n'est pas posée. Nommer la cause évite de chercher un défaut de droits.
        raise OSError(
            f"dossier de données appartenant à un autre compte : {dossier} "
            "(sous WSL, /mnt/c appartient à root sans l'option metadata)")


def s_assurer_dossier(dossier: Path | None = None) -> Path:
    """Crée le dossier de données au besoin et vérifie qu'on peut y écrire.

    Le test d'écriture n'est pas décoratif : en mode portable lancé depuis un support en
    lecture seule, on veut un message clair tout de suite, pas une erreur au premier
    enregistrement de configuration.
    """
    dossier = dossier or dossier_donnees()
    dossier.mkdir(parents=True, exist_ok=True)
    _verifier_dossier_prive(dossier)
    # Le dossier porte le secret chiffre, le journal et la configuration : il n'a aucune
    # raison d'etre lisible par les autres comptes d'une machine Linux partagee. Sous
    # Windows, os.chmod ne change pas les ACL et ne fait rien de nuisible.
    if os.name == "posix":
        try:
            os.chmod(dossier, 0o700)
        except OSError:                 # noqa: BLE001 - mode best-effort, pas une panne
            pass
    sonde = dossier / ".ecriture"
    try:
        sonde.write_text("ok", encoding="utf-8")
    except OSError as exc:
        raise OSError(f"dossier de données non inscriptible : {dossier}") from exc
    finally:
        # Si la sonde ne peut pas etre supprimee (dossier en lecture seule), l'erreur du
        # `unlink` masquait le message soigne qui vient d'etre construit.
        with contextlib.suppress(OSError):
            sonde.unlink(missing_ok=True)
    return dossier


def chemin_config() -> Path:
    return dossier_donnees() / "config.json"


def chemin_secret() -> Path:
    return dossier_donnees() / "secret.dpapi"


def chemin_journal() -> Path:
    return dossier_donnees() / "journal.log"


def chemin_etat(nom: str) -> Path:
    """Fichiers d'état du moteur : seen.json, stats.db, caches…"""
    return dossier_donnees() / nom

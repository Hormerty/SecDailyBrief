"""Journal de l'application : horodaté, en UTF-8, avec rotation.

Le format est décidé ici et nulle part ailleurs : le moteur écrit ses propres messages
sans horodatage (ils sont préfixés par GitHub Actions en production), donc c'est le
lanceur qui date les lignes qu'il capture. Sans ça, le filtre par date du panneau
n'aurait rien sur quoi s'appuyer.
"""
from __future__ import annotations

import contextlib
import logging
import os
from logging.handlers import RotatingFileHandler
from pathlib import Path

FORMAT = "%(asctime)s %(levelname)-7s %(message)s"
DATE = "%Y-%m-%d %H:%M:%S"
TAILLE_MAX = 2 * 1024 * 1024   # 2 Mo
SAUVEGARDES = 5                # ~10 Mo d'historique, largement de quoi tenir un mois


def fermer() -> None:
    """Ferme les gestionnaires du journal et les détache du logger.

    Sous Windows, un fichier encore ouvert ne se supprime pas : sans cette fermeture,
    « supprimer toutes mes données » laissait le journal et ses cinq copies derrière lui.
    """
    logger = logging.getLogger("secdailybrief")
    for gestionnaire in list(logger.handlers):
        try:
            gestionnaire.close()
        except Exception:       # noqa: BLE001 - un gestionnaire déjà fermé n'est pas une erreur
            pass
    logger.handlers.clear()


def journaliser(chemin: Path, niveau: int = logging.INFO) -> logging.Logger:
    """Configure le journal applicatif et renvoie son logger.

    Sans effet de bord quand le fichier est déjà celui du gestionnaire en place : fermer puis
    rouvrir à chaque appel retirait les gestionnaires sous les pieds des autres fils - l'appel
    vient du panneau comme des fils de travail - et `logging` signalait alors
    « --- Logging error --- » en perdant la ligne.
    """
    chemin = Path(chemin)
    chemin.parent.mkdir(parents=True, exist_ok=True)
    # `RotatingFileHandler` suit un lien symbolique : un `journal.log` pointant vers un autre
    # fichier du compte y ferait ajouter des lignes de journal. Les écritures d'état, elles,
    # passent par `os.replace` et ne suivent pas les liens ; le journal est le seul point
    # faible, et c'est ici qu'il se ferme.
    if chemin.is_symlink():
        raise OSError(f"journal symbolique refuse : {chemin}")
    logger = logging.getLogger("secdailybrief")
    logger.setLevel(niveau)
    for gestionnaire in list(logger.handlers):
        if (isinstance(gestionnaire, RotatingFileHandler)
                and gestionnaire.stream is not None
                and Path(gestionnaire.baseFilename).resolve() == chemin.resolve()):
            return logger
    # clear() sans close() laissait un descripteur ouvert à chaque appel : le journal était
    # rouvert des dizaines de fois dans une session.
    fermer()
    gestionnaire = RotatingFileHandler(chemin, maxBytes=TAILLE_MAX,
                                       backupCount=SAUVEGARDES, encoding="utf-8")
    gestionnaire.setFormatter(logging.Formatter(FORMAT, DATE))
    logger.addHandler(gestionnaire)
    logger.propagate = False
    # Le journal peut nommer des chemins, des sources et des erreurs d'envoi : il reste
    # prive a l'utilisateur, comme le fichier de configuration.
    if os.name == "posix":
        with contextlib.suppress(OSError):
            os.chmod(chemin, 0o600)
    return logger

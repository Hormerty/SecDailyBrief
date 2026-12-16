"""Écriture atomique d'un fichier d'état : provisoire privé, vidé sur disque, renommé.

`config.json`, le magasin de secrets et l'historique écrivaient le même geste trois fois. Il vit
ici, avec la ceinture qui manquait sous Windows : quand la destination est ouverte par un autre
processus, `os.replace` lève `PermissionError` au lieu de remplacer, et le remplacement est
retenté quelques fois avant d'échouer. Un écrivain qui tient déjà le verrou n'en a pas besoin ;
celui qui ne le tient pas y gagne une entrée au lieu d'un échec.
"""
from __future__ import annotations

import contextlib
import os
import tempfile
import time
from pathlib import Path

#: Nombre de tentatives de remplacement avant d'abandonner.
TENTATIVES = 5
#: Pause entre deux tentatives, en secondes : le temps qu'un lecteur referme son fichier.
PAUSE = 0.05


def _remplacer(provisoire: str, destination: Path) -> None:
    """`os.replace`, avec une courte reprise quand la destination est ouverte ailleurs."""
    for tentative in range(TENTATIVES):
        try:
            os.replace(provisoire, destination)
            return
        except PermissionError:
            if tentative == TENTATIVES - 1:
                raise
            time.sleep(PAUSE)


def ecrire_atomique(destination: Path, donnees: str | bytes) -> None:
    """Écrit `donnees` dans `destination` d'un bloc, ou ne touche à rien.

    Le provisoire est créé par `mkstemp` - nom imprévisible, création exclusive, mode 0600 - puis
    vidé sur disque avant le renommage : une coupure laisse l'ancien fichier intact. Le provisoire
    ne survit pas à un échec, y compris une `UnicodeEncodeError`.
    """
    destination.parent.mkdir(parents=True, exist_ok=True)
    descripteur, provisoire = tempfile.mkstemp(
        dir=str(destination.parent), prefix=destination.name + ".", suffix=".tmp")
    try:
        if isinstance(donnees, bytes):
            with os.fdopen(descripteur, "wb") as fichier:
                descripteur = None
                fichier.write(donnees)
                fichier.flush()
                os.fsync(fichier.fileno())
        else:
            with os.fdopen(descripteur, "w", encoding="utf-8") as fichier:
                descripteur = None
                fichier.write(donnees)
                fichier.flush()
                os.fsync(fichier.fileno())
        _remplacer(provisoire, destination)
        if os.name == "posix":
            # A15-L2 : le `fsync` du provisoire ne rend pas durable le renommage lui-meme.
            # Sans cette synchronisation du dossier, une coupure juste apres `os.replace`
            # peut laisser l'ancien nom. Le moteur fait deja ce geste (`_write_json_atomic`).
            # Un systeme de fichiers qui refuse le fsync d'un dossier (CIFS, FUSE, 9p) ne
            # doit pas transformer un remplacement deja effectue en echec : le nom est a jour.
            with contextlib.suppress(OSError):
                dossier = os.open(destination.parent, os.O_RDONLY)
                try:
                    os.fsync(dossier)
                finally:
                    os.close(dossier)
    except BaseException:
        if descripteur is not None:
            os.close(descripteur)
        with contextlib.suppress(OSError):
            Path(provisoire).unlink()
        raise

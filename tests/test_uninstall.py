"""Le désinstalleur doit retirer aussi le secret du trousseau.

Sous Linux, le mot de passe peut vivre dans le trousseau du bureau et non dans un fichier :
supprimer les dossiers ne le retire pas. Ce test exécute le vrai script avec un faux
`secret-tool` et un faux `systemctl` en tête de `PATH`, dans un `HOME` temporaire, et vérifie
l'appel exact plutôt que la présence d'une phrase dans le fichier.

Le `rm -rf` que le script affiche n'est qu'imprimé ; les seules suppressions exécutées portent
sur le `HOME` temporaire, et le faux `systemctl` garantit qu'aucune unité réelle n'est touchée.
"""
from __future__ import annotations

import os
import stat
import subprocess
import sys
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parent.parent
SCRIPT = RACINE / "build" / "uninstall.sh"

LINUX_SEULEMENT = pytest.mark.skipif(sys.platform == "win32",
                                     reason="script bash : Linux seulement")


def _executable(chemin: Path, contenu: str) -> None:
    chemin.write_text(contenu, encoding="utf-8")
    chemin.chmod(chemin.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)


@LINUX_SEULEMENT
def test_le_desinstalleur_retire_l_entree_du_trousseau(tmp_path):
    """L'argument doit être celui que l'application a utilisé pour ranger le secret."""
    faux = tmp_path / "bin"
    faux.mkdir()
    appels = tmp_path / "appels.txt"

    _executable(faux / "secret-tool",
                '#! /bin/sh\necho "$*" >> "' + str(appels) + '"\n')
    _executable(faux / "systemctl", "#! /bin/sh\nexit 0\n")

    environnement = dict(os.environ)
    environnement["PATH"] = str(faux) + os.pathsep + environnement.get("PATH", "")
    environnement["HOME"] = str(tmp_path / "home")
    environnement["XDG_DATA_HOME"] = str(tmp_path / "data")
    environnement["XDG_CONFIG_HOME"] = str(tmp_path / "config")
    environnement["USER"] = "testeur"

    subprocess.run(["bash", str(SCRIPT)], env=environnement, check=False,
                   capture_output=True, timeout=60)

    lignes = appels.read_text(encoding="utf-8").splitlines() if appels.exists() else []
    assert lignes, "le trousseau doit être interrogé"
    arguments = lignes[0].split()
    assert arguments[0] == "clear"
    assert arguments[1:3] == ["service", "SecDailyBrief"]
    assert arguments[3:5] == ["account", "testeur"]

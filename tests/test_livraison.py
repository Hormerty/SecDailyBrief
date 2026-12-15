"""La livraison Linux ne doit pas porter le texte Windows.

L'archive 1.7.8 embarquait le README de Windows : %APPDATA%, un .exe, une tache planifiee.
Un utilisateur Linux y lisait des chemins qui n'existent pas chez lui. Ces tests gardent la
propriete qui compte : le modele Linux existe, il parle Linux, build.sh l'utilise, et la
montee de version suit les deux titres.
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parent.parent
BUILD = RACINE / "build"


def test_build_linux_utilise_le_modele_linux():
    script = (BUILD / "build.sh").read_text(encoding="utf-8")
    assert "build/README-linux.txt" in script
    assert "build/README.txt" not in script


def test_modele_linux_ne_parle_pas_windows():
    texte = (BUILD / "README-linux.txt").read_text(encoding="utf-8")
    assert "%APPDATA%" not in texte
    assert ".exe" not in texte
    assert "systemd" in texte
    assert "uninstall.sh" in texte


def _charger_bump_version():
    chemin = RACINE / "tools" / "bump_version.py"
    specification = importlib.util.spec_from_file_location("bump_version", chemin)
    module = importlib.util.module_from_spec(specification)
    specification.loader.exec_module(module)
    return module


def test_bump_version_suit_les_deux_readme(tmp_path, monkeypatch):
    module = _charger_bump_version()
    init = tmp_path / "__init__.py"
    init.write_text('__version__ = "1.7.8"\n', encoding="utf-8")
    pyproject = tmp_path / "pyproject.toml"
    pyproject.write_text('version = "1.7.8"\n', encoding="utf-8")
    version_txt = tmp_path / "version.txt"
    version_txt.write_text(
        "filevers=(1, 7, 8, 0)\n"
        "prodvers=(1, 7, 8, 0)\n"
        "StringStruct('FileVersion', '1.7.8.0')\n"
        "StringStruct('ProductVersion', '1.7.8.0')\n",
        encoding="utf-8",
    )
    windows = tmp_path / "README.txt"
    windows.write_text("SecDailyBrief 1.7.8\n===================\nWindows\n", encoding="utf-8")
    linux = tmp_path / "README-linux.txt"
    linux.write_text("SecDailyBrief 1.7.8\n===================\nLinux\n", encoding="utf-8")

    monkeypatch.setattr(module, "INIT", init)
    monkeypatch.setattr(module, "PYPROJECT", pyproject)
    monkeypatch.setattr(module, "VERSION_TXT", version_txt)
    monkeypatch.setattr(module, "README_TXT", windows)
    monkeypatch.setattr(module, "README_LINUX", linux)
    monkeypatch.setattr(module, "RACINE", tmp_path)

    module.appliquer("1.7.9")

    assert "SecDailyBrief 1.7.9" in windows.read_text(encoding="utf-8")
    assert "SecDailyBrief 1.7.9" in linux.read_text(encoding="utf-8")


def _arbre_temporaire(module, tmp_path):
    """Isole la montee de version : un test ne doit jamais ecrire la version du vrai depot."""
    init = tmp_path / "__init__.py"
    init.write_text('__version__ = "1.7.8"\n', encoding="utf-8")
    pyproject = tmp_path / "pyproject.toml"
    pyproject.write_text('version = "1.7.8"\n', encoding="utf-8")
    version_txt = tmp_path / "version.txt"
    version_txt.write_text(
        "filevers=(1, 7, 8, 0)\n"
        "prodvers=(1, 7, 8, 0)\n"
        "StringStruct('FileVersion', '1.7.8.0')\n"
        "StringStruct('ProductVersion', '1.7.8.0')\n",
        encoding="utf-8",
    )
    windows = tmp_path / "README.txt"
    windows.write_text("SecDailyBrief 1.7.8\n===================\nWindows\n", encoding="utf-8")
    linux = tmp_path / "README-linux.txt"
    linux.write_text("SecDailyBrief 1.7.8\n===================\nLinux\n", encoding="utf-8")

    module.INIT = init
    module.PYPROJECT = pyproject
    module.VERSION_TXT = version_txt
    module.README_TXT = windows
    module.README_LINUX = linux
    module.RACINE = tmp_path
    return init


def test_la_version_ne_monte_que_le_dernier_chiffre():
    """Regle du proprietaire, 28 novembre 2026 : jamais de cran mineur ni majeur."""
    module = _charger_bump_version()

    assert module.suivante("1.7.8") == "1.7.9"
    assert module.suivante("1.7.9") == "1.7.10"
    assert module.suivante("1.7.99") == "1.7.100"


@pytest.mark.parametrize("cran", ["minor", "major"])
def test_les_anciens_crans_sont_refuses(cran, tmp_path, monkeypatch):
    """Un appel a « minor » doit apprendre la regle, pas seulement echouer."""
    module = _charger_bump_version()
    _arbre_temporaire(module, tmp_path)
    monkeypatch.setattr(sys, "argv", ["bump_version.py", cran])

    with pytest.raises(SystemExit) as sortie:
        module.main()

    assert "dernier chiffre" in str(sortie.value)
    assert module.version_actuelle() == "1.7.8"      # rien n'a ete ecrit


def test_un_motif_en_double_refuse_la_montee(tmp_path):
    """Deux versions dans un fichier : en remplacer une seule laisserait l'autre."""
    module = _charger_bump_version()
    init = _arbre_temporaire(module, tmp_path)
    module.PYPROJECT.write_text(
        'version = "1.7.8"\nversion = "7.7.7"\n', encoding="utf-8")

    with pytest.raises(SystemExit) as sortie:
        module.appliquer("1.7.9")

    assert "correspondance" in str(sortie.value)
    assert "1.7.8" in init.read_text(encoding="utf-8")


def test_check_signale_un_ecart_sans_rien_ecrire(tmp_path, monkeypatch):
    module = _charger_bump_version()
    _arbre_temporaire(module, tmp_path)
    avant = module.PYPROJECT.read_text(encoding="utf-8")

    assert module.verifier() == []
    module.README_LINUX.write_text("SecDailyBrief 1.7.7\n===================\n",
                                   encoding="utf-8")
    soucis = module.verifier()

    assert soucis and "README-linux.txt" in soucis[0]
    assert module.PYPROJECT.read_text(encoding="utf-8") == avant

    monkeypatch.setattr(sys, "argv", ["bump_version.py", "--check"])
    assert module.main() == 1

def test_audit_sortie_distingue_base_absente_et_aucune_source(tmp_path, monkeypatch):
    """« aucune source morte » et « statistiques illisibles » ne doivent pas se confondre."""
    chemin = RACINE / "tools" / "audit_sortie.py"
    specification = importlib.util.spec_from_file_location("audit_sortie", chemin)
    module = importlib.util.module_from_spec(specification)
    specification.loader.exec_module(module)
    monkeypatch.setattr(module.paths, "chemin_etat", lambda nom: tmp_path / nom)

    with pytest.raises(FileNotFoundError):
        module.rendement()

"""La livraison Linux ne doit pas porter le texte Windows.

L'archive 1.7.8 embarquait le README de Windows : %APPDATA%, un .exe, une tache planifiee.
Un utilisateur Linux y lisait des chemins qui n'existent pas chez lui. Ces tests gardent la
propriete qui compte : le modele Linux existe, il parle Linux, build.sh l'utilise, et la
montee de version suit les deux titres.
"""
from __future__ import annotations

import importlib.util
from pathlib import Path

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

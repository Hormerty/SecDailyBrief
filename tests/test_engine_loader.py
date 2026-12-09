"""Le chargeur vérifié : lecture unique, restauration, refus d'un import préalable figé."""
from __future__ import annotations

import hashlib
import json
import sys
import types
from pathlib import Path

import pytest

from secdailybrief import engine


def _vendor(tmp_path, contenu: bytes, empreinte: str | None = None):
    (tmp_path / "veille.py").write_bytes(contenu)
    (tmp_path / "engine.json").write_text(json.dumps({
        "depot": "Hormerty/Sec_Daily_report-",
        "commit": "a" * 40,
        "sha256": empreinte or hashlib.sha256(contenu).hexdigest(),
        "octets": len(contenu),
    }), encoding="utf-8")
    return tmp_path


def test_une_empreinte_differente_est_refusee(tmp_path, monkeypatch):
    _vendor(tmp_path, b"print('autre chose')\n", empreinte="0" * 64)
    monkeypatch.setattr(engine, "_module", None)
    monkeypatch.setattr(engine, "dossier", lambda: tmp_path)

    with pytest.raises(RuntimeError, match="empreinte"):
        engine.module()


def test_le_module_precedent_est_restaure_si_l_execution_echoue(tmp_path, monkeypatch):
    _vendor(tmp_path, b"raise RuntimeError('boum')\n")
    monkeypatch.setattr(engine, "_module", None)
    monkeypatch.setattr(engine, "dossier", lambda: tmp_path)
    precedent = types.ModuleType("veille")
    monkeypatch.setitem(sys.modules, "veille", precedent)

    with pytest.raises(RuntimeError, match="boum"):
        engine.module()

    assert sys.modules["veille"] is precedent
    assert engine._module is None


def test_un_veille_deja_importe_est_refuse_en_fige(monkeypatch):
    """Le PYZ embarque une copie compilée : elle ne doit jamais être exécutée avant le contrôle."""
    monkeypatch.setattr(engine, "_module", None)
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setitem(sys.modules, "veille", object())

    with pytest.raises(RuntimeError, match="deja importe"):
        engine.module()


def test_le_chargeur_ne_lit_les_octets_qu_une_fois(tmp_path, monkeypatch):
    """Deux lectures (hacher puis compiler) rouvriraient la fenêtre que 1.8.24 a fermée."""
    _vendor(tmp_path, b"valeur = 1\n")
    monkeypatch.setattr(engine, "_module", None)
    monkeypatch.setattr(engine, "dossier", lambda: tmp_path)
    monkeypatch.setitem(sys.modules, "veille", None)
    lectures = []
    original = Path.read_bytes

    def compter(self):
        lectures.append(self)
        return original(self)

    monkeypatch.setattr(Path, "read_bytes", compter)

    module = engine.module()

    assert module.valeur == 1
    assert sum(1 for chemin in lectures if chemin.name == "veille.py") == 1


def test_une_empreinte_fausse_n_execute_pas(tmp_path, monkeypatch):
    """Vérifier sans exécuter : le code refusé ne doit produire aucun effet de bord."""
    marqueur = tmp_path / "execute.txt"
    source = f"from pathlib import Path\nPath({str(marqueur)!r}).write_text('oui')\n".encode()
    _vendor(tmp_path, source, empreinte="0" * 64)
    monkeypatch.setattr(engine, "_module", None)
    monkeypatch.setattr(engine, "dossier", lambda: tmp_path)

    with pytest.raises(RuntimeError, match="empreinte"):
        engine.module()

    assert not marqueur.exists()


def test_le_chemin_fige_legitime_charge_le_moteur(tmp_path, monkeypatch):
    """Le garde-fou ne doit pas refuser le premier chargement d'un binaire figé propre."""
    vendor = tmp_path / "vendor"
    vendor.mkdir()
    _vendor(vendor, b"valeur = 42\n")
    monkeypatch.setattr(engine, "_module", None)
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "_MEIPASS", str(tmp_path), raising=False)
    monkeypatch.setitem(sys.modules, "veille", None)

    module = engine.module()

    assert module.valeur == 42

"""Le verrou moteur s'écrit contre un SHA complet et, si fourni, une empreinte revue."""
from __future__ import annotations

import hashlib
import importlib.util
import json
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parent.parent


def _module():
    spec = importlib.util.spec_from_file_location(
        "fetch_engine", RACINE / "tools" / "fetch_engine.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _isole(monkeypatch, tmp_path):
    fe = _module()
    monkeypatch.setattr(fe, "RACINE", tmp_path)
    monkeypatch.setattr(fe, "VENDOR", tmp_path)
    monkeypatch.setattr(fe, "FICHIER", tmp_path / "veille.py")
    monkeypatch.setattr(fe, "VERROU", tmp_path / "engine.json")
    return fe


def test_un_sha_abrege_est_refuse(monkeypatch, tmp_path):
    fe = _isole(monkeypatch, tmp_path)

    assert fe.main(["--sha", "abc1234"]) == 2
    assert not (tmp_path / "veille.py").exists()


def test_un_sha_complet_est_ecrit_en_minuscules(monkeypatch, tmp_path):
    fe = _isole(monkeypatch, tmp_path)
    monkeypatch.setattr(fe, "telecharger", lambda sha: b"contenu")

    assert fe.main(["--sha", "A" * 40]) == 0
    verrou = json.loads((tmp_path / "engine.json").read_text(encoding="utf-8"))
    assert verrou["commit"] == "a" * 40


def test_une_empreinte_inattendue_n_ecrit_rien(monkeypatch, tmp_path):
    fe = _isole(monkeypatch, tmp_path)
    monkeypatch.setattr(fe, "telecharger", lambda sha: b"contenu")

    assert fe.main(["--sha", "a" * 40, "--expect", "b" * 64]) == 1
    assert not (tmp_path / "veille.py").exists()
    assert not (tmp_path / "engine.json").exists()


def test_une_empreinte_revue_est_acceptee(monkeypatch, tmp_path):
    fe = _isole(monkeypatch, tmp_path)
    monkeypatch.setattr(fe, "telecharger", lambda sha: b"contenu")
    attendu = hashlib.sha256(b"contenu").hexdigest()

    assert fe.main(["--sha", "a" * 40, "--expect", attendu]) == 0
    assert (tmp_path / "veille.py").read_bytes() == b"contenu"


def test_une_empreinte_vide_est_refusee(monkeypatch, tmp_path):
    """`--expect ""` ne doit pas valoir « pas de controle » : c'est le fail-open du shell."""
    fe = _isole(monkeypatch, tmp_path)
    monkeypatch.setattr(fe, "telecharger", lambda sha: b"contenu")

    assert fe.main(["--sha", "a" * 40, "--expect", ""]) == 2
    assert not (tmp_path / "veille.py").exists()


def test_une_empreinte_malformee_est_refusee(monkeypatch, tmp_path):
    fe = _isole(monkeypatch, tmp_path)
    monkeypatch.setattr(fe, "telecharger", lambda sha: b"contenu")

    assert fe.main(["--sha", "a" * 40, "--expect", "pas-un-sha"]) == 2
    assert not (tmp_path / "veille.py").exists()


def test_verify_refuse_une_empreinte(monkeypatch, tmp_path):
    """`--verify --expect` est une contradiction : la vérification n'écrit rien."""
    fe = _isole(monkeypatch, tmp_path)

    with pytest.raises(SystemExit) as sortie:
        fe.main(["--verify", "--expect", ""])

    assert sortie.value.code == 2

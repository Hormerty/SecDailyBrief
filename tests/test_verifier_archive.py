"""Le controle du rapport de diagnostic des archives publiees."""
from __future__ import annotations

import json
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE))

from tools import verifier_archive  # noqa: E402


def _rapport(statut_moteur="ok", statut_import="ok", detail="D:\\donnees (profil Windows)"):
    return {"version": "1.9.0", "verifications": [
        {"nom": "Moteur", "statut": statut_moteur, "detail": "commit abc, empreinte verifiee"},
        {"nom": "Moteur importable", "statut": statut_import, "detail": "7 produits"},
        {"nom": "Dossier de donnees", "statut": "ok", "detail": detail},
    ]}


def test_un_rapport_conforme_passe():
    assert verifier_archive.verifier(_rapport()) == []


def test_une_empreinte_bonne_mais_un_import_rate_est_refuse():
    """Le defaut livre en 1.8.30 : l'empreinte verifiee, feedparser absent."""
    reproches = verifier_archive.verifier(_rapport(statut_import="echec"))
    assert any("Moteur importable" in reproche for reproche in reproches)


def test_une_archive_portable_doit_demarrer_en_portable():
    reproches = verifier_archive.verifier(
        _rapport(detail="D:\\donnees (profil Windows)"), mode="portable")
    assert any("portable" in reproche for reproche in reproches)
    assert verifier_archive.verifier(
        _rapport(detail="D:\\donnees (portable)"), mode="portable") == []


def test_un_rapport_qui_n_est_pas_un_objet_est_refuse():
    """Un JSON valide de type liste ne doit pas lever : il doit etre reproche."""
    assert verifier_archive.verifier([{"nom": "Moteur", "statut": "ok"}]) == [
        "rapport qui n'est pas un objet JSON"]


def test_un_rapport_sans_verifications_est_refuse(tmp_path):
    chemin = tmp_path / "rapport.json"
    chemin.write_text(json.dumps({"version": "1.9.0"}), encoding="utf-8")
    assert verifier_archive.main(["verifier_archive.py", str(chemin)]) == 1


def test_un_rapport_illisible_sort_en_deux(tmp_path):
    chemin = tmp_path / "rapport.json"
    chemin.write_text("{ ceci n'est pas du json", encoding="utf-8")
    assert verifier_archive.main(["verifier_archive.py", str(chemin)]) == 2

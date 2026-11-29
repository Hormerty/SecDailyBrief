"""La porte de relecture : un tag sans confirmation valide ne se publie pas.

Les fonctions pures sont testées ici ; un cas d'intégration vérifie le passage par git (tag
sans annotation, refusé), parce que c'est cette branche-là que le workflow `release` exécute.
"""
from __future__ import annotations

import importlib.util
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent


def _module():
    chemin = RACINE / "tools" / "verifier_revue.py"
    specification = importlib.util.spec_from_file_location("verifier_revue", chemin)
    module = importlib.util.module_from_spec(specification)
    specification.loader.exec_module(module)
    return module


ANNOTATION = """SecDailyBrief 1.7.11

revue: aller
arbre: abc123
relu_le: 2026-11-29T10:30:00Z
relu_sur: def456
relu_par: agent externe
"""

COMMIT = datetime(2026, 11, 29, 10, 0, tzinfo=timezone.utc)


def test_une_annotation_complete_est_lue():
    champs = _module().lire_annotation(ANNOTATION)
    assert champs["arbre"] == "abc123"
    assert champs["revue"] == "aller"
    assert champs["relu_par"] == "agent externe"


def test_un_champ_manquant_refuse():
    texte = ANNOTATION.replace("relu_par: agent externe\n", "")
    soucis = _module().problemes(texte, "abc123", COMMIT)
    assert any("relu_par" in souci for souci in soucis)


def test_un_verdict_bloquant_refuse():
    texte = ANNOTATION.replace("revue: aller", "revue: bloquant")
    soucis = _module().problemes(texte, "abc123", COMMIT)
    assert any("non confirm" in souci for souci in soucis)


def test_un_arbre_different_refuse():
    soucis = _module().problemes(ANNOTATION, "autre-arbre", COMMIT)
    assert any("arbre" in souci for souci in soucis)


def test_une_relecture_anterieure_au_commit_refuse():
    """Une relecture faite avant le commit ne l'a pas vu : elle ne peut pas le confirmer."""
    soucis = _module().problemes(ANNOTATION, "abc123",
                                 datetime(2026, 11, 29, 13, 0, tzinfo=timezone.utc))
    assert any("précède" in souci for souci in soucis)


def test_une_annotation_valide_passe():
    maintenant = datetime(2026, 11, 29, 11, 0, tzinfo=timezone.utc)
    assert _module().problemes(ANNOTATION, "abc123", COMMIT, maintenant=maintenant) == []


def _depot(tmp_path: Path) -> Path:
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True, capture_output=True)
    subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=tmp_path,
                   check=True, capture_output=True)
    subprocess.run(["git", "config", "user.name", "Test"], cwd=tmp_path, check=True,
                   capture_output=True)
    (tmp_path / "fichier.txt").write_text("x", encoding="utf-8")
    subprocess.run(["git", "add", "fichier.txt"], cwd=tmp_path, check=True,
                   capture_output=True)
    subprocess.run(["git", "commit", "-qm", "un commit"], cwd=tmp_path, check=True,
                   capture_output=True)
    return tmp_path


def test_un_tag_sans_annotation_est_refuse(tmp_path):
    """C'est le cas réel : quelqu'un pousse `git tag` à la main, sans passer par le script."""
    depot = _depot(tmp_path)
    subprocess.run(["git", "tag", "-a", "v1.0.0", "-m", "pose a la main"], cwd=depot,
                   check=True, capture_output=True)

    soucis = _module().verifier("v1.0.0", depot)

    assert any("annotation" in souci for souci in soucis)


def _annoter(depot: Path, tag: str, *, verdict: str = "aller",
             relu_le: datetime | None = None, commit: str | None = None) -> None:
    commit = commit or subprocess.run(["git", "rev-parse", "HEAD"], cwd=depot, check=True,
                                      capture_output=True, text=True).stdout.strip()
    arbre = subprocess.run(["git", "rev-parse", f"{commit}^{{tree}}"], cwd=depot, check=True,
                           capture_output=True, text=True).stdout.strip()
    moment = relu_le or datetime.now(timezone.utc) + timedelta(seconds=60)
    message = "\n".join([
        "SecDailyBrief test",
        "",
        f"revue: {verdict}",
        f"arbre: {arbre}",
        f"relu_le: {moment.strftime('%Y-%m-%dT%H:%M:%SZ')}",
        f"relu_sur: {commit}",
        "relu_par: test",
    ])
    subprocess.run(["git", "tag", "-a", tag, "-m", message], cwd=depot, check=True,
                   capture_output=True)


def _sur_main(depot: Path) -> Path:
    subprocess.run(["git", "update-ref", "refs/remotes/origin/main", "HEAD"], cwd=depot,
                   check=True, capture_output=True)
    return depot


def test_une_annotation_valide_sur_main_passe(tmp_path):
    depot = _sur_main(_depot(tmp_path))
    _annoter(depot, "v1.0.0")

    assert _module().verifier("v1.0.0", depot) == []


def test_une_relecture_dans_le_futur_est_refusee(tmp_path):
    """Une horloge fausse ne doit pas fabriquer une relecture qui n'a pas eu lieu."""
    depot = _sur_main(_depot(tmp_path))
    _annoter(depot, "v1.0.0",
             relu_le=datetime.now(timezone.utc) + timedelta(days=1))

    soucis = _module().verifier("v1.0.0", depot)

    assert any("futur" in souci for souci in soucis)


def test_un_tag_hors_de_main_est_refuse(tmp_path):
    """Un tag posé sur une branche latérale ne doit pas pouvoir publier."""
    depot = _sur_main(_depot(tmp_path))
    subprocess.run(["git", "checkout", "-qb", "side"], cwd=depot, check=True,
                   capture_output=True)
    (depot / "autre.txt").write_text("y", encoding="utf-8")
    subprocess.run(["git", "add", "autre.txt"], cwd=depot, check=True, capture_output=True)
    subprocess.run(["git", "commit", "-qm", "sur une branche"], cwd=depot, check=True,
                   capture_output=True)
    _annoter(depot, "v1.0.1")

    soucis = _module().verifier("v1.0.1", depot)

    assert any("pas sur main" in souci for souci in soucis)


def test_un_tag_leger_est_refuse(tmp_path):
    """`git tag vX` sans `-a` ne porte aucune annotation : rien à lire, donc rien à publier."""
    depot = _sur_main(_depot(tmp_path))
    subprocess.run(["git", "tag", "v1.0.2"], cwd=depot, check=True, capture_output=True)

    soucis = _module().verifier("v1.0.2", depot)

    assert any("léger" in souci for souci in soucis)

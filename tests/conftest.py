"""Isolation des tests : aucun d'eux n'écrit dans le profil de l'utilisateur.

Sans ce garde-fou, un test qui traversait `main()` écrivait dans le vrai journal et dans le vrai
historique. Le symptôme était visible à l'écran : chaque exécution y apparaissait deux fois, une
fois « terminée » et une fois « en erreur » en 0,1 s, et le journal se remplissait de traces de
tests. Le défaut n'était pas dans l'application, il était dans l'absence de ce fichier.
"""
import pytest


def pytest_configure(config):
    config.addinivalue_line(
        "markers",
        "planificateur_reel: laisse les fonctions du planificateur intactes pour ce test")


@pytest.fixture(autouse=True)
def profil_isole(tmp_path, monkeypatch):
    """Chaque test travaille dans son propre dossier de données."""
    monkeypatch.setenv("SECDailyBrief_DATA", str(tmp_path / "profil"))


@pytest.fixture(autouse=True)
def planificateur_inerte(request, monkeypatch):
    """Aucun test n'installe, ne retire ni n'interroge une vraie tâche planifiée.

    `_terminer` appelle `_programmer` sur le chemin réel de l'assistant. Sans ce garde, une
    suite lancée sur un poste réécrivait les tâches « SecDailyBrief » et « SecDailyBrief-Alerte »
    avec l'interpréteur du venv et l'heure écrite dans le test : la machine qui exécute les
    tests cessait d'être celle de son propriétaire. Un test qui veut observer l'installation
    remplace lui-même `schedule.installer`, et c'est alors explicite.
    """
    from secdailybrief import schedule

    if request.node.get_closest_marker("planificateur_reel"):
        return
    monkeypatch.setattr(schedule, "installer", lambda *a, **k: None)
    monkeypatch.setattr(schedule, "supprimer", lambda *a, **k: None)
    monkeypatch.setattr(schedule, "existe", lambda *a, **k: False)

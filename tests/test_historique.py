"""Tests de l'historique : borné, tolérant aux fichiers abîmés, daté."""
from __future__ import annotations

import os
from datetime import datetime, timedelta

import pytest

from secdailybrief import historique, paths


@pytest.fixture
def isole_donnees(tmp_path, monkeypatch):
    """Les tests écrivent dans un dossier temporaire, jamais dans le profil réel."""
    monkeypatch.setenv(paths.VARIABLE_DONNEES, str(tmp_path))
    return tmp_path


def test_une_execution_est_enregistree(isole_donnees):
    historique.enregistrer("ok", 12.34, "run")

    entrees = historique.charger()

    assert len(entrees) == 1
    assert entrees[0]["statut"] == "ok"
    assert entrees[0]["duree"] == 12.3
    assert entrees[0]["mode"] == "run"


def test_l_historique_est_synchronise_avant_d_etre_renomme(isole_donnees, monkeypatch):
    """`write_text` + `replace` ne vidait pas le disque : une coupure tronquait l'historique."""
    ordre = []
    vrai_fsync, vrai_replace = os.fsync, os.replace

    def fsync_surveille(descripteur):
        ordre.append("fsync")
        return vrai_fsync(descripteur)

    def replace_surveille(source, destination):
        ordre.append("replace")
        return vrai_replace(source, destination)

    monkeypatch.setattr(os, "fsync", fsync_surveille)
    monkeypatch.setattr(os, "replace", replace_surveille)

    historique.enregistrer("ok", 1.0, "run")

    # A15-L2 : sous POSIX, le dossier est synchronise apres le remplacement.
    assert ordre[:2] == ["fsync", "replace"], ordre
    assert ordre[2:] in ([], ["fsync"]), ordre
    assert len(historique.charger()) == 1


def test_l_historique_est_borne(isole_donnees):
    # Des horodatages distincts : deux exécutions dans la même seconde sont désormais fusionnées,
    # parce qu'elles viennent du même lancement vu par deux processus.
    depart = datetime.now() - timedelta(days=3)
    for indice in range(historique.MAX_ENTREES + 10):
        historique.enregistrer("ok", indice, "run", maintenant=depart + timedelta(minutes=indice))

    assert len(historique.charger()) == historique.MAX_ENTREES


def test_les_entrees_recentes_excluent_les_anciennes(isole_donnees):
    maintenant = datetime.now()
    historique.enregistrer("ok", 1, "run", maintenant=maintenant - timedelta(days=10))
    historique.enregistrer("ok", 2, "run", maintenant=maintenant)

    recentes = historique.recentes(7, maintenant=maintenant)

    assert [entree["duree"] for entree in recentes] == [2]


def test_les_plus_recentes_viennent_en_premier(isole_donnees):
    maintenant = datetime.now()
    historique.enregistrer("ok", 1, "run", maintenant=maintenant - timedelta(days=1))
    historique.enregistrer("ok", 2, "run", maintenant=maintenant)

    assert [entree["duree"] for entree in historique.recentes(7, maintenant=maintenant)] \
        == [2, 1]


def test_un_fichier_abime_ne_leve_pas(isole_donnees):
    historique.chemin().write_text("{ceci n'est pas du json", encoding="utf-8")

    assert historique.charger() == []
    assert historique.recentes() == []


def test_une_entree_sans_date_est_ignoree(isole_donnees):
    historique.chemin().write_text('[{"statut": "ok"}]', encoding="utf-8")

    assert historique.charger() == [{"statut": "ok"}]
    assert historique.recentes() == []

# --- Historique attribuable, et certificats poses dans l'environnement ---------------------

def test_deux_executions_dans_la_meme_seconde_sont_fusionnees(isole_donnees):
    """Le planificateur et l'interface peuvent lancer la même exécution : une seule ligne."""
    moment = datetime.now()
    historique.enregistrer("ok", 0.1, "run", maintenant=moment, origine="interface")
    historique.enregistrer("erreur", 0.2, "run", maintenant=moment, origine="planificateur")

    entrees = historique.charger()

    assert len(entrees) == 1
    assert entrees[0]["statut"] == "erreur"      # le statut le plus grave l'emporte
    assert entrees[0]["duree"] == 0.2
    assert entrees[0]["origine"] == "planificateur"


def test_deux_modes_differents_ne_sont_pas_fusionnes(isole_donnees):
    moment = datetime.now()
    historique.enregistrer("ok", 1, "run", maintenant=moment)
    historique.enregistrer("ok", 1, "alerte", maintenant=moment)

    assert len(historique.charger()) == 2


def test_l_origine_est_conservee(isole_donnees):
    historique.enregistrer("ok", 1.5, "run", origine="interface")

    assert historique.charger()[-1]["origine"] == "interface"


def test_le_paquet_de_certificats_est_pose_dans_l_environnement(tmp_path):
    """Sans lui, une exécution mourait en 0,1 s sur « CA certificate bundle »."""
    from pathlib import Path

    from secdailybrief import runner

    env = runner.environnement({"email_user": "a@b.c", "timezone": "Europe/Brussels"},
                               "motdepasse", Path("."), {}, )

    assert env["REQUESTS_CA_BUNDLE"] == env["SSL_CERT_FILE"]
    assert env["REQUESTS_CA_BUNDLE"].endswith("cacert.pem")
    assert "WEBHOOKS" not in env

# --- A15, A20 : historique borné, en-têtes du message de test -------------------------

def test_l_historique_couvre_une_semaine_meme_avec_les_alertes(isole_donnees):
    """Neuf passages par jour (le rapport plus huit alertes) font 63 entrées : 60 en tronquait une."""
    from datetime import datetime, timedelta

    from secdailybrief import historique

    depart = datetime.now() - timedelta(days=7)
    for indice in range(7 * 9):
        historique.enregistrer("ok", 1.0, "run", maintenant=depart + timedelta(hours=indice))

    assert len(historique.charger()) == 63          # rien n'a été perdu
    assert historique.MAX_ENTREES >= 7 * 9


def test_enregistrer_attend_que_le_verrou_se_libere():
    """Relire hors verrou faisait perdre une entree quand deux ecrivains se croisaient.

    Le test tient le verrou du systeme, lance une ecriture dans un fil, et verifie qu'elle n'a
    pas encore eu lieu : c'est l'attente qui prouve le verrou, pas le contenu final.
    """
    import threading

    from secdailybrief import plateforme

    ecrit = {"fait": False}

    def ecrire():
        historique.enregistrer("ok", 1.0, "run")
        ecrit["fait"] = True

    with plateforme.verrou_fichier(historique.chemin().with_suffix(".verrou")):
        fil = threading.Thread(target=ecrire)
        fil.start()
        fil.join(timeout=0.2)
        assert not ecrit["fait"], "l'ecriture doit attendre le verrou"

    fil.join(timeout=10)
    assert ecrit["fait"]
    assert len(historique.charger()) == 1


def test_un_verrou_abandonne_ne_bloque_pas():
    """Un fichier de verrou laisse par un processus tue ne doit rien bloquer.

    C'est la difference avec un verrou par creation de fichier : le systeme libere le sien a la
    mort du processus, donc le fichier peut rester sans que personne ne l'ait pris.
    """
    verrou = historique.chemin().with_suffix(".verrou")
    verrou.parent.mkdir(parents=True, exist_ok=True)
    verrou.write_text("999999", encoding="ascii")

    historique.enregistrer("ok", 1.0, "run")

    assert len(historique.charger()) == 1


# --- Lecture sous verrou, et « illisible » n'est pas « vide » ------------------------------


def test_la_lecture_prend_le_verrou_de_l_historique(isole_donnees, monkeypatch):
    """Le panneau lisait sans verrou : sous Windows, `os.replace` le faisait échouer."""
    pris = []
    vrai = historique.plateforme.verrou_fichier

    def surveille(chemin):
        pris.append(str(chemin))
        return vrai(chemin)

    monkeypatch.setattr(historique.plateforme, "verrou_fichier", surveille)

    historique.charger()

    assert pris, "la lecture doit prendre le verrou"
    assert pris[0].endswith(".verrou")


def test_un_fichier_absent_rend_une_liste_vide(isole_donnees):
    assert historique.charger() == []


def test_un_fichier_illisible_leve_au_lieu_de_rendre_vide(isole_donnees):
    """Un dossier a la place du fichier : le panneau doit dire « illisible », pas « vide »."""
    chemin = historique.chemin()
    chemin.parent.mkdir(parents=True, exist_ok=True)
    chemin.mkdir()

    with pytest.raises(OSError):
        historique.charger()


def test_l_ecriture_ne_prend_pas_deux_fois_le_verrou(isole_donnees, monkeypatch):
    """`charger()` prend le verrou ; l'ecrivain, qui le tient deja, lit sans le reprendre."""
    appels = []
    vrai = historique.plateforme.verrou_fichier

    def surveille(chemin):
        appels.append(str(chemin))
        return vrai(chemin)

    monkeypatch.setattr(historique.plateforme, "verrou_fichier", surveille)

    historique.enregistrer("ok", 1.0, "run")

    assert len(appels) == 1, appels

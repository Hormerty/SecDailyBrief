"""Les constats de l'audit du 11 décembre 2026, chacun figé par le test qui le ferme.

Dix-neuf de ces tests échouent sur l'arbre d'avant le correctif ; les autres fixent une garde ou
une couverture qui manquait - c'est la règle du dépôt pour un point accepté d'un rapport
d'audit. Les constats refusés ne sont pas ici : ils sont dans la réponse au rapport et, pour
ce qui est durable, dans `docs/PROTECTION.md`.
"""
from __future__ import annotations

import hashlib
import io
import json
import logging
import os
import re
import stat
import sys
from pathlib import Path

import pytest

from secdailybrief import __main__ as point_entree
from secdailybrief import config, doctor, engine, logging_setup, paths, runner, schedule

RACINE = Path(__file__).resolve().parents[1]


def _vendor(tmp_path, contenu: bytes, **champs):
    (tmp_path / "veille.py").write_bytes(contenu)
    verrou = {
        "depot": "Hormerty/Sec_Daily_report-",
        "commit": "a" * 40,
        "sha256": hashlib.sha256(contenu).hexdigest(),
        "octets": len(contenu),
    }
    verrou.update(champs)
    (tmp_path / "engine.json").write_text(json.dumps(verrou), encoding="utf-8")
    return tmp_path


def test_un_verrou_avec_bom_est_lu(tmp_path, monkeypatch):
    """`engine.json` est le seul JSON lu en UTF-8 strict : un BOM bloquait le démarrage."""
    _vendor(tmp_path, b"x = 1\n")
    (tmp_path / "engine.json").write_text(
        "\ufeff" + (tmp_path / "engine.json").read_text(encoding="utf-8"), encoding="utf-8")
    monkeypatch.setattr(engine, "dossier", lambda: tmp_path)

    assert engine.verrou()["octets"] == 6


def test_un_commit_epingle_qui_n_est_pas_un_commit_est_refuse(tmp_path, monkeypatch):
    """Un commit abrégé ne peut pas être retéléchargé : il ne prouve aucune origine."""
    _vendor(tmp_path, b"x = 1\n", commit="abc1234")
    monkeypatch.setattr(engine, "dossier", lambda: tmp_path)

    with pytest.raises(RuntimeError, match="commit"):
        engine.verrou()


def test_une_taille_fausse_dans_le_verrou_est_signalee(tmp_path, monkeypatch):
    """Le diagnostic imprimait les octets du verrou au lieu de la taille réellement lue."""
    _vendor(tmp_path, b"x = 1\n", octets=999999)
    monkeypatch.setattr(engine, "dossier", lambda: tmp_path)

    assert "taille" in (engine.verifier() or "")
    assert doctor.verifier_moteur().statut == doctor.ECHEC


def _fetch_engine():
    import importlib.util

    specification = importlib.util.spec_from_file_location(
        "fetch_engine_audit", RACINE / "tools" / "fetch_engine.py")
    module = importlib.util.module_from_spec(specification)
    specification.loader.exec_module(module)
    return module


def _paire(tmp_path, contenu: bytes, amont: bytes, monkeypatch):
    (tmp_path / "veille.py").write_bytes(contenu)
    verrou = {
        "depot": "Hormerty/Sec_Daily_report-",
        "commit": "a" * 40,
        "sha256": hashlib.sha256(contenu).hexdigest(),
        "octets": len(contenu),
    }
    (tmp_path / "engine.json").write_text(json.dumps(verrou), encoding="utf-8")
    moteur = _fetch_engine()
    monkeypatch.setattr(moteur, "FICHIER", tmp_path / "veille.py")
    monkeypatch.setattr(moteur, "VERROU", tmp_path / "engine.json")
    monkeypatch.setattr(moteur, "RACINE", tmp_path)
    monkeypatch.setattr(moteur, "telecharger", lambda sha: amont)
    monkeypatch.setattr(moteur, "sur_main", lambda sha: True)
    return moteur


def test_une_paire_retouchee_ne_passe_que_sans_le_controle_reseau(tmp_path, monkeypatch):
    """Le verrou voisin ne prouve pas l'origine : seul l'amont la prouve.

    C'est le constat C-1 : `veille.py` et `engine.json` réécrits ensemble passent la
    vérification locale, et le contrôle réseau est la seule ancre extérieure.
    """
    origine = b"x = 1\n"
    moteur = _paire(tmp_path, origine + b"\n_retouche = True\n", origine, monkeypatch)

    assert moteur.verifier() == 0
    assert moteur.verifier(avec_reseau=True) == 1


def test_une_paire_conforme_passe_le_controle_reseau(tmp_path, monkeypatch):
    origine = b"x = 1\n"
    moteur = _paire(tmp_path, origine, origine, monkeypatch)

    assert moteur.verifier(avec_reseau=True) == 0


def test_un_reseau_muet_fait_echouer_le_controle_d_origine(tmp_path, monkeypatch):
    """Sans amont, la vérification ne dit rien de l'origine : elle échoue, elle ne suppose pas."""
    origine = b"x = 1\n"
    moteur = _paire(tmp_path, origine, origine, monkeypatch)

    def indisponible(sha):
        raise OSError("reseau absent")

    monkeypatch.setattr(moteur, "telecharger", indisponible)

    assert moteur.verifier(avec_reseau=True) == 1


def test_un_run_planifie_n_ouvre_jamais_de_boite(monkeypatch, tmp_path):
    """Une tâche planifiée n'a personne pour cliquer : elle doit sortir, pas attendre."""
    monkeypatch.setenv("SECDailyBrief_DATA", str(tmp_path))
    ouvertes = []
    monkeypatch.setattr(point_entree, "_signaler", lambda exc: ouvertes.append(exc))

    def casse(argv=None):
        raise OSError("disque plein")

    monkeypatch.setattr(point_entree, "_main", casse)

    code = point_entree.main(["--run", "--planifie"])

    assert code == 1
    assert not ouvertes, "aucune boîte modale ne doit s'ouvrir en mode planifié"


def test_une_erreur_dans_l_interface_est_encore_signalee(monkeypatch, tmp_path):
    """Le mode par défaut garde sa boîte : c'est le seul cas où quelqu'un peut la fermer."""
    monkeypatch.setenv("SECDailyBrief_DATA", str(tmp_path))
    ouvertes = []
    monkeypatch.setattr(point_entree, "_signaler", lambda exc: ouvertes.append(exc))
    monkeypatch.setattr(point_entree, "_main",
                        lambda argv=None: (_ for _ in ()).throw(OSError("boum")))

    assert point_entree.main([]) == 1
    assert ouvertes


def test_la_sortie_redirigee_est_forcee_en_utf8(monkeypatch):
    """Un chemin hors de la page de code locale rendait `--doctor` vide, code 1."""
    flux = io.TextIOWrapper(io.BytesIO(), encoding="cp1252", errors="strict")
    monkeypatch.setattr(sys, "stdout", flux)

    point_entree._forcer_utf8()
    print("données-\u30c7\u30fc\u30bf")
    flux.flush()

    assert "données-\u30c7\u30fc\u30bf".encode("utf-8") in flux.buffer.getvalue()


def test_le_rapport_du_diagnostic_ne_publie_pas_l_adresse(monkeypatch):
    """Le rapport se copie dans un ticket : l'adresse d'envoi n'y a rien à faire."""
    # Domaine réservé à la documentation : aucune adresse personnelle dans les tests.
    adresse = "analyste@exemple.invalid"
    monkeypatch.setattr(doctor.configuration, "valider", lambda reglages: [])
    verification = doctor.verifier_configuration(
        {"email_user": adresse, "recipient_email": adresse})

    masquee = f"{adresse[:2]}***@{adresse.partition('@')[2]}"
    assert verification.detail == f"{masquee} -> {masquee}"


def test_un_nom_de_tache_inattendu_est_refuse():
    """Le nom part dans une commande PowerShell : une apostrophe y ferait du code."""
    with pytest.raises(ValueError):
        schedule.prochaine_execution("SecDailyBrief'; calc '")


def _verrou_libre():
    """Le mutex de l'application ne se prête pas à la concurrence avec la suite.

    Ce cas partage `Local\\SecDailyBrief` avec l'application : sur une machine où elle tourne,
    il répondait « deja_en_cours » au lieu d'observer le refus du moteur - rouge pour une
    raison qui n'a rien à voir avec la garde testée. Les fixtures de `test_runner.py` et
    `test_app_smoke.py` remplacent déjà ce verrou ; celui-ci l'oubliait.
    """
    import contextlib

    @contextlib.contextmanager
    def verrou():
        yield True

    return verrou()


def test_un_moteur_refuse_entre_dans_l_historique(monkeypatch, tmp_path):
    """« Aucune exécution » alors que le programme vient de refuser de travailler."""
    vus = []
    monkeypatch.setattr(runner.historique, "enregistrer",
                        lambda *a, **k: vus.append(a[0]))
    monkeypatch.setattr(runner.engine, "verifier", lambda: "empreinte differente")
    monkeypatch.setattr(runner.lock, "instance_unique", _verrou_libre)

    resultat = runner.executer({}, "", logging.getLogger("test"), mode="run",
                               dossier=tmp_path, preflight=False)

    assert resultat.statut == "moteur"
    assert vus == ["moteur"]


def test_un_ps1_sans_bom_ne_porte_que_de_l_ascii():
    """PowerShell 5.1 lit un script sans BOM comme de l'ANSI : un accent y devient invalide."""
    for fichier in sorted((RACINE / "build").glob("*.ps1")):
        brut = fichier.read_bytes()
        if brut.startswith(b"\xef\xbb\xbf"):
            continue
        try:
            brut.decode("ascii")
        except UnicodeDecodeError as exc:
            pytest.fail(f"{fichier.name} : sans BOM et non ASCII ({exc})")


def test_les_renvois_de_tests_des_documents_existent():
    """Un test renommé casse la promesse d'un document sans rien faire échouer."""
    motif = re.compile(r"tests/(test_[A-Za-z0-9_]+\.py)::([A-Za-z0-9_]+)")
    documents = [RACINE / "README.md", *sorted((RACINE / "docs").glob("*.md"))]
    manquants = []
    for document in documents:
        for fichier, nom in motif.findall(document.read_text(encoding="utf-8")):
            source = RACINE / "tests" / fichier
            if not source.exists() or not re.search(
                    rf"^def {nom}\(", source.read_text(encoding="utf-8"), re.MULTILINE):
                manquants.append(f"{document.name}: {fichier}::{nom}")
    assert not manquants, "\n".join(manquants)


def test_les_deux_validations_d_hote_s_accorder():
    """`config._hote_valide` est la copie de `veille._hote_valide` : elles doivent dire pareil."""
    veille = engine.module()
    hotes = ["", "localhost", "example.com", "a_b.com", "exa mple.com", "1.2.3.4",
             "::1", "fe80::1%eth0", "a" * 64 + ".com", "xn--bcher-kva.example",
             "exemple.", "-a.com", "a..b"]
    for hote in hotes:
        assert config._hote_valide(hote) == veille._hote_valide(hote), hote

def test_le_moteur_reessaie_les_codes_de_transport():
    """M-5 : `Retry` est du comportement, et aucun test ne le couvrait."""
    veille = engine.module()
    session = veille.create_session()
    try:
        for schema in ("https://", "http://"):
            adapter = session.get_adapter(schema + "example.com")
            assert adapter.max_retries.total == 3
            assert {429, 503} <= set(adapter.max_retries.status_forcelist)
            assert adapter.max_retries.respect_retry_after_header is False
    finally:
        session.close()


def test_un_429_ne_declenche_pas_le_second_agent():
    """Un 429 est un refus de debit, pas un echec de lecture : le second agent n'y a rien a faire."""
    assert 429 in engine.module()._PAS_DE_REPLI


def test_un_flux_annonce_trop_gros_est_refuse_avant_lecture():
    """M-5 : les plafonds memoire n'etaient exerces par aucun test."""
    class Reponse:
        def __init__(self):
            self.headers = {"Content-Length": "999999999"}

        def iter_content(self, chunk_size=0):
            raise AssertionError("le corps ne doit pas etre lu")

    with pytest.raises(ValueError, match="trop volumineuse"):
        engine.module().lire_borne(Reponse(), plafond=1000)


def test_un_flux_qui_depasse_le_plafond_est_refuse_en_cours_de_lecture():
    class Reponse:
        def __init__(self):
            self.headers = {}

        def iter_content(self, chunk_size=0):
            for _ in range(3):
                yield b"x" * 600

    with pytest.raises(ValueError, match="trop volumineuse"):
        engine.module().lire_borne(Reponse(), plafond=1000)
def test_un_dossier_posix_d_un_autre_compte_est_refuse(tmp_path, monkeypatch):
    """M-3 : un dossier 0777 d'un autre compte acceptait la configuration et le journal."""
    monkeypatch.setattr(paths.os, "name", "posix")
    monkeypatch.setattr(paths.os, "getuid", lambda: 1000, raising=False)

    class Info:
        st_mode = stat.S_IFDIR | 0o700
        st_uid = 0

    monkeypatch.setattr(Path, "lstat", lambda self: Info())

    with pytest.raises(OSError, match="autre compte"):
        paths.s_assurer_dossier(tmp_path)


def test_un_dossier_posix_symbolique_est_refuse(tmp_path, monkeypatch):
    monkeypatch.setattr(paths.os, "name", "posix")
    monkeypatch.setattr(paths.os, "getuid", lambda: 1000, raising=False)

    class Info:
        st_mode = stat.S_IFLNK | 0o777
        st_uid = 1000

    monkeypatch.setattr(Path, "lstat", lambda self: Info())

    with pytest.raises(OSError, match="symbolique"):
        paths.s_assurer_dossier(tmp_path)


def test_un_journal_symbolique_est_refuse(tmp_path, monkeypatch):
    monkeypatch.setattr(Path, "is_symlink", lambda self: True)

    with pytest.raises(OSError, match="symbolique"):
        logging_setup.journaliser(tmp_path / "journal.log")


def test_config_file_est_rendu_a_son_etat_apres_chargement(tmp_path, monkeypatch):
    """o-3 : un chargement avec dossier ne doit pas laisser son chemin aux appels suivants."""
    _vendor(tmp_path, b"VALEUR = 1\n")
    monkeypatch.setattr(engine, "dossier", lambda: tmp_path)
    monkeypatch.setattr(engine, "_module", None)
    monkeypatch.setenv("CONFIG_FILE", "avant.json")
    precedent = sys.modules.pop("veille", None)
    try:
        engine.module(tmp_path)
        assert os.environ["CONFIG_FILE"] == "avant.json"
    finally:
        engine._module = None
        sys.modules.pop("veille", None)
        if precedent is not None:
            sys.modules["veille"] = precedent


def test_le_verrou_versionne_est_en_lf():
    assert b"\r\n" not in (RACINE / "vendor" / "engine.json").read_bytes()
def test_le_point_d_entree_force_utf8_avant_de_parser(monkeypatch):
    """Le forcage doit etre branche dans `_main`, pas seulement exister."""
    appels = []
    monkeypatch.setattr(point_entree, "_forcer_utf8", lambda: appels.append(1))
    monkeypatch.setattr(point_entree, "_verifier_tube", lambda: 0)

    assert point_entree._main(["--verifier-tube"]) == 0
    assert appels == [1]


def test_le_verrou_est_ecrit_en_lf(tmp_path, monkeypatch):
    """o-2 : `write_text` traduisait `\\n` en `\\r\\n` sous Windows, selon le poste."""
    moteur = _fetch_engine()
    monkeypatch.setattr(moteur, "VENDOR", tmp_path)
    monkeypatch.setattr(moteur, "FICHIER", tmp_path / "veille.py")
    monkeypatch.setattr(moteur, "VERROU", tmp_path / "engine.json")

    moteur.enregistrer("a" * 40, b"x = 1\n")

    assert b"\r\n" not in (tmp_path / "engine.json").read_bytes()

def test_un_verrou_non_utf8_est_une_erreur_lisible(tmp_path, monkeypatch):
    """Un engine.json binaire faisait remonter UnicodeDecodeError jusqu'a la fenetre A propos."""
    (tmp_path / "engine.json").write_bytes(b"\xff\xfe\x00verrou")
    monkeypatch.setattr(engine, "dossier", lambda: tmp_path)

    with pytest.raises(RuntimeError, match="verrou illisible"):
        engine.verrou()

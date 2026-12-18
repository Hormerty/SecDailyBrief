"""Régressions de l'audit sécurité du 18 décembre 2026.

Chaque test vise le comportement public fautif, pas l'implémentation proposée par le rapport.
Les tests moteur du titre multiligne vivent dans le dépôt du moteur.
"""
from __future__ import annotations

import base64
import json
import logging
import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

from secdailybrief import (
    __main__ as point_entree,
    config as configuration,
    doctor,
    editions,
    exposition,
    logging_setup,
    paths,
    pdf_rapport,
    runner,
    secrets,
    synthese,
)


BASE = dict(configuration.DEFAUTS, email_user="bot@example.org",
            recipient_email="default@example.org", consentement=True)


def _profils(dossier: Path, profils: dict) -> None:
    (dossier / "editions.json").write_text(json.dumps(profils), encoding="utf-8")


def _script_etat(tmp_path: Path) -> Path:
    """Imprime le cwd, le périmètre lu et l'état copié : de quoi vérifier le vrai lanceur."""
    script = tmp_path / "etat.py"
    script.write_text(
        "import json, os\n"
        "from pathlib import Path\n"
        "p = Path('perimetre.json')\n"
        "s = Path('seen.json')\n"
        "print(json.dumps({'cwd': os.getcwd(), "
        "'perimetre': json.loads(p.read_text(encoding='utf-8')) if p.exists() else None, "
        "'seen': s.read_text(encoding='utf-8') if s.exists() else None}))\n",
        encoding="utf-8")
    return script


def test_doctor_survit_a_une_configuration_illisible_et_garde_les_autres_sondes(tmp_path):
    (tmp_path / "config.json").write_text("{broken", encoding="utf-8")

    verifications = doctor.collecter(
        dossier=tmp_path, jetons={}, tester_reseau=lambda: True,
        tester_smtp=lambda config, mot: None, tache_existe=lambda: True,
        prochaine=lambda: "2026-12-18T12:00:00")

    configuration_verifiee = next(v for v in verifications if v.nom == "Configuration")
    assert configuration_verifiee.statut == doctor.ECHEC
    assert "illisible" in configuration_verifiee.detail
    noms = {v.nom for v in verifications}
    assert {"Moteur", "Moteur importable", "Dossier de donnees", "Reseau",
            "SMTP", "Planificateur"} <= noms


def test_doctor_json_emet_un_json_valide_malgre_une_configuration_illisible(
        tmp_path, monkeypatch, capsys):
    dossier = paths.dossier_donnees()
    dossier.mkdir(parents=True, exist_ok=True)
    (dossier / "config.json").write_text("{broken", encoding="utf-8")

    def sain(nom):
        return lambda *a, **k: doctor.Verification(nom, doctor.OK, "sonde de test")

    for nom, fonction in (
            ("Reseau", "verifier_reseau"),
            ("SMTP", "verifier_smtp"),
            ("Planificateur", "verifier_planificateur")):
        monkeypatch.setattr(doctor, fonction, sain(nom))
    monkeypatch.setattr(doctor, "verifier_session_linux", sain("Session systemd"))

    code = doctor.executer(en_json=True)
    sortie = capsys.readouterr()

    assert code == 1
    rapport = json.loads(sortie.out)
    assert rapport["resume"]["total"] == len(rapport["verifications"])
    configuration_verifiee = next(
        v for v in rapport["verifications"] if v["nom"] == "Configuration")
    assert configuration_verifiee["statut"] == doctor.ECHEC
    assert "illisible" in configuration_verifiee["detail"]
    assert "Configuration" in json.dumps(rapport)


def test_doctor_lit_le_perimetre_et_le_secret_du_dossier_demande(
        tmp_path, monkeypatch):
    global_dossier = tmp_path / "profil-global"
    monkeypatch.setenv(paths.VARIABLE_DONNEES, str(global_dossier))
    custom = tmp_path / "dossier-custom"
    custom.mkdir()
    (custom / "perimetre.json").write_text(
        json.dumps({"stack": {"Alpha": ["alpha"], "Beta": ["beta"]}}), encoding="utf-8")
    (custom / "secret.dpapi").write_bytes(base64.b64encode(b"secret-service"))
    appels_secret: list[Path] = []

    def charger_secret(chemin):
        appels_secret.append(Path(chemin))
        return {"smtp_password": "mot-de-passe-de-test"}

    monkeypatch.setattr(doctor.secrets, "charger_jetons", charger_secret)
    monkeypatch.setattr(doctor.sys, "platform", "linux")
    monkeypatch.setattr(doctor, "verifier_session_linux",
                        lambda: doctor.Verification("Session systemd", doctor.OK, "test"))
    module = doctor.engine.module()
    produits, regex = dict(module.STACK_PRODUCTS), dict(module.RE_STACK)
    try:
        verifications = doctor.collecter(
            dossier=custom, reglages=dict(configuration.DEFAUTS), jetons=None,
            tester_reseau=lambda: True, tester_smtp=lambda config, mot: None,
            tache_existe=lambda: True, prochaine=lambda: "2026-12-18T12:00:00")
        importable = next(v for v in verifications if v.nom == "Moteur importable")
        secret = next(v for v in verifications if v.nom == "Mot de passe")
        assert "9 produits" in importable.detail
        assert "trousseau" in secret.detail
        assert appels_secret == [custom / "secret.dpapi"]
        assert not global_dossier.exists()
    finally:
        module.STACK_PRODUCTS.clear()
        module.STACK_PRODUCTS.update(produits)
        module.RE_STACK.clear()
        module.RE_STACK.update(regex)
        module.CONFIG_FILE = "config.json"


def test_exposition_est_un_mode_sans_interface():
    assert "--exposition" in point_entree.MODES_SANS_INTERFACE
    assert point_entree._sans_personne_devant_l_ecran(["--exposition"]) is True


def test_les_erreurs_de_validation_cli_sont_ecrites_sur_stderr(tmp_path, capsys):
    dossier = paths.s_assurer_dossier()
    (dossier / "config.json").write_text("{broken", encoding="utf-8")

    assert point_entree._executer("preview") == 2
    assert "Reglages illisibles" in capsys.readouterr().err


def test_une_edition_inconnue_est_dite_sur_stderr(tmp_path, capsys):
    configuration.enregistrer(paths.s_assurer_dossier(), BASE)

    assert point_entree._executer("preview", edition="inconnue") == 2
    assert "profil absent" in capsys.readouterr().err


def test_une_configuration_incomplete_est_dite_sur_stderr(tmp_path, capsys):
    configuration.enregistrer(paths.s_assurer_dossier(),
                              dict(BASE, timezone="Mars/Olympus"))

    assert point_entree._executer("preview") == 2
    assert "Configuration incomplete" in capsys.readouterr().err


def test_un_magasin_de_secrets_illisible_est_dit_sur_stderr(
        tmp_path, monkeypatch, capsys):
    configuration.enregistrer(paths.s_assurer_dossier(), BASE)
    monkeypatch.setattr(point_entree.secrets, "charger_jetons",
                        lambda _chemin: (_ for _ in ()).throw(ValueError("magasin abime")))

    assert point_entree._executer("preview") == 2
    assert "Magasin de secrets illisible" in capsys.readouterr().err


def test_un_mot_de_passe_absent_est_dit_sur_stderr(tmp_path, monkeypatch, capsys):
    configuration.enregistrer(paths.s_assurer_dossier(), BASE)
    monkeypatch.setattr(point_entree.secrets, "charger_jetons", lambda _chemin: {})

    assert point_entree._executer("run") == 2
    assert "Aucun mot de passe enregistre" in capsys.readouterr().err


def test_preparer_ne_cree_plus_de_fichier_avant_le_verrou(tmp_path):
    _profils(tmp_path, {"direction": {
        "titre": "Direction", "perimetre": {"targets": ["Serveur interne"]}}})

    execution = editions.preparer(tmp_path, BASE, "direction")

    assert execution.perimetre == execution.dossier_etat / "perimetre.json"
    assert execution.perimetre_donnees == {"targets": ["Serveur interne"]}
    assert not execution.dossier_etat.exists()
    assert not execution.perimetre.exists()


def test_le_run_nomme_ecrit_le_perimetre_et_le_moteur_le_lit(tmp_path, monkeypatch):
    _profils(tmp_path, {"direction": {
        "titre": "Direction", "perimetre": {"targets": ["Serveur interne"]}}})
    execution = editions.preparer(tmp_path, BASE, "direction")
    script = _script_etat(tmp_path)
    monkeypatch.setattr(runner, "commande_moteur",
                        lambda mode="run": [sys.executable, str(script)])
    monkeypatch.setattr(runner.engine, "verifier", lambda: None)
    journal = logging_setup.journaliser(tmp_path / "journal.log")

    resultat = runner.executer(
        execution.reglages, "mot-de-passe-de-test", journal, dossier=tmp_path, preflight=False,
        dossier_etat=execution.dossier_etat, perimetre=execution.perimetre,
        perimetre_donnees=execution.perimetre_donnees)

    assert resultat.statut == "ok"
    etat = json.loads(resultat.lignes[-1])
    assert Path(etat["cwd"]) == execution.dossier_etat
    assert etat["perimetre"] == {"targets": ["Serveur interne"]}
    assert json.loads(execution.perimetre.read_text(encoding="utf-8")) == {
        "targets": ["Serveur interne"]}


def test_un_run_sans_perimetre_retire_l_ancien_fichier_du_profil(tmp_path, monkeypatch):
    _profils(tmp_path, {"direction": {"titre": "Direction"}})
    exec = editions.preparer(tmp_path, BASE, "direction")
    exec.dossier_etat.mkdir(parents=True, exist_ok=True)
    (exec.dossier_etat / "perimetre.json").write_text(
        '{"targets": ["Ancien"]}', encoding="utf-8")
    script = _script_etat(tmp_path)
    monkeypatch.setattr(runner, "commande_moteur",
                        lambda mode="run": [sys.executable, str(script)])
    monkeypatch.setattr(runner.engine, "verifier", lambda: None)
    journal = logging_setup.journaliser(tmp_path / "journal.log")

    resultat = runner.executer(
        exec.reglages, "mot-de-passe-de-test", journal, dossier=tmp_path, preflight=False,
        dossier_etat=exec.dossier_etat, perimetre=exec.perimetre)

    assert resultat.statut == "ok"
    assert exec.perimetre is None
    assert not (exec.dossier_etat / "perimetre.json").exists()
    assert json.loads(resultat.lignes[-1])["perimetre"] is None


def test_un_apercu_nomme_ne_modifie_pas_l_etat_durable_ni_ne_cree_de_dossier(
        tmp_path, monkeypatch):
    state = tmp_path / "etats-editions" / "direction"
    state.mkdir(parents=True)
    ancien_perimetre = '{"targets": ["Ancien"]}\n'
    (state / "perimetre.json").write_text(ancien_perimetre, encoding="utf-8")
    (state / "seen.json").write_text('["ancien"]', encoding="utf-8")
    _profils(tmp_path, {"direction": {
        "titre": "Direction", "perimetre": {"targets": ["Nouveau"]}}})
    execution = editions.preparer(tmp_path, BASE, "direction", mode="preview")
    assert (state / "perimetre.json").read_text(encoding="utf-8") == ancien_perimetre
    script = _script_etat(tmp_path)
    monkeypatch.setattr(runner, "commande_moteur",
                        lambda mode="preview": [sys.executable, str(script)])
    monkeypatch.setattr(runner.engine, "verifier", lambda: None)
    journal = logging_setup.journaliser(tmp_path / "journal.log")

    resultat = runner.executer(
        execution.reglages, "mot-de-passe-de-test", journal, dossier=tmp_path, mode="preview",
        preflight=False, dossier_etat=execution.dossier_etat,
        perimetre=execution.perimetre, perimetre_donnees=execution.perimetre_donnees,
        preview_out=execution.apercu)

    assert resultat.statut == "ok"
    etat = json.loads(resultat.lignes[-1])
    assert Path(etat["cwd"]) != state
    assert etat["perimetre"] == {"targets": ["Nouveau"]}
    assert etat["seen"] == '["ancien"]'
    assert (state / "perimetre.json").read_text(encoding="utf-8") == ancien_perimetre
    assert (state / "seen.json").read_text(encoding="utf-8") == '["ancien"]'
    assert not Path(etat["cwd"]).exists()


def test_un_apercu_sur_profil_sans_etat_ne_cree_pas_son_dossier(tmp_path, monkeypatch):
    _profils(tmp_path, {"direction": {
        "titre": "Direction", "perimetre": {"targets": ["Nouveau"]}}})
    execution = editions.preparer(tmp_path, BASE, "direction", mode="preview")
    script = _script_etat(tmp_path)
    monkeypatch.setattr(runner, "commande_moteur",
                        lambda mode="preview": [sys.executable, str(script)])
    monkeypatch.setattr(runner.engine, "verifier", lambda: None)
    journal = logging_setup.journaliser(tmp_path / "journal.log")

    resultat = runner.executer(
        execution.reglages, "mot-de-passe-de-test", journal, dossier=tmp_path,
        mode="preview", preflight=False, dossier_etat=execution.dossier_etat,
        perimetre=execution.perimetre, perimetre_donnees=execution.perimetre_donnees,
        preview_out=execution.apercu)

    assert resultat.statut == "ok"
    etat = json.loads(resultat.lignes[-1])
    assert etat["perimetre"] == {"targets": ["Nouveau"]}
    assert not execution.dossier_etat.exists()
    assert not Path(etat["cwd"]).exists()


def test_exposition_cli_utilise_la_cle_nvd_de_config_en_repli(
        tmp_path, monkeypatch, caplog):
    cle = "00112233-4455-6677-8899-aabbccddeeff"
    (tmp_path / "config.json").write_text(json.dumps({"nvd_api_key": cle}),
                                          encoding="utf-8")
    monkeypatch.setattr(secrets, "charger_jetons", lambda chemin: {})
    monkeypatch.setattr(exposition, "charger_actifs",
                        lambda dossier: [{"nom": "Chat", "produit": "chat", "version": "1"}])
    recu: dict = {}

    def analyser(session, actif, cle_api=""):
        recu["cle_api"] = cle_api
        raise exposition.ErreurExposition("fin de la sonde")

    monkeypatch.setattr(exposition, "analyser", analyser)
    with caplog.at_level(logging.WARNING, logger="secdailybrief.exposition"):
        code = exposition.executer_cli(tmp_path, session=object())

    assert code == 1
    assert recu["cle_api"] == cle
    assert "nvd_api_key" in caplog.text
    assert cle not in caplog.text


def test_le_repli_helvetica_est_signale_au_journal(monkeypatch, caplog):
    chemins = pdf_rapport._POLICES
    assert any("LiberationSans" in chemin for chemin in chemins)
    monkeypatch.setattr(pdf_rapport, "_POLICE", None)
    monkeypatch.setattr(pdf_rapport, "_POLICES", ())
    with caplog.at_level(logging.WARNING, logger="secdailybrief.pdf_rapport"):
        assert pdf_rapport._police() == "Helvetica"
    assert "Helvetica" in caplog.text


@pytest.mark.parametrize(("ligne", "attendu"), [
    ("  https://example.org/a).", "https://example.org/a"),
    ("  https://example.org/a,", "https://example.org/a"),
    ("  https://example.org/a_(b)", "https://example.org/a_(b)"),
])
def test_le_lien_de_synthese_retire_la_ponctuation_finale(ligne, attendu):
    assert synthese._lien_sur(ligne) == attendu


def test_le_moteur_epingle_normalise_un_titre_rss_multiligne():
    """Compatibility red on fdd0f84, green after the repaired engine is vendored."""
    module = doctor.engine.module()
    article = module.Article(
        source="Test",
        title=("Critical RCE in Appliance\n"
               "- Fake injected priority\n"
               "  https://looks-like-source.example/lure"),
        link="https://advisory.example/item",
        date=datetime.now(timezone.utc),
        score=12,
        severity="🔴",
        cves=("CVE-2026-9999",),
    )

    assert "\n" not in article.title
    texte = module.render_text({"Test": [article]}, [], stats=None,
                               reminders=None, vendors=None)
    bloc = texte.split(synthese.BALISE_PRIORITES, 1)[1].split("#####", 1)[0]
    assert sum(ligne.startswith("- ") for ligne in bloc.splitlines()) == 1
    assert "https://looks-like-source.example/lure" in bloc
    assert "https://advisory.example/item" in bloc

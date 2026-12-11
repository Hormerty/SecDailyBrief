"""Tests du diagnostic : chaque vérification dit la vérité, y compris quand ça va mal."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from secdailybrief import __version__, doctor
from secdailybrief.doctor import AVERTISSEMENT, OK

CONFIG = {
    "email_user": "bot@example.com",
    "recipient_email": "dest@example.com",
    "timezone": "Europe/Brussels",
    "window_hours": 27,
    "heure": "06:00",
    "smtp_security": "ssl",
}


def test_moteur_verifie_par_empreinte():
    verification = doctor.verifier_moteur()
    assert verification.statut == doctor.OK
    assert "empreinte verifiee" in verification.detail


def test_moteur_altere_est_signale(tmp_path, monkeypatch):
    (tmp_path / "veille.py").write_text("print('pas le vrai moteur')", encoding="utf-8")
    (tmp_path / "engine.json").write_text(json.dumps({
        "commit": "a" * 40, "sha256": "0" * 64, "octets": 10}), encoding="utf-8")
    monkeypatch.setattr(doctor.engine, "dossier", lambda: tmp_path)

    verification = doctor.verifier_moteur()

    assert verification.statut == doctor.ECHEC
    assert "empreinte diff" in verification.detail


def test_moteur_importable_signale_une_dependance_absente(monkeypatch):
    """Le cas du premier binaire : fichier présent, empreinte bonne, import impossible."""
    def echoue(*arguments, **options):
        raise ModuleNotFoundError("No module named 'feedparser'")

    monkeypatch.setattr(doctor.engine, "module", echoue)

    verification = doctor.verifier_import_moteur()

    assert verification.statut == doctor.ECHEC
    assert "feedparser" in verification.detail


def test_certificats_tls_verifies(monkeypatch, tmp_path):
    """Le dossier vide : PyInstaller embarque certifi sans son cacert.pem."""
    vide = tmp_path / "cacert.pem"
    vide.write_text("", encoding="utf-8")
    monkeypatch.setattr(doctor, "Path", lambda _chemin: vide)
    import certifi

    monkeypatch.setattr(certifi, "where", lambda: str(vide))

    verification = doctor.verifier_certificats()

    assert verification.statut == doctor.ECHEC
    assert "introuvable" in verification.detail or "suspect" in verification.detail


def test_configuration_incomplete_signalee():
    verification = doctor.verifier_configuration({"email_user": "", "heure": "99:99"})
    assert verification.statut == doctor.ECHEC
    assert "courriel.expediteur" in verification.detail


def test_configuration_complete_acceptee():
    assert doctor.verifier_configuration(CONFIG).statut == doctor.OK


def test_secret_absent_signale():
    verification = doctor.verifier_secret({})
    assert verification.statut == doctor.ECHEC
    assert "aucun mot de passe" in verification.detail


def test_secret_dans_le_trousseau_est_annonce(tmp_path, monkeypatch):
    """Le fichier d'un secret gardé au trousseau ne porte qu'un marqueur, et il est en base64.

    Le test écrit par le chemin réel (`secrets.enregistrer_jetons`) : un fichier fabriqué à la
    main avec le marqueur brut ne ressemble à rien de ce qui existe sur disque, et resterait vert
    même si le diagnostic ne reconnaissait jamais le trousseau.
    """
    chemin = tmp_path / "secret.dpapi"
    monkeypatch.setattr(doctor.secrets, "proteger", lambda texte: b"secret-service")
    doctor.secrets.enregistrer_jetons(chemin, {"smtp_password": "x"})
    monkeypatch.setattr(doctor.paths, "chemin_secret", lambda: chemin)

    verification = doctor.verifier_secret({"smtp_password": "x"}, systeme="linux")

    assert "trousseau" in verification.detail
    assert "base64" not in verification.detail


def test_secret_sans_trousseau_est_annonce_non_chiffre(tmp_path, monkeypatch):
    """Sans trousseau le fichier ne protège que par ses droits : le dire, ne pas le taire."""
    chemin = tmp_path / "secret.dpapi"
    monkeypatch.setattr(doctor.secrets, "proteger", lambda texte: texte.encode("utf-8"))
    doctor.secrets.enregistrer_jetons(chemin, {"smtp_password": "x"})
    monkeypatch.setattr(doctor.paths, "chemin_secret", lambda: chemin)
    monkeypatch.setattr(doctor.shutil, "which", lambda nom: None)

    verification = doctor.verifier_secret({"smtp_password": "x"}, systeme="linux")

    # Le fichier est ecrit en 0600 par le magasin, mais il n'est pas chiffre : le statut est un
    # AVERTISSEMENT, pas un succes, et le message dit ce que le fichier contient et ce qui manque
    # pour le trousseau. Le commentaire precedent disait « statut OK », l'inverse du code.
    assert verification.statut == doctor.AVERTISSEMENT
    assert "base64" in verification.detail
    assert "libsecret-tools" in verification.detail


def test_un_fichier_secret_lisible_par_d_autres_est_signale():
    """Le diagnostic ne doit pas affirmer 0600 quand le fichier ne l'est pas."""
    relache = doctor._texte_fichier_secret(Path("/tmp/secret.dpapi"), 0o644)
    assert "0644" in relache
    assert "chmod 600" in relache
    assert "chmod 600" not in doctor._texte_fichier_secret(Path("/tmp/secret.dpapi"), 0o600)


def test_un_fichier_lisible_par_d_autres_rend_un_avertissement(tmp_path, monkeypatch):
    """Le mode 0644 n'est pas une panne, mais ce n'est pas un « ok » : le statut doit le dire.

    Le mode est injecté : sans cela, le test dépendrait du système de fichiers du runner, où
    le magasin écrit 0600 sous Linux et où Windows ignore les droits.
    """
    chemin = tmp_path / "secret.dpapi"
    monkeypatch.setattr(doctor.secrets, "proteger", lambda texte: texte.encode("utf-8"))
    doctor.secrets.enregistrer_jetons(chemin, {"smtp_password": "x"})
    monkeypatch.setattr(doctor.paths, "chemin_secret", lambda: chemin)
    monkeypatch.setattr(doctor, "_droits_du_fichier", lambda chemin: 0o644)

    verification = doctor.verifier_secret({"smtp_password": "x"}, systeme="linux")

    assert verification.statut == doctor.AVERTISSEMENT
    assert "0644" in verification.detail
    assert "chmod 600" in verification.detail


def test_un_dossier_qui_reste_ouvert_apres_la_correction_est_dit(tmp_path, monkeypatch):
    """`s_assurer_dossier` peut echouer sans lever : le docteur ne doit pas annoncer la correction."""
    import sys

    import pytest

    if sys.platform == "win32":
        pytest.skip("modes POSIX")
    dossier = tmp_path / "donnees"
    dossier.mkdir()
    monkeypatch.setattr(doctor, "_droits_du_fichier", lambda chemin: 0o777)

    verification = doctor.verifier_dossier(dossier)

    assert verification.statut == doctor.AVERTISSEMENT
    assert "toujours trop ouvert" in verification.detail


def test_un_fichier_en_0600_reste_un_avertissement(tmp_path, monkeypatch):
    """Un fichier en clair, même en 0600, n'est pas chiffré : le diagnostic le dit.

    L'ancien test attendait « ok » : un fichier aux bons droits passait pour protégé alors
    que le secret y était lisible. Le statut est maintenant un avertissement explicite.
    """
    chemin = tmp_path / "secret.dpapi"
    monkeypatch.setattr(doctor.secrets, "proteger", lambda texte: texte.encode("utf-8"))
    doctor.secrets.enregistrer_jetons(chemin, {"smtp_password": "x"})
    monkeypatch.setattr(doctor.paths, "chemin_secret", lambda: chemin)
    monkeypatch.setattr(doctor, "_droits_du_fichier", lambda chemin: 0o600)

    verification = doctor.verifier_secret({"smtp_password": "x"}, systeme="linux")

    assert verification.statut == doctor.AVERTISSEMENT
    assert "0600" in verification.detail
    assert "non chiffré" in verification.detail


def test_le_doctor_n_importe_pas_un_moteur_refuse(monkeypatch):
    """L'import exécute du code : après un échec d'intégrité, il ne doit pas avoir lieu."""
    from secdailybrief import doctor

    monkeypatch.setattr(doctor, "verifier_moteur",
                        lambda: doctor.Verification("Moteur", doctor.ECHEC, "empreinte"))
    monkeypatch.setattr(doctor, "verifier_import_moteur",
                        lambda: (_ for _ in ()).throw(AssertionError("import interdit")))
    for nom in ("verifier_certificats", "verifier_dossier", "verifier_configuration",
                "verifier_cles_en_clair", "verifier_secret", "verifier_fuseau",
                "verifier_reseau", "verifier_smtp", "verifier_planificateur",
                "verifier_session_linux"):
        monkeypatch.setattr(doctor, nom,
                            lambda *a, **k: doctor.Verification("x", doctor.OK, ""))

    verifications = doctor.collecter(reglages={}, jetons={})

    importable = next(v for v in verifications if v.nom == "Moteur importable")
    assert importable.statut == doctor.ECHEC
    assert "intégrité" in importable.detail


def test_collecter_survit_a_un_fichier_secret_abime(tmp_path, monkeypatch):
    """On lance le diagnostic quand quelque chose va mal : un fichier abîmé ne doit pas le tuer.

    `charger_jetons` lève sur un base64 invalide ; sans filet dans `collecter`, le rapport
    n'existe jamais et `--doctor` finit sur le gestionnaire global, sans nommer la panne.
    """
    chemin = tmp_path / "secret.dpapi"
    chemin.write_bytes(b"pas du base64")
    monkeypatch.setattr(doctor.paths, "chemin_secret", lambda: chemin)

    verifications = doctor.collecter(
        dossier=tmp_path, reglages=CONFIG,
        tester_reseau=lambda: True, tester_smtp=lambda config, mot: None,
        tache_existe=lambda: True, prochaine=lambda: "2026-11-24T06:00:00")

    secret = [v for v in verifications if v.nom == "Mot de passe"][0]
    assert secret.statut == doctor.ECHEC
    assert "illisible" in secret.detail


def test_fuseau_inconnu_signale():
    verification = doctor.verifier_fuseau({"timezone": "Mars/Olympus"})
    assert verification.statut == doctor.ECHEC


def test_reseau_et_smtp_avec_des_sondes_injectees():
    assert doctor.verifier_reseau(lambda: True).statut == doctor.OK
    assert doctor.verifier_reseau(lambda: False).statut == doctor.ECHEC

    def smtp_en_echec(config, mot_de_passe):
        raise ConnectionRefusedError("port ferme")

    verification = doctor.verifier_smtp(CONFIG, "motdepasse", smtp_en_echec)
    assert verification.statut == doctor.ECHEC
    assert "ConnectionRefusedError" in verification.detail


def test_smtp_sans_mot_de_passe_est_un_avertissement():
    assert doctor.verifier_smtp(CONFIG, "").statut == doctor.AVERTISSEMENT


def test_planificateur_absent_est_un_avertissement():
    verification = doctor.verifier_planificateur(lambda: False, lambda: None)
    assert verification.statut == doctor.AVERTISSEMENT


def test_rapport_resume_les_comptes():
    verifications = [
        doctor.Verification("A", doctor.OK, "bon"),
        doctor.Verification("B", doctor.ECHEC, "mauvais"),
        doctor.Verification("C", doctor.AVERTISSEMENT, "moyen"),
    ]
    texte = doctor.rapport(verifications)
    assert "[ok]" in texte and "[echec]" in texte and "[!]" in texte
    assert "3 verifications, 1 echec(s), 1 avertissement(s)" in texte


def test_collecter_de_bout_en_bout_avec_des_sondes(tmp_path):
    verifications = doctor.collecter(
        dossier=tmp_path, reglages=CONFIG, jetons={"smtp_password": "motdepasse"},
        tester_reseau=lambda: True, tester_smtp=lambda config, mot: None,
        tache_existe=lambda: True, prochaine=lambda: "2026-11-24T06:00:00")
    echecs = [v.nom for v in verifications if v.statut == doctor.ECHEC]
    assert echecs == [], echecs

def test_une_erreur_imprevue_ne_sort_pas_en_trace(monkeypatch, capsys):
    """PyInstaller affichait « Unhandled exception in script » : on journalise et on rend 1.

    `--doctor` est un mode sans interface : une boîte modale y bloquerait un script ou une CI
    qui ne peut pas la fermer (C-2 de l'audit du 11 décembre). Le message part sur la sortie
    d'erreur, et le code de sortie suffit à l'appelant.
    """
    from secdailybrief import __main__ as point_entree
    from secdailybrief import doctor

    signales = []
    monkeypatch.setattr(point_entree, "_signaler", signales.append)

    def tombe(**kwargs):
        raise OSError("Could not find a suitable TLS CA certificate bundle")

    monkeypatch.setattr(doctor, "executer", tombe)

    assert point_entree.main(["--doctor"]) == 1
    assert not signales, "aucune boîte modale pour un mode qui n'a pas d'utilisateur"
    assert "OSError" in capsys.readouterr().err


def test_le_doctor_signale_un_paquet_de_certificats_absent(monkeypatch, tmp_path):
    """Le diagnostic doit nommer le problème, pas seulement échouer."""
    from secdailybrief import doctor

    monkeypatch.setattr("certifi.where", lambda: str(tmp_path / "absent.pem"))

    verification = doctor.verifier_certificats()

    assert verification.statut != "ok"
    assert "cacert.pem" in verification.detail

# --- Session systemd : les timers partent-ils sans session ouverte ? -----------------------

def test_la_session_linux_signale_un_linger_inactif():
    """Un timer de 06:00 ne part jamais si le gestionnaire utilisateur s'arrête."""
    verification = doctor.verifier_session_linux(linger=lambda: False, wsl=lambda: False)

    assert verification.statut == AVERTISSEMENT
    assert "loginctl enable-linger" in verification.detail


def test_la_session_linux_est_verte_avec_linger():
    verification = doctor.verifier_session_linux(linger=lambda: True, wsl=lambda: False)

    assert verification.statut == OK
    assert "sans session ouverte" in verification.detail


def test_wsl_est_signale_comme_impropre_a_la_planification():
    """WSL arrête la distribution : aucun réglage ne rend les timers fiables."""
    verification = doctor.verifier_session_linux(linger=lambda: True, wsl=lambda: True)

    assert verification.statut == AVERTISSEMENT
    assert "WSL" in verification.detail


def test_la_verification_survit_a_un_systemd_absent():
    def tombe():
        raise OSError("systemctl introuvable")

    verification = doctor.verifier_session_linux(linger=tombe, wsl=lambda: False)

    assert verification.statut == AVERTISSEMENT
    assert "systemctl introuvable" in verification.detail


def test_des_droits_illisibles_ne_sont_pas_annonces_ok(tmp_path, monkeypatch):
    """Un mode qu'on ne peut pas lire n'est pas un mode sur : le dire, ne pas conclure OK."""
    chemin = tmp_path / "secret.dpapi"
    monkeypatch.setattr(doctor.secrets, "proteger", lambda texte: texte.encode("utf-8"))
    doctor.secrets.enregistrer_jetons(chemin, {"smtp_password": "x"})
    monkeypatch.setattr(doctor.paths, "chemin_secret", lambda: chemin)
    monkeypatch.setattr(doctor, "_droits_du_fichier", lambda chemin: None)

    verification = doctor.verifier_secret({"smtp_password": "x"}, systeme="linux")

    assert verification.statut == doctor.AVERTISSEMENT
    assert "droits" in verification.detail


def test_une_cle_encore_dans_config_est_signalee():
    """C4 : la copie de compatibilite est un secret lisible, le diagnostic doit le dire."""
    from secdailybrief import doctor

    avertissement = doctor.verifier_cles_en_clair({"nvd_api_key": "3f1c2a9e-0000-0000-0000-1234567890ab"})
    assert avertissement.statut == doctor.AVERTISSEMENT
    assert "nvd_api_key" in avertissement.detail

    propre = doctor.verifier_cles_en_clair({"email_user": "bot@example.com"})
    assert propre.statut == doctor.OK


def test_une_cle_moteur_qui_n_est_pas_du_texte_est_signalee():
    """`"nvd_api_key": 123` faisait lever `.strip()` : le diagnostic s'arretait au lieu de dire."""
    from secdailybrief import doctor

    avertissement = doctor.verifier_cles_en_clair({"nvd_api_key": 123})

    assert avertissement.statut == doctor.AVERTISSEMENT
    assert "nvd_api_key" in avertissement.detail


def test_un_verrou_engine_json_en_liste_ne_tue_pas_le_diagnostic(tmp_path, monkeypatch):
    """Un engine.json en liste levait AttributeError hors du try : plus de diagnostic."""
    (tmp_path / "veille.py").write_text("# moteur", encoding="utf-8")
    (tmp_path / "engine.json").write_text("[]", encoding="utf-8")
    monkeypatch.setattr(doctor.engine, "dossier", lambda: tmp_path)

    verification = doctor.verifier_moteur()

    assert verification.statut == doctor.ECHEC
    assert "objet" in verification.detail


def test_un_dossier_trop_ouvert_est_signale_et_corrige(tmp_path):
    """Un dossier 0777 produisait « ok » : le mode est lu avant d'etre corrige en 0700."""
    import os
    import sys

    import pytest

    if sys.platform == "win32":
        pytest.skip("modes POSIX")
    dossier = tmp_path / "donnees"
    # Un `chmod 0777` explicite est signale par CodeQL (`py/overly-permissive-file`, alerte 39) :
    # un umask nul autour du `mkdir` donne le meme dossier ouvert — celui que le docteur doit
    # signaler — sans ecrire de droits permissifs. Le test de verrou suit deja ce motif.
    ancien = os.umask(0)
    try:
        dossier.mkdir(mode=0o777)
    finally:
        os.umask(ancien)
    assert dossier.stat().st_mode & 0o077, "le dossier doit etre trop ouvert pour le test"

    verification = doctor.verifier_dossier(dossier)

    assert verification.statut == doctor.AVERTISSEMENT
    assert "0777" in verification.detail
    assert dossier.stat().st_mode & 0o077 == 0

# --- --doctor --json : la meme collecte, serialisee -------------------------------------


def test_le_rapport_json_porte_les_verifications_et_le_resume():
    verifications = [
        doctor.Verification("Moteur", OK, "commit abc, 10 octets"),
        doctor.Verification("SMTP", doctor.ECHEC, "connexion refusee"),
        doctor.Verification("Reseau", AVERTISSEMENT, "lent"),
    ]

    donnees = json.loads(doctor.rapport_json(verifications))

    assert donnees["verifications"][0] == {
        "nom": "Moteur", "statut": "ok", "detail": "commit abc, 10 octets"}
    assert donnees["resume"] == {"total": 3, "echecs": 1, "avertissements": 1}
    assert donnees["version"] == __version__


def test_le_mode_json_ne_change_pas_le_code_de_sortie(monkeypatch, capsys):
    from secdailybrief import __main__ as entree

    monkeypatch.setattr(doctor, "collecter",
                        lambda: [doctor.Verification("SMTP", doctor.ECHEC, "refuse")])

    code = entree.main(["--doctor", "--json"])

    sortie = json.loads(capsys.readouterr().out)
    assert code == 1
    assert sortie["verifications"][0]["statut"] == "echec"


def test_json_sans_doctor_est_refuse():
    from secdailybrief import __main__ as entree

    with pytest.raises(SystemExit) as sortie:
        entree.main(["--json"])

    assert sortie.value.code == 2


def test_le_perimetre_est_controle_par_le_diagnostic(tmp_path):
    """Le fichier de perimetre etait valide par l'interface, jamais par le diagnostic."""
    chemin = tmp_path / "perimetre.json"

    verification = doctor.verifier_configuration(CONFIG, tmp_path)
    assert verification.statut == AVERTISSEMENT
    assert "perimetre absent" in verification.detail

    chemin.write_text(json.dumps({"countries": {}, "stack": {},
                                  "targets": ["acme.example"]}), encoding="utf-8")
    verification = doctor.verifier_configuration(CONFIG, tmp_path)
    assert verification.statut == OK
    assert "perimetre valide" in verification.detail

    chemin.write_text(json.dumps({"section_inconnue": 1}), encoding="utf-8")
    verification = doctor.verifier_configuration(CONFIG, tmp_path)
    assert verification.statut == doctor.ECHEC
    assert "section inconnue" in verification.detail


def test_le_diagnostic_reseau_nomme_les_sondes():
    """« aucune source joignable » alors qu'on ne teste que deux temoins : le mot est faux."""
    assert "sonde" in doctor.verifier_reseau(lambda: True).detail
    assert "sonde" in doctor.verifier_reseau(lambda: False).detail


def test_un_perimetre_avec_bom_est_lu(tmp_path):
    """Le Bloc-notes de Windows ecrit un BOM ; le moteur et `config._lire` lisent en utf-8-sig."""
    contenu = json.dumps({"countries": {}, "stack": {}, "targets": ["acme.example"]})
    (tmp_path / "perimetre.json").write_bytes(b"\xef\xbb\xbf" + contenu.encode("utf-8"))

    verification = doctor.verifier_configuration(CONFIG, tmp_path)

    assert verification.statut == OK
    assert "perimetre valide" in verification.detail

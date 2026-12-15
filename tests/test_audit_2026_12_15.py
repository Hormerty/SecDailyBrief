"""Constats de l'audit du 15 decembre 2026, chacun reproduit avant correction.

Les constats du moteur (vendor/veille.py) sont corriges dans Sec_Daily_report- et leur sonde
de compatibilite viendra avec le re-epinglage. Ici figurent les correctifs de l'application.
"""
from __future__ import annotations

import contextlib
import os
import socket
import subprocess
import tempfile
import threading
from pathlib import Path

import pytest

from secdailybrief import config, doctor, runner, schedule, updates


# --- C-1 : verrou d'instance sous Linux ------------------------------------------------

def test_c1_verrou_instance_bascule_si_entree_tmp_est_un_fichier_ou_lien(tmp_path, monkeypatch):
    pytest.importorskip("fcntl")
    from secdailybrief.plateforme import linux

    monkeypatch.delenv("XDG_RUNTIME_DIR", raising=False)
    monkeypatch.setattr(tempfile, "gettempdir", lambda: str(tmp_path))
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "etat"))
    cible = tmp_path / f"sdb-{os.getuid()}"

    for preparation in (
        lambda p: p.write_bytes(b""),
        lambda p: p.symlink_to(tmp_path / "inexistant"),
    ):
        if cible.exists() or cible.is_symlink():
            cible.unlink()
        preparation(cible)
        with linux.verrou_instance("SecDailyBrief-c1") as seule:
            assert seule is True


def test_c1_repli_verrou_ne_modifie_pas_la_cible_d_un_lien_symbolique(tmp_path, monkeypatch):
    pytest.importorskip("fcntl")
    import stat

    from secdailybrief.plateforme import linux

    cible_repertoire = tmp_path / "cible_utilisateur"
    ancien = os.umask(0)
    try:
        cible_repertoire.mkdir(mode=0o750)
    finally:
        os.umask(ancien)
    etat = tmp_path / "etat"
    etat.mkdir()
    (etat / "SecDailyBrief").symlink_to(cible_repertoire)
    monkeypatch.setenv("XDG_STATE_HOME", str(etat))

    with pytest.raises(OSError):
        linux._dossier_verrou_repli()
    assert stat.S_IMODE(cible_repertoire.lstat().st_mode) == 0o750


# --- M-1 : le consentement http survit a la tache planifiee ----------------------------

def test_m1_webhook_http_persiste_pour_le_run_planifie_sans_env_parent(tmp_path, monkeypatch):
    monkeypatch.delenv("WEBHOOKS_HTTP", raising=False)
    reglages = dict(config.DEFAUTS, email_user="analyste@exemple.fr",
                    alerte_mail=False, alerte_slack=True, webhooks_http=True)

    env = runner.environnement(reglages, "secret-smtp", tmp_path, mode="alerte")

    assert env.get("WEBHOOKS_HTTP") == "1"


def test_m1_sans_consentement_http_le_webhook_reste_refuse(monkeypatch):
    monkeypatch.delenv("WEBHOOKS_HTTP", raising=False)
    assert config.canaux_invalides(
        {"slack": True}, {"slack": "http://mattermost.interne/hooks/jeton"}
    ) == ("slack", "non_chiffre")
    assert config.canaux_invalides(
        {"slack": True}, {"slack": "http://mattermost.interne/hooks/jeton"},
        {"webhooks_http": True},
    ) is None


def test_m1_un_consentement_non_booleen_ne_vaut_pas_consentement(monkeypatch):
    monkeypatch.delenv("WEBHOOKS_HTTP", raising=False)
    assert config._http_autorise({"webhooks_http": "false"}) is False
    assert config.canaux_invalides(
        {"slack": True}, {"slack": "http://mattermost.interne/hooks/jeton"},
        {"webhooks_http": "false"},
    ) == ("slack", "non_chiffre")
    assert "reglages.booleen" in config.valider(
        {**config.DEFAUTS, "webhooks_http": "false"})


# --- M-3 : lecture bornee de la derniere release ---------------------------------------

def test_m3_derniere_release_borne_la_lecture_http(monkeypatch):
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.bind(("127.0.0.1", 0))
    srv.listen(1)
    port = srv.getsockname()[1]
    charge = b'{"tag_name":"v9.9.9","pad":"' + (b"A" * (6 * 1024 * 1024)) + b'"}'

    def servir():
        conn, _ = srv.accept()
        conn.recv(4096)
        entete = (
            f"HTTP/1.1 200 OK\r\nContent-Length: {len(charge)}\r\n"
            "Connection: close\r\n\r\n"
        ).encode("ascii")
        try:
            with contextlib.suppress(OSError):
                conn.sendall(entete + charge)
        finally:
            conn.close()
            srv.close()

    threading.Thread(target=servir, daemon=True).start()
    monkeypatch.setattr(updates, "URL", f"http://127.0.0.1:{port}/latest")
    assert updates.derniere_release(timeout=3) is None


# --- M-5 : echeance des appels au planificateur et a logind ----------------------------

def test_m5_schtasks_impose_une_echeance(monkeypatch):
    options_vues: list[dict] = []

    def faux_run(commande, **options):
        options_vues.append(options)
        return subprocess.CompletedProcess(commande, 0, b"", b"")

    monkeypatch.setattr(schedule.subprocess, "run", faux_run)
    schedule._schtasks("/Query")

    assert options_vues[-1].get("timeout") is not None


def test_m5_linger_impose_une_echeance_et_retombe_sur_pwd(monkeypatch):
    pytest.importorskip("fcntl")
    from secdailybrief.plateforme import linux

    options_vues: list[dict] = []

    def faux_run(commande, **options):
        options_vues.append(options)
        return subprocess.CompletedProcess(commande, 0, "Linger=yes\n", "")

    monkeypatch.delenv("USER", raising=False)
    monkeypatch.delenv("LOGNAME", raising=False)
    monkeypatch.setattr(linux.subprocess, "run", faux_run)

    assert linux.linger_actif() is True
    assert options_vues[-1].get("timeout") is not None


def test_m5_schtasks_reel_repond_dans_le_delai():
    import sys

    if sys.platform != "win32":
        pytest.skip("schtasks est un outil Windows")
    resultat = schedule._schtasks("/Query")
    assert resultat.returncode == 0


def test_m5_loginctl_reel_repond_dans_le_delai():
    pytest.importorskip("fcntl")
    import getpass
    import shutil

    from secdailybrief.plateforme import linux

    if shutil.which("loginctl") is None:
        pytest.skip("loginctl absent")
    resultat = linux._appel_loginctl(getpass.getuser())
    assert isinstance(resultat.stdout, str)


# --- m-1 : sonde VulnCheck sur une reponse chunked -------------------------------------

def test_min1_verifier_vulncheck_accepte_un_json_fragmente():
    morceaux = [b'{"data": [{"url": ', b'"https://cdn.invalid/a.zip"}]}']

    class ReponseMorcelee:
        status_code = 200

        def iter_content(self, chunk_size=1):
            yield from morceaux

        def close(self):
            pass

    class SessionMorcelee:
        def get(self, *a, **k):
            return ReponseMorcelee()

    verdict = doctor.verifier_vulncheck(
        {"vulncheck_api_key": "jeton_test_vulncheck_valide_1234"},
        session=SessionMorcelee(),
    )
    assert verdict.statut == doctor.OK


# --- m-2 : verrou de fichier sans suivi de lien ----------------------------------------

def test_min2_verrou_fichier_refuse_un_lien_symbolique(tmp_path):
    pytest.importorskip("fcntl")
    from secdailybrief.plateforme import linux

    cible = tmp_path / "ailleurs.txt"
    lien = tmp_path / "config.json.lock"
    lien.symlink_to(cible)
    with pytest.raises(OSError):
        with linux.verrou_fichier(lien):
            pass
    assert not cible.exists()


# --- m-5 : bootstrap pip verifie par empreinte dans codeql.yml --------------------------

def test_min5_codeql_verifie_les_empreintes_du_bootstrap_pip():
    workflow = (Path(__file__).resolve().parents[1]
                / ".github" / "workflows" / "codeql.yml").read_text(encoding="utf-8")
    for ligne in workflow.splitlines():
        if "pip install" in ligne and "-e ." not in ligne:
            assert "--require-hashes" in ligne, ligne

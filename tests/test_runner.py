"""Tests du lanceur : pré-vol, environnement, exécution, journal."""
from __future__ import annotations

import contextlib
import json
import logging
from pathlib import Path
import sys

import pytest

from secdailybrief import config as configuration
from secdailybrief import historique, lock, logging_setup, runner

# Le verrou est un mutex Windows nommé : si l'application tourne pendant les tests - ce qui
# arrive quand on la teste justement - tous les cas partent en « deja_en_cours ».
RACINE = Path(__file__).resolve().parent.parent
REEL = lock.instance_unique


@pytest.fixture(autouse=True)
def verrou_isole(monkeypatch):
    @contextlib.contextmanager
    def libre(nom=None):
        yield True

    monkeypatch.setattr(runner.lock, "instance_unique", libre)

CONFIG = {
    "email_user": "bot@example.com",
    "recipient_email": "dest@example.com",
    "timezone": "Europe/Brussels",
    "window_hours": 27,
    "nvd_api_key": "nvd-123",
}


class _Reponse:
    def __init__(self, code: int) -> None:
        self.status_code = code
        self.fermee = False

    def close(self) -> None:
        self.fermee = True


def test_reseau_disponible_des_qu_une_source_repond(monkeypatch):
    def faux_get(url, **kwargs):
        if "cisa" in url:
            return _Reponse(200)
        raise runner.requests.ConnectionError("injoignable")

    monkeypatch.setattr(runner.requests, "get", faux_get)
    assert runner.reseau_disponible() is True


def test_reseau_indisponible_quand_tout_echoue(monkeypatch):
    def faux_get(url, **kwargs):
        raise runner.requests.ConnectionError("injoignable")

    monkeypatch.setattr(runner.requests, "get", faux_get)
    assert runner.reseau_disponible() is False


def test_environnement_ne_porte_pas_les_secrets_et_ecarte_le_shell(tmp_path, monkeypatch):
    monkeypatch.setenv("EMAIL_PASSWORD", "vieux-secret-du-shell")
    monkeypatch.setenv("SMTP_HOST", "smtp.autre-fournisseur.fr")

    env = runner.environnement(CONFIG, "mot-de-passe-dpapi", tmp_path)
    secrets = runner.secrets_enfant(CONFIG, "mot-de-passe-dpapi", None)

    assert "EMAIL_PASSWORD" not in env, "le secret ne doit pas etre dans l'environnement"
    assert secrets["EMAIL_PASSWORD"] == "mot-de-passe-dpapi", "l'environnement hérité ne doit pas gagner"
    assert env["SMTP_HOST"] == "smtp.gmail.com", "la valeur du shell doit être écartée"
    assert env["EMAIL_USER"] == "bot@example.com"
    assert env["RECIPIENT_EMAIL"] == "dest@example.com"
    assert env["CONFIG_FILE"] == str(tmp_path / "perimetre.json"), \
        "le moteur reçoit le périmètre, pas les réglages de l'interface"
    assert secrets["NVD_API_KEY"] == "nvd-123"
    assert env["PYTHONUTF8"] == "1"


def test_format_pdf_est_transmis_au_moteur(tmp_path):
    """Le choix texte/pdf de la configuration arrive au sous-processus par REPORT_FORMAT."""
    env = runner.environnement(dict(CONFIG, format_rapport="pdf"), "x", tmp_path)

    assert env["REPORT_FORMAT"] == "pdf"


def test_plusieurs_formats_sont_transmis_dans_l_ordre_au_moteur(tmp_path):
    env = runner.environnement(dict(CONFIG, format_rapport=["jpg", "texte", "html", "pdf"]),
                               "x", tmp_path)

    assert env["REPORT_FORMAT"] == "texte,html,pdf,jpg,"
    assert configuration.formats_depuis_env(env["REPORT_FORMAT"]) == (
        "texte", "html", "pdf", "jpg")


def test_le_texte_seul_reste_distinct_de_l_ancien_texte_plus_html(tmp_path):
    env = runner.environnement(dict(CONFIG, format_rapport=["texte"]), "x", tmp_path)
    assert env["REPORT_FORMAT"] == "texte,"
    assert configuration.formats_depuis_env(env["REPORT_FORMAT"]) == ("texte",)
    assert configuration.formats_effectifs("texte") == ("texte", "html")


def test_l_environnement_ne_garde_pas_une_variable_du_moteur(tmp_path, monkeypatch):
    """Une variable heritee ne doit pas changer le run ni l'ancre TLS."""
    monkeypatch.setenv("FORCE_VEILLE", "1")
    monkeypatch.setenv("PREVIEW_OUT", "/tmp/ailleurs")
    monkeypatch.setenv("MODE_ALERTE", "1")
    monkeypatch.setenv("PYTHONPATH", "/tmp/ailleurs")
    monkeypatch.setenv("PYTHONBREAKPOINT", "1")
    monkeypatch.setenv("SSL_CERT_FILE", "/tmp/faux-cacert.pem")

    env = runner.environnement(CONFIG, "x", tmp_path)

    for nom in ("FORCE_VEILLE", "PREVIEW_OUT", "MODE_ALERTE", "PYTHONPATH", "PYTHONBREAKPOINT"):
        assert nom not in env, f"{nom} ne doit pas etre heritee"
    assert env.get("SSL_CERT_FILE") != "/tmp/faux-cacert.pem"


def test_l_environnement_garde_les_proxys(tmp_path, monkeypatch):
    """Un reseau filtre ne laisse passer que par le proxy : l'enfant doit le connaitre.

    Le pre-vol du parent utilise `requests` avec l'environnement de l'hote et passe ; sans les
    variables de proxy, le moteur ne joignait plus aucun flux.
    """
    monkeypatch.setenv("HTTPS_PROXY", "http://proxy.interne:3128")
    monkeypatch.setenv("no_proxy", "localhost,127.0.0.1")

    env = runner.environnement(CONFIG, "x", tmp_path)

    assert env["HTTPS_PROXY"] == "http://proxy.interne:3128"
    assert env["no_proxy"] == "localhost,127.0.0.1"


def test_une_cle_non_textuelle_ne_casse_pas_l_environnement(tmp_path):
    """`Popen` n'accepte que des chaines : une cle numerique faisait echouer chaque run."""
    env = runner.environnement({"email_user": "bot@example.com", "nvd_api_key": 123},
                               "x", tmp_path)

    assert "NVD_API_KEY" not in env


def test_l_environnement_ne_transmet_que_des_chaines(tmp_path):
    """`Popen` n'accepte que des chaines : `"email_user": 5` levait une TypeError au lancement."""
    env = runner.environnement({"email_user": 5, "timezone": 42, "smtp_security": 1},
                               "x", tmp_path)

    assert all(isinstance(valeur, str) for valeur in env.values())
    assert env["EMAIL_USER"] == "5"


def test_l_apercu_force_le_garde_du_moteur(tmp_path):
    """Le garde « rapport deja envoye » ne connait pas le mode apercu : on le contourne."""
    env = runner.environnement(CONFIG, "x", tmp_path, mode="preview")
    assert env["FORCE_VEILLE"] == "1"

    env = runner.environnement(CONFIG, "x", tmp_path)
    assert "FORCE_VEILLE" not in env, "un run normal ne doit pas contourner le garde"


def test_la_commande_du_moteur_ne_contient_aucun_secret():
    commande = runner.commande_moteur("run")
    assert all("mot-de-passe" not in argument for argument in commande)
    assert commande[-1] != "--preview"


def test_la_commande_du_moteur_passe_par_le_point_d_entree(monkeypatch):
    """En développement, l'enfant exécutait vendor/veille.py tel quel, sans contrôle."""
    monkeypatch.setattr(runner.sys, "frozen", False, raising=False)

    commande = runner.commande_moteur("run")

    assert commande[1:4] == ["-m", "secdailybrief", "--moteur"]
    assert not any(argument.endswith("veille.py") for argument in commande)


def test_le_mode_moteur_apercu_applique_l_etat_jetable(monkeypatch):
    """`--moteur` appelle main() directement : l'aperçu doit copier l'état, pas l'écrire."""
    import contextlib

    from secdailybrief import __main__ as point_entree
    from secdailybrief import engine

    etapes = []

    class FauxModule:
        @contextlib.contextmanager
        def _preview_state(self):
            etapes.append("preview")
            yield

        def main(self):
            etapes.append("main")
            return 0

    monkeypatch.setattr(engine, "module", lambda *a, **k: FauxModule())

    assert point_entree.executer_moteur("preview") == 0
    assert etapes == ["preview", "main"]


def test_moteur_apercu_transmet_le_mode(monkeypatch):
    from secdailybrief import __main__ as point_entree

    appels = []

    def faux(mode="rapport"):
        appels.append(mode)
        return 0

    monkeypatch.setattr(point_entree, "executer_moteur", faux)

    assert point_entree.main(["--moteur", "--preview"]) == 0
    assert appels == ["preview"]


def test_mode_apercu_transmet_l_option():
    assert "--preview" in runner.commande_moteur("preview")


def test_execution_journalise_la_sortie_du_moteur(tmp_path, monkeypatch):
    faux_moteur = tmp_path / "faux_moteur.py"
    faux_moteur.write_text(
        "import sys\n"
        "print('INFO Daily report already sent on 2026-11-22: nothing to do.')\n"
        "print('WARNING Feed A: timeout')\n"
        "sys.exit(0)\n", encoding="utf-8")
    monkeypatch.setattr(runner, "commande_moteur",
                        lambda mode="run": [sys.executable, str(faux_moteur)])
    monkeypatch.setattr(runner, "reseau_disponible", lambda *a, **k: True)
    journal = logging_setup.journaliser(tmp_path / "journal.log")

    resultat = runner.executer(CONFIG, "motdepasse", journal, dossier=tmp_path)

    assert resultat.statut == "ok"
    assert resultat.code == 0
    assert len(resultat.lignes) == 2
    contenu = (tmp_path / "journal.log").read_text(encoding="utf-8")
    assert "Daily report already sent" in contenu
    assert "WARNING" in contenu


def test_execution_refusee_si_une_autre_tourne(tmp_path, monkeypatch):
    monkeypatch.setattr(runner.lock, "instance_unique", REEL)
    monkeypatch.setattr(runner, "reseau_disponible", lambda *a, **k: True)
    journal = logging_setup.journaliser(tmp_path / "journal.log")

    with REEL() as seule:
        if not seule:
            pytest.skip("une instance de l'application tourne en ce moment")
        assert seule is True
        resultat = runner.executer(CONFIG, "motdepasse", journal, dossier=tmp_path)

    assert resultat.statut == "deja_en_cours"
    # M-9 : le refus laisse une ligne, sinon une alerte tombee pendant un rapport disparaissait
    # sans trace. L'écriture est sure parce que `historique.enregistrer` prend son propre
    # verrou : l'execution en cours peut écrire en meme temps, elles se sérialisent.
    entrees = historique.charger()
    assert [entree["statut"] for entree in entrees] == ["deja_en_cours"]


def test_execution_reportee_sans_reseau(tmp_path, monkeypatch):
    monkeypatch.setattr(runner, "reseau_disponible", lambda *a, **k: False)
    journal = logging_setup.journaliser(tmp_path / "journal.log")

    resultat = runner.executer(CONFIG, "motdepasse", journal, dossier=tmp_path)

    assert resultat.statut == "reseau"
    contenu = (tmp_path / "journal.log").read_text(encoding="utf-8")
    assert "Reseau injoignable" in contenu
    # La sonde et sa duree restent au journal : une journee sans rapport doit pouvoir se
    # distinguer d'un reseau absent sans relire le journal du moteur (issue #93).
    assert "Prevol reseau : injoignable en" in contenu


def test_le_prevol_journalise_son_verdict_et_sa_duree(tmp_path, monkeypatch):
    """Un pre-vol qui passe laisse une ligne datée : joignable, et en combien de temps."""
    faux = tmp_path / "moteur_ok.py"
    faux.write_text("print('INFO moteur ok')\n", encoding="utf-8")
    monkeypatch.setattr(runner, "commande_moteur",
                        lambda mode="run": [sys.executable, str(faux)])
    monkeypatch.setattr(runner, "reseau_disponible", lambda *a, **k: True)
    journal = logging_setup.journaliser(tmp_path / "journal.log")

    resultat = runner.executer(CONFIG, "motdepasse", journal, dossier=tmp_path)

    assert resultat.statut == "ok"
    assert "Prevol reseau : joignable en" in (tmp_path / "journal.log").read_text(encoding="utf-8")


def test_une_trace_python_du_moteur_est_journalisee_en_erreur(tmp_path, monkeypatch):
    """Une exception du moteur n'annonce pas « ERROR » : elle doit quand même ressortir."""
    faux_moteur = tmp_path / "moteur_en_echec.py"
    faux_moteur.write_text(
        "import sys\n"
        "print('Traceback (most recent call last):')\n"
        "print('veille.ConfigurationError: section inconnue : section_bidon')\n"
        "sys.exit(1)\n", encoding="utf-8")
    monkeypatch.setattr(runner, "commande_moteur",
                        lambda mode="run": [sys.executable, str(faux_moteur)])
    monkeypatch.setattr(runner, "reseau_disponible", lambda *a, **k: True)
    journal = logging_setup.journaliser(tmp_path / "journal.log")

    resultat = runner.executer(CONFIG, "motdepasse", journal, dossier=tmp_path)

    assert resultat.statut == "erreur"
    assert resultat.code == 1
    contenu = (tmp_path / "journal.log").read_text(encoding="utf-8")
    assert "ERROR" in contenu
    assert "Moteur termine en erreur" in contenu

def test_le_decodeur_accepte_utf8_et_cp1252():
    """Le journal affichait « NVD (�diteurs) » : les deux encodages doivent être lus."""
    texte = "NVD (éditeurs): 8 new"

    assert runner._decoder(texte.encode("utf-8")) == texte
    assert runner._decoder(texte.encode("cp1252")) == texte
    assert runner._decoder(b"ascii seulement") == "ascii seulement"


def test_le_mode_alerte_passe_le_drapeau_au_moteur():
    """La tâche d'alerte doit lancer le moteur dans son mode, pas le mode rapport."""
    assert runner.MODES["alerte"] == ["--alerte"]
    assert runner.MODES["run"] == []


def test_la_commande_d_alerte_passe_par_l_application():
    """Comme pour --run : pré-vol, verrou, journal et dossier de données restent en place."""
    commande = runner.commande_application("alerte")

    assert commande[-1] == "--alerte"


def test_la_tache_planifiee_prend_pythonw(tmp_path, monkeypatch):
    """Une tâche de fond ne doit pas ouvrir de fenêtre : `pythonw.exe` à côté de l'interpréteur."""
    interpreteur = tmp_path / "python.exe"
    interpreteur.write_bytes(b"")
    (tmp_path / "pythonw.exe").write_bytes(b"")
    monkeypatch.setattr(runner.sys, "executable", str(interpreteur))

    commande = runner.commande_tache("run")

    assert commande[0] == str(tmp_path / "pythonw.exe")
    assert commande[1:] == ["-m", "secdailybrief", "--run"]


def test_sans_pythonw_la_tache_garde_l_interpreteur(tmp_path, monkeypatch):
    """Le passage n'est pas une condition de marche : sans `pythonw.exe`, on garde l'existant."""
    interpreteur = tmp_path / "python.exe"
    interpreteur.write_bytes(b"")
    monkeypatch.setattr(runner.sys, "executable", str(interpreteur))

    assert runner.commande_tache("alerte")[0] == str(interpreteur)


def test_dans_l_executable_fige_la_commande_de_tache_ne_change_pas(tmp_path, monkeypatch):
    """La construction est en `--windowed` : l'exécutable n'ouvre déjà aucune console."""
    executable = tmp_path / "SecDailyBrief.exe"
    executable.write_bytes(b"")
    (tmp_path / "pythonw.exe").write_bytes(b"")
    monkeypatch.setattr(runner.sys, "executable", str(executable))
    monkeypatch.setattr(runner.sys, "frozen", True, raising=False)

    assert runner.commande_tache("run")[0] == str(executable)


def test_le_mode_alerte_est_active_par_defaut(monkeypatch, tmp_path):
    assert configuration.DEFAUTS["alertes_immediates"] is True
    assert configuration.charger(tmp_path)["alertes_immediates"] is True

def test_le_mode_alerte_appelle_bien_la_fonction_d_alerte_du_moteur(monkeypatch):
    """Le 26 novembre, --alerte appelait main() et envoyait un rapport complet."""
    from secdailybrief import __main__ as point_entree

    appels = []

    class ModuleFactice:
        def main(self):
            appels.append("rapport")
            return 0

        def main_alert(self):
            appels.append("alerte")
            return 0

    monkeypatch.setattr(point_entree.engine, "module", lambda: ModuleFactice())
    monkeypatch.setattr(point_entree.logging_setup, "journaliser", lambda chemin: None)

    assert point_entree.executer_moteur("alerte") == 0
    assert appels == ["alerte"]
    assert point_entree.executer_moteur("rapport") == 0
    assert appels == ["alerte", "rapport"]


# --- Canaux d'alerte : courriel, Slack, Discord, Telegram -----------------------------------

def test_les_canaux_suivent_les_cases_et_les_secrets():
    config = {"alerte_slack": True, "alerte_discord": False, "alerte_telegram": True}
    jetons = {"slack_webhook": "https://hooks.slack.com/x",
              "telegram_token": "T", "telegram_chat": "42"}

    cibles = runner.canaux_alerte(config, jetons)

    assert [c["type"] for c in cibles] == ["slack", "telegram"]
    assert cibles[0]["url"].startswith("https://hooks.slack.com/")
    assert cibles[1]["chat"] == "42"


def test_une_case_cochee_sans_secret_ne_cree_pas_de_canal():
    """Cocher Slack sans webhook ne doit pas produire un canal vide."""
    config = {"alerte_slack": True, "alerte_discord": True, "alerte_telegram": True}

    assert runner.canaux_alerte(config, {}) == []


def test_les_webhooks_et_le_courriel_passent_par_le_tube(tmp_path):
    config = dict(CONFIG)
    config.update({"alerte_mail": False, "alerte_slack": True})
    jetons = {"slack_webhook": "https://hooks.slack.com/x"}

    env = runner.environnement(config, "motdepasse", tmp_path, jetons)
    secrets = runner.secrets_enfant(config, "motdepasse", jetons)

    assert env["ALERT_MAIL"] == "0"
    assert "WEBHOOKS" not in env and "EMAIL_PASSWORD" not in env
    assert json.loads(secrets["WEBHOOKS"])[0]["url"] == "https://hooks.slack.com/x"
    # Aucun secret ne doit fuir dans une variable héritée du shell.
    assert secrets["EMAIL_PASSWORD"] == "motdepasse"

# --- Boutons « Sources » et « Liens » du panneau -------------------------------------------

def test_les_verifications_du_moteur_ont_un_mode():
    """Sans entrée dans MODES, les boutons ne lançaient rien."""
    assert runner.MODES["sources"] == ["--check-feeds"]
    assert runner.MODES["liens"] == ["--check-links"]


def test_seuls_les_modes_qui_envoient_exigent_le_mot_de_passe():
    """Tester les sources n'envoie aucun courriel : le mot de passe n'a rien à y faire."""
    assert runner.exige_mot_de_passe("run")
    assert runner.exige_mot_de_passe("alerte")
    assert not runner.exige_mot_de_passe("sources")
    assert not runner.exige_mot_de_passe("liens")
    assert not runner.exige_mot_de_passe("preview")


def test_l_application_accepte_les_drapeaux_du_moteur(monkeypatch):
    """L'exécutable figé rejetait « --check-feeds » : unrecognized arguments."""
    from secdailybrief import __main__ as point_entree

    appels = []
    monkeypatch.setattr(point_entree, "executer_moteur", lambda mode: appels.append(mode) or 0)

    assert point_entree.main(["--moteur", "--check-feeds"]) == 0
    assert point_entree.main(["--moteur", "--check-links"]) == 0
    assert point_entree.main(["--moteur", "--alerte"]) == 0
    assert appels == ["sources", "liens", "alerte"]


def test_un_moteur_absent_n_est_pas_un_verrou_indisponible(tmp_path, monkeypatch):
    """S-21 : `Popen` vivait dans le try du verrou ; un interpreteur disparu disait « verrou »."""
    monkeypatch.setattr(runner, "reseau_disponible", lambda *a, **k: True)
    monkeypatch.setattr(runner.engine, "verifier", lambda: None)
    monkeypatch.setattr(runner.historique, "enregistrer", lambda *a, **k: None)

    def absent(*a, **k):
        raise FileNotFoundError("interpreteur absent")

    monkeypatch.setattr(runner.subprocess, "Popen", absent)
    journal = logging_setup.journaliser(tmp_path / "journal.log")

    resultat = runner.executer(CONFIG, "motdepasse", journal, dossier=tmp_path)

    assert resultat.statut == "erreur"
    contenu = (tmp_path / "journal.log").read_text(encoding="utf-8")
    assert "Moteur non lance" in contenu
    assert "Verrou indisponible" not in contenu


def test_un_verrou_impossible_ne_remonte_pas(tmp_path, monkeypatch):
    """S-21 : `lock.instance_unique` est un `@contextmanager` ; son corps leve a `__enter__`."""
    monkeypatch.setattr(runner, "reseau_disponible", lambda *a, **k: True)
    monkeypatch.setattr(runner.engine, "verifier", lambda: None)
    monkeypatch.setattr(runner.historique, "enregistrer", lambda *a, **k: None)

    @contextlib.contextmanager
    def verrou_impossible(nom=None):
        raise OSError(13, "dossier de verrou non prive")
        yield True

    monkeypatch.setattr(runner.lock, "instance_unique", verrou_impossible)
    journal = logging_setup.journaliser(tmp_path / "journal.log")

    resultat = runner.executer(CONFIG, "motdepasse", journal, dossier=tmp_path)

    assert resultat.statut == "erreur"
    contenu = (tmp_path / "journal.log").read_text(encoding="utf-8")
    assert "Verrou indisponible" in contenu


def test_un_argument_invalide_pour_popen_est_un_moteur_non_lance(tmp_path, monkeypatch):
    """S-21 : `ValueError` de `Popen` (octet NUL) n'etait rattrape par personne."""
    monkeypatch.setattr(runner, "reseau_disponible", lambda *a, **k: True)
    monkeypatch.setattr(runner.engine, "verifier", lambda: None)
    monkeypatch.setattr(runner.historique, "enregistrer", lambda *a, **k: None)

    def refuse(*a, **k):
        raise ValueError("embedded null byte")

    monkeypatch.setattr(runner.subprocess, "Popen", refuse)
    journal = logging_setup.journaliser(tmp_path / "journal.log")

    resultat = runner.executer(CONFIG, "motdepasse", journal, dossier=tmp_path)

    assert resultat.statut == "erreur"
    contenu = (tmp_path / "journal.log").read_text(encoding="utf-8")
    assert "Moteur non lance" in contenu


def test_executer_moteur_appelle_les_bonnes_fonctions(monkeypatch):
    from secdailybrief import __main__ as point_entree

    appels = []

    class Module:
        def check_feeds(self):
            appels.append("feeds")
            return 0

        def check_country_links(self):
            appels.append("liens")
            return 0

        def main(self):
            appels.append("rapport")
            return 0

        def main_alert(self):
            appels.append("alerte")
            return 0

    monkeypatch.setattr(point_entree.engine, "module", lambda: Module())
    monkeypatch.setattr(point_entree.logging_setup, "journaliser", lambda chemin: None)

    point_entree.executer_moteur("sources")
    point_entree.executer_moteur("liens")
    point_entree.executer_moteur("rapport")

    assert appels == ["feeds", "liens", "rapport"]


def test_le_mode_liens_appelle_le_contrat_reel_du_moteur(monkeypatch):
    """Le moteur expose `check_country_links`, pas `check_links`.

    Le faux module du test precedent portait `check_links` : il certifiait un contrat qui
    n'existe pas, et le bouton « Verifier les liens » levait un AttributeError en vrai.
    """
    from types import SimpleNamespace

    from secdailybrief import __main__ as point_entree

    moteur = SimpleNamespace(check_country_links=lambda: 17)
    monkeypatch.setattr(point_entree.engine, "module", lambda: moteur)

    assert point_entree.executer_moteur("liens") == 17

# --- Remarques sur runner.py --------------------------------------------------------------

def _config(**extra):
    base = {"email_user": "a@b.c", "timezone": "Europe/Brussels"}
    base.update(extra)
    return base


def test_environnement_fonctionne_sans_journal(tmp_path):
    """Il levait un NameError dans le chemin de secours des certificats : l'aide devenait une panne."""
    from pathlib import Path

    from secdailybrief import runner

    env = runner.environnement(_config(), "motdepasse", Path("."), {})
    secrets = runner.secrets_enfant(_config(), "motdepasse", {})
    assert "EMAIL_PASSWORD" not in env
    assert secrets["EMAIL_PASSWORD"] == "motdepasse"


def test_sans_cacert_l_environnement_ne_leve_pas(tmp_path, monkeypatch):
    from pathlib import Path

    from secdailybrief import runner

    monkeypatch.setattr("certifi.where", lambda: str(tmp_path / "absent.pem"))
    env = runner.environnement(_config(), "x", Path("."), {})
    assert "REQUESTS_CA_BUNDLE" not in env      # absent : rien n'est pose, rien ne casse


def test_une_cle_api_vient_du_magasin_chiffre(tmp_path, monkeypatch):
    from secdailybrief import runner

    secrets = runner.secrets_enfant(_config(nvd_api_key="depuis-config"), "x",
                                    {"nvd_api_key": "depuis-coffre"})
    assert secrets["NVD_API_KEY"] == "depuis-coffre"


def test_une_cle_api_restee_dans_config_est_signalee(tmp_path):
    from secdailybrief import runner

    journal = logging.getLogger("test-runner-revue")
    enregistre = []
    journal.warning = lambda *a, **k: enregistre.append(a[0] % a[1:] if len(a) > 1 else a[0])

    secrets = runner.secrets_enfant(_config(github_token="en-clair"), "x", {}, journal)

    assert secrets["GITHUB_TOKEN"] == "en-clair"          # compatibilite : la cle passe encore
    assert any("config.json" in message for message in enregistre)   # mais on le dit


def test_les_variables_heritees_de_secrets_ne_passent_pas(tmp_path, monkeypatch):
    """Une variable parasite de l'hote ferait passer une cle qu'on croyait absente."""
    from pathlib import Path

    from secdailybrief import runner

    monkeypatch.setenv("GITHUB_TOKEN", "jeton-de-l-hote")
    monkeypatch.setenv("NVD_API_KEY", "cle-de-l-hote")
    env = runner.environnement(_config(), "x", Path("."), {})
    assert "GITHUB_TOKEN" not in env
    assert "NVD_API_KEY" not in env

def test_un_moteur_qui_ne_rend_pas_la_main_est_arrete(tmp_path, monkeypatch):
    """Sans delai maximal, la fenetre restait desarmee jusqu'a sa fermeture, sans message."""
    import time

    lent = tmp_path / "lent.py"
    lent.write_text("import time\ntime.sleep(60)\n", encoding="utf-8")
    monkeypatch.setattr(runner, "commande_moteur",
                        lambda mode="run": [sys.executable, str(lent)])
    monkeypatch.setattr(runner, "reseau_disponible", lambda *a, **k: True)
    monkeypatch.setattr(runner, "DELAI_MAX", 1)
    monkeypatch.setattr(runner, "DELAI_GRACE", 2)
    journal = logging_setup.journaliser(tmp_path / "journal.log")

    depart = time.monotonic()
    resultat = runner.executer(CONFIG, "motdepasse", journal, dossier=tmp_path)
    ecoule = time.monotonic() - depart

    assert resultat.statut == "delai"
    assert ecoule < 15, "le moteur devait etre arrete, pas attendu"
    assert "arret demande" in (tmp_path / "journal.log").read_text(encoding="utf-8")


def test_le_resultat_ne_garde_que_la_fin_de_la_sortie(tmp_path, monkeypatch):
    """Un moteur bavard ne doit pas remplir la mémoire : le journal garde tout, le résultat la fin."""
    faux_moteur = tmp_path / "faux_moteur.py"
    faux_moteur.write_text(
        "for numero in range(1, 501):\n"
        "    print(f'INFO ligne {numero}')\n", encoding="utf-8")
    monkeypatch.setattr(runner, "commande_moteur",
                        lambda mode="run": [sys.executable, str(faux_moteur)])
    monkeypatch.setattr(runner, "reseau_disponible", lambda *a, **k: True)
    journal = logging_setup.journaliser(tmp_path / "journal.log")

    resultat = runner.executer(CONFIG, "motdepasse", journal, dossier=tmp_path)

    assert resultat.statut == "ok"
    assert len(resultat.lignes) == runner.LIGNES_MAX
    assert resultat.lignes[-1] == "INFO ligne 500"
    assert resultat.lignes[0] == "INFO ligne %d" % (500 - runner.LIGNES_MAX + 1)
    # Le journal, lui, n'a rien perdu.
    contenu = (tmp_path / "journal.log").read_text(encoding="utf-8")
    assert "ligne 1" in contenu
    assert "ligne 500" in contenu


def test_la_sonde_ne_telecharge_pas_le_corps(monkeypatch):
    """Le corps des témoins ne sert à rien : 1,9 Mo de JSON partaient à chaque exécution."""
    appels = []
    fermetures = []

    class Reponse:
        status_code = 200

        def close(self):
            fermetures.append(True)

    def faux_get(url, **options):
        appels.append((url, options))
        return Reponse()

    monkeypatch.setattr(runner.requests, "get", faux_get)

    assert runner._sonde("https://exemple.test/feed", 5) is True
    assert appels[0][1]["stream"] is True
    assert appels[0][1]["timeout"] == 5
    assert fermetures == [True]


def test_la_sonde_ferme_la_reponse_meme_sur_erreur(monkeypatch):
    fermetures = []

    class Reponse:
        status_code = 503

        def close(self):
            fermetures.append(True)

    monkeypatch.setattr(runner.requests, "get", lambda url, **options: Reponse())

    assert runner._sonde("https://exemple.test/feed", 5) is False
    assert fermetures == [True]


def test_reseau_absent_apres_tous_les_essais(monkeypatch):
    appels = []

    def faux_get(url, **options):
        appels.append(url)
        raise runner.requests.ConnectionError("injoignable")

    monkeypatch.setattr(runner.requests, "get", faux_get)

    assert runner.reseau_disponible(("a", "b"), essais=2) is False
    assert appels == ["a", "b", "a", "b"]


def test_le_premier_temoin_qui_repond_suffit(monkeypatch):
    appels = []

    class Reponse:
        status_code = 200

        def close(self):
            pass

    def faux_get(url, **options):
        appels.append(url)
        if url == "a":
            raise runner.requests.Timeout("trop lent")
        return Reponse()

    monkeypatch.setattr(runner.requests, "get", faux_get)

    assert runner.reseau_disponible(("a", "b"), essais=2) is True
    assert appels == ["a", "b"]


# --- M-8 et M-9 : journal du binaire figé, et trace d'un run refusé ------------------------


def test_le_moteur_ne_rouvre_pas_le_journal_du_parent(monkeypatch):
    """M-8 : deux RotatingFileHandler sur journal.log faisaient perdre la rotation."""
    from secdailybrief import __main__ as point_entree

    def interdit(*a, **k):
        raise AssertionError("le processus --moteur ne doit pas ouvrir le journal")

    class ModuleEnPanne:
        def main(self):
            raise OSError("moteur casse")

    monkeypatch.setattr(point_entree.engine, "module", lambda: ModuleEnPanne())
    monkeypatch.setattr(point_entree.logging_setup, "journaliser", interdit)

    assert point_entree.executer_moteur("rapport") == 1


def test_un_run_refuse_est_inscrit_dans_l_historique(monkeypatch):
    """M-9 : une alerte tombée pendant un rapport disparaissait sans aucune trace."""
    @contextlib.contextmanager
    def occupe(nom=None):
        yield False

    monkeypatch.setattr(runner.lock, "instance_unique", occupe)

    resultat = runner.executer(CONFIG, "", logging.getLogger("test"), mode="alerte")

    assert resultat.statut == "deja_en_cours"
    assert historique.charger()[-1]["statut"] == "deja_en_cours"


def test_les_secrets_ne_sont_pas_journalises(tmp_path, monkeypatch):
    """Une ligne du moteur qui porte le mot de passe ou un webhook ne doit pas finir au journal."""
    faux = tmp_path / "faux_moteur.py"
    faux.write_text(
        "print('ERROR webhook https://hooks.slack.com/services/SENTINELLE-JETON')\n"
        "print('WARNING mot de passe SENTINELLE-MOTDEPASSE')\n",
        encoding="utf-8")
    monkeypatch.setattr(runner, "commande_moteur",
                        lambda mode="run": [sys.executable, str(faux)])
    monkeypatch.setattr(runner, "reseau_disponible", lambda *a, **k: True)
    journal = logging_setup.journaliser(tmp_path / "journal.log")

    resultat = runner.executer(
        CONFIG, "SENTINELLE-MOTDEPASSE", journal, dossier=tmp_path,
        jetons={"slack_webhook": "https://hooks.slack.com/services/SENTINELLE-JETON"})

    contenu = (tmp_path / "journal.log").read_text(encoding="utf-8")
    assert "SENTINELLE-MOTDEPASSE" not in contenu
    assert "SENTINELLE-JETON" not in contenu
    assert "***" in contenu
    assert all("SENTINELLE" not in ligne for ligne in resultat.lignes)

def test_la_cle_vulncheck_part_par_le_tube():
    """Le jeton VulnCheck suit le meme chemin que les quatre autres cles d'API."""
    secrets = runner.secrets_enfant(CONFIG, "", {"vulncheck_api_key": "jeton-vulncheck-0123456789"})

    assert secrets["VULNCHECK_API_KEY"] == "jeton-vulncheck-0123456789"
def test_une_cle_vulncheck_restee_dans_config_est_masquee():
    """Une cle lue dans config.json (ancien emplacement) ne doit pas reapparaitre au journal."""
    secrets = runner._secrets_a_masquer(
        {"vulncheck_api_key": "VULNCHECK-KEY-0123456789"}, "", None)

    assert "VULNCHECK-KEY-0123456789" in secrets

def test_un_secret_court_est_masque(tmp_path):
    """C-101 : un mot de passe de sept caracteres ne doit pas survivre au masquage."""
    secrets = runner._secrets_a_masquer({"nvd_api_key": "k"}, "weak123", None)

    assert "weak123" in secrets
    assert "weak123" not in runner._masquer("erreur SMTP : weak123 refuse", secrets)


def test_un_secret_tres_court_masque_la_ligne_sans_la_mutiler():
    secrets = runner._secrets_a_masquer({"nvd_api_key": "k"}, "ab", None)

    assert runner._masquer("erreur SMTP : ab refuse", secrets) == "[ligne masquee : secret court]"
    assert runner._masquer("ligne sans secret", secrets) == "ligne sans secret"


def test_pas_d_operande_duplique():
    """Un `or A` duplique est du code mort : le test le refuse dans le lanceur (m-2)."""
    import ast

    arbre = ast.parse((RACINE / "src" / "secdailybrief" / "runner.py")
                      .read_text(encoding="utf-8"))
    for noeud in ast.walk(arbre):
        if isinstance(noeud, ast.BoolOp):
            operandes = [ast.dump(valeur) for valeur in noeud.values]
            assert len(operandes) == len(set(operandes)), "operande duplique dans un BoolOp"


def test_l_exception_http_du_webhook_est_transmise(tmp_path, monkeypatch):
    config = dict(CONFIG)
    monkeypatch.setenv("WEBHOOKS_HTTP", "1")
    assert runner.environnement(config, "motdepasse", tmp_path)["WEBHOOKS_HTTP"] == "1"

    monkeypatch.delenv("WEBHOOKS_HTTP")
    assert "WEBHOOKS_HTTP" not in runner.environnement(config, "motdepasse", tmp_path)

def test_le_drainage_masque_l_url_du_webhook_dans_une_exception():
    """C-1 (audit du 14 decembre) : une exception qui cite l'URL du webhook ne l'ecrit pas au journal."""
    url = "https://hooks.slack.com/services/T000/B000/TOPSECRET"
    masques = runner._secrets_a_masquer({}, "motdepasse", {"slack_webhook": url})
    lignes: list[str] = []
    journal = logging.getLogger("test-drainage-webhook")

    runner._drainer([f"ERROR Echec du moteur : {url}\n".encode()], lignes, journal, masques)

    texte = " ".join(lignes)
    assert url not in texte
    assert "***" in texte


def test_le_fuseau_par_defaut_du_lanceur_vient_de_la_configuration(tmp_path, monkeypatch):
    """B-11 (audit du 14 decembre) : une seule definition du fuseau par defaut."""
    monkeypatch.setattr(configuration, "FUSEAU_PAR_DEFAUT", "Asia/Tokyo")
    env = runner.environnement(
        {"email_user": "bot@example.com", "timezone": ""}, "", tmp_path,
        journal=logging.getLogger("test-fuseau"))

    assert env["TZ"] == "Asia/Tokyo"

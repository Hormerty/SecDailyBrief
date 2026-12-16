"""Vérifie que le moteur épinglé expose encore tout ce dont l'application dépend.

C'est le prix de l'épinglage : l'application injecte sa configuration dans veille.py de
l'extérieur - elle réaffecte STACK_PRODUCTS puis reconstruit RE_STACK avec _pattern().
Un renommage côté moteur casserait donc l'application sans casser le moteur. Ici, la
casse se produit à la compilation, pas chez un utilisateur.
"""
from __future__ import annotations

import errno
import inspect
import json
import os
import sys

import pytest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

RACINE = Path(__file__).resolve().parent.parent
VENDOR = RACINE / "vendor"
sys.path.insert(0, str(VENDOR))

import veille  # noqa: E402  (import après l'ajout du chemin)
from secdailybrief import paths  # noqa: E402


@pytest.fixture(autouse=True)
def _webhooks_http(monkeypatch):
    """Ces tests eprouvent la forme des canaux avec http : l'exception explicite est activee."""
    monkeypatch.setenv("WEBHOOKS_HTTP", "1")


@pytest.fixture(autouse=True)
def _resolution_publique(monkeypatch):
    """Les noms de test ne resolvent pas : le moteur vendu les voit publics."""
    if hasattr(veille, "_resoudre_adresses"):
        monkeypatch.setattr(veille, "_resoudre_adresses", lambda hote: {"93.184.216.34"})


def test_moteur_present_et_verrouille():
    verrou = json.loads((VENDOR / "engine.json").read_text(encoding="utf-8"))
    assert verrou["commit"], "le verrou doit citer le commit épinglé"
    assert verrou["sha256"], "le verrou doit citer l'empreinte"
    assert Path(veille.__file__).resolve() == (VENDOR / "veille.py").resolve()


def test_points_accroche_utilises_par_l_application():
    for nom in ("STACK_PRODUCTS", "RE_STACK", "_pattern", "detect_stack",
                "main", "validate_config", "render_html", "send_email",
                # Les trois modes appeles par `executer_moteur` : le nom se verifie ici,
                # pas dans un faux module (`check_links` n'a jamais existe).
                "check_feeds", "check_country_links", "main_alert"):
        assert hasattr(veille, nom), f"le moteur n'expose plus {nom}"
    assert isinstance(veille.STACK_PRODUCTS, dict)


def test_chaque_source_du_moteur_a_un_poids():
    """Le moteur doit ponderer chaque source : une absente vaut 0 et sort plus bas.

    Le moteur lui-meme a le meme controle ; celui-ci le rejoue sur le fichier **vendorise**,
    donc dans la suite de l'application et dans le job `revue` avant toute publication.
    """
    noms = {source["name"] for source in veille.RSS_SOURCES}
    manquants = sorted(noms - set(veille.SOURCE_WEIGHTS))
    assert not manquants, f"sources sans poids : {manquants}"


def test_le_moteur_epingle_suit_le_flux_safeonweb_vivant():
    """L'ancienne adresse /fr/rss.xml repond 200 mais ne publie plus depuis aout 2025.

    Le moteur corrige l'URL ; l'application verifie la copie **vendorisee**, parce que ce sont
    ses octets qui partent dans les archives. Rouge sur l'ancienne epingle, vert sur la
    nouvelle, comme le veut `docs/RELEASE.md` : sinon le correctif ne serait prouve que dans
    le depot du moteur, pas dans le binaire livre.
    """
    source = next(s for s in veille.RSS_SOURCES if s["name"] == "Safeonweb (Belgique)")
    assert source["url"] == "https://safeonweb.be/fr/rss"


def test_degrade_et_apercu_disponibles():
    assert callable(veille.degradation_reason)
    assert callable(veille._preview_state)
    assert hasattr(veille, "PREVIEW")
    assert hasattr(veille, "SEND_IF_DEGRADED")


def test_injection_de_la_stack_fonctionne():
    """Le mécanisme même de l'application : remplacer la stack sans toucher au moteur."""
    stack, regex = dict(veille.STACK_PRODUCTS), dict(veille.RE_STACK)
    try:
        veille.STACK_PRODUCTS["Zabbix"] = ["zabbix"]
        veille.RE_STACK = {nom: veille._pattern(mots)
                           for nom, mots in veille.STACK_PRODUCTS.items()}
        assert "Zabbix" in veille.detect_stack("Zabbix 7.0.4 fixes a critical RCE")
    finally:
        veille.STACK_PRODUCTS.clear()
        veille.STACK_PRODUCTS.update(stack)
        veille.RE_STACK.clear()
        veille.RE_STACK.update(regex)


def test_perimetre_editable_disponible():
    """L'application n'injecte plus la stack à la main : elle écrit config.json.

    Ce chemin remplace le monkey-patch de STACK_PRODUCTS / RE_STACK, qui dépendait de noms
    internes. S'il disparaît, la configuration de l'utilisateur ne s'applique plus du tout.
    """
    for nom in ("charger_configuration", "valider_configuration", "ConfigurationError"):
        assert hasattr(veille, nom), f"le moteur n'expose plus {nom}"
    assert isinstance(veille.CONFIG_FILE, str) and veille.CONFIG_FILE


def test_l_import_du_moteur_ne_lit_pas_la_configuration(tmp_path):
    """S-17 : l'application suppose un import muet, même avec un périmètre cassé.

    `engine.module()` est appelé par le docteur et par chaque run ; si le moteur se remettait
    à lire `config.json` à l'import, une configuration invalide ferait mourir le démarrage
    (et cette suite resterait verte sans ce test). Le chargement explicite, lui, doit refuser.
    """
    import os
    import subprocess

    fichier = tmp_path / "perimetre.json"
    fichier.write_text("{ pas du json", encoding="utf-8")
    env = dict(os.environ, CONFIG_FILE=str(fichier))

    importe = subprocess.run([sys.executable, "-c", "import veille; print('import ok')"],
                             capture_output=True, text=True, cwd=str(VENDOR), env=env,
                             timeout=120)
    assert importe.returncode == 0, importe.stderr
    assert "import ok" in importe.stdout

    charge = subprocess.run([sys.executable, "-c", "import veille; veille.charger_perimetre()"],
                            capture_output=True, text=True, cwd=str(VENDOR), env=env,
                            timeout=120)
    assert charge.returncode != 0
    assert "ConfigurationError" in charge.stderr


def test_fuseau_resolu_et_jamais_utc():
    """Sur Windows sans tzdata, le moteur retombe silencieusement sur UTC."""
    assert ZoneInfo("Europe/Brussels").key == "Europe/Brussels"
    assert str(veille.TZ) != "UTC", "le moteur est retombé sur UTC : tzdata manque"


def test_le_moteur_refuse_une_section_nulle_et_l_application_aussi(tmp_path):
    """Le contrat que l'application promet : refuser ce que le moteur refuse.

    Le moteur lit `perimetre.json` au démarrage du run : une section présente et nulle leve
    ConfigurationError. `valider_perimetre` doit donc la refuser aussi, sinon il declare sain
    un fichier qui echouera a 06:00 - c'est exactement ce que 1.7.14 a corrige pour
    `targets: []`, et le meme oubli restait pour `null`.
    """
    import os
    import subprocess

    from secdailybrief import config

    for section in ("countries", "stack", "targets"):
        fichier = tmp_path / f"{section}.json"
        fichier.write_text(json.dumps({section: None}), encoding="utf-8")
        resultat = subprocess.run(
            [sys.executable, "-c", "import veille; veille.charger_perimetre()"],
            capture_output=True, text=True, cwd=str(VENDOR),
            env=dict(os.environ, CONFIG_FILE=str(fichier)),
            timeout=120)
        assert resultat.returncode != 0, f"le moteur accepte {section}: null"
        assert "ConfigurationError" in resultat.stderr, (section, resultat.stderr[-300:])
        assert config.valider_perimetre({section: None}), f"l'application accepte {section}: null"


def test_les_deux_validateurs_de_perimetre_disent_la_meme_chose():
    """A15-M3 : l'application ne doit déclarer sain que ce que le moteur accepte."""
    from secdailybrief import config

    fiche = {"flag": "FR", "name": "France", "keywords": ["france"],
             "links": [["ANSSI", "https://www.cert.ssi.gouv.fr/"]]}
    echanti = {
        "valide": {"countries": {"FR": fiche}, "stack": {"Box": ["box"]},
                   "targets": ["struts"]},
        "pays_sans_links": {"countries": {"FR": {"flag": "FR", "name": "France",
                                                "keywords": ["france"]}}},
        "lien_http": {"countries": {"FR": {**fiche, "links": [["x", "http://exemple.test"]]}}},
        "commentaire": {"_commentaire": "note", "stack": {}},
        "stack_null": {"stack": None},
        "stack_produit_null": {"stack": {"Box": None}},
        "cibles_vides": {"targets": []},
        "pays_vide": {"countries": {}},
        "pays_null": {"countries": {"FR": None}},
        "keywords_vides": {"countries": {"FR": {**fiche, "keywords": []}}},
    }
    for nom, perimetre in echanti.items():
        problemes = config.valider_perimetre(perimetre)
        try:
            veille.valider_configuration(perimetre)
            refuse_par_le_moteur = False
        except veille.ConfigurationError:
            refuse_par_le_moteur = True
        assert bool(problemes) == refuse_par_le_moteur, (
            nom, problemes, refuse_par_le_moteur)


def test_le_moteur_epingle_ne_compte_plus_comme_affiche_un_article_coupe():
    """A15-M4 : `liens_affiches` doit suivre les articles reellement rendus."""
    articles = []
    for rang in range(3):
        articles.append(veille.Article(
            source="Alertes", title=f"Article {rang}",
            link=f"https://exemple.test/{rang}",
            date=datetime.now(timezone.utc), score=50 - rang))
    groupes = {"Alertes": articles}

    liens = veille.liens_affiches(groupes, 2)

    assert "https://exemple.test/2" not in liens


# --- S2 : l'empreinte du moteur est vérifiée avant de l'exécuter ----------------------

def test_le_moteur_epingle_est_conforme():
    from secdailybrief import engine

    assert engine.verifier() is None


def test_un_moteur_modifie_est_refuse(tmp_path, monkeypatch):
    """Le diagnostic vérifiait l'empreinte, aucun chemin d'exécution ne le faisait."""
    import hashlib

    from secdailybrief import engine

    (tmp_path / "veille.py").write_text("# moteur trafique\n", encoding="utf-8")
    (tmp_path / "engine.json").write_text(
        json.dumps({"commit": "a" * 40, "octets": 17,
                    "sha256": hashlib.sha256(b"autre chose").hexdigest()}),
        encoding="utf-8")

    monkeypatch.setattr(engine, "dossier", lambda: tmp_path)
    souci = engine.verifier()

    assert souci and "empreinte" in souci


def test_un_moteur_sans_verrou_est_refuse(tmp_path, monkeypatch):
    from secdailybrief import engine

    (tmp_path / "veille.py").write_text("# moteur\n", encoding="utf-8")
    monkeypatch.setattr(engine, "dossier", lambda: tmp_path)

    assert engine.verifier() == "engine.json introuvable"


def test_le_module_est_execute_depuis_les_octets_verifies(tmp_path, monkeypatch):
    """Une seule lecture sert au hash et à l'exécution : pas de fenêtre entre les deux."""
    import hashlib
    import sys

    from secdailybrief import engine

    source = b"VALEUR = 42\n"
    (tmp_path / "veille.py").write_bytes(source)
    (tmp_path / "engine.json").write_text(json.dumps({
        "commit": "a" * 40, "octets": len(source),
        "sha256": hashlib.sha256(source).hexdigest()}), encoding="utf-8")
    monkeypatch.setattr(engine, "dossier", lambda: tmp_path)
    monkeypatch.setattr(engine, "_module", None)
    ancien = sys.modules.get("veille")
    try:
        moteur = engine.module()
        assert moteur.VALEUR == 42
        assert moteur.__file__ == str(tmp_path / "veille.py")
    finally:
        if ancien is not None:
            sys.modules["veille"] = ancien
        else:
            sys.modules.pop("veille", None)


def test_un_moteur_trafique_n_est_pas_execute(tmp_path, monkeypatch):
    """Le contrôle et l'exécution portent sur les mêmes octets : un fichier changé est refusé."""
    import hashlib
    import sys

    import pytest

    from secdailybrief import engine

    (tmp_path / "veille.py").write_bytes(b"LEVER = True\n")
    (tmp_path / "engine.json").write_text(json.dumps({
        "commit": "a" * 40, "octets": 13,
        "sha256": hashlib.sha256(b"autre chose").hexdigest()}), encoding="utf-8")
    monkeypatch.setattr(engine, "dossier", lambda: tmp_path)
    monkeypatch.setattr(engine, "_module", None)
    ancien = sys.modules.get("veille")
    try:
        with pytest.raises(RuntimeError, match="empreinte"):
            engine.module()
        assert "LEVER" not in sys.modules
    finally:
        if ancien is not None:
            sys.modules["veille"] = ancien
        else:
            sys.modules.pop("veille", None)


def test_une_execution_refuse_un_moteur_non_conforme(tmp_path, monkeypatch):
    import subprocess

    from secdailybrief import engine, logging_setup, runner

    def interdit(*args, **kwargs):
        raise AssertionError("le moteur a été lancé malgré une empreinte non conforme")

    # Sans cet interdit, la preuve inverse lançait un vrai rapport : 4 min 34 de réseau, et le
    # test passait pour de mauvaises raisons.
    monkeypatch.setattr(subprocess, "Popen", interdit)
    monkeypatch.setattr(engine, "verifier", lambda: "empreinte differente du verrou")
    monkeypatch.setattr(runner.lock, "instance_unique", _libre)
    monkeypatch.setattr(runner, "reseau_disponible", lambda *a, **k: True)
    journal = logging_setup.journaliser(tmp_path / "journal.log")
    reglages = {"email_user": "a@b.c", "timezone": "Europe/Brussels",
                "heure": "07:00", "window_hours": "27", "smtp_security": "ssl",
                "consentement": True}

    resultat = runner.executer(reglages, "motdepasse", journal, dossier=tmp_path)

    assert resultat.statut == "moteur"


def _libre():
    import contextlib

    @contextlib.contextmanager
    def verrou():
        yield True

    return verrou()


# --- Invariants moteur que l'application depend de la copie vendorisee -----------------------
# `docs/RELEASE.md` : un test vert dans le depot moteur ne prouve pas que les octets livres
# portent le correctif. Ces trois tests lisent `vendor/veille.py` et etaient rouges sur
# l'epingle precedente (8e3ab36).

def _article_vendorise(source="X", lien="https://example.com/1", cves=(), tags="", score=0):
    return veille.Article(source=source, title="t", link=lien,
                          date=datetime(2026, 12, 10, tzinfo=timezone.utc),
                          tags=tags, cves=cves, score=score)


def test_la_corroboration_vendorisee_compte_par_cve():
    """Deux CVE a deux sources ne font pas trois sources : le maximum, pas l'union."""
    article = _article_vendorise(cves=("CVE-2026-0001", "CVE-2026-0002"), score=10)
    veille.apply_corroboration(
        {"X": [article]},
        {"CVE-2026-0001": {"A", "B"}, "CVE-2026-0002": {"A", "C"}})
    assert article.corroborated == 2
    assert article.score == 10


def test_la_fusion_vendorisee_annote_toutes_les_cve():
    """L'article fusionne annote les deux articles conserves, pas seulement le premier."""
    premier = _article_vendorise(source="A", lien="https://example.com/a1",
                                 cves=("CVE-2026-1001",), score=10)
    second = _article_vendorise(source="B", lien="https://example.com/b1",
                                cves=("CVE-2026-1002",), score=10)
    fusion = _article_vendorise(source="C", lien="https://example.com/c1",
                                cves=("CVE-2026-1001", "CVE-2026-1002"),
                                tags="⚡", score=10)

    veille.group_articles([([premier], None), ([second], None), ([fusion], None)])

    assert premier.also_covered == [("C", "https://example.com/c1")]
    assert second.also_covered == [("C", "https://example.com/c1")]
    assert "⚡" in premier.tags and "⚡" in second.tags


def test_la_copie_vendorisee_porte_les_contrats_de_1_8_43(monkeypatch):
    """S-05, S-07, S-12, S-18 : les invariants dont l'application depend, dans le module livre.

    Le pin SHA protege les octets, pas les contrats : un re-pin peut revenir a un moteur sans
    `SECRETS_RECUS`, sans marqueur ou qui suit une redirection, et la suite resterait verte alors
    que `__main__._deplacer_secrets` retomberait silencieusement dans l'ancien chemin.
    """
    assert isinstance(veille.SECRETS_RECUS, dict)
    assert veille.MARQUEUR_DERNIERE_VEILLE == "derniere_veille.json"
    assert veille.CorpsLu("https://exemple.test/", b"x").donnees == b"x"

    assert paths.NOM_MARQUEUR_DERNIERE_VEILLE == veille.MARQUEUR_DERNIERE_VEILLE
    assert (paths.NOM_VERROU_MOTEUR
            == inspect.signature(veille.verrou_etat).parameters["nom"].default)

    # `_secret` lit la memoire du lanceur avant l'environnement.
    monkeypatch.delenv("NVD_API_KEY", raising=False)
    monkeypatch.setitem(veille.SECRETS_RECUS, "NVD_API_KEY", "depuis-la-memoire")
    assert veille._secret("NVD_API_KEY") == "depuis-la-memoire"

    # Un webhook qui redirige n'est pas suivi : une seule requete, puis un refus.
    appels = []

    class Reponse:
        status_code = 302
        headers = {}

        def close(self):
            return None

    def faux_post(url, **options):
        appels.append(options)
        return Reponse()

    monkeypatch.setattr(veille.requests, "post", faux_post)
    monkeypatch.setattr(veille.time, "sleep", lambda secondes: None)

    assert veille._poster_webhook("https://exemple.test/hook", {}) == (302, "")
    assert len(appels) == 1
    assert appels[0].get("allow_redirects") is False


def _alerte_vendorisee_isolee(monkeypatch, article):
    """Neutralise collecte et enrichissement : seul le chemin de livraison reste a tester."""
    monkeypatch.setattr(veille, "validate_config", lambda smtp_requis=True: {})
    monkeypatch.setattr(veille, "load_alert_state", lambda: (["deja-vu"], True))
    monkeypatch.setattr(veille, "create_session", object)
    monkeypatch.setattr(veille, "demarrer_budget", lambda: None)
    monkeypatch.setattr(veille, "sources_alerte", lambda: [])
    monkeypatch.setattr(veille, "fetch_mirage_stats", lambda session: {})
    monkeypatch.setattr(veille, "enrich_with_mirage", lambda groupes, stats: None)
    monkeypatch.setattr(veille, "open_db", lambda: None)
    monkeypatch.setattr(veille, "record_source_results", lambda conn, resultats: None)
    monkeypatch.setattr(veille, "load_cvss_cache", lambda conn: {})
    monkeypatch.setattr(veille, "load_products", lambda conn: {})
    monkeypatch.setattr(veille, "enrich", lambda *a, **k: None)
    monkeypatch.setattr(veille, "group_articles", lambda resultats: ({}, []))
    monkeypatch.setattr(veille, "dedupe_ransomware", lambda resultats: resultats)
    monkeypatch.setattr(veille, "preselect", lambda groupes, connus: {"X": [article]})
    monkeypatch.setattr(veille, "choose_alerts", lambda candidats, connus: [article])
    monkeypatch.setattr(veille, "render_alert", lambda envoi, reste: ("s", "h", "t"))
    monkeypatch.setattr(veille, "message_alerte", lambda envoi, reste: "alerte")
    for nom in ("collect_cisa_kev", "collect_github_advisories",
                "collect_ransomware_victims", "collect_hibp", "collect_euvd",
                "collect_redhat", "collect_nvd_vendors", "collect_metasploit_cves",
                "collect_gcp"):
        monkeypatch.setattr(veille, nom, lambda *a, **k: ([], None))


def _smtp_casse(*args, **kwargs):
    raise OSError("SMTP indisponible")


def test_l_alerte_vendorisee_n_est_pas_memorisee_sans_livraison(monkeypatch):
    """Courriel decoche et tous les webhooks en echec : l'etat ne doit pas etre ecrit."""
    article = _article_vendorise(lien="https://example.com/alerte",
                                 cves=("CVE-2026-9001",),
                                 score=veille.ALERT_THRESHOLD + 10)
    _alerte_vendorisee_isolee(monkeypatch, article)
    monkeypatch.setattr(veille, "ALERT_MAIL", False)
    monkeypatch.setattr(veille, "_cibles_webhooks",
                        lambda: [{"type": "slack", "url": "https://exemple.example/hook"}])
    monkeypatch.setattr(veille, "poster_alertes", lambda texte: 0)
    memorisees = []
    monkeypatch.setattr(veille, "save_alert_state",
                        lambda previous, articles: memorisees.append(list(articles)))

    assert veille.main_alert() == 1
    assert memorisees == []


def test_l_alerte_vendorisee_part_par_webhook_si_le_courriel_echoue(monkeypatch):
    """Un SMTP casse ne doit pas empecher le webhook de livrer (correctif 1.8.34)."""
    article = _article_vendorise(lien="https://example.com/alerte2",
                                 cves=("CVE-2026-9002",),
                                 score=veille.ALERT_THRESHOLD + 10)
    _alerte_vendorisee_isolee(monkeypatch, article)
    monkeypatch.setattr(veille, "ALERT_MAIL", True)
    monkeypatch.setattr(veille, "_cibles_webhooks",
                        lambda: [{"type": "slack", "url": "https://exemple.example/hook"}])
    monkeypatch.setattr(veille, "send_email", _smtp_casse)
    monkeypatch.setattr(veille, "poster_alertes", lambda texte: 1)
    memorisees = []
    monkeypatch.setattr(veille, "save_alert_state",
                        lambda previous, articles: memorisees.append(list(articles)))

    assert veille.main_alert() == 0
    assert len(memorisees) == 1


def test_un_webhook_vendorise_incomplet_ramene_au_courriel(monkeypatch):
    """Un webhook sans URL n'est pas un canal : le repli courriel s'applique (1.8.34)."""
    article = _article_vendorise(lien="https://example.com/alerte3",
                                 cves=("CVE-2026-9003",),
                                 score=veille.ALERT_THRESHOLD + 10)
    _alerte_vendorisee_isolee(monkeypatch, article)
    monkeypatch.setattr(veille, "ALERT_MAIL", False)
    monkeypatch.setattr(veille, "_cibles_webhooks", lambda: [{"type": "slack"}])
    monkeypatch.setattr(veille, "poster_alertes", lambda texte: 0)
    courriels = []
    monkeypatch.setattr(veille, "send_email", lambda *a, **k: courriels.append(True))
    memorisees = []
    monkeypatch.setattr(veille, "save_alert_state",
                        lambda previous, articles: memorisees.append(list(articles)))

    assert veille.main_alert() == 0
    assert courriels == [True]
    assert len(memorisees) == 1


def test_un_canal_vendorise_malforme_n_est_pas_un_canal():
    """`http://` sans hote, Telegram de blancs : pas des canaux (correctif 1.8.35).

    Le repli courriel se decide sur cette reponse : la laisser dire « oui » a un canal qui ne
    peut pas livrer sautait le courriel et ne livrait rien.
    """
    assert not veille._cible_utilisable({"type": "slack", "url": "http://"})
    assert not veille._cible_utilisable({"type": "slack", "url": "http://:8080"})
    assert not veille._cible_utilisable({"type": "slack", "url": "http://ho st:8080"})
    assert not veille._cible_utilisable({"type": "slack", "url": "http://_:8080"})
    assert not veille._cible_utilisable({"type": "slack", "url": "http://host:bad"})
    assert not veille._cible_utilisable({"type": "telegram", "token": " ", "chat": " "})
    assert veille._cible_utilisable({"type": "slack", "url": "https://exemple.example/hook"})
    # IDN : Unicode refuse, punycode accepte (reserve ecrite dans docs/TESTS.md).
    assert not veille._cible_utilisable({"type": "slack", "url": "http://hé.example:8080"})
    assert veille._cible_utilisable({"type": "slack",
                                     "url": "http://xn--xample-9ua.example:8080"})


def test_le_moteur_epingle_suit_le_flux_citizen_lab_vivant():
    """L'ancienne adresse /category/lab-news/feed/ repond 200 mais est figee depuis 2025."""
    source = next(s for s in veille.RSS_SOURCES if s["name"] == "Citizen Lab")
    assert source["url"] == "https://citizenlab.ca/feed/"


def test_le_moteur_epingle_remplace_red_canary_par_zscaler():
    """Red Canary a rejoint Zscaler : le vieux flux est fige, la recherche ThreatLabz publie."""
    noms = {s["name"] for s in veille.RSS_SOURCES}
    assert "Red Canary" not in noms
    source = next(s for s in veille.RSS_SOURCES
                  if s["name"] == "Zscaler ThreatLabz (Red Canary)")
    assert source["url"] == "https://www.zscaler.com/blogs/feeds/security-research"


def test_le_moteur_epingle_ne_suit_plus_welivesecurity():
    """Le site a demenage vers une page sans flux RSS : la source a ete retiree."""
    assert "WeLiveSecurity (ESET)" not in {s["name"] for s in veille.RSS_SOURCES}


def test_le_moteur_epingle_porte_le_collecteur_siemens():
    """Le RSS de Siemens repond 403 ; son flux CSAF exige un collecteur dedie."""
    assert hasattr(veille, "collect_siemens")
    assert veille.SOURCE_SIEMENS in veille.EXTRA_SOURCE_NAMES


def test_le_moteur_epingle_porte_les_cadences_mesurees():
    """Une source lente ne doit plus crier « muette » : la table voyage avec les octets."""
    assert veille.CADENCE_SOURCES["MITRE ATT&CK"] == 180
    assert veille.CADENCE_SOURCES["Oracle Security Alerts"] == 60
    assert veille.cadence_source({"name": "MITRE ATT&CK", "category": veille.INTEL}) == 180


def test_le_moteur_epingle_sort_les_sources_dormantes_du_bandeau():
    """DFIR et Embrace The Red ne publient plus depuis des mois : cadence d'un an."""
    assert veille.CADENCE_SOURCES["The DFIR Report"] == 365
    assert veille.CADENCE_SOURCES["Embrace The Red"] == 365
    for nom in ("The DFIR Report", "Embrace The Red"):
        assert veille.cadence_source({"name": nom, "category": veille.INTEL}) == 365


def test_le_moteur_epingle_ne_signale_plus_un_port_explicite():
    """AttackIQ redirige vers son propre flux en ajoutant :443 : ce n'est pas un deplacement."""

    class Reponse:
        url = "https://exemple.test:443/feed.xml"

    assert veille._redirect_target({"url": "https://exemple.test/feed.xml"}, Reponse()) is None
    urls = {s["name"]: s["url"] for s in veille.RSS_SOURCES}
    assert urls["Splunk Security Announcements"] == "https://advisory.splunk.com/feed.xml"
    assert urls["TrustedSec"] == "https://www.trustedsec.com/feed.rss"
    assert urls["0patch Blog"] == "https://0patch.com/rss.xml"


def test_le_moteur_epingle_lit_elastique_a_douze_mega():
    """Le flux Elastic fait 8,9 Mo : le plafond global de 8 Mo le refusait."""
    source = next(s for s in veille.RSS_SOURCES if s["name"] == "Elastic Security Labs")
    assert source.get("taille_max") == 12_000_000


def test_le_moteur_epingle_score_ses_avis_siemens():
    """Un avis Siemens sans score ne pouvait jamais franchir le seuil d'alerte."""
    charge = {"feed": {"entry": [
        {"id": "SSA-1", "title": "Critical Vulnerabilities in SIMATIC S7-1500",
         "published": "2026-12-08T00:00:00Z", "updated": "2026-12-10T00:00:00Z",
         "summary": {"content": "Siemens corrige CVE-2026-1111."}},
    ]}}

    class Reponse:
        headers = {}

        def raise_for_status(self):
            return None

        def iter_content(self, chunk_size=1):
            import json as _json
            return iter([_json.dumps(charge).encode("utf-8")])

        def close(self):
            return None

    class Session:
        def get(self, *arguments, **options):
            return Reponse()

    articles, erreur = veille.collect_siemens(Session(), datetime(2026, 12, 9, tzinfo=timezone.utc))

    assert erreur is None
    assert articles and articles[0].score >= veille.SOURCE_WEIGHTS[veille.SOURCE_SIEMENS]
    assert articles[0].severity
    assert articles[0].link.endswith("ssa-1.html")

def test_la_borne_decompressee_du_catalogue_est_dans_le_moteur_epingle(monkeypatch, caplog):
    """Le plafond du telechargement ne borne pas la taille decompressee du zip.

    Meme invariant que le test moteur, mais lu dans les octets que l'application epingle :
    c'est le moteur livre qui doit refuser un catalogue gonfle.
    """
    import hashlib
    import io
    import zipfile

    monkeypatch.setenv("VULNCHECK_API_KEY", "jeton-de-test")
    monkeypatch.setattr(veille, "TAILLE_MAX_CATALOGUE", 50)
    enregistrements = [{"cve": ["CVE-2026-1"], "date_added": "2026-12-11T00:00:00Z",
                        "cisa_date_added": None, "knownRansomwareCampaignUse": "Unknown",
                        "reported_exploited_by_vulncheck_canaries": True}]
    tampon = io.BytesIO()
    with zipfile.ZipFile(tampon, "w") as paquet:
        paquet.writestr(veille.VULNCHECK_FICHIER, json.dumps(enregistrements))
    archive = tampon.getvalue()

    class Reponse:
        def __init__(self, contenu: bytes):
            self._contenu = contenu
            self.status_code = 200
            self.headers: dict = {}

        def raise_for_status(self):
            pass

        def iter_content(self, chunk_size: int = 0):
            yield self._contenu

        def close(self):
            pass

    class Session:
        def get(self, url: str, **options):
            if url == veille.VULNCHECK_URL:
                return Reponse(json.dumps({"data": [{
                    "url": "https://stockage.example/kev.zip",
                    "sha256": hashlib.sha256(archive).hexdigest()}]}).encode())
            return Reponse(archive)

    articles, erreur = veille.collect_vulncheck_kev(
        Session(), datetime.now(timezone.utc) - timedelta(days=2))

    assert articles == []
    assert erreur and veille.SOURCE_VULNCHECK in erreur
    assert "decompresse" in caplog.text


def test_l_alerte_vendorisee_signale_un_echec_total_des_sources(monkeypatch):
    """M-1 : sans jeton VulnCheck, le moteur epingle doit rendre 1 si tout echoue."""
    article = _article_vendorise(lien="https://example.com/alerte",
                                 cves=("CVE-2026-9001",),
                                 score=veille.ALERT_THRESHOLD + 10)
    monkeypatch.delenv("VULNCHECK_API_KEY", raising=False)
    monkeypatch.setattr(veille, "SECRETS_RECUS", {})
    _alerte_vendorisee_isolee(monkeypatch, article)
    sources = tuple({"name": f"S{i}", "url": "https://example.test/feed"}
                    for i in range(3))
    monkeypatch.setattr(veille, "sources_alerte", lambda: sources)
    for nom in ("collect_cisa_kev", "collect_github_advisories",
                "collect_ransomware_victims", "collect_hibp", "collect_euvd",
                "collect_redhat", "collect_siemens", "collect_nvd_vendors",
                "collect_metasploit_cves", "collect_gcp"):
        monkeypatch.setattr(veille, nom, lambda *a, **k: ([], "api down"))
    monkeypatch.setattr(veille, "collect_source", lambda *a, **k: ([], "rss down"))
    monkeypatch.setattr(veille, "choose_alerts", lambda candidats, connus: [])

    assert veille.main_alert() == 1


# --- Audit du 15 decembre 2026 : invariants du moteur corriges, lus dans la copie vendue -----
# Rouge sur l'epingle dbb94aa, vert apres le re-epinglage (docs/RELEASE.md, rule 7).


def test_la_borne_decompression_vendorisee_tient_si_la_taille_zip_est_falsifiee(monkeypatch):
    """C-2 : `file_size` vient du repertoire central ; le plafond doit tenir sans lui."""
    import hashlib
    import io
    import struct
    import tracemalloc
    import zipfile

    monkeypatch.setenv("VULNCHECK_API_KEY", "jeton-de-test")
    monkeypatch.setattr(veille, "TAILLE_MAX_CATALOGUE", 128 * 1024)
    charge = b"0" * (4 * 1024 * 1024)
    tampon = io.BytesIO()
    with zipfile.ZipFile(tampon, "w", compression=zipfile.ZIP_DEFLATED) as paquet:
        paquet.writestr(veille.VULNCHECK_FICHIER, charge)
    brut = bytearray(tampon.getvalue())
    pos = brut.rfind(b"PK\x01\x02")
    struct.pack_into("<I", brut, pos + 24, 16)
    archive = bytes(brut)

    class Reponse:
        def __init__(self, contenu: bytes):
            self._contenu = contenu
            self.status_code = 200
            self.headers: dict = {}

        def raise_for_status(self):
            pass

        def iter_content(self, chunk_size: int = 0):
            yield self._contenu

        def close(self):
            pass

    class Session:
        def get(self, url: str, **options):
            if url == veille.VULNCHECK_URL:
                return Reponse(json.dumps({"data": [{
                    "url": "https://stockage.example/kev.zip",
                    "sha256": hashlib.sha256(archive).hexdigest()}]}).encode())
            return Reponse(archive)

    tracemalloc.start()
    try:
        articles, erreur = veille.collect_vulncheck_kev(
            Session(), datetime.now(timezone.utc) - timedelta(days=2))
        _, pic = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()

    assert articles == []
    assert erreur and veille.SOURCE_VULNCHECK in erreur
    assert pic < 1024 * 1024


def test_la_copie_vendorisee_refuse_une_compression_zip_non_bornee(monkeypatch):
    """C-2 : BZIP2 et LZMA sont decompresses sans longueur maximale par zipfile."""
    import hashlib
    import io
    import zipfile

    monkeypatch.setenv("VULNCHECK_API_KEY", "jeton-de-test")
    for compression in (zipfile.ZIP_BZIP2, zipfile.ZIP_LZMA):
        tampon = io.BytesIO()
        with zipfile.ZipFile(tampon, "w", compression=compression) as paquet:
            paquet.writestr(veille.VULNCHECK_FICHIER, json.dumps([]))
        archive = tampon.getvalue()

        class Reponse:
            def __init__(self, contenu: bytes):
                self._contenu = contenu
                self.status_code = 200
                self.headers: dict = {}

            def raise_for_status(self):
                pass

            def iter_content(self, chunk_size: int = 0):
                yield self._contenu

            def close(self):
                pass

        class Session:
            def __init__(self, archive):
                self.archive = archive

            def get(self, url: str, **options):
                if url == veille.VULNCHECK_URL:
                    return Reponse(json.dumps({"data": [{
                        "url": "https://stockage.example/kev.zip",
                        "sha256": hashlib.sha256(self.archive).hexdigest()}]}).encode())
                return Reponse(self.archive)

        articles, erreur = veille.collect_vulncheck_kev(
            Session(archive), datetime.now(timezone.utc) - timedelta(days=2))

        assert articles == [], compression
        assert erreur and veille.SOURCE_VULNCHECK in erreur, compression


def test_la_decouverte_vendorisee_refuse_un_lien_interne():
    """M-2 : un flux tombe ne doit pas faire interroger 127.0.0.1."""
    from urllib.parse import urlsplit

    appels: list[str] = []

    class Page:
        ok = True
        status_code = 200
        url = "https://flux-mort.example/"
        encoding = "utf-8"
        headers: dict = {}

        def iter_content(self, chunk_size=1):
            yield (b'<link rel="alternate" type="application/rss+xml" '
                   b'href="http://127.0.0.1:9191/interne.xml">')

        def close(self):
            pass

    class Session:
        def get(self, url, **k):
            appels.append(url)
            if urlsplit(url).hostname == "flux-mort.example":
                return Page()
            raise OSError("appel interdit")

    assert veille.discover_feed(Session(), "https://flux-mort.example/rss.xml") is None
    assert all(urlsplit(url).hostname != "127.0.0.1" for url in appels)


def test_la_decouverte_vendorisee_borne_le_nombre_de_candidats():
    """M-2 : une page compromise ne fait pas partir des milliers de requetes."""
    liens = "".join(
        f'<link rel="alternate" type="application/rss+xml" '
        f'href="https://public.example/feed{i}.xml">'
        for i in range(100))
    appels: list[str] = []

    class Page:
        ok = True
        status_code = 200
        url = "https://public.example/"
        encoding = "utf-8"
        headers: dict = {}

        def iter_content(self, chunk_size=1):
            yield liens.encode("utf-8")

        def close(self):
            pass

    class Session:
        def get(self, url, **k):
            appels.append(url)
            return Page()

    assert veille.discover_feed(Session(), "https://public.example/rss.xml") is None
    assert len(appels) <= 1 + 8 + len(veille.FEED_GUESS_PATHS)
    assert not any("feed8.xml" in url for url in appels)


def test_la_collecte_vendorisee_ne_republie_pas_une_entree_sans_date_vue(monkeypatch):
    """M-4 : `IGNORE_SEEN=True` ne doit pas resservir chaque jour une entree sans date."""
    source = next(s for s in veille.RSS_SOURCES if s.get("sans_date"))
    lien = "https://www.sk-cert.sk/varovanie-test/"

    class FauxFlux:
        url = source["url"]
        headers = {"Content-Type": "application/rss+xml"}
        donnees = (
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<rss version="2.0"><channel><title>SK</title>'
            '<item><title>Kritická zraniteľnosť v systéme</title>'
            f"<link>{lien}</link></item></channel></rss>"
        ).encode("utf-8")

    monkeypatch.setattr(veille, "fetch_feed", lambda *a, **k: FauxFlux())

    articles, erreur = veille.collect_rss(
        None, source, datetime.now(timezone.utc) - timedelta(hours=27), {lien})

    assert erreur is None
    assert articles == []


def test_la_copie_vendorisee_ne_suit_pas_un_lien_symbolique(tmp_path):
    """m-3 : rapport.html et le mode PREVIEW passent par une ecriture atomique."""
    import os

    if os.name != "posix":
        pytest.skip("lien symbolique POSIX")
    externe = tmp_path / "confidentiel.txt"
    externe.write_text("intact", encoding="utf-8")
    lien = tmp_path / "rapport.html"
    lien.symlink_to(externe)

    veille.ecrire_copie_rapport("<p>rapport</p>", "texte", dossier=tmp_path)

    assert externe.read_text(encoding="utf-8") == "intact"
    assert not lien.is_symlink()
    assert lien.read_text(encoding="utf-8") == "<p>rapport</p>"


def test_la_copie_vendorisee_refuse_un_nom_qui_resout_en_prive(monkeypatch):
    """M-2 (revue) : un nom public peut resoudre vers 127.0.0.1."""
    if not hasattr(veille, "_resoudre_adresses"):
        pytest.fail("le moteur vendu ne resout pas les noms")
    monkeypatch.setattr(veille, "_resoudre_adresses", lambda hote: {"127.0.0.1"})
    assert not veille._url_publique("http://public.example/x")


def test_la_copie_vendorisee_refuse_une_redirection_interne():
    """M-2 (revue) : une reponse publique ne peut pas rediriger vers le reseau interne."""
    appels: list[str] = []

    class Reponse:
        def __init__(self, code, location=""):
            self.status_code = code
            self.headers = {"Location": location} if location else {}
            self.url = ""

        def raise_for_status(self):
            pass

        def iter_content(self, chunk_size=1):
            return iter([b""])

        def close(self):
            pass

    class Session:
        def get(self, url, **options):
            appels.append(url)
            if len(appels) == 1:
                return Reponse(302, "http://127.0.0.1:9191/interne.xml")
            return Reponse(200)

    with pytest.raises(ValueError):
        veille.fetch_feed(Session(), "https://public.example/feed")

    assert len(appels) == 1


def test_la_copie_vendorisee_retire_l_authentification_sur_une_redirection():
    """M-2 (revue) : le jeton de l'API ne part pas vers un autre hote ou en http."""
    for destination in ("https://autre.example/suite", "http://public.example/suite"):
        vus: list[dict] = []

        class Reponse:
            def __init__(self, code, location=""):
                self.status_code = code
                self.headers = {"Location": location} if location else {}

            def close(self):
                pass

        class Session:
            def __init__(self, vus, destination):
                self.vus = vus
                self.destination = destination

            def get(self, url, **options):
                self.vus.append(dict(options.get("headers") or {}))
                if len(self.vus) == 1:
                    return Reponse(302, self.destination)
                return Reponse(200)

        veille._get_publique(
            Session(vus, destination), "https://public.example/x",
            headers={"Authorization": "Bearer secret", "Accept": "application/json"})

        assert vus[0].get("Authorization") == "Bearer secret"
        assert "Authorization" not in vus[1], destination


def test_c1_la_copie_vendorisee_refuse_les_ipv6_de_transition():
    """C-1 (passe 3) : l'application embarque aussi le filtre SSRF corrige."""
    for url in (
        "http://[64:ff9b::a9fe:a9fe]/latest/meta-data/",
        "http://[64:ff9b::7f00:1]:8080/admin",
        "http://[::169.254.169.254]/latest/meta-data/",
        "http://[::127.0.0.1]/secret",
    ):
        assert veille._url_publique(url) is False, url


def test_m2_la_copie_vendorisee_refuse_une_redirection_vulncheck_http():
    """M-2 (passe 3) : https_seulement refuse la baisse de schema a chaque saut."""
    vus: list[str] = []

    class Reponse:
        status_code = 302
        headers = {"Location": "http://public.example/kev.zip"}

        def close(self):
            pass

    class Session:
        def get(self, url, **options):
            vus.append(url)
            return Reponse()

    with pytest.raises(veille.AdresseRefusee):
        veille._get_publique(Session(), "https://vulncheck.example/api",
                             https_seulement=True)
    assert vus == ["https://vulncheck.example/api"]


def test_m3_la_copie_vendorisee_accepte_un_nom_derriere_proxy_sans_dns_local(monkeypatch):
    """M-3 (passe 3) : le nom est laisse au proxy quand le DNS local ne repond pas."""
    for cle in ("NO_PROXY", "no_proxy", "HTTP_PROXY", "http_proxy",
                "ALL_PROXY", "all_proxy"):
        monkeypatch.delenv(cle, raising=False)
    monkeypatch.setenv("HTTPS_PROXY", "http://proxy.interne.local:3128")
    monkeypatch.setattr(veille, "_resoudre_adresses", lambda hote: set())

    class Reponse:
        status_code = 200
        headers: dict[str, str] = {}

        def close(self):
            pass

    class Session:
        proxies: dict[str, str] = {}
        trust_env = True

        def get(self, url, **options):
            return Reponse()

    assert veille._get_publique(Session(), "https://public.example/feed").status_code == 200
    with pytest.raises(veille.AdresseRefusee):
        veille._get_publique(Session(), "http://169.254.169.254/latest/meta-data/")


def test_m4_la_copie_vendorisee_tolere_un_fsync_de_dossier_refuse(tmp_path, monkeypatch):
    """M-4 (passe 3) : un remplacement deja fait ne devient pas un echec."""
    cible = tmp_path / "seen.json"
    vrai_open, vrai_fsync, vrai_close = os.open, os.fsync, os.close
    sentinelle = 987654321

    def faux_open(chemin, drapeaux, *args, **kwargs):
        if str(chemin) == str(tmp_path):
            return sentinelle
        return vrai_open(chemin, drapeaux, *args, **kwargs)

    def faux_fsync(fd):
        if fd == sentinelle:
            raise OSError(errno.EINVAL, "fsync de dossier refuse")
        return vrai_fsync(fd)

    def faux_close(fd):
        if fd == sentinelle:
            return None
        return vrai_close(fd)

    class OsPosix:
        name = "posix"
        open = staticmethod(faux_open)
        fsync = staticmethod(faux_fsync)
        close = staticmethod(faux_close)

        def __getattr__(self, nom):
            return getattr(os, nom)

    monkeypatch.setattr(veille, "os", OsPosix())

    assert veille._write_json_atomic(cible, ["https://example.test/1"]) is True
    assert cible.read_text(encoding="utf-8") == '["https://example.test/1"]'


@pytest.mark.skipif(not hasattr(os, "O_NOFOLLOW"), reason="O_NOFOLLOW absent")
def test_m2_la_copie_vendorisee_ne_suit_pas_un_lien_symbolique_de_verrou(tmp_path):
    """m-2 (passe 3) : le verrou d'etat vendorise ouvre avec O_NOFOLLOW."""
    cible = tmp_path / "cible_vide.txt"
    cible.write_bytes(b"")
    lien = tmp_path / ".moteur.verrou"
    lien.symlink_to(cible)

    with veille.verrou_etat(str(lien)):
        pass

    assert cible.read_bytes() == b""

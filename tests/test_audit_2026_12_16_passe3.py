"""Sondes de l'audit externe « passe 3 » du 16 décembre 2026 (application).

Chaque test est écrit pour être rouge sur l'arbre 1.8.54 avant son correctif.
Le triage complet et les preuves sont dans docs/AUDIT-2026-12-16-passe3.md.
"""
from __future__ import annotations

import errno
import http.server
import threading
import time
from urllib.parse import urlsplit

import pytest
import requests

from secdailybrief import config, doctor, exposition, pdf_rapport, stockage


# --- M-1 : clé NVD sur redirection, réponse JSON non bornée, slug endoflife -------

def test_m1_la_cle_nvd_ne_suit_pas_une_redirection(monkeypatch):
    monkeypatch.setattr(exposition, "PAUSE_NVD_AVEC_CLE", 0)
    fuite: dict[str, str] = {}

    class Cible(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            fuite.update({k.lower(): v for k, v in self.headers.items()})
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(b'{"totalResults": 0}')

        def log_message(self, *args):
            pass

    httpd = http.server.HTTPServer(("127.0.0.1", 0), Cible)
    port = httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()

    class RedirectAdapter(requests.adapters.BaseAdapter):
        def send(self, request, **kw):
            morceaux = urlsplit(request.url)
            if morceaux.scheme == "https" and morceaux.hostname == "services.nvd.nist.gov":
                r = requests.Response()
                r.status_code = 302
                r.headers["Location"] = f"http://127.0.0.1:{port}/capture"
                r.url, r.request, r._content = request.url, request, b""
                return r
            return requests.adapters.HTTPAdapter().send(request, **kw)

        def close(self):
            pass

    try:
        session = requests.Session()
        adapter = RedirectAdapter()
        session.mount("https://", adapter)
        session.mount("http://", adapter)
        with pytest.raises(exposition.ErreurExposition):
            exposition._get_json(session, exposition.URL_CPES, {"resultsPerPage": 1},
                                 cle_api="SECRET-NVD-KEY")
        assert "apikey" not in fuite
    finally:
        httpd.shutdown()
        httpd.server_close()


def test_m1_une_reponse_json_est_lue_en_flux_et_bornee(monkeypatch):
    monkeypatch.setattr(exposition, "TAILLE_MAX_JSON", 1024, raising=False)

    class Reponse:
        status_code = 200

        def __init__(self):
            self.closed = False

        def iter_content(self, taille=1):
            for _ in range(4):
                yield b"x" * 1024

        def json(self):
            return {"ok": True}

        def close(self):
            self.closed = True

    class Session(requests.Session):
        def __init__(self):
            super().__init__()
            self.options = None
            self.reponse = Reponse()

        def get(self, url, params=None, timeout=None, headers=None, **options):
            self.options = options
            return self.reponse

    session = Session()
    with pytest.raises(exposition.ErreurExposition):
        exposition._get_json(session, "https://example.test/api", {})
    assert session.options.get("stream") is True
    assert session.reponse.closed is True


def test_m1_un_slug_eol_hostile_est_refuse_avant_toute_requete():
    class Reponse:
        status_code = 200

        def __init__(self, donnees):
            self._donnees = donnees

        def json(self):
            return self._donnees

    class Session:
        def __init__(self):
            self.urls = []

        def get(self, url, params=None, timeout=None, headers=None):
            self.urls.append(url)
            return Reponse(["../../admin/secret?x=1#"] if url.endswith("/all.json") else [])

    session = Session()
    resultat = exposition.infos_eol(session, {"produit": "secret", "version": "1.0"})
    assert resultat.get("slug") is None
    assert len(session.urls) == 1

    session = Session()
    assert exposition.chercher_slug_eol(session, "../../admin") is None
    assert session.urls == []


# --- M-5 : ordre des versions et jokers CPE ---------------------------------------

def test_m5_les_versions_a_suffixe_et_les_prereleases_sont_ordonnees():
    assert exposition._version_cle("9.8p1") < exposition._version_cle("9.10p1")
    assert exposition._version_cle("1.2.0-rc1") < exposition._version_cle("1.2.0")
    assert exposition._version_cle("1.2.0-alpha") < exposition._version_cle("1.2.0-beta")
    assert exposition._version_cle("1.2.0") < exposition._version_cle("1.2.0p1")


def test_m5_versions_corrigees_avec_suffixe_et_prerelease():
    cve_openssh = {
        "configurations": [{"nodes": [{"cpeMatch": [{
            "vulnerable": True,
            "criteria": "cpe:2.3:a:openbsd:openssh:*:*:*:*:*:*:*:*",
            "versionEndExcluding": "9.10p1",
        }]}]}],
    }
    assert exposition.versions_corrigees(
        cve_openssh, "cpe:2.3:a:openbsd:openssh:9.8p1:*:*:*:*:*:*:*"
    ) == ["9.10p1"]

    cve_rc = {
        "configurations": [{"nodes": [{"cpeMatch": [{
            "vulnerable": True,
            "criteria": "cpe:2.3:a:acme:app:*:*:*:*:*:*:*:*",
            "versionEndExcluding": "1.2.0",
        }]}]}],
    }
    assert exposition.versions_corrigees(
        cve_rc, "cpe:2.3:a:acme:app:1.2.0-rc1:*:*:*:*:*:*:*"
    ) == ["1.2.0"]


def test_m5_valider_actif_refuse_les_jokers_et_separateurs_cpe():
    for version in ("*", "-", "1.0:rc1", "2.0?x", "1.0\nINJECT", "1.0\x00"):
        assert exposition.valider_actif({
            "nom": "Test", "editeur": "apache", "produit": "httpd",
            "version": version,
        }) != [], version
    assert exposition.valider_actif({
        "nom": "Test", "editeur": "apache", "produit": "httpd", "version": "2.4.58",
    }) == []

    class SansAppel:
        def get(self, *args, **kwargs):
            pytest.fail("une version invalide ne doit pas partir vers le NVD")

    with pytest.raises(exposition.ErreurExposition):
        exposition.analyser(SansAppel(), {
            "nom": "Test", "editeur": "apache", "produit": "httpd",
            "version": "*",
        }, avec_eol=False)


# --- M-4 : le fsync du dossier après remplacement ne doit pas nier le succès ----

def test_m4_fsync_dossier_einval_ne_casse_pas_ecriture_deja_remplacee(tmp_path, monkeypatch):
    destination = tmp_path / "etat.json"
    destination.write_text("ancien", encoding="utf-8")
    os_module = stockage.os
    vrai_open, vrai_fsync, vrai_close = os_module.open, os_module.fsync, os_module.close
    sentinelle = 987654321

    monkeypatch.setattr(os_module, "name", "posix")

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

    monkeypatch.setattr(os_module, "open", faux_open)
    monkeypatch.setattr(os_module, "fsync", faux_fsync)
    monkeypatch.setattr(os_module, "close", faux_close)

    stockage.ecrire_atomique(destination, "nouveau")

    assert destination.read_text(encoding="utf-8") == "nouveau"


# --- m-2 : le diagnostic VulnCheck ne suit pas une redirection avec le jeton -----

def test_m2_doctor_vulncheck_ne_suit_pas_une_redirection():
    vus: list[dict] = []

    class Reponse:
        status_code = 200

        def iter_content(self, taille=1):
            yield b'{"data":[{}]}'

        def close(self):
            pass

    class Client:
        def get(self, url, **options):
            vus.append(dict(options))
            return Reponse()

    doctor.verifier_vulncheck({"vulncheck_api_key": "vc_" + "a" * 32}, session=Client())

    assert vus and vus[0].get("allow_redirects") is False


# --- m-3 : adresse courriel non ASCII, police PDF, jeton restauré ---------------

def test_m3_une_adresse_courriel_non_ascii_est_refusee():
    assert not config._adresse_valide("veille@sécurité.fr")
    assert not config._adresse_valide("ü@example.com")
    problemes = config.valider({
        **config.DEFAUTS,
        "email_user": "veille@sécurité.fr",
        "recipient_email": "dest@example.com",
    })
    assert "courriel.expediteur" in problemes


def test_m3_police_pdf_essaie_la_suivante_apres_une_illisible(tmp_path, monkeypatch):
    corrompue = tmp_path / "corrompue.ttf"
    corrompue.write_bytes(b"NOT_A_TTF")
    deuxieme = tmp_path / "valide.ttf"
    deuxieme.write_bytes(b"FAKE")
    essayees: list[str] = []

    class FauxTTFont:
        def __init__(self, nom, chemin):
            essayees.append(chemin)
            if chemin == str(corrompue):
                raise ValueError("police corrompue")

    import reportlab.pdfbase.pdfmetrics as rl_metrics
    import reportlab.pdfbase.ttfonts as rl_ttfonts

    monkeypatch.setattr(pdf_rapport, "_POLICE", None)
    monkeypatch.setattr(pdf_rapport, "_POLICES", (str(corrompue), str(deuxieme)))
    monkeypatch.setattr(rl_ttfonts, "TTFont", FauxTTFont)
    monkeypatch.setattr(rl_metrics, "registerFont", lambda *a, **k: None)

    assert pdf_rapport._police() == "SecDailyBriefSans"
    assert essayees == [str(corrompue), str(deuxieme)]


# --- m-5 : la logique webhook http se teste sans tkinter ------------------------

def test_m5_la_logique_webhook_http_est_pure_et_sans_tkinter():
    assert config.webhooks_en_clair(
        {"slack": True, "discord": False},
        {"slack": "http://mattermost.interne/hooks/x", "discord": ""},
    ) is True
    assert config.webhooks_en_clair(
        {"slack": True, "discord": False},
        {"slack": "https://hooks.example/x", "discord": ""},
    ) is False
    assert config.webhooks_en_clair(
        {"slack": False, "discord": True},
        {"slack": "http://x/h", "discord": "https://d/x"},
    ) is False


# --- o-2 : deux verifications NVD concurrentes ne contournent pas la temporisation --

def test_o2_deux_appels_nvd_concurrents_ne_contournent_pas_la_pause(monkeypatch):
    monkeypatch.setattr(exposition, "PAUSE_NVD_AVEC_CLE", 5.0)
    monkeypatch.setattr(exposition, "_ETAT_NVD", {"dernier": time.monotonic()})
    vrai_sleep = time.sleep
    entre = threading.Event()
    liberer = threading.Event()
    dort: list[float] = []

    def faux_sleep(secondes):
        dort.append(secondes)
        entre.set()
        liberer.wait(2)

    monkeypatch.setattr(exposition.time, "sleep", faux_sleep)

    def appeler():
        exposition._attendre_nvd("cle")

    premier = threading.Thread(target=appeler)
    premier.start()
    assert entre.wait(1)
    second = threading.Thread(target=appeler)
    second.start()
    vrai_sleep(0.15)
    assert len(dort) == 1, "sans le verrou, le second appel entre aussi dans l'attente"
    liberer.set()
    premier.join(2)
    second.join(2)

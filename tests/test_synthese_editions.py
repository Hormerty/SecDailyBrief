"""Synthèse compacte des rapports et profils d'édition : la même collecte, d'autres vues."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from secdailybrief import config as configuration
from secdailybrief import editions, pdf_rapport, runner, synthese


RAPPORT = (
    "42 item(s) over 27 h · 7/199 sources active · 12 CVE · critical: 2 · "
    "important: 5 · CVE ransomware: 1 · cyberattacks recorded: 3 · "
    "IBM countries flagged: 4/11\n"
    "TTP: T1566 (3) · Actors: Example (2)\n"
    "\n##### TOP PRIORITIES TODAY #####\n"
    "- 🔴 [KEV] Première faille & <script>\n"
    "  https://example.org/a?x=1&y=2\n"
    "- 🟠 Deuxième sujet\n"
    "  https://example.org/b\n"
    "- [NEW] Troisième sujet\n"
    "  https://example.org/c\n"
    "- Quatrième sujet hors résumé\n"
    "  https://example.org/d\n"
    "\n##### ACTUALITÉS #####\n"
    "- Détail\n"
)


def test_la_synthese_lit_les_chiffres_et_les_trois_priorites():
    resume = synthese.depuis_texte(RAPPORT)

    assert resume is not None
    assert (
        resume.elements, resume.fenetre_heures, resume.sources_actives,
        resume.sources_total, resume.cves, resume.critiques, resume.importants,
        resume.cves_rancongiciel, resume.attaques, resume.pays, resume.pays_total,
    ) == (42, 27, 7, 199, 12, 2, 5, 1, 3, 4, 11)
    assert len(resume.priorites) == 3
    assert resume.priorites[0].titre == "🔴 [KEV] Première faille & <script>"
    assert resume.priorites[0].lien == "https://example.org/a?x=1&y=2"
    assert resume.priorites[2].titre == "[NEW] Troisième sujet"


def test_une_synthese_absente_ou_tronquee_ne_produit_rien():
    assert synthese.depuis_texte("Rapport quelconque") is None
    assert synthese.depuis_texte(RAPPORT.split(" · critical:", 1)[0] + "\n") is None


def test_le_bandeau_html_echappe_tout_et_ne_garde_que_les_liens_http():
    resume = synthese.depuis_texte(RAPPORT)

    page = synthese.decorer_apercu_html(
        "<html><body><h1>Titre du moteur</h1><p>Dashboard</p></body></html>",
        resume,
        libelle="Direction <2027>",
        format_prevu="pdf",
    )

    assert synthese.BANDEAU_APERCU in page
    assert "Direction &lt;2027&gt;" in page
    assert "PDF" in page
    assert "Top priorities" not in page
    assert "Première faille" not in page
    assert "example.org" not in page
    assert "<script>" not in page
    assert "javascript:" not in page.lower()
    assert page.index("<h1") < page.index(synthese.BANDEAU_APERCU) < page.index("Dashboard")
    # Le décorateur est idempotent : un second passage n'empile pas les bandeaux.
    assert synthese.decorer_apercu_html(page, resume, libelle="Direction <2027>") == page


def test_un_lien_de_priorite_non_http_est_oublie():
    texte = RAPPORT.replace("https://example.org/a?x=1&y=2", "javascript:alert(1)")

    resume = synthese.depuis_texte(texte)

    assert resume is not None
    assert resume.priorites[0].lien == ""


def test_le_decorateur_de_fichier_ecrit_l_apercu_local_atomiquement(tmp_path):
    html = tmp_path / "preview.html"
    texte = tmp_path / "preview.txt"
    html.write_text("<html><body><h1>Titre</h1><p>Dashboard</p></body></html>",
                    encoding="utf-8")
    texte.write_text(RAPPORT, encoding="utf-8")

    synthese.decorer_fichier_apercu(html, texte, libelle="Quotidien", format_prevu="texte")

    resultat = html.read_text(encoding="utf-8")
    assert synthese.BANDEAU_APERCU in resultat and "Quotidien" in resultat
    assert "42" in resultat
    assert "Première faille" not in resultat
    assert "Top priorities" not in resultat
    assert list(tmp_path.glob("*.tmp")) == []


def test_la_validation_d_apercu_ignore_les_champs_de_livraison():
    reglages = dict(configuration.DEFAUTS)
    reglages["email_user"] = "pas une adresse"
    reglages["recipient_email"] = "ni une adresse"
    reglages["smtp_host"] = "hôte invalide avec espaces"

    assert configuration.valider(reglages, exiger_envoi=False) == []
    assert configuration.valider(reglages), "l'envoi continue d'exiger une configuration valide"
    # Les réglages qui changent réellement le rapport restent contrôlés sans envoi.
    assert configuration.valider(dict(configuration.DEFAUTS, timezone="inconnu"),
                                  exiger_envoi=False) == ["planif.fuseau"]


def test_la_ligne_de_commande_genere_un_apercu_sans_adresse_configuree(monkeypatch):
    from secdailybrief import __main__ as point_entree

    vus = {}

    def faux_executer(reglages, mot_de_passe, journal, **options):
        vus.update(reglages=reglages, mot_de_passe=mot_de_passe, options=options)
        return runner.Resultat("ok")

    monkeypatch.setattr(runner, "executer", faux_executer)

    assert point_entree._executer("preview") == 0
    assert vus["reglages"]["email_user"] == ""
    assert vus["mot_de_passe"] == ""
    assert vus["options"]["mode"] == "preview"


def test_l_apercu_lu_par_le_moteur_est_decore_et_n_envoie_rien(monkeypatch, tmp_path):
    import contextlib

    from secdailybrief import __main__ as point_entree
    from secdailybrief import engine

    sortie = tmp_path / "preview"
    appels = []

    class FauxModule:
        PREVIEW_OUT = str(sortie)

        @staticmethod
        def build_subject(now, totals):
            return "Sujet du moteur"

        @contextlib.contextmanager
        def _preview_state(self):
            appels.append("preview")
            yield

        def main(self):
            appels.append("main")
            Path(str(sortie) + ".html").write_text(
                "<html><body><h1>Rapport moteur</h1><p>Dashboard</p></body></html>",
                encoding="utf-8")
            Path(str(sortie) + ".txt").write_text(RAPPORT, encoding="utf-8")
            return 0

    monkeypatch.setenv("EDITION_LABEL", "Direction")
    monkeypatch.setenv("REPORT_FORMAT", "pdf")
    monkeypatch.setattr(engine, "module", lambda *a, **k: FauxModule())

    assert point_entree.executer_moteur("preview") == 0
    page = Path(str(sortie) + ".html").read_text(encoding="utf-8")
    assert appels == ["preview", "main"]
    assert synthese.BANDEAU_APERCU in page and "Direction" in page and "PDF" in page
    assert "Top priorities" not in page
    assert "Première faille" not in page


def test_le_pdf_ouvre_sur_une_synthese_compacte(monkeypatch):
    monkeypatch.setattr(pdf_rapport, "_police", lambda: "Helvetica")

    donnees = pdf_rapport.construire_pdf(RAPPORT, titre="Rapport du jour")
    flux = _flux_decompresses(donnees).lower()

    assert donnees.startswith(b"%PDF")
    assert "at a glance" in flux
    assert "42" in flux and "12 distinct cves" not in flux
    # Conservé une seule fois dans le corps du rapport, plus de doublon dans l'encadré.
    assert flux.count("top priorities") == 1
    # Le badge critique est coloré en fragments distincts par ReportLab ; le reste du titre
    # reste en ASCII (les accents sont écrits en octal dans le flux).
    assert "critical" in flux and "[kev] premi" in flux


def _flux_decompresses(donnees: bytes) -> str:
    import base64
    import re
    import zlib

    morceaux = []
    for marqueur in re.finditer(rb"(?<!end)stream\r?\n", donnees):
        fin = donnees.find(b"endstream", marqueur.end())
        brut = donnees[marqueur.end():fin].strip()
        try:
            if brut.endswith(b"~>"):
                brut = base64.a85decode(brut[:-2])
            morceaux.append(zlib.decompress(brut).decode("latin-1"))
        except (zlib.error, ValueError):
            continue
    return "\n".join(morceaux)


BASE = dict(configuration.DEFAUTS, email_user="bot@example.org",
            recipient_email="default@example.org")


def _profils(dossier: Path, profils: dict) -> None:
    (dossier / "editions.json").write_text(json.dumps(profils), encoding="utf-8")


def test_sans_profil_l_execution_est_celle_par_defaut(tmp_path):
    execution = editions.preparer(tmp_path, BASE, None)

    assert execution.reglages == BASE
    assert execution.libelle == ""
    assert execution.dossier_etat is None and execution.perimetre is None
    assert editions.charger(tmp_path) == {}


def test_un_profil_change_destinataire_fenetre_format_et_titre_sans_muter_la_base(tmp_path):
    _profils(tmp_path, {"direction": {
        "titre": "Direction générale", "destinataire": "board@example.org",
        "fenetre_heures": 72, "format": "pdf"}})
    base = dict(BASE)

    execution = editions.preparer(tmp_path, base, "direction")

    assert base == BASE, "le profil ne modifie pas le dictionnaire de base"
    assert execution.reglages["recipient_email"] == "board@example.org"
    assert execution.reglages["window_hours"] == 72
    assert execution.reglages["format_rapport"] == "pdf"
    assert execution.libelle == "Direction générale"
    assert execution.dossier_etat == tmp_path / "etats-editions" / "direction"
    # La materialisation attend le verrou du lanceur : preparer ne cree plus d'etat.
    assert not execution.dossier_etat.exists()
    assert edition_apercu(tmp_path, "direction") == tmp_path / "preview-direction"


def edition_apercu(tmp_path: Path, nom: str) -> Path:
    execution = editions.preparer(tmp_path, BASE, nom, mode="preview")
    assert execution.dossier_etat == tmp_path / "etats-editions" / nom
    return execution.apercu


def test_un_profil_fournit_son_perimetre_sans_toucher_au_fichier_global(tmp_path):
    _profils(tmp_path, {"strict": {
        "titre": "Mon parc", "perimetre": {"targets": ["Serveur interne"],
                                           "stack": {"Serveur": ["serveur interne"]}}}})
    global_data = {"targets": ["Produit par défaut"]}
    (tmp_path / "perimetre.json").write_text(json.dumps(global_data), encoding="utf-8")

    execution = editions.preparer(tmp_path, BASE, "strict")

    assert execution.perimetre == execution.dossier_etat / "perimetre.json"
    assert execution.perimetre_donnees == {
        "targets": ["Serveur interne"], "stack": {"Serveur": ["serveur interne"]}}
    assert not execution.perimetre.exists()
    assert json.loads((tmp_path / "perimetre.json").read_text(encoding="utf-8")) == global_data


@pytest.mark.parametrize(("nom", "profil", "attendu"), [
    ("../evasion", {"titre": "x"}, "nom"),
    ("direction", {"titre": "x", "inconnu": 1}, "champ"),
    ("direction", {"titre": ""}, "titre"),
    ("direction", {"titre": "x", "destinataire": "pas une adresse"}, "destinataire"),
    ("direction", {"titre": "x", "fenetre_heures": True}, "fenetre_heures"),
    ("direction", {"titre": "x", "fenetre_heures": 169}, "fenetre_heures"),
    ("direction", {"titre": "x", "format": "exe"}, "format"),
    ("direction", {"titre": "x", "perimetre": {"inconnue": []}}, "perimetre"),
])
def test_un_profil_invalide_est_refuse_avant_toute_execution(tmp_path, nom, profil, attendu):
    _profils(tmp_path, {nom: profil})

    with pytest.raises(editions.ErreurEdition) as erreur:
        editions.charger(tmp_path)

    assert attendu in str(erreur.value).lower()


def test_un_profil_inconnu_est_nomme(tmp_path):
    with pytest.raises(editions.ErreurEdition, match="absent"):
        editions.preparer(tmp_path, BASE, "absent")


def test_greffer_ajoute_le_libelle_au_sujet_et_reste_idempotent():
    class Moteur:
        @staticmethod
        def build_subject(now, totals):
            return "Sujet du moteur"

    editions.greffer(Moteur, "Direction")
    une = Moteur.build_subject(None, {})
    editions.greffer(Moteur, "Direction")
    deux = Moteur.build_subject(None, {})

    assert une == deux == "Direction · Sujet du moteur"


def test_l_environnement_recoit_le_perimetre_l_apercu_et_le_libelle_explicites(tmp_path, monkeypatch):
    monkeypatch.setenv("PREVIEW_OUT", str(tmp_path / "herite"))
    monkeypatch.setenv("EDITION_LABEL", "Hérité")

    defaut = runner.environnement(BASE, "x", tmp_path, mode="preview")
    assert "PREVIEW_OUT" not in defaut and "EDITION_LABEL" not in defaut

    perimetre = tmp_path / "etats-editions" / "direction" / "perimetre.json"
    apercu = tmp_path / "preview-direction"
    env = runner.environnement(BASE, "x", tmp_path, mode="preview",
                               perimetre=perimetre, preview_out=apercu,
                               edition_titre="Direction")

    assert env["CONFIG_FILE"] == str(perimetre)
    assert env["PREVIEW_OUT"] == str(apercu)
    assert env["EDITION_LABEL"] == "Direction"


def test_le_lanceur_travaille_dans_l_etat_propre_a_l_edition(tmp_path, monkeypatch):
    import sys

    from secdailybrief import logging_setup

    script = tmp_path / "cwd.py"
    script.write_text("import os\nprint(os.getcwd())\n", encoding="utf-8")
    state = tmp_path / "etats-editions" / "direction"
    state.mkdir(parents=True)
    monkeypatch.setattr(runner, "commande_moteur",
                        lambda mode="run": [sys.executable, str(script)])
    monkeypatch.setattr(runner.engine, "verifier", lambda: None)
    journal = logging_setup.journaliser(tmp_path / "journal.log")

    resultat = runner.executer(BASE, "x", journal, dossier=tmp_path,
                               dossier_etat=state, preflight=False)

    assert resultat.statut == "ok"
    assert resultat.lignes == [str(state)]


def test_la_ligne_de_commande_transmet_l_edition_aux_deux_modes(monkeypatch):
    from secdailybrief import __main__ as point_entree

    appels = []
    monkeypatch.setattr(point_entree, "_executer",
                        lambda mode, origine="", edition=None: appels.append((mode, edition)) or 0)

    assert point_entree.main(["--preview", "--edition", "direction"]) == 0
    assert point_entree.main(["--run", "--edition", "direction"]) == 0
    assert appels == [("preview", "direction"), ("run", "direction")]


def test_une_edition_n_est_pas_acceptee_pour_les_alertes_ou_l_interface(monkeypatch):
    from secdailybrief import __main__ as point_entree

    for arguments in (["--alerte", "--edition", "direction"], ["--edition", "direction"]):
        with pytest.raises(SystemExit) as sortie:
            point_entree.main(arguments)
        assert sortie.value.code == 2


def test_executer_applique_le_profil_et_transmet_son_etat_isole(tmp_path, monkeypatch):
    from secdailybrief import __main__ as point_entree
    from secdailybrief import paths

    dossier = paths.s_assurer_dossier()
    configuration.enregistrer(dossier, BASE)
    _profils(dossier, {"direction": {
        "titre": "Direction", "destinataire": "board@example.org",
        "fenetre_heures": 72, "format": "pdf",
        "perimetre": {"targets": ["Serveur interne"]}}})
    vus = {}

    def faux_executer(reglages, mot_de_passe, journal, **options):
        vus.update(reglages=reglages, options=options)
        return runner.Resultat("ok")

    monkeypatch.setattr(runner, "executer", faux_executer)
    monkeypatch.setattr(point_entree.secrets, "charger_jetons",
                        lambda _chemin: {"smtp_password": "mot de passe de test"})

    assert point_entree._executer("run", edition="direction") == 0
    assert vus["reglages"]["recipient_email"] == "board@example.org"
    assert vus["options"]["mode"] == "run"
    assert vus["options"]["dossier_etat"] == dossier / "etats-editions" / "direction"
    assert vus["options"]["perimetre"] == (
        dossier / "etats-editions" / "direction" / "perimetre.json")
    assert vus["options"]["perimetre_donnees"] == {"targets": ["Serveur interne"]}
    assert vus["options"]["preview_out"] is None
    assert vus["options"]["edition_titre"] == "Direction"

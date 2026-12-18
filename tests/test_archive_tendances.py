"""Archive locale datée (7 jours) et vue tendances."""
from __future__ import annotations

import json
import sqlite3
import sys
from datetime import date
from pathlib import Path

import pytest

from secdailybrief import archive, logging_setup, runner, tendances

RAPPORT = (
    "42 item(s) over 27 h · 7/199 sources active · 12 CVE · critical: 2 · important: 5 · "
    "CVE ransomware: 1 · cyberattacks recorded: 3 · IBM countries flagged: 4/11\n"
    "##### TOP PRIORITIES TODAY #####\n"
    "- 🔴 Première faille & <script>\n"
    "  https://example.org/a\n"
)
PAGE = "<html><body><h1>Rapport du jour</h1><p>Texte</p></body></html>"


def _ecrire(dossier: Path, jour: str, page: str = PAGE, texte: str = RAPPORT):
    return archive.enregistrer(dossier, jour, page, texte)


def test_enregistrer_cree_json_page_texte_et_index(tmp_path):
    entrees = _ecrire(tmp_path, "2026-12-18")

    base = tmp_path / "archive"
    for nom in ("2026-12-18.json", "2026-12-18.html", "2026-12-18.txt",
                "index.json", "index.html"):
        assert (base / nom).is_file(), nom
    assert [e["date"] for e in entrees] == ["2026-12-18"]
    entree = archive.lire_index(tmp_path)[0]
    assert (entree["elements"], entree["critiques"], entree["cves"]) == (42, 2, 12)
    assert (entree["sources_actives"], entree["sources_total"]) == (7, 199)

    page = (base / "2026-12-18.html").read_text(encoding="utf-8")
    assert "Rapport du jour" in page
    assert "sdb-archive-banner" in page
    assert 'href="index.html"' in page
    assert (base / "2026-12-18.txt").read_text(encoding="utf-8") == RAPPORT

    donnees = json.loads((base / "2026-12-18.json").read_text(encoding="utf-8"))
    assert donnees["date"] == "2026-12-18"
    assert donnees["html"] == PAGE


def test_la_page_accueil_offre_le_selecteur_valide_et_la_liste_sans_js(tmp_path):
    _ecrire(tmp_path, "2026-12-18")
    _ecrire(tmp_path, "2026-12-17")

    accueil = (tmp_path / "archive" / "index.html").read_text(encoding="utf-8")
    assert 'type="date"' in accueil
    assert "date-form" in accueil and "data-dates" in accueil
    assert 'href="2026-12-18.html"' in accueil
    assert 'href="2026-12-17.html"' in accueil
    assert "<details>" in accueil and "<summary>" in accueil
    assert '"2026-12-18"' in accueil and '"2026-12-17"' in accueil
    # Le sélecteur est un formulaire soumis, contre la liste JSON embarquée des dates.
    assert 'type="submit"' in accueil
    assert "JSON.parse" in accueil


def test_la_retention_ne_garde_que_les_sept_dates_les_plus_recentes(tmp_path):
    for jour in range(1, 12):
        _ecrire(tmp_path, f"2026-01-{jour:02d}")

    entrees = archive.lire_index(tmp_path)
    dates = [e["date"] for e in entrees]
    assert dates == [f"2026-01-{jour:02d}" for jour in range(11, 4, -1)]
    base = tmp_path / "archive"
    for jour in range(1, 5):
        for extension in (".json", ".html", ".txt"):
            assert not (base / f"2026-01-{jour:02d}{extension}").exists()
    for jour in range(5, 12):
        assert (base / f"2026-01-{jour:02d}.json").is_file()


def test_un_index_abime_ne_produit_pas_de_chemin_hors_archive(tmp_path):
    base = tmp_path / "archive"
    base.mkdir()
    # Ces entrées ne sont pas des dates réelles ou tentent de sortir du dossier.
    (base / "index.json").write_text(json.dumps({
        "version": 1,
        "jours": [
            {"date": "../hors-archive"},
            {"date": "2026-13-40"},
            {"date": "2026-01-01", "elements": "beaucoup"},
            "pas un objet",
        ],
    }), encoding="utf-8")

    assert archive.lire_index(tmp_path) == []
    assert archive.reconstruire(tmp_path) == []
    assert not (tmp_path / "hors-archive.html").exists()


def test_reconstruire_refait_les_pages_depuis_le_json_sans_relancer_le_moteur(tmp_path):
    _ecrire(tmp_path, "2026-12-18")
    _ecrire(tmp_path, "2026-12-17")
    base = tmp_path / "archive"
    for nom in ("2026-12-18.html", "2026-12-17.html", "2026-12-18.txt", "index.html"):
        (base / nom).unlink()

    entrees = archive.reconstruire(tmp_path, langue="fr")

    assert [e["date"] for e in entrees] == ["2026-12-18", "2026-12-17"]
    assert "sdb-archive-banner" in (base / "2026-12-18.html").read_text(encoding="utf-8")
    assert (base / "2026-12-18.txt").read_text(encoding="utf-8") == RAPPORT
    assert (base / "index.html").is_file()


def test_un_json_abime_et_une_page_vide_sont_ignores(tmp_path):
    _ecrire(tmp_path, "2026-12-18")
    base = tmp_path / "archive"
    # JSON daté corrompu, puis une page HTML vide.
    (base / "2026-12-17.json").write_text("{abîmé", encoding="utf-8")
    (base / "2026-12-16.json").write_text(
        json.dumps({"date": "2026-12-16", "html": "   ", "texte": "x"}), encoding="utf-8")
    (base / "index.json").write_text(json.dumps({
        "version": 1,
        "jours": [{"date": "2026-12-18", "elements": 42, "critiques": 2, "cves": 12},
                  {"date": "2026-12-17"}, {"date": "2026-12-16"}],
    }), encoding="utf-8")

    assert [e["date"] for e in archive.lire_index(tmp_path)] == ["2026-12-18"]
    assert [e["date"] for e in archive.reconstruire(tmp_path)] == ["2026-12-18"]


def test_une_date_invalide_est_refusee(tmp_path):
    with pytest.raises(ValueError):
        archive.enregistrer(tmp_path, "../2026-12-18", PAGE, RAPPORT)
    with pytest.raises(ValueError):
        archive.enregistrer(tmp_path, "2026-02-31", PAGE, RAPPORT)
    with pytest.raises(ValueError):
        archive.enregistrer(tmp_path, "2026-12-18", "   ", RAPPORT)


def test_archiver_depuis_rapport_lit_le_marqueur_du_moteur(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    (source / "rapport.html").write_text(PAGE, encoding="utf-8")
    (source / "rapport.txt").write_text(RAPPORT, encoding="utf-8")

    assert archive.archiver_depuis_rapport(tmp_path / "data", source) is None
    assert not (tmp_path / "data" / "archive").exists()

    (source / "derniere_veille.json").write_text(
        json.dumps({"date": "2026-12-18"}), encoding="utf-8")
    assert archive.archiver_depuis_rapport(tmp_path / "data", source) == "2026-12-18"
    assert (tmp_path / "data" / "archive" / "2026-12-18.html").is_file()


def test_la_bande_ancien_nouveau_ne_relie_que_des_dates_valides(tmp_path):
    _ecrire(tmp_path, "2026-12-18")
    _ecrire(tmp_path, "2026-12-17")
    page = (tmp_path / "archive" / "2026-12-17.html").read_text(encoding="utf-8")
    assert 'href="2026-12-18.html"' in page
    # La bannière ne tire aucun lien de données autres que des dates relues.
    assert "../rapport.html" not in page  # aucun rapport racine dans ce test


# --------------------------------------------------------------------------- tendances


def _base_stats(tmp_path: Path) -> Path:
    chemin = tmp_path / "stats.db"
    conn = sqlite3.connect(chemin)
    conn.executescript(
        "CREATE TABLE articles (lien TEXT PRIMARY KEY, vu_le TEXT NOT NULL, source TEXT,"
        " categorie TEXT, titre TEXT, score INTEGER, criticite TEXT, nb_cves INTEGER,"
        " ransomware INTEGER);"
        "CREATE TABLE cves (cve TEXT PRIMARY KEY, vue_le TEXT NOT NULL, epss REAL, cvss REAL,"
        " kev INTEGER DEFAULT 0, ransomware INTEGER DEFAULT 0, produit TEXT);")
    lignes = [
        ("a", "2026-12-15", "Source A", 12, "🔴"),
        ("b", "2026-12-15", "Source B", 3, ""),
        ("c", "2026-12-16", "Source A", 11, "🔴"),
    ]
    for lien, jour, source, score, criticite in lignes:
        conn.execute("INSERT INTO articles VALUES (?,?,?,?,?,?,?,?,?)",
                     (lien, jour, source, None, "titre", score, criticite, 0, 0))
    # `weekly_stats` ignore les trois premiers jours d'historique (amorçage) : trois jours
    # anciens hors fenêtre donnent un historique réel sans fausser les compteurs.
    for indice in range(3):
        conn.execute("INSERT INTO articles VALUES (?,?,?,?,?,?,?,?,?)",
                     (f"seed-{indice}", f"2026-11-0{indice + 1}", "Source A", None, "titre",
                      0, "", 0, 0))
    conn.execute("INSERT INTO cves (cve, vue_le) VALUES ('CVE-2026-0001', '2026-12-16')")
    conn.commit()
    conn.close()
    return chemin


def test_la_serie_couvre_les_sept_jours_complets_avant_aujourd_hui(tmp_path):
    _base_stats(tmp_path)

    donnees = tendances.charger(tmp_path, date(2026, 12, 18))

    assert donnees is not None
    assert [e["date"] for e in donnees["serie"]] == [
        "2026-12-11", "2026-12-12", "2026-12-13", "2026-12-14",
        "2026-12-15", "2026-12-16", "2026-12-17"]
    assert sum(e["articles"] for e in donnees["serie"]) == 3
    assert sum(e["critiques"] for e in donnees["serie"]) == 2
    par_jour = {e["date"]: e for e in donnees["serie"]}
    assert par_jour["2026-12-15"] == {"date": "2026-12-15", "articles": 2, "critiques": 1}
    assert par_jour["2026-12-13"]["articles"] == 0       # un jour vide reste dans la série
    assert donnees["statistiques"]["current"]["articles"] == 3
    assert donnees["statistiques"]["current"]["critical"] == 2
    assert "3 items" in donnees["tendance"]
    assert "Source A" in donnees["sources"]


def test_tendances_sans_base_ou_sans_donnees_ne_levent_pas(tmp_path):
    assert tendances.charger(tmp_path / "absent", date(2026, 12, 18)) is None
    vide = tmp_path / "vide"
    vide.mkdir()
    conn = sqlite3.connect(vide / "stats.db")
    conn.executescript(
        "CREATE TABLE articles (lien TEXT PRIMARY KEY, vu_le TEXT NOT NULL, source TEXT,"
        " categorie TEXT, titre TEXT, score INTEGER, criticite TEXT, nb_cves INTEGER,"
        " ransomware INTEGER);"
        "CREATE TABLE cves (cve TEXT PRIMARY KEY, vue_le TEXT NOT NULL, epss REAL, cvss REAL,"
        " kev INTEGER DEFAULT 0, ransomware INTEGER DEFAULT 0, produit TEXT);")
    conn.close()
    # Une base sans deux jours d'historique : weekly_stats rend None, la vue aussi.
    assert tendances.charger(vide, date(2026, 12, 18)) is None


def test_un_run_reussi_archive_le_rapport_envoye(tmp_path, monkeypatch):
    faux = tmp_path / "faux_moteur.py"
    faux.write_text(
        "import json, pathlib\n"
        "pathlib.Path('rapport.html').write_text('<html><body><h1>Rapport</h1></body></html>', encoding='utf-8')\n"
        "pathlib.Path('rapport.txt').write_text('42 item(s) over 27 h · 7/199 sources active · 12 CVE · critical: 2 · important: 5 · CVE ransomware: 1 · cyberattacks recorded: 3 · IBM countries flagged: 4/11\\n', encoding='utf-8')\n"
        "pathlib.Path('derniere_veille.json').write_text(json.dumps({'date': '2026-12-18'}), encoding='utf-8')\n",
        encoding="utf-8")
    monkeypatch.setattr(runner, "commande_moteur",
                        lambda mode="run": [sys.executable, str(faux)])
    monkeypatch.setattr(runner, "reseau_disponible", lambda *a, **k: True)
    journal = logging_setup.journaliser(tmp_path / "journal.log")

    resultat = runner.executer({"email_user": "bot@example.com",
                                "recipient_email": "dest@example.com"},
                               "motdepasse", journal, dossier=tmp_path)

    assert resultat.statut == "ok"
    assert (tmp_path / "archive" / "2026-12-18.json").is_file()
    assert "Rapport" in (tmp_path / "archive" / "2026-12-18.html").read_text(encoding="utf-8")


def test_un_run_en_echec_n_archive_pas(tmp_path, monkeypatch):
    faux = tmp_path / "faux_moteur.py"
    faux.write_text(
        "import pathlib, sys\n"
        "pathlib.Path('rapport.html').write_text('<html><body>x</body></html>', encoding='utf-8')\n"
        "pathlib.Path('rapport.txt').write_text('x', encoding='utf-8')\n"
        "pathlib.Path('derniere_veille.json').write_text('{\"date\": \"2026-12-18\"}', encoding='utf-8')\n"
        "sys.exit(1)\n", encoding="utf-8")
    monkeypatch.setattr(runner, "commande_moteur",
                        lambda mode="run": [sys.executable, str(faux)])
    monkeypatch.setattr(runner, "reseau_disponible", lambda *a, **k: True)
    journal = logging_setup.journaliser(tmp_path / "journal.log")

    resultat = runner.executer({"email_user": "bot@example.com",
                                "recipient_email": "dest@example.com"},
                               "motdepasse", journal, dossier=tmp_path)

    assert resultat.statut == "erreur"
    assert not (tmp_path / "archive").exists()

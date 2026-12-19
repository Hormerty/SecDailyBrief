"""Les renvois entre documents doivent résoudre : fichier, ligne, ancre, titre cité.

La règle du dépôt est de mécaniser ce qui peut l'être. Les cinq documents ne fusionnent pas -
lecteurs et rôles différents - mais leurs renvois croisés ne corrigent la dérive que si quelque
chose les vérifie. Ce test le fait pour les formes réellement utilisées : liens Markdown,
références en code (`docs/RELEASE.md:132`), et titres de section cités entre guillemets.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
DOCUMENTS = [RACINE / "README.md", *sorted((RACINE / "docs").glob("*.md"))]
#: Documents cités par nom mais qui ne vivent pas ici : `SOURCES.md` dans le dépôt du moteur,
#: `AGENTS.md` à la racine du workspace (règle de travail, hors des deux dépôts).
EXTERNES = {"SOURCES.md", "AGENTS.md"}

LIEN = re.compile(r"\[[^\]]*\]\(([^)]+)\)")
CODE_DOCS = re.compile(r"`(docs/[A-Za-z0-9_.-]+\.md)(?::(\d+))?`")
CODE_COURT = re.compile(r"`([A-Z][A-Za-z0-9_.-]*\.md)(?::(\d+))?`")
TITRE_CITE = re.compile(r"`docs/([A-Za-z0-9_.-]+\.md)`\s*\(\s*[\"“](.+?)[\"”]\s*\)")


def _slug(titre: str) -> str:
    """L'ancre GitHub d'un titre, pour les accents et la ponctuation des docs."""
    texte = titre.strip().lower()
    texte = re.sub(r"<[^>]+>", "", texte)
    texte = re.sub(r"[`*_~]", "", texte)
    texte = re.sub(r"[^\w\s-]", "", texte, flags=re.UNICODE)
    return re.sub(r"\s+", "-", texte.strip()).strip("-")


def _titres(fichier: Path) -> set[str]:
    resultat = set()
    dans_code = False
    for ligne in fichier.read_text(encoding="utf-8").splitlines():
        if ligne.strip().startswith("```"):
            dans_code = not dans_code
            continue
        if dans_code:
            continue
        trouve = re.match(r"^(#{1,6})\s+(.*?)\s*#*\s*$", ligne)
        if trouve:
            resultat.add(_slug(trouve.group(2)))
    return resultat


def _resoudre(fichier: Path, chemin: str) -> Path | None:
    """Le fichier visé, ou None si le renvoi sort du dépôt (page GitHub, URL)."""
    if not chemin:
        return fichier
    candidat = (fichier.parent / chemin).resolve()
    try:
        candidat.relative_to(RACINE)
    except ValueError:
        return None
    if not candidat.exists() and (RACINE / chemin).exists():
        return RACINE / chemin
    return candidat


def test_les_renvois_entre_documents_resolvent():
    problemes = []
    for fichier in DOCUMENTS:
        texte = fichier.read_text(encoding="utf-8")

        for cible in LIEN.findall(texte):
            cible = cible.strip().strip("<>")
            if cible.startswith(("http://", "https://", "mailto:", "#")):
                continue
            chemin, _, ancre = cible.partition("#")
            if not chemin.endswith(".md"):
                continue                    # page GitHub (../../releases/latest)
            destination = _resoudre(fichier, chemin)
            if destination is None or not destination.exists():
                problemes.append(f"{fichier.name}: lien mort vers {cible}")
                continue
            if ancre and ancre not in _titres(destination):
                problemes.append(f"{fichier.name}: ancre absente dans {cible}")

        for chemin, ligne in CODE_DOCS.findall(texte) + CODE_COURT.findall(texte):
            if chemin in EXTERNES:
                continue
            destination = _resoudre(fichier, chemin)
            if destination is None or not destination.exists():
                problemes.append(f"{fichier.name}: référence à un fichier absent : {chemin}")
                continue
            if ligne:
                total = len(destination.read_text(encoding="utf-8").splitlines())
                if not 1 <= int(ligne) <= total:
                    problemes.append(
                        f"{fichier.name}: {chemin}:{ligne} hors du fichier ({total} lignes)")

        for nom, titre in TITRE_CITE.findall(texte):
            destination = _resoudre(fichier, f"docs/{nom}")
            if destination is None or not destination.exists():
                problemes.append(f"{fichier.name}: section citée d'un fichier absent : {nom}")
            elif _slug(titre) not in _titres(destination):
                problemes.append(f"{fichier.name}: section absente de {nom} : {titre!r}")

    assert not problemes, "\n".join(problemes)


def test_launch_annonce_le_bon_nombre_de_sources():
    """m-4 et A15-L8 : refuse « 198 » meme separe de « sources » par un mot."""
    texte = (RACINE / "docs" / "launch.md").read_text(encoding="utf-8")
    assert not re.search(r"\b198\b.{0,40}\bsources?\b", texte, re.IGNORECASE)
    assert "199 sources" in texte


def test_le_lien_sources_suit_le_moteur_epingle():
    """Le SOURCES.md montré au lecteur est celui du commit réellement embarqué."""
    verrou = json.loads((RACINE / "vendor" / "engine.json").read_text(encoding="utf-8"))
    texte = (RACINE / "README.md").read_text(encoding="utf-8")
    assert f"Sec_Daily_report-/blob/{verrou['commit']}/SOURCES.md" in texte


def test_la_licence_apache_ses_notices_et_sa_presence_dans_les_archives():
    licence = (RACINE / "LICENSE").read_text(encoding="utf-8")
    notice = (RACINE / "NOTICE").read_text(encoding="utf-8")
    contribution = (RACINE / "CONTRIBUTING.md").read_text(encoding="utf-8")

    assert "Apache License" in licence and "Version 2.0, January 2004" in licence
    assert "SecDailyBrief" in notice and "github.com/Hormerty/SecDailyBrief" in notice
    assert "Apache License 2.0" in contribution
    assert "Developer Certificate of Origin" in contribution
    assert 'license = { text = "Apache-2.0" }' in (
        RACINE / "pyproject.toml").read_text(encoding="utf-8")
    for nom in ("README.txt", "README-linux.txt"):
        paquet = (RACINE / "build" / nom).read_text(encoding="utf-8")
        assert "Apache License 2.0: see LICENSE and NOTICE" in paquet
    assert 'Copy-Item "NOTICE"' in (
        RACINE / "build" / "build.ps1").read_text(encoding="utf-8")
    assert 'cp LICENSE NOTICE CHANGELOG.md' in (
        RACINE / "build" / "build.sh").read_text(encoding="utf-8")

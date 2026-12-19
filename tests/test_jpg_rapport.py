"""Le rapport quotidien en images JPG jointes (une page par image)."""
from __future__ import annotations

import io

import pytest
from PIL import Image

from secdailybrief import jpg_rapport


def test_le_jpg_produit_des_images_valides_avec_la_hierarchie_du_pdf():
    texte = (
        "Titre du rapport\n\n"
        "##### TOP PRIORITIES TODAY #####\n"
        "- [CRITICAL] [ACTIVE] CVE-2026-0001: une alerte avec un très long lien "
        "https://example.org/" + "a" * 180 + "\n"
        "  https://example.org/source\n\n"
        "== DNSC (Roumanie) (1) ==\n"
        "- [IMPORTANT] Une alerte importante\n"
    )

    pages = jpg_rapport.construire_jpg(texte, titre="Rapport de contrôle")

    assert pages
    for donnees in pages:
        assert donnees.startswith(b"\xff\xd8") and donnees.endswith(b"\xff\xd9")
        with Image.open(io.BytesIO(donnees)) as image:
            assert image.format == "JPEG"
            assert image.size == (jpg_rapport.LARGEUR, jpg_rapport.HAUTEUR)
            assert image.mode == "RGB"
    assert jpg_rapport.noms_pieces("2026-12-19", total=2) == [
        "SecDailyBrief-2026-12-19-01.jpg", "SecDailyBrief-2026-12-19-02.jpg",
    ]


def test_les_garde_fous_de_taille_et_de_pages_empechent_une_piece_geante(monkeypatch):
    monkeypatch.setattr(jpg_rapport, "MAX_OCTETS", 1)
    with pytest.raises(ValueError, match="trop lourd"):
        jpg_rapport.construire_jpg("Une ligne", titre="Rapport")

    monkeypatch.undo()
    monkeypatch.setattr(jpg_rapport, "MAX_PAGES", 1)
    with pytest.raises(ValueError, match="trop long"):
        jpg_rapport.construire_jpg("\n".join(f"- alerte {i}" for i in range(120)), titre="Rapport")


def test_la_page_1_garde_le_cadre_synthese_et_ne_met_plus_de_barres_rouges(monkeypatch):
    texte = (
        "412 item(s) over 27 h · 67/199 sources active · 205 CVE · critical: 92 · "
        "important: 151 · CVE ransomware: 1 · cyberattacks recorded: 0 · "
        "IBM countries flagged: 13/29\n"
        "TTP: T1190 (18)\n"
        "Sources in error: CERT-EU: injoignable\n"
        "Silent sources: Objective-See (62 d, cadence 60)\n"
        "##### TOP PRIORITIES TODAY #####\n"
        "- [CRITICAL] [ACTIVE] Une alerte prioritaire\n"
    )
    cadres = []
    original = jpg_rapport._Pages.cadre_synthese

    def espion(self, diagnostics):
        cadres.append((self.resume, list(diagnostics)))
        return original(self, diagnostics)

    monkeypatch.setattr(jpg_rapport._Pages, "cadre_synthese", espion)
    pages = jpg_rapport.construire_jpg(texte, titre="Rapport de contrôle")

    assert len(cadres) == 1
    resume, diagnostics = cadres[0]
    assert resume.elements == 412 and resume.critiques == 92
    assert diagnostics[:2] == [texte.splitlines()[0], "TTP: T1190 (18)"]
    assert any("Silent sources" in ligne for ligne in diagnostics)

    with Image.open(io.BytesIO(pages[0])) as image:
        rgb = image.convert("RGB")
        # Les deux traits rouge et orange sous le filet bleu ont disparu : dans la zone du
        # titre, aucun pixel rouge vif ne forme de barre horizontale.
        rouges_par_ligne = []
        for y in range(130):
            rouges = 0
            for x in range(rgb.width):
                r, g, b = rgb.getpixel((x, y))
                if r > g + 35 and r > b + 35 and r > 100:
                    rouges += 1
            rouges_par_ligne.append(rouges)
        assert max(rouges_par_ligne) < 30

"""Rapport quotidien en images JPG, une page par image.

Le rendu part du même rapport texte que le PDF. Les polices et les couleurs reprennent la
hiérarchie du PDF (titres bleus encadrés, origines en bande foncée, alertes critiques en
rouge, importantes en ambre). Un JPG ne peut pas contenir de liens cliquables : le
courriel qui choisit ce format ajoute automatiquement la version HTML cliquable.
"""
from __future__ import annotations

import io
import logging
import os
import re
from functools import lru_cache

from . import synthese
from .pdf_rapport import _classer_ligne, _grouper_lignes, _texte_affichable

log = logging.getLogger(__name__)

LARGEUR = 1240
HAUTEUR = 1754
MARGE = 64

#: Un rapport ordinaire tient largement dans ces limites. Au-delà, le JPG est omis avec un
#: avertissement plutôt que de produire une pièce jointe géante.
MAX_PAGES = 60
#: Mesuré sur le rapport complet du 19 décembre 2026 : 22 pages pour 8,0 Mo de JPEG.
MAX_OCTETS = 12_000_000

_REGULIER = (
    r"C:\Windows\Fonts\DejaVuSans.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/TTF/DejaVuSans.ttf",
    "/Library/Fonts/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    "/usr/share/fonts/liberation/LiberationSans-Regular.ttf",
)
_GRAS = (
    r"C:\Windows\Fonts\DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
    "/Library/Fonts/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "/usr/share/fonts/liberation/LiberationSans-Bold.ttf",
)

_NOIR = "#17212b"
_BLEU = "#17365d"
_BLEU_CLAIR = "#d8ecfa"
_BLEU_BORD = "#4b8fbd"
_BLEU_SOURCE = "#24557a"
_ROUGE = "#9f1d16"
_AMBRE = "#7a4100"
_LIEN = "#0b57d0"
_GRIS = "#5f6b7a"


@lru_cache(maxsize=32)
def _police(taille: int, gras: bool = False):
    """Police DejaVu (ou Liberation) ; repli sur la police par défaut de Pillow."""
    from PIL import ImageFont

    for chemin in (_GRAS if gras else _REGULIER):
        if os.path.isfile(chemin):
            try:
                return ImageFont.truetype(chemin, taille)
            except OSError:
                continue
    return ImageFont.load_default(size=taille)


def _envelopper(texte: str, police, largeur: float) -> list[str]:
    """Coupe le texte aux espaces, puis les URL trop longues, sans en perdre un caractère."""
    texte = " ".join(str(texte).split())
    if not texte:
        return []
    lignes: list[str] = []
    courant = ""
    for mot in texte.split(" "):
        essai = f"{courant} {mot}".strip()
        if not courant or police.getlength(essai) <= largeur:
            if police.getlength(essai) > largeur:
                # Mot plus large qu'une ligne (souvent une URL) : coupe par caractère.
                morceau = ""
                for caractere in mot:
                    if police.getlength(morceau + caractere) <= largeur:
                        morceau += caractere
                    else:
                        if morceau:
                            lignes.append(morceau)
                        morceau = caractere
                courant = morceau
            else:
                courant = essai
            continue
        lignes.append(courant)
        courant = mot
        while police.getlength(courant) > largeur:
            morceau = ""
            for caractere in courant:
                if police.getlength(morceau + caractere) <= largeur:
                    morceau += caractere
                else:
                    break
            lignes.append(morceau)
            courant = courant[len(morceau):]
    if courant:
        lignes.append(courant)
    return lignes


def _couleur_ligne(ligne: str, premier: bool) -> str:
    alerte = premier and ligne.startswith("• ")
    if alerte and "[CRITICAL]" in ligne:
        return _ROUGE
    if alerte and "[IMPORTANT]" in ligne:
        return _AMBRE
    if ligne.lstrip().startswith(("http://", "https://")):
        return _LIEN
    return _NOIR


class _Pages:
    """Dessine les pages une à une et garde leurs octets JPEG."""

    def __init__(self, titre: str, texte: str):
        from PIL import Image, ImageDraw

        self.Image = Image
        self.ImageDraw = ImageDraw
        self.titre = " ".join(_texte_affichable(titre or "SecDailyBrief").split())
        self.texte = texte
        self.resume = synthese.depuis_texte(texte)
        self.pages: list[bytes] = []
        self.numero = 0
        self.image = None
        self.dessin = None
        self.y = 0
        self.bas = HAUTEUR - 62
        self.nouvelle_page()

    def nouvelle_page(self) -> None:
        if self.image is not None:
            self._terminer_page()
        self.image = self.Image.new("RGB", (LARGEUR, HAUTEUR), "white")
        self.dessin = self.ImageDraw.Draw(self.image)
        self.numero += 1
        if self.numero == 1:
            police = _police(30, gras=True)
            lignes = _envelopper(self.titre, police, LARGEUR - 2 * MARGE)
            y = 48
            for ligne in lignes:
                largeur = police.getlength(ligne)
                self.dessin.text(((LARGEUR - largeur) / 2, y), ligne, font=police, fill=_BLEU)
                y += 38
            self.dessin.line((MARGE, y + 6, LARGEUR - MARGE, y + 6), fill=_BLEU_BORD, width=3)
            self.y = y + 24
        else:
            police = _police(13, gras=True)
            self.dessin.text((MARGE, 22), self.titre, font=police, fill=_GRIS)
            self.dessin.line((MARGE, 47, LARGEUR - MARGE, 47), fill="#d5dce5", width=1)
            self.y = 68
        self.bas = HAUTEUR - 62

    def _terminer_page(self) -> None:
        self.dessin.line((MARGE, HAUTEUR - 45, LARGEUR - MARGE, HAUTEUR - 45),
                         fill="#b8c6d8", width=1)
        police = _police(12)
        self.dessin.text((MARGE, HAUTEUR - 36), "SecDailyBrief · JPEG", font=police, fill=_GRIS)
        numero = f"page {self.numero}"
        self.dessin.text((LARGEUR - MARGE - police.getlength(numero), HAUTEUR - 36),
                         numero, font=police, fill=_GRIS)
        flux = io.BytesIO()
        self.image.save(flux, "JPEG", quality=75, optimize=True, subsampling=2)
        self.pages.append(flux.getvalue())

    def place(self, hauteur: int) -> None:
        """Passe à la page suivante si le prochain élément ne tient pas."""
        if self.y + hauteur > self.bas:
            self.nouvelle_page()

    def cadre_synthese(self, diagnostics: list[str]) -> None:
        """Le bandeau supérieur du PDF : compteurs, fenêtre et diagnostics dans un cadre."""
        assert self.resume is not None
        valeur_police = _police(32, gras=True)
        etiquette_police = _police(12)
        texte_police = _police(15)
        bord = 16
        entre = 8
        hauteur_carte = 82
        largeur_utile = LARGEUR - 2 * MARGE - 2 * bord
        largeur_carte = (largeur_utile - 4 * entre) // 5
        cartes = (
            (str(self.resume.elements), "ITEMS", _BLEU),
            (str(self.resume.cves), "DISTINCT CVES", _BLEU),
            (str(self.resume.critiques), "CRITICAL", "#a62929"),
            (str(self.resume.importants), "IMPORTANT", "#9a5b00"),
            (f"{self.resume.sources_actives}/{self.resume.sources_total}", "SOURCES", _BLEU),
        )
        detail = (
            f"Window: {self.resume.fenetre_heures} h · "
            f"Ransomware-linked CVEs: {self.resume.cves_rancongiciel} · "
            f"Recorded cyberattacks: {self.resume.attaques} · "
            f"Countries flagged: {self.resume.pays}/{self.resume.pays_total}"
        )
        lignes_detail = _envelopper(detail, texte_police, largeur_utile)
        lignes_diag = [
            ligne
            for diagnostic in diagnostics
            for ligne in _envelopper(diagnostic, texte_police, largeur_utile)
        ]
        hauteur = (bord + hauteur_carte + 12 + len(lignes_detail) * 21
                   + (6 + len(lignes_diag) * 21 if lignes_diag else 0) + bord)

        self.place(22 + hauteur + 10)
        self.dessin.text((MARGE, self.y), "AT A GLANCE", font=_police(14, gras=True),
                         fill=_GRIS)
        self.y += 22
        haut = self.y
        self.dessin.rounded_rectangle((MARGE, haut, LARGEUR - MARGE, haut + hauteur),
                                      radius=10, fill="#fbfcfe", outline="#b8c6d8", width=2)
        x = MARGE + bord
        for valeur, etiquette, couleur in cartes:
            self.dessin.rounded_rectangle((x, haut + bord, x + largeur_carte,
                                           haut + bord + hauteur_carte),
                                          radius=4, fill="#f3f6fb", outline="#b8c6d8", width=1)
            self.dessin.text((x + 12, haut + bord + 6), valeur, font=valeur_police,
                             fill=couleur)
            self.dessin.text((x + 12, haut + bord + 53), etiquette, font=etiquette_police,
                             fill="#526071")
            x += largeur_carte + entre
        y = haut + bord + hauteur_carte + 12
        for ligne in lignes_detail:
            self.dessin.text((MARGE + bord, y), ligne, font=texte_police, fill="#394558")
            y += 21
        if lignes_diag:
            y += 6
            for ligne in lignes_diag:
                self.dessin.text((MARGE + bord, y), ligne, font=texte_police, fill="#394558")
                y += 21
        self.y = haut + hauteur + 14

    def titre_section(self, texte: str) -> None:
        police = _police(24, gras=True)
        lignes = _envelopper(texte, police, LARGEUR - 2 * MARGE - 36)
        hauteur = len(lignes) * 31 + 22
        # Une rubrique ne reste jamais seule en bas de page : on lui garde trois lignes.
        self.place(hauteur + 80)
        self.dessin.rounded_rectangle((MARGE, self.y, LARGEUR - MARGE, self.y + hauteur),
                                      radius=10, fill=_BLEU_CLAIR, outline=_BLEU_BORD, width=2)
        y = self.y + 10
        for ligne in lignes:
            largeur = police.getlength(ligne)
            self.dessin.text(((LARGEUR - largeur) / 2, y), ligne, font=police, fill=_BLEU)
            y += 31
        self.y += hauteur + 12

    def titre_source(self, texte: str) -> None:
        police = _police(17, gras=True)
        lignes = _envelopper(texte, police, LARGEUR - 2 * MARGE - 32)
        hauteur = len(lignes) * 24 + 16
        self.place(hauteur + 55)
        self.dessin.rounded_rectangle((MARGE, self.y, LARGEUR - MARGE, self.y + hauteur),
                                      radius=4, fill=_BLEU_SOURCE, outline=_BLEU,
                                      width=1)
        y = self.y + 7
        for ligne in lignes:
            self.dessin.text((MARGE + 15, y), ligne, font=police, fill="white")
            y += 24
        self.y += hauteur + 9

    def rubrique(self, texte: str) -> None:
        police = _police(16, gras=True)
        lignes = _envelopper(texte, police, LARGEUR - 2 * MARGE)
        self.place(len(lignes) * 22 + 30)
        for ligne in lignes:
            self.dessin.text((MARGE, self.y), ligne, font=police, fill="#46515d")
            self.y += 22
        self.y += 4

    def separateur(self) -> None:
        self.place(24)
        self.dessin.line((MARGE, self.y + 10, LARGEUR - MARGE, self.y + 10),
                         fill="#aab6c4", width=1)
        self.y += 22

    def corps(self, bloc: list[str]) -> None:
        police = _police(16)
        for indice, brute in enumerate(bloc):
            propre = _texte_affichable(brute).strip()
            if not propre:
                continue
            if propre.startswith("- "):
                propre = "• " + propre[2:]
            couleur = _couleur_ligne(propre, indice == 0)
            retrait = 16 if brute[:1].isspace() else 0
            for ligne in _envelopper(propre, police, LARGEUR - 2 * MARGE - retrait):
                self.place(23)
                self.dessin.text((MARGE + retrait, self.y), ligne, font=police, fill=couleur)
                self.y += 23
        self.y += 3

    def rendre(self) -> list[bytes]:
        blocs = _grouper_lignes(self.texte)
        diagnostics: list[str] = []
        if self.resume is not None:
            while blocs:
                premier_diagnostic = _texte_affichable(blocs[0][0])
                if not re.match(
                        r"^(?:\d+ item\(s\) over |TTP:|Sources in error:|Silent sources|"
                        r"Broken sources|Moved feeds)", premier_diagnostic):
                    break
                diagnostics.append(premier_diagnostic)
                blocs.pop(0)
            self.cadre_synthese(diagnostics)
        for bloc in blocs:
            premier = _texte_affichable(bloc[0])
            genre, contenu = _classer_ligne(premier)
            if genre == "section":
                self.titre_section(contenu)
            elif genre == "sous_section":
                self.titre_source(contenu)
            elif genre == "rubrique":
                self.rubrique(contenu)
            elif genre == "separateur":
                self.separateur()
            else:
                self.corps(bloc)
        self._terminer_page()
        if len(self.pages) > MAX_PAGES:
            raise ValueError(f"rapport JPG trop long : {len(self.pages)} pages (maximum {MAX_PAGES})")
        if sum(map(len, self.pages)) > MAX_OCTETS:
            raise ValueError(
                f"rapport JPG trop lourd : {sum(map(len, self.pages))} octets (maximum {MAX_OCTETS})")
        return self.pages


def construire_jpg(texte: str, titre: str = "SecDailyBrief") -> list[bytes]:
    """Rend le rapport en pages JPEG ; chaque élément est un fichier autonome."""
    return _Pages(titre, texte).rendre()


def noms_pieces(jour: str | None = None, total: int = 1) -> list[str]:
    """Noms de pièces joints, numérotés pour que le client mail garde l'ordre."""
    from datetime import date

    jour = jour or date.today().isoformat()
    return [f"SecDailyBrief-{jour}-{numero:02d}.jpg" for numero in range(1, total + 1)]

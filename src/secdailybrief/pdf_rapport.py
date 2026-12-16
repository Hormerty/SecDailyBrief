"""Rapport quotidien en PDF joint au courriel (réglage `format_rapport = pdf`).

Le PDF est construit depuis le rapport texte que le moteur produit déjà. Le courriel garde
sa partie texte et HTML : le PDF est une pièce jointe en plus, jamais un remplacement.
Les alertes immédiates ne passent pas ici : `__main__.executer_moteur` n'installe la greffe
que pour le mode « rapport ».

Le module moteur (`vendor/veille.py`) n'est pas modifié : `installer` remplace à l'exécution
la fonction `build_message` du module chargé, qui est le seul point où le message est formé.
"""
from __future__ import annotations

import io
import logging
import os
from datetime import date
from xml.sax.saxutils import escape

log = logging.getLogger(__name__)

_POLICE = None
_POLICES = (
    r"C:\Windows\Fonts\DejaVuSans.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/TTF/DejaVuSans.ttf",
    "/Library/Fonts/DejaVuSans.ttf",
)


def _police() -> str:
    """La police du PDF. DejaVu quand elle est là, sinon Helvetica (latin seulement)."""
    global _POLICE
    if _POLICE is not None:
        return _POLICE
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont

    for chemin in _POLICES:
        if os.path.isfile(chemin):
            try:
                pdfmetrics.registerFont(TTFont("SecDailyBriefSans", chemin))
                _POLICE = "SecDailyBriefSans"
                return _POLICE
            except Exception as exc:       # noqa: BLE001 - police illisible : on essaie la suivante
                log.info("Police PDF ignorée (%s) : %s", chemin, exc)
            break
    _POLICE = "Helvetica"
    return _POLICE


def construire_pdf(texte: str, titre: str = "SecDailyBrief") -> bytes:
    """Le rapport texte rendu en PDF (A4, texte sélectionnable)."""
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

    flux = io.BytesIO()
    doc = SimpleDocTemplate(flux, pagesize=A4, leftMargin=16 * mm, rightMargin=16 * mm,
                            topMargin=15 * mm, bottomMargin=15 * mm,
                            title=str(titre or "SecDailyBrief"), author="SecDailyBrief")
    police = _police()
    corps = ParagraphStyle("corps", fontName=police, fontSize=8.7, leading=11.2,
                           spaceAfter=1.5)
    entete = ParagraphStyle("entete", parent=corps, fontSize=15, leading=19, spaceAfter=8)
    titre_section = ParagraphStyle("section", parent=corps, fontSize=10.5, leading=13,
                                   spaceBefore=6, spaceAfter=3)
    histoire = [Paragraph(escape(str(titre or "SecDailyBrief")), entete)]
    for ligne in str(texte or "").splitlines():
        nue = ligne.rstrip()
        if not nue.strip():
            histoire.append(Spacer(1, 2 * mm))
            continue
        texte_xml = escape(nue)
        court = len(nue) <= 110 and any(c.isalpha() for c in nue)
        if court and nue == nue.upper():
            histoire.append(Paragraph(texte_xml, titre_section))
        else:
            histoire.append(Paragraph(texte_xml, corps))
    if len(histoire) == 1:
        histoire.append(Paragraph("(rapport vide)", corps))
    doc.build(histoire)
    return flux.getvalue()


def _nom_piece_jointe() -> str:
    return f"SecDailyBrief-{date.today().isoformat()}.pdf"


def installer(module) -> None:
    """Greffe le PDF sur `module.build_message`. Appel idempotent.

    La pièce jointe n'est ajoutée que si sa fabrication réussit : sinon le message d'origine
    (texte + HTML) part sans PDF et le journal dit pourquoi. Un rapport ne doit jamais être
    perdu parce que la mise en page a échoué.
    """
    if getattr(module, "_pdf_rapport_installe", False):
        return
    original = module.build_message

    def build_message_avec_pdf(sender, recipient, subject, html_body, text_body):
        base = original(sender, recipient, subject, html_body, text_body)
        try:
            pdf = construire_pdf(text_body, titre=subject)
        except Exception as exc:           # noqa: BLE001 - le rapport texte part quand même
            log.warning("PDF du rapport non genere, courriel envoye sans piece jointe : %s", exc)
            return base
        from email.mime.application import MIMEApplication
        from email.mime.multipart import MIMEMultipart

        enveloppe = MIMEMultipart("mixed")
        for cle in ("Subject", "From", "To", "Date", "Message-ID"):
            valeur = base.get(cle)
            if valeur is not None:
                enveloppe[cle] = valeur
            if cle in base:
                del base[cle]
        enveloppe.attach(base)
        piece = MIMEApplication(pdf, _subtype="pdf")
        piece.add_header("Content-Disposition", "attachment", filename=_nom_piece_jointe())
        enveloppe.attach(piece)
        return enveloppe

    module.build_message = build_message_avec_pdf
    module._pdf_rapport_installe = True

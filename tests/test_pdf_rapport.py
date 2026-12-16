"""Le rapport quotidien en PDF joint au courriel (réglage format_rapport = pdf)."""
from __future__ import annotations

import logging
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from secdailybrief import pdf_rapport


class _FauxMoteur:
    """Le minimum de `build_message` du moteur pour éprouver la greffe."""

    def __init__(self):
        self._pdf_rapport_installe = False

    def build_message(self, sender, recipient, subject, html_body, text_body):
        msg = MIMEMultipart("alternative")
        msg["Subject"], msg["From"], msg["To"] = subject, sender, recipient
        msg["Date"] = "Thu, 16 Dec 2026 08:00:00 +0000"
        msg["Message-ID"] = "<essai@example.com>"
        msg.attach(MIMEText(text_body, "plain", "utf-8"))
        msg.attach(MIMEText(html_body, "html", "utf-8"))
        return msg


def _message(module):
    return module.build_message("bot@example.com", "dest@example.com", "Rapport du jour",
                                "<p>Bonjour</p>", "Bonjour")


def test_le_pdf_a_un_en_tete_pdf_et_un_contenu():
    donnees = pdf_rapport.construire_pdf("Titre\n\nCorps du rapport", titre="Rapport")

    assert donnees.startswith(b"%PDF")
    assert len(donnees) > 500


def test_le_pdf_est_une_piece_jointe_en_plus_du_texte_et_du_html():
    module = _FauxMoteur()
    avant = _message(module)
    assert avant.get_content_type() == "multipart/alternative"

    pdf_rapport.installer(module)
    msg = _message(module)

    assert msg.get_content_type() == "multipart/mixed"
    types = [part.get_content_type() for part in msg.walk()]
    assert "multipart/alternative" in types
    assert "text/plain" in types and "text/html" in types and "application/pdf" in types
    piece = [p for p in msg.walk() if p.get_content_type() == "application/pdf"][0]
    assert "attachment" in piece.get("Content-Disposition", "")
    assert piece.get_filename().endswith(".pdf")
    assert piece.get_payload(decode=True).startswith(b"%PDF")


def test_installer_est_idempotent():
    module = _FauxMoteur()
    pdf_rapport.installer(module)
    une_fois = _message(module)
    pdf_rapport.installer(module)
    deux_fois = _message(module)

    assert sum(1 for p in une_fois.walk() if p.get_content_type() == "application/pdf") == 1
    assert sum(1 for p in deux_fois.walk() if p.get_content_type() == "application/pdf") == 1


def test_un_echec_du_pdf_laisse_partir_le_message_texte(monkeypatch, caplog):
    def panne(*a, **k):
        raise RuntimeError("mise en page impossible")

    monkeypatch.setattr(pdf_rapport, "construire_pdf", panne)
    module = _FauxMoteur()
    pdf_rapport.installer(module)

    with caplog.at_level(logging.WARNING):
        msg = _message(module)

    assert msg.get_content_type() == "multipart/alternative"
    assert not [p for p in msg.walk() if p.get_content_type() == "application/pdf"]
    assert "sans piece jointe" in caplog.text

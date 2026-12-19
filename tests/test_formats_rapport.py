"""Le courriel quotidien peut combiner plusieurs formats sans perdre les liens."""
from __future__ import annotations

import logging
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from secdailybrief import formats_rapport, jpg_rapport, pdf_rapport


class _FauxMoteur:
    def __init__(self):
        self.build_message = self._build_message

    @staticmethod
    def _mime_part(corps, sous_type):
        return MIMEText(corps, sous_type, "utf-8")

    def _build_message(self, sender, recipient, subject, html_body, text_body):
        msg = MIMEMultipart("alternative")
        msg["Subject"], msg["From"], msg["To"] = subject, sender, recipient
        msg["Date"] = "Thu, 16 Dec 2026 08:00:00 +0000"
        msg["Message-ID"] = "<essai@example.com>"
        msg.attach(MIMEText(text_body, "plain", "utf-8"))
        msg.attach(MIMEText(html_body, "html", "utf-8"))
        return msg

    def message(self):
        return self.build_message(
            "bot@example.com", "dest@example.com", "Rapport du jour",
            '<p>Bonjour <a href="https://example.org/x">lien</a></p>', "Bonjour")


def _types(msg):
    return [part.get_content_type() for part in msg.walk()]


def _parties(msg, content_type):
    return [part for part in msg.walk() if part.get_content_type() == content_type]


def _corps(part):
    return part.get_payload(decode=True).decode("utf-8")


def test_les_quatre_formats_coexistent_dans_un_meme_courriel(monkeypatch):
    monkeypatch.setattr(pdf_rapport, "construire_pdf", lambda texte, titre: b"%PDF-1.4")
    monkeypatch.setattr(jpg_rapport, "construire_jpg", lambda texte, titre: [b"\xff\xd8\xff\xd9"] * 2)
    module = _FauxMoteur()

    msg = formats_rapport.composer_message(
        module.message(), module, ("texte", "html", "pdf", "jpg"), "Rapport du jour",
        '<p>Bonjour <a href="https://example.org/x">lien</a></p>', "Bonjour")

    assert msg.get_content_type() == "multipart/mixed"
    assert _types(msg) == [
        "multipart/mixed", "multipart/alternative", "text/plain", "text/html",
        "application/pdf", "image/jpeg", "image/jpeg",
    ]
    assert len(_parties(msg, "application/pdf")) == 1
    images = _parties(msg, "image/jpeg")
    assert len(images) == 2
    assert [part.get_filename() for part in images] == [
        f"SecDailyBrief-{__import__('datetime').date.today().isoformat()}-01.jpg",
        f"SecDailyBrief-{__import__('datetime').date.today().isoformat()}-02.jpg",
    ]
    assert all("attachment" in part.get("Content-Disposition", "") for part in images)
    assert 'href="https://example.org/x"' in _corps(_parties(msg, "text/html")[0])
    for entete in ("Subject", "From", "To", "Date", "Message-ID"):
        assert msg.get(entete) == module.message().get(entete)


def test_html_seul_garde_le_corps_riche_cliquable_sans_alternative_texte():
    module = _FauxMoteur()

    msg = formats_rapport.composer_message(
        module.message(), module, ("html",), "Rapport du jour",
        '<p>Bonjour <a href="https://example.org/x">lien</a></p>', "Bonjour")

    assert msg.get_content_type() == "text/html"
    assert "text/plain" not in _types(msg)
    assert 'href="https://example.org/x"' in _corps(msg)
    assert msg["Subject"] == "Rapport du jour"


def test_texte_seul_ne_garde_pas_le_html_et_le_pdf_seul_reste_exclusif(monkeypatch):
    module = _FauxMoteur()
    text_only = formats_rapport.composer_message(
        module.message(), module, ("texte",), "Rapport du jour", "<p>Bonjour</p>", "Bonjour")
    assert text_only.get_content_type() == "text/plain"
    assert _corps(text_only) == "Bonjour"

    monkeypatch.setattr(pdf_rapport, "construire_pdf", lambda texte, titre: b"%PDF-1.4")
    pdf_only = formats_rapport.composer_message(
        module.message(), module, ("pdf",), "Rapport du jour", "<p>Bonjour</p>", "Bonjour")
    assert _types(pdf_only) == ["multipart/mixed", "application/pdf"]


def test_jpg_seul_ajoute_le_html_cliquable_car_une_image_n_a_pas_de_liens(monkeypatch):
    monkeypatch.setattr(jpg_rapport, "construire_jpg", lambda texte, titre: [b"\xff\xd8\xff\xd9"])
    module = _FauxMoteur()

    msg = formats_rapport.composer_message(
        module.message(), module, ("jpg",), "Rapport du jour",
        '<p>Bonjour <a href="https://example.org/x">lien</a></p>', "Bonjour")

    assert _types(msg) == ["multipart/mixed", "text/html", "image/jpeg"]
    assert 'href="https://example.org/x"' in _corps(_parties(msg, "text/html")[0])


def test_un_echec_de_piece_jointe_n_empeche_pas_les_autres_formats(monkeypatch, caplog):
    def panne(*a, **k):
        raise RuntimeError("rendu impossible")

    module = _FauxMoteur()
    monkeypatch.setattr(pdf_rapport, "construire_pdf", panne)
    monkeypatch.setattr(jpg_rapport, "construire_jpg", lambda texte, titre: [b"\xff\xd8\xff\xd9"])
    with caplog.at_level(logging.WARNING):
        msg = formats_rapport.composer_message(
            module.message(), module, ("texte", "html", "pdf", "jpg"), "Rapport du jour",
            "<p>Bonjour</p>", "Bonjour")

    assert "PDF du rapport non genere, piece jointe omise" in caplog.text
    assert "application/pdf" not in _types(msg)
    assert len(_parties(msg, "image/jpeg")) == 1
    assert "multipart/alternative" in _types(msg)

    monkeypatch.setattr(jpg_rapport, "construire_jpg", panne)
    caplog.clear()
    with caplog.at_level(logging.WARNING):
        html_only = formats_rapport.composer_message(
            module.message(), module, ("jpg",), "Rapport du jour", "<p>Bonjour</p>", "Bonjour")
    assert "JPG du rapport non genere, piece jointe omise" in caplog.text
    assert html_only.get_content_type() == "text/html"


def test_le_pdf_seul_en_echec_restaure_le_message_texte_html_d_origine(monkeypatch):
    def panne(*a, **k):
        raise RuntimeError("rendu impossible")

    module = _FauxMoteur()
    monkeypatch.setattr(pdf_rapport, "construire_pdf", panne)
    msg = formats_rapport.composer_message(
        module.message(), module, ("pdf",), "Rapport du jour", "<p>Bonjour</p>", "Bonjour")

    assert _types(msg) == ["multipart/alternative", "text/plain", "text/html"]


def test_installer_est_idempotent_et_suit_les_formats_choisis(monkeypatch):
    monkeypatch.setattr(pdf_rapport, "construire_pdf", lambda texte, titre: b"%PDF-1.4")
    module = _FauxMoteur()

    formats_rapport.installer(module, ("pdf",))
    formats_rapport.installer(module, ("pdf",))

    assert len(_parties(module.message(), "application/pdf")) == 1
    assert module._formats_rapport_installes is True

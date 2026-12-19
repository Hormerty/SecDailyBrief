"""Le rapport quotidien en PDF joint au courriel (réglage format_rapport = pdf)."""
from __future__ import annotations

import logging
import base64
import re
import zlib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from secdailybrief import pdf_rapport, synthese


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


def test_en_mode_pdf_le_rapport_n_est_pas_aussi_dans_le_texte_du_courriel():
    module = _FauxMoteur()
    avant = _message(module)
    assert avant.get_content_type() == "multipart/alternative"

    pdf_rapport.installer(module)
    msg = _message(module)

    assert msg.get_content_type() == "multipart/mixed"
    types = [part.get_content_type() for part in msg.walk()]
    assert types == ["multipart/mixed", "application/pdf"]
    for entete in ("Subject", "From", "To", "Date", "Message-ID"):
        assert msg.get(entete) == avant.get(entete)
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


def test_le_texte_du_pdf_remplace_les_emojis_et_drapeaux():
    """DejaVuSans ne couvre ni les emojis ni les drapeaux : le PDF ne doit pas produire de carrés."""
    lignes = pdf_rapport._texte_affichable(
        "🛡️ Rapport · 🔴 3 · 🟠 2 · 🆕 ⚔️ SSVC:active 🤖 SSVC:automatable "
        "🧪 SSVC:poc 🎯 cible 💥 exploit 🧰 stack ⚡ campagne ⚠️ alerte 🔥 ransomware "
        "🇫🇷 France 🇸🇪 Sweden 😈"
    )

    assert "\ufe0f" not in lignes
    assert "\u200d" not in lignes
    assert "🛡" not in lignes and "🇫" not in lignes and "😈" not in lignes
    assert "[CRITICAL] 3" in lignes
    assert "[IMPORTANT] 2" in lignes
    assert "[NEW] [ACTIVE] SSVC:active" in lignes
    assert "[AUTOMATABLE] SSVC:automatable" in lignes
    assert "[POC] SSVC:poc" in lignes
    assert "[TARGET]" in lignes and "[EXPLOIT]" in lignes and "[STACK]" in lignes
    assert "[CAMPAIGN]" in lignes and "[WARNING]" in lignes and "[RANSOMWARE]" in lignes
    assert "[FR] France" in lignes and "[SE] Sweden" in lignes
    assert all(ord(c) < 0x1F000 for c in lignes)


def test_les_marqueurs_de_titres_deviennent_des_styles():
    assert pdf_rapport._classer_ligne(synthese.BALISE_PRIORITES) == (
        "section", "TOP PRIORITIES TODAY")
    assert pdf_rapport._classer_ligne("== CISA KEV (24) ==") == (
        "sous_section", "CISA KEV (24)")
    assert pdf_rapport._classer_ligne("-- [FR] France (6) --") == (
        "rubrique", "[FR] France (6)")
    assert pdf_rapport._classer_ligne("--------------------------------------------------") == (
        "separateur", "")
    assert pdf_rapport._classer_ligne("- [CRITICAL] CVE-2026-0001") == (
        "corps", "- [CRITICAL] CVE-2026-0001")


def test_les_titres_restent_dans_le_meme_bloc_que_le_premier_element(monkeypatch):
    import reportlab.platypus as plat

    groupes = []

    class Capture(plat.KeepTogether):
        def __init__(self, flowables, *args, **kwargs):
            groupes.append(list(flowables))
            super().__init__(flowables, *args, **kwargs)

    monkeypatch.setattr(plat, "KeepTogether", Capture)
    pdf_rapport.construire_pdf(
        "##### AI INCIDENTS & AGENTS #####\n"
        "== Orca AI Incident Archive (1) ==\n"
        "- Première fiche\n"
        "  Suite de la fiche\n")

    styles = [[getattr(getattr(f, "style", None), "name", None) for f in groupe]
              for groupe in groupes]
    assert any(g[:2] == ["section", "sous_section"] and "corps" in g[2:]
               for g in styles), styles


def test_le_bandeau_et_ses_diagnostics_partagent_un_cadre(monkeypatch):
    import reportlab.platypus as plat

    tableaux = []

    class Capture(plat.Table):
        def __init__(self, data, *args, **kwargs):
            tableaux.append(self)
            self._data_source = data
            super().__init__(data, *args, **kwargs)

    monkeypatch.setattr(plat, "Table", Capture)
    pdf_rapport.construire_pdf(
        "412 item(s) over 27 h · 67/199 sources active · 205 CVE · critical: 92 · "
        "important: 151 · CVE ransomware: 1 · cyberattacks recorded: 0 · "
        "IBM countries flagged: 13/29\n"
        "TTP: T1190 (18)\n"
        "Sources in error: CERT-EU: injoignable\n"
        "Silent sources: Objective-See (62 d, cadence 60)\n"
        "##### TOP PRIORITIES TODAY #####\n- Une priorité\n")

    cadres = [t for t in tableaux if isinstance(t._data_source[0][0], list)
              and any("Sources in error: CERT-EU" in getattr(flowable, "text", "")
                      for flowable in t._data_source[0][0])]
    assert cadres, "le résumé doit être entouré d'un cadre"
    contenu = cadres[0]._data_source[0][0]
    textes = [getattr(flowable, "text", "") for flowable in contenu]
    assert any("Sources in error: CERT-EU" in texte for texte in textes)
    assert any("Silent sources: Objective-See" in texte for texte in textes)
    assert any("TTP: T1190" in texte for texte in textes)
    assert any("412 item(s) over 27 h" in texte for texte in textes)
    assert any(commande[0] == "BOX" for commande in cadres[0]._linecmds)


def test_les_origines_des_sources_ont_un_bandeau_visuel(monkeypatch):
    import reportlab.platypus as plat

    paragraphes = []

    class Capture(plat.Paragraph):
        def __init__(self, text, style, *args, **kwargs):
            paragraphes.append((text, style))
            super().__init__(text, style, *args, **kwargs)

    monkeypatch.setattr(plat, "Paragraph", Capture)
    pdf_rapport.construire_pdf(
        "== DNSC (Roumanie) (1) ==\n"
        "- Alerte de test\n"
        "== CISA KEV (2) ==\n"
        "- Deuxième source\n")

    bandes = [style for texte, style in paragraphes
              if texte in ("DNSC (Roumanie) (1)", "CISA KEV (2)")]
    assert bandes
    corps = next(style for texte, style in paragraphes if texte.startswith("- Alerte"))
    for bande in bandes:
        assert bande.backColor is not None and bande.backColor != corps.backColor
        assert bande.textColor != corps.textColor
        assert bande.spaceBefore > 0 and bande.spaceAfter > 0
        assert bande.borderWidth > 0


def test_le_titre_your_stack_est_dans_un_cadre(monkeypatch):
    import reportlab.platypus as plat

    paragraphes = []

    class Capture(plat.Paragraph):
        def __init__(self, text, style, *args, **kwargs):
            paragraphes.append((text, style))
            super().__init__(text, style, *args, **kwargs)

    monkeypatch.setattr(plat, "Paragraph", Capture)
    pdf_rapport.construire_pdf(
        "##### YOUR STACK (BOX · SLACK · TEAMS) #####\n"
        "-- Microsoft 365 (1) --\n"
        "- Une alerte de stack\n"
        "##### EUROPEAN FOCUS (IBM FOOTPRINT) #####\n"
        "-- France (1) --\n"
        "- Une alerte pays\n")

    titres = [style for texte, style in paragraphes
              if style.name == "section" and "YOUR STACK" in texte]
    assert titres
    titre = titres[0]
    corps = next(style for texte, style in paragraphes if "Une alerte de stack" in texte)
    assert titre.backColor is not None and titre.backColor != corps.backColor
    assert titre.borderWidth > 0 and titre.borderPadding
    assert titre.spaceBefore > 0 and titre.spaceAfter > 0
    assert titre.alignment == 1
    entete = next(style for texte, style in paragraphes if style.name == "entete")
    assert entete.alignment == 1 and entete.textColor != corps.textColor


def test_les_badges_d_alerte_sont_colores_et_le_texte_reste_echappe():
    critique = pdf_rapport._colorer_alertes(
        pdf_rapport._ligne_en_xml("- [CRITICAL] [ACTIVE] Titre <script> & suite"))
    assert 'backColor="#b42318"' in critique and 'backColor="#c2410c"' in critique
    assert critique.startswith('<font color="#b42318">●</font> ')
    assert "&lt;script&gt; &amp; suite" in critique
    assert "<script>" not in critique

    important = pdf_rapport._colorer_alertes(
        pdf_rapport._ligne_en_xml("- [IMPORTANT] Sujet orange"))
    assert 'backColor="#ffe2a8"' in important and "●" not in important
    # Un paragraphe libre n'est jamais transforme.
    libre = pdf_rapport._ligne_en_xml("Texte [CRITICAL] hors alerte")
    assert pdf_rapport._colorer_alertes(libre) == libre


def test_pied_encadre_signature_centree_et_annuaire_plus_petit(monkeypatch):
    import reportlab.platypus as plat

    paragraphes = []
    tableaux = []

    class CaptureParagraphe(plat.Paragraph):
        def __init__(self, text, style, *args, **kwargs):
            paragraphes.append((text, style))
            super().__init__(text, style, *args, **kwargs)

    class CaptureTable(plat.Table):
        def __init__(self, data, *args, **kwargs):
            self._data_source = data
            tableaux.append(self)
            super().__init__(data, *args, **kwargs)

    monkeypatch.setattr(plat, "Paragraph", CaptureParagraphe)
    monkeypatch.setattr(plat, "Table", CaptureTable)
    pdf_rapport.construire_pdf(
        "##### ALERTES #####\n- Une alerte normale\n"
        "##### NATIONAL CERT & TRUSTED SOURCES #####\n"
        "France — CERT-FR (https://cert.cyber.gouv.fr/)\n"
        "##### EXPLOITED BY VENDOR (30 D, KEV — NOT ATTACK COUNTS) #####\n"
        "Mitel (13) [NEW] · Microsoft (5) ▲\n"
        "##### TREND (previous 7 days) #####\n"
        "2587 items · [CRITICAL] 394 · 1338 new CVE\n"
        "Most critical sources: GitHub Advisory (199)\n"
        "----------------------------------------------------------\n"
        "Generated automatically by SecDailyBrief\n")

    def style_du(terme):
        return next(style for texte, style in paragraphes if terme in texte)

    annuaire = style_du("CERT-FR")
    alerte = style_du("Une alerte normale")
    signature = style_du("Generated automatically")
    assert annuaire.fontSize < alerte.fontSize
    assert annuaire.fontSize >= 7
    assert signature.alignment == 1 and signature.fontSize > alerte.fontSize

    cadres = [t for t in tableaux if isinstance(t._data_source[0][0], list)
              and any("Mitel (13)" in getattr(f, "text", "") for f in t._data_source[0][0])]
    assert cadres
    contenus = [f.text for f in cadres[0]._data_source[0][0] if hasattr(f, "text")]
    assert any("EXPLOITED BY VENDOR" in texte for texte in contenus)
    assert any("TREND" in texte for texte in contenus)
    assert any("Most critical sources" in texte for texte in contenus)
    assert any(commande[0] == "BOX" for commande in cadres[0]._linecmds)


def test_les_url_deviennent_des_liens_sans_avaler_la_ponctuation():
    xml = pdf_rapport._ligne_en_xml(
        'Voir <script> https://example.com/a?x=1&y=2), puis "la suite".')

    assert '<a href="https://example.com/a?x=1&amp;y=2"' in xml
    assert xml.count("<a href=") == 1
    assert '>https://example.com/a?x=1&amp;y=2</a>), puis "la suite".' in xml
    assert "&lt;script&gt;" in xml and "<script>" not in xml


def test_une_url_trop_longue_est_coupee_en_ancres_qui_tiennent():
    url = "https://example.com/" + "a" * 180 + "?x=1"
    xml = pdf_rapport._ligne_en_xml(f"Voir {url}.")

    assert xml.count("<a href=") >= 2
    assert "</a><br/><a href=" in xml
    visible = re.sub(r"<[^>]+>", "", xml)
    assert visible == f"Voir {url}."


def test_les_lignes_d_un_element_restent_dans_le_meme_bloc():
    texte = (
        "- [CRITICAL] CVE-2026-0001\n"
        "  https://example.com/a\n"
        "  NVD: https://example.com/b\n"
        "- [NEW] CVE-2026-0002\n"
        "  https://example.com/c\n"
        "== Section ==\n"
        "texte libre\n"
    )

    blocs = pdf_rapport._grouper_lignes(texte)

    assert blocs[0] == [
        "- [CRITICAL] CVE-2026-0001", "  https://example.com/a",
        "  NVD: https://example.com/b"]
    assert blocs[1] == ["- [NEW] CVE-2026-0002", "  https://example.com/c"]
    assert blocs[2] == ["== Section =="]
    assert blocs[3] == ["texte libre"]


def test_une_ligne_vide_dans_une_cve_ne_coupe_pas_son_element():
    texte = "- [IMPORTANT] CVE-2026-146239: titre qui continue\n\nsuite sur une autre ligne\n  https://example.com/x\n- [NEW] element suivant\n"

    blocs = pdf_rapport._grouper_lignes(texte)

    assert blocs[0] == [
        "- [IMPORTANT] CVE-2026-146239: titre qui continue",
        "suite sur une autre ligne", "  https://example.com/x"]
    assert blocs[1] == ["- [NEW] element suivant"]


def _flux_decompresses(donnees):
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


def test_le_pdf_produit_des_liens_et_des_signets():
    donnees = pdf_rapport.construire_pdf(
        "##### ALERTES #####\n- [NEW] CVE-2026-0001\n  https://example.com/rapport")

    assert b"/URI" in donnees
    assert b"/Outlines" in donnees


def test_le_pdf_numerote_ses_pages(monkeypatch):
    # Helvetica garde les nombres lisibles dans le flux, pour vérifier le pied de page.
    monkeypatch.setattr(pdf_rapport, "_police", lambda: "Helvetica")
    donnees = pdf_rapport.construire_pdf("\n".join(f"ligne {i}" for i in range(180)))
    flux = _flux_decompresses(donnees)

    assert "page 1 / " in flux
    assert "page 2 / " in flux

"""Rapport quotidien en PDF joint au courriel (réglage `format_rapport = pdf`).

Le PDF est construit depuis le rapport texte que le moteur produit déjà. Le courriel garde
alors le PDF seul : le rapport n'est pas répété dans une partie texte/HTML. Si la mise en
page échoue, le message texte et HTML d'origine part sans pièce jointe et le journal dit
pourquoi. Les alertes immédiates ne passent pas ici : `__main__.executer_moteur` n'installe
la greffe que pour le mode « rapport ».

Le module moteur (`vendor/veille.py`) n'est pas modifié : `installer` remplace à l'exécution
la fonction `build_message` du module chargé, qui est le seul point où le message est formé.
"""
from __future__ import annotations

import io
import logging
import os
import re
from datetime import date
from xml.sax.saxutils import escape

from . import synthese

log = logging.getLogger(__name__)

_POLICE = None
_POLICES = (
    r"C:\Windows\Fonts\DejaVuSans.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/TTF/DejaVuSans.ttf",
    "/Library/Fonts/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    "/usr/share/fonts/liberation/LiberationSans-Regular.ttf",
    "/usr/share/fonts/liberation-sans/LiberationSans-Regular.ttf",
)

# Le PDF est aussi lu sur des postes sans police d'emojis : DejaVuSans, la police
# embarquée, ne couvre ni les visages ni les drapeaux. Les badges du rapport texte
# deviennent donc des mots, dans la même langue que le rapport.
_LIBELLES = {
    0x1F6E1: "",                 # 🛡️ bouclier décoratif du titre
    0x1F534: "[CRITICAL]",       # 🔴
    0x1F7E0: "[IMPORTANT]",      # 🟠
    0x1F195: "[NEW]",            # 🆕
    0x1F3AF: "[TARGET]",         # 🎯
    0x1F4A5: "[EXPLOIT]",        # 💥
    0x1F9F0: "[STACK]",          # 🧰
    0x1F9EA: "[POC]",            # 🧪
    0x1F916: "[AUTOMATABLE]",    # 🤖
    0x2694: "[ACTIVE]",          # ⚔️
    0x26A1: "[CAMPAIGN]",        # ⚡
    0x1F525: "[RANSOMWARE]",     # 🔥
    0x26A0: "[WARNING]",         # ⚠️
    0x1F575: "[ACTOR]",          # 🕵️
}
_DEBUT_DRAPEAU = 0x1F1E6
_FIN_DRAPEAU = 0x1F1FF
_URL = re.compile(r"https?://[^\s<>\"']+")
_LARGEUR_URL = 500.0       # A4 moins les deux marges de 16 mm, avec une petite réserve


def _morceaux_url(url: str) -> list[str]:
    """Ne coupe que les URL trop longues, à leurs séparateurs, en morceaux qui tiennent."""
    from reportlab.pdfbase.pdfmetrics import stringWidth

    police = _police()
    if stringWidth(url, police, 8.7) <= _LARGEUR_URL:
        return [url]
    trouve = re.match(r"(https?://[^/?#]+)(.*)", url)
    if not trouve:
        bases = [url]
    else:
        tete, reste = trouve.groups()
        if reste.startswith("/"):
            tete += "/"
            reste = reste[1:]
        bases = [tete]
        while reste:
            separateur = re.search(r"[/?&=_-]", reste)
            if not separateur:
                bases.append(reste)
                break
            fin = separateur.start() + 1
            bases.append(reste[:fin])
            reste = reste[fin:]
        bases = [base for base in bases if base]
    morceaux: list[str] = []
    courant = ""
    for base in bases:
        if courant and stringWidth(courant + base, police, 8.7) > _LARGEUR_URL:
            morceaux.append(courant)
            courant = base
        else:
            courant += base
    if courant:
        morceaux.append(courant)
    resultat = []
    for morceau in morceaux:
        while stringWidth(morceau, police, 8.7) > _LARGEUR_URL:
            bas, haut = 1, len(morceau)
            while bas < haut:
                milieu = (bas + haut + 1) // 2
                if stringWidth(morceau[:milieu], police, 8.7) <= _LARGEUR_URL:
                    bas = milieu
                else:
                    haut = milieu - 1
            resultat.append(morceau[:bas])
            morceau = morceau[bas:]
        if morceau:
            resultat.append(morceau)
    return resultat


def _texte_affichable(texte: str) -> str:
    """Ramène le texte du rapport à ce que la police PDF sait réellement rendre.

    Les drapeaux (deux indicateurs régionaux) deviennent ``[FR]``, les badges du rapport
    deviennent des libellés entre crochets, et les emojis décoratifs inconnus sont retirés.
    Sans cela ReportLab dessine des carrés vides et la couche texte contient des NUL.
    """
    morceaux: list[str] = []
    source = str(texte or "")
    i = 0
    while i < len(source):
        caractere = source[i]
        point = ord(caractere)
        if point in (0x200D, 0xFE0E, 0xFE0F):       # joineur et sélecteurs de variante
            i += 1
            continue
        if (_DEBUT_DRAPEAU <= point <= _FIN_DRAPEAU and i + 1 < len(source)
                and _DEBUT_DRAPEAU <= ord(source[i + 1]) <= _FIN_DRAPEAU):
            code = "".join(chr(ord("A") + ord(c) - _DEBUT_DRAPEAU) for c in source[i:i + 2])
            morceaux.append(f"[{code}]")
            i += 2
            continue
        if point in _LIBELLES:
            morceaux.append(_LIBELLES[point])
            i += 1
            continue
        # Restes d'emojis non répertoriés : les supprimer vaut mieux qu'un carré vide.
        if (0x1F000 <= point <= 0x1FAFF) or (0x2600 <= point <= 0x27BF) or point == 0x20E3:
            i += 1
            continue
        morceaux.append(caractere)
        i += 1
    resultat = "".join(morceaux)
    return re.sub(r"[ \t]{2,}", " ", resultat).strip()


def _classer_ligne(ligne: str) -> tuple[str, str]:
    """Classe une ligne déjà rendue affichable et retire son balisage de titre."""
    nue = str(ligne or "").strip()
    if not nue:
        return "vide", ""
    if re.fullmatch(r"-{8,}", nue):
        return "separateur", ""
    trouve = re.fullmatch(r"#{2,6}\s*(.+?)\s*#{2,6}", nue)
    if trouve:
        return "section", trouve.group(1).strip()
    trouve = re.fullmatch(r"==\s*(.+?)\s*==", nue)
    if trouve:
        return "sous_section", trouve.group(1).strip()
    trouve = re.fullmatch(r"--\s+(.+?)\s+--", nue)
    if trouve:
        return "rubrique", trouve.group(1).strip()
    return "corps", nue


def _ligne_en_xml(texte: str) -> str:
    """Échappe une ligne et transforme ses URL en vrais liens ReportLab."""
    morceaux: list[str] = []
    position = 0
    for trouve in _URL.finditer(texte):
        url = trouve.group(0)
        suffixe = ""
        while url and url[-1] in ".,;:!?":
            suffixe = url[-1] + suffixe
            url = url[:-1]
        while url.endswith(")") and url.count(")") > url.count("("):
            suffixe = ")" + suffixe
            url = url[:-1]
        if not url:
            continue
        morceaux.append(escape(texte[position:trouve.start()]))
        lien = escape(url, {'"': "&quot;"})
        ancres = [f'<a href="{lien}" color="#0b57d0">{escape(morceau)}</a>'
                  for morceau in _morceaux_url(url)]
        # Une URL trop large est découpée en lignes de morceaux, chacun restant cliquable.
        morceaux.append("<br/>".join(ancres) if len(ancres) > 1 else ancres[0])
        morceaux.append(escape(suffixe))
        position = trouve.end()
    morceaux.append(escape(texte[position:]))
    return "".join(morceaux)


def _colorer_alertes(xml: str) -> str:
    """Donne un badge colore aux niveaux de gravite et au statut ACTIVE.

    Le rapport texte reste neutre pour le courriel texte et les journaux ; seule la mise en
    page PDF ajoute ces reperes visuels faciles a retrouver dans une longue liste.
    """
    if not xml.startswith("- "):
        return xml
    a_critique = "[CRITICAL]" in xml
    a_active = "[ACTIVE]" in xml
    if "[CRITICAL]" in xml:
        xml = xml.replace("[CRITICAL]",
                          '<font color="#ffffff" backColor="#b42318">'
                          '&#160;<b>CRITICAL</b>&#160;</font>&#160;')
    if "[IMPORTANT]" in xml:
        xml = xml.replace("[IMPORTANT]",
                          '<font color="#78350f" backColor="#ffe2a8">'
                          '&#160;<b>IMPORTANT</b>&#160;</font>&#160;')
    if a_active:
        xml = xml.replace("[ACTIVE]",
                          '<font color="#ffffff" backColor="#c2410c">'
                          '&#160;<b>ACTIVE</b>&#160;</font>&#160;')
    if a_critique or a_active:
        couleur = "#b42318" if a_critique else "#c2410c"
        xml = f'<font color="{couleur}">●</font> ' + xml[2:]
    return xml


def _grouper_lignes(texte: str) -> list[list[str]]:
    """Regroupe chaque élément du rapport avec ses lignes de continuation indentées."""
    blocs: list[list[str]] = []
    courant: list[str] = []

    def vider() -> None:
        if courant:
            blocs.append(list(courant))
            courant.clear()

    for brute in str(texte or "").splitlines():
        nue = brute.rstrip()
        if not nue.strip():
            # Une description de CVE peut contenir une ligne vide : elle ne coupe pas l'élément.
            if courant and not courant[0].lstrip().startswith("- "):
                vider()
            continue
        genre, _ = _classer_ligne(_texte_affichable(nue))
        if genre != "corps":
            vider()
            blocs.append([nue])
            continue
        if nue.lstrip().startswith("- "):
            vider()
            courant.append(nue)
        elif courant and courant[0].lstrip().startswith("- "):
            courant.append(nue)
        elif nue[:1].isspace() and courant:
            courant.append(nue)
        else:
            vider()
            courant.append(nue)
    vider()
    return blocs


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
    _POLICE = "Helvetica"
    log.warning(
        "Aucune police Unicode PDF trouvee : repli Helvetica, les caracteres hors "
        "Windows-1252 seront remplaces par des carres.")
    return _POLICE


def _bloc_synthese(resume: synthese.Resume, style_cle, style_valeur, style_detail,
                   style_priorite, diagnostics: list[str] | None = None):
    """Encadré « AT A GLANCE » : compteurs, fenêtre et diagnostics dans un même cadre."""
    from reportlab.lib import colors
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.platypus import KeepTogether, Paragraph, Spacer, Table, TableStyle

    cartes = []
    for libelle, valeur, couleur in (
            ("ITEMS", resume.elements, "#17365d"),
            ("DISTINCT CVES", resume.cves, "#17365d"),
            ("CRITICAL", resume.critiques, "#a62929"),
            ("IMPORTANT", resume.importants, "#9a5b00"),
            ("SOURCES", f"{resume.sources_actives}/{resume.sources_total}", "#17365d")):
        cartes.append([
            Paragraph(f'<font color="{couleur}">{escape(str(valeur))}</font>', style_valeur),
            Paragraph(escape(libelle), style_cle),
        ])
    largeur_totale = 210 * mm - 32 * mm
    marge = 6
    largeur = (largeur_totale - 2 * marge) / len(cartes)
    tableau = Table([cartes], colWidths=[largeur] * len(cartes))
    tableau.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f3f6fb")),
        ("BOX", (0, 0), (-1, -1), 0.6, colors.HexColor("#b8c6d8")),
        ("INNERGRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#d6dfea")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    detail = (
        f"Window: {resume.fenetre_heures} h · "
        f"Ransomware-linked CVEs: {resume.cves_rancongiciel} · "
        f"Recorded cyberattacks: {resume.attaques} · "
        f"Countries flagged: {resume.pays}/{resume.pays_total}"
    )
    contenu = [
        tableau,
        Paragraph(escape(detail), style_detail),
    ]
    if diagnostics:
        # Le bandeau de tête reste lisible d'un seul coup d'œil : fenêtre, synthèse,
        # TTP, sources en erreur et sources silencieuses partagent le cadre des compteurs.
        style_diag = ParagraphStyle(
            "synthese_diagnostic", parent=style_detail, fontSize=8, leading=10.5,
            spaceBefore=1, spaceAfter=0)
        contenu.append(Spacer(1, 3))
        for ligne in diagnostics:
            contenu.append(Paragraph(escape(ligne), style_diag))
    cadre = Table([[contenu]], colWidths=[largeur_totale])
    cadre.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#fbfcfe")),
        ("BOX", (0, 0), (-1, -1), 0.6, colors.HexColor("#b8c6d8")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), marge),
        ("RIGHTPADDING", (0, 0), (-1, -1), marge),
        ("TOPPADDING", (0, 0), (-1, -1), marge),
        ("BOTTOMPADDING", (0, 0), (-1, -1), marge + 1),
    ]))
    bloc = [
        Paragraph("AT A GLANCE", style_detail),
        Spacer(1, 2),
        cadre,
    ]
    bloc.append(Spacer(1, 9))
    return KeepTogether(bloc)


def construire_pdf(texte: str, titre: str = "SecDailyBrief") -> bytes:
    """Le rapport texte rendu en PDF (A4, texte sélectionnable, liens et signets)."""
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.lib import colors
    from reportlab.platypus import (
        HRFlowable, KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle,
    )

    police = _police()
    corps = ParagraphStyle("corps", fontName=police, fontSize=8.7, leading=11.2,
                           spaceAfter=1.5, splitLongWords=0)
    entete = ParagraphStyle("entete", parent=corps, fontSize=15, leading=19, spaceAfter=10,
                            alignment=1, textColor=colors.HexColor("#17365d"))
    # Les grands titres de section (TOP PRIORITIES, ALERTS, YOUR STACK, EUROPEAN FOCUS…)
    # sont les portes d'entree du rapport : un cadre bleu clair les isole du corps, tandis
    # que les origines de sources restent les bandeaux bleu fonce plus discrets dessous.
    titre_section = ParagraphStyle("section", parent=corps, fontSize=12.5, leading=15.5,
                                   spaceBefore=12, spaceAfter=6,
                                   alignment=1, textColor=colors.HexColor("#0b4f78"),
                                   backColor=colors.HexColor("#d8ecfa"),
                                   borderColor=colors.HexColor("#4b8fbd"), borderWidth=0.9,
                                   borderPadding=(5, 6, 5, 6), borderRadius=2)
    # Les noms de sources sont les reprises visuelles du rapport : sans bandeau, ils se
    # confondaient avec les dizaines d'alertes bleues qui les suivent. Une bande pleine
    # largeur, plus d'air avant/après et un libelle blanc sur bleu les distinguent des
    # categories (grand titre), des pays (petite rubrique) et du corps des alertes.
    sous_section = ParagraphStyle("sous_section", parent=corps, fontSize=9.6, leading=12.4,
                                  spaceBefore=11, spaceAfter=6,
                                  textColor=colors.white,
                                  backColor=colors.HexColor("#24557a"),
                                  borderColor=colors.HexColor("#17365d"), borderWidth=0.6,
                                  borderPadding=(4, 5, 4, 5), borderRadius=1.5)
    rubrique = ParagraphStyle("rubrique", parent=corps, fontSize=9, leading=11.5,
                              spaceBefore=3, spaceAfter=1.5, keepWithNext=1,
                              textColor=colors.HexColor("#444444"))
    titre_affiche = _texte_affichable(titre) or "SecDailyBrief"
    titre_court = titre_affiche if len(titre_affiche) <= 100 else titre_affiche[:97] + "..."
    resume = synthese.depuis_texte(texte)
    style_synthese_cle = ParagraphStyle("synthese_cle", parent=corps, fontSize=7,
                                        leading=8.5, spaceAfter=1,
                                        textColor=colors.HexColor("#526071"))
    style_synthese_valeur = ParagraphStyle("synthese_valeur", parent=corps, fontSize=15,
                                           leading=18, spaceAfter=0)
    style_synthese_detail = ParagraphStyle("synthese_detail", parent=corps, fontSize=8,
                                           leading=10.5, spaceBefore=4,
                                           textColor=colors.HexColor("#394558"))
    style_synthese_priorite = ParagraphStyle("synthese_priorite", parent=corps, fontSize=8,
                                             leading=10.5, leftIndent=8, spaceAfter=1.5)
    # L'annuaire des CERT ferme un rapport de plusieurs dizaines de pages : il reste
    # lisible mais prend moins de place que les alertes. La signature, elle, est au
    # contraire mise en avant et centrée.
    style_pays = ParagraphStyle("annuaire_pays", parent=corps, fontSize=7.2, leading=9.2,
                                spaceAfter=0.4, textColor=colors.HexColor("#394558"))
    style_pied_titre = ParagraphStyle("pied_titre", parent=corps, fontSize=10.5, leading=13,
                                      spaceBefore=0, spaceAfter=2,
                                      textColor=colors.HexColor("#17365d"))
    style_pied_corps = ParagraphStyle("pied_corps", parent=corps, fontSize=8.8, leading=11.7,
                                      spaceAfter=2)
    style_signature = ParagraphStyle("signature", parent=corps, fontSize=10.5, leading=14,
                                     alignment=1, spaceBefore=10, spaceAfter=4,
                                     textColor=colors.HexColor("#17365d"))

    def fragments(histoire: list, xml: str, style, signet: str | None = None):
        paragraphe = Paragraph(xml, style)
        if signet:
            paragraphe._signet = signet
        histoire.append(paragraphe)

    def fabriquer_histoire() -> list:
        histoire: list = []
        titres_en_attente: list = []
        fragments(histoire, _ligne_en_xml(titre_affiche), entete)
        blocs = _grouper_lignes(texte)
        diagnostics: list[str] = []
        if resume is not None:
            # Le résumé PDF reprend en tête les lignes de diagnostic du rapport texte
            # (totaux, TTP, sources en erreur ou silencieuses). Les sortir du corps
            # évite de les afficher deux fois et les place dans le cadre du résumé.
            while blocs:
                premier_diagnostic = _texte_affichable(blocs[0][0])
                if not re.match(
                        r"^(?:\d+ item\(s\) over |TTP:|Sources in error:|Silent sources|"
                        r"Broken sources|Moved feeds)", premier_diagnostic):
                    break
                diagnostics.append(premier_diagnostic)
                blocs.pop(0)
            histoire.append(_bloc_synthese(resume, style_synthese_cle,
                                           style_synthese_valeur, style_synthese_detail,
                                           style_synthese_priorite, diagnostics))
        if not blocs and not diagnostics:
            fragments(histoire, "(rapport vide)", corps)
        # Les statistiques de fin sont un bloc autonome dans le texte. Dans le PDF elles
        # partagent un cadre, comme le résumé de tête, et la signature devient une vraie
        # ligne de clôture centrée plutôt qu'un paragraphe de corps ordinaire.
        blocs_pied: list[list[str]] = []
        signature = ""
        debut_pied = next((i for i, b in enumerate(blocs)
                           if _classer_ligne(_texte_affichable(b[0]))[0] == "section"
                           and _classer_ligne(_texte_affichable(b[0]))[1].startswith(
                               "EXPLOITED BY VENDOR")), None)
        if debut_pied is not None:
            i_signature = next((i for i in range(debut_pied, len(blocs))
                                if _classer_ligne(_texte_affichable(blocs[i][0]))[1].startswith(
                                    "Generated automatically")), None)
            if i_signature is not None and i_signature - 1 >= debut_pied:
                i_sep = i_signature - 1
                if _classer_ligne(_texte_affichable(blocs[i_sep][0]))[0] == "separateur":
                    blocs_pied = blocs[debut_pied:i_sep]
                    signature = _classer_ligne(_texte_affichable(blocs[i_signature][0]))[1]
                    blocs = blocs[:debut_pied]
        a_la_fin: list = []
        if blocs_pied:
            contenu_pied: list = []
            for bloc_pied in blocs_pied:
                premier_pied = _texte_affichable(bloc_pied[0])
                genre_pied, texte_pied = _classer_ligne(premier_pied)
                if genre_pied == "section":
                    if contenu_pied:
                        contenu_pied.append(Spacer(1, 6))
                    contenu_pied.append(Paragraph(_ligne_en_xml(texte_pied), style_pied_titre))
                    continue
                for brute_pied in bloc_pied:
                    propre_pied = _texte_affichable(brute_pied)
                    if propre_pied:
                        contenu_pied.append(Paragraph(_ligne_en_xml(propre_pied), style_pied_corps))
            largeur_pied = 210 * mm - 32 * mm
            cadre_pied = Table([[contenu_pied]], colWidths=[largeur_pied])
            cadre_pied.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f8fafc")),
                ("BOX", (0, 0), (-1, -1), 0.6, colors.HexColor("#b8c6d8")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), 7),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
            ]))
            a_la_fin.append(KeepTogether([Spacer(1, 10), cadre_pied]))
        if signature:
            a_la_fin.append(HRFlowable(width="100%", thickness=0.4,
                                       color=colors.HexColor("#b8c6d8"),
                                       spaceBefore=10, spaceAfter=4))
            a_la_fin.append(Paragraph(_ligne_en_xml(signature), style_signature))
        section_courante = ""
        for bloc in blocs:
            premier = _texte_affichable(bloc[0])
            genre, contenu = _classer_ligne(premier)
            if genre == "separateur":
                histoire.extend(titres_en_attente)
                titres_en_attente.clear()
                histoire.append(HRFlowable(width="100%", thickness=0.4,
                                           color=colors.HexColor("#888888"),
                                           spaceBefore=4, spaceAfter=4))
                continue
            if genre == "section":
                # ReportLab n'implémente pas keepWithNext sur ParagraphStyle : garder le titre
                # nous-mêmes avec le premier contenu qui le suit. Sans cela, une rubrique peut
                # rester seule en bas de page et son premier élément commencer a la suivante.
                titre = Paragraph(_ligne_en_xml(contenu), titre_section)
                titre._signet = contenu
                titres_en_attente.append(titre)
                section_courante = contenu
                continue
            if genre == "sous_section":
                titres_en_attente.append(Paragraph(_ligne_en_xml(contenu), sous_section))
                continue
            if genre == "rubrique":
                titres_en_attente.append(Paragraph(_ligne_en_xml(contenu), rubrique))
                continue
            lignes = []
            style_ligne = (style_pays if section_courante == "NATIONAL CERT & TRUSTED SOURCES"
                           else corps)
            for brute in bloc:
                propre = _texte_affichable(brute)
                if not propre:
                    continue
                genre_ligne, contenu_ligne = _classer_ligne(propre)
                if genre_ligne == "corps":
                    xml_ligne = _ligne_en_xml(contenu_ligne)
                    if style_ligne is corps:
                        xml_ligne = _colorer_alertes(xml_ligne)
                    lignes.append(Paragraph(xml_ligne, style_ligne))
                elif genre_ligne == "separateur":
                    lignes.append(HRFlowable(width="100%", thickness=0.4,
                                             color=colors.HexColor("#888888"),
                                             spaceBefore=4, spaceAfter=4))
                else:
                    lignes.append(Paragraph(_ligne_en_xml(contenu_ligne), style_ligne))
            if titres_en_attente:
                histoire.append(KeepTogether(titres_en_attente + lignes))
                titres_en_attente = []
            elif len(lignes) == 1:
                histoire.extend(lignes)
            elif lignes:
                histoire.append(KeepTogether(lignes))
        histoire.extend(titres_en_attente)
        histoire.extend(a_la_fin)
        return histoire

    class DocumentPDF(SimpleDocTemplate):
        def __init__(self, flux, **options):
            super().__init__(flux, **options)
            self._signets = 0

        def afterFlowable(self, flowable):
            signet = getattr(flowable, "_signet", None)
            if not signet:
                return
            self._signets += 1
            cle = f"section-{self._signets}"
            self.canv.bookmarkPage(cle)
            self.canv.addOutlineEntry(signet, cle, level=0, closed=False)

    def construire(total: int | None) -> tuple[bytes, int]:
        flux = io.BytesIO()
        doc = DocumentPDF(flux, pagesize=A4, leftMargin=16 * mm, rightMargin=16 * mm,
                          topMargin=15 * mm, bottomMargin=17 * mm,
                          title=titre_affiche, author="SecDailyBrief")

        def decorer(canvas, document) -> None:
            canvas.saveState()
            canvas.setFont(police, 7)
            canvas.setFillColor(colors.HexColor("#666666"))
            canvas.setStrokeColor(colors.HexColor("#bbbbbb"))
            canvas.setLineWidth(0.3)
            largeur, hauteur = A4
            if document.page > 1:
                canvas.drawString(16 * mm, hauteur - 9 * mm, titre_court)
            canvas.line(16 * mm, 11.5 * mm, largeur - 16 * mm, 11.5 * mm)
            numero = (f"page {document.page} / {total}" if total
                      else f"page {document.page}")
            canvas.drawRightString(largeur - 16 * mm, 8.2 * mm, numero)
            canvas.restoreState()

        doc.build(fabriquer_histoire(), onFirstPage=decorer, onLaterPages=decorer)
        return flux.getvalue(), doc.page

    _, total = construire(None)
    donnees, _ = construire(total)
    return donnees


def _nom_piece_jointe() -> str:
    return f"SecDailyBrief-{date.today().isoformat()}.pdf"


def installer(module) -> None:
    """Greffe le PDF sur `module.build_message`. Appel idempotent.

    Le réglage `format_rapport = pdf` est exclusif : quand la pièce est fabriquée, le PDF
    remplace le corps texte + HTML, qui n'est pas joint en double. Un échec de mise en page
    laisse toutefois partir le message d'origine (texte + HTML) sans PDF ; le journal dit
    pourquoi. Un rapport ne doit jamais être perdu parce que la mise en page a échoué.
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
        # Le format PDF ne joint pas aussi la version texte/HTML : elle n'est que le repli
        # en cas d'échec de fabrication ci-dessus.
        piece = MIMEApplication(pdf, _subtype="pdf")
        piece.add_header("Content-Disposition", "attachment", filename=_nom_piece_jointe())
        enveloppe.attach(piece)
        return enveloppe

    module.build_message = build_message_avec_pdf
    module._pdf_rapport_installe = True

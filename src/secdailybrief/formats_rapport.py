"""Assemblage du courriel quotidien selon plusieurs formats cochés.

Le moteur fournit toujours le rapport texte et son rendu HTML. Cette greffe choisit les
corps à garder et fabrique les pièces jointes demandées. Le format HTML est le courriel
riche d'origine, avec ses liens cliquables ; PDF et JPG sont des pièces jointes.

Un fichier JPG ne peut pas porter de liens cliquables. Lorsque JPG est coché sans HTML,
le corps HTML cliquable est donc ajouté automatiquement : l'image reste lisible partout et
les liens restent utilisables dans le même courriel.
"""
from __future__ import annotations

import logging
import os
from email.mime.application import MIMEApplication
from email.mime.image import MIMEImage
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from . import config as configuration

log = logging.getLogger(__name__)

_ENTETES = ("Subject", "From", "To", "Date", "Message-ID")


def _copier_entetes(destination, source) -> None:
    for entete in _ENTETES:
        valeur = source.get(entete)
        if valeur is not None:
            destination[entete] = valeur


def _partie(module, corps: str, sous_type: str):
    """Réutilise l'encodeur du moteur (8bit/base64) quand il existe."""
    fabrique = getattr(module, "_mime_part", None)
    if callable(fabrique):
        return fabrique(corps, sous_type)
    return MIMEText(corps, sous_type, "utf-8")


def _piece_pdf(sujet: str, texte: str):
    from . import pdf_rapport

    donnees = pdf_rapport.construire_pdf(texte, titre=sujet)
    piece = MIMEApplication(donnees, _subtype="pdf")
    piece.add_header("Content-Disposition", "attachment",
                     filename=pdf_rapport._nom_piece_jointe())
    return piece


def _pieces_jpg(sujet: str, texte: str) -> list:
    from . import jpg_rapport

    donnees = jpg_rapport.construire_jpg(texte, titre=sujet)
    noms = jpg_rapport.noms_pieces(total=len(donnees))
    pieces = []
    for octets, nom in zip(donnees, noms, strict=True):
        piece = MIMEImage(octets, _subtype="jpeg")
        piece.add_header("Content-Disposition", "attachment", filename=nom)
        pieces.append(piece)
    return pieces


def composer_message(base, module, formats, sujet: str, html_body: str, text_body: str):
    """Construit le message à partir du message texte+HTML d'origine.

    Les formats de corps sont ``texte`` et ``html`` ; ``pdf`` et ``jpg`` sont des pièces
    jointes. Un échec de pièce jointe n'annule jamais l'envoi : le ou les corps choisis
    partent sans elle, et si aucun corps n'était choisi le message d'origine sert de repli.
    """
    demandes = set(formats)
    corps = demandes & {"texte", "html"}
    if "jpg" in demandes:
        corps.add("html")

    pieces = []
    if "pdf" in demandes:
        try:
            pieces.append(_piece_pdf(sujet, text_body))
        except Exception as exc:  # noqa: BLE001 - une pièce jointe ne fait pas perdre le rapport
            log.warning("PDF du rapport non genere, piece jointe omise : %s", exc)
    if "jpg" in demandes:
        try:
            pieces.extend(_pieces_jpg(sujet, text_body))
        except Exception as exc:  # noqa: BLE001 - le HTML cliquable reste dans le message
            log.warning("JPG du rapport non genere, piece jointe omise : %s", exc)

    if not corps:
        if not pieces:
            return base
        racine = MIMEMultipart("mixed")
        _copier_entetes(racine, base)
        for piece in pieces:
            racine.attach(piece)
        return racine

    if len(corps) == 2:
        # Le message d'origine est déjà multipart/alternative (texte puis HTML).
        if not pieces:
            return base
        racine = MIMEMultipart("mixed")
        _copier_entetes(racine, base)
        corps_mime = base
        for entete in _ENTETES:
            if entete in corps_mime:
                del corps_mime[entete]
    else:
        sous_type = "plain" if "texte" in corps else "html"
        corps_texte = text_body if sous_type == "plain" else html_body
        corps_mime = _partie(module, corps_texte, sous_type)
        if not pieces:
            _copier_entetes(corps_mime, base)
            return corps_mime
        racine = MIMEMultipart("mixed")
        _copier_entetes(racine, base)

    racine.attach(corps_mime)
    for piece in pieces:
        racine.attach(piece)
    return racine


def installer(module, formats=None) -> None:
    """Greffe l'assemblage multi-format sur ``module.build_message`` (idempotent).

    ``formats`` vient de l'application ; à défaut on lit ``REPORT_FORMAT``, ce qui permet
    aussi à un développement ou à un test de l'activer par l'environnement.
    """
    if getattr(module, "_formats_rapport_installes", False):
        return
    if formats is None:
        formats = configuration.formats_depuis_env(os.environ.get("REPORT_FORMAT"))
    formats = tuple(configuration.formats_effectifs(list(formats)))
    if not formats:
        formats = configuration.FORMATS_RAPPORT_DEFAUT
    original = module.build_message

    def build_message_multiformats(sender, recipient, subject, html_body, text_body):
        base = original(sender, recipient, subject, html_body, text_body)
        return composer_message(base, module, formats, subject, html_body, text_body)

    module.build_message = build_message_multiformats
    module._formats_rapport_installes = True

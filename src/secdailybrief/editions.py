"""Profils d'édition : une seule collecte, plusieurs destinataires ou présentations.

Un profil vit dans `editions.json` dans le dossier de données. Il ne collecte rien et ne
contient aucun secret : il surcharge quelques réglages du moteur pour une exécution nommée
(destinataire, fenêtre, format, titre et périmètre éventuel). L'édition par défaut reste
exactement le comportement historique sans option. Un run nommé possède son propre dossier
d'état (`etats-editions/<nom>`), sans quoi le marqueur « rapport du jour déjà envoyé »
empêcherait une seconde édition le même jour.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

from . import config as configuration

NOM_PROFILS = "editions.json"
NOM_DOSSIER_ETATS = "etats-editions"
_NOM = re.compile(r"^[a-z0-9][a-z0-9_-]{0,31}$")
_CHAMPS = frozenset({"titre", "destinataire", "fenetre_heures", "format", "perimetre"})


class ErreurEdition(ValueError):
    """Profil absent, illisible ou invalide : refusé avant de lancer quoi que ce soit."""


@dataclass(frozen=True)
class Execution:
    """Ce que le lanceur doit ajouter à une exécution, ou ses valeurs par défaut."""

    reglages: dict = field(default_factory=dict)
    libelle: str = ""
    dossier_etat: Path | None = None
    perimetre: Path | None = None
    perimetre_donnees: dict | None = None
    apercu: Path | None = None


def chemin(dossier: Path) -> Path:
    return dossier / NOM_PROFILS


def dossier_etats(dossier: Path) -> Path:
    return dossier / NOM_DOSSIER_ETATS


def _valider_profil(nom: object, brut: object) -> dict:
    """Rend le profil normalisé, ou lève une ErreurEdition qui nomme le champ fautif."""
    if not isinstance(nom, str) or not _NOM.fullmatch(nom):
        raise ErreurEdition("nom de profil invalide : minuscules, chiffres, - et _ seulement")
    if not isinstance(brut, dict):
        raise ErreurEdition(f"{nom} : objet JSON attendu")
    inconnus = set(brut) - _CHAMPS
    if inconnus:
        raise ErreurEdition(f"{nom} : champ inconnu : {', '.join(sorted(inconnus))}")
    if not brut:
        raise ErreurEdition(f"{nom} : profil vide")
    propre: dict = {}
    if "titre" in brut:
        titre = brut["titre"]
        if (not isinstance(titre, str) or not titre.strip() or len(titre.strip()) > 80
                or any(c in titre for c in "\r\n\x00")):
            raise ErreurEdition(f"{nom} : titre texte non vide de 80 caracteres maximum attendu")
        propre["titre"] = titre.strip()
    if "destinataire" in brut:
        dest = brut["destinataire"]
        if not isinstance(dest, str) or not configuration._adresse_valide(dest.strip()):
            raise ErreurEdition(f"{nom} : destinataire adresse e-mail ASCII valide attendue")
        propre["destinataire"] = dest.strip()
    if "fenetre_heures" in brut:
        heures = configuration._entier(brut["fenetre_heures"])
        if heures is None or not 1 <= heures <= 168:
            raise ErreurEdition(f"{nom} : fenetre_heures entier entre 1 et 168 attendu")
        propre["fenetre_heures"] = heures
    if "format" in brut:
        fmt = brut["format"]
        if not configuration.formats_valides(fmt):
            raise ErreurEdition(
                f"{nom} : format texte, html, pdf ou jpg attendu, seul ou en liste")
        propre["format"] = (fmt.strip().lower() if isinstance(fmt, str)
                            else list(configuration.formats_effectifs(fmt)))
    if "perimetre" in brut:
        perimetre = brut["perimetre"]
        problemes = configuration.valider_perimetre(perimetre)
        if problemes:
            raise ErreurEdition(f"{nom} : perimetre invalide ({'; '.join(problemes)})")
        propre["perimetre"] = perimetre
    return propre


def charger(dossier: Path) -> dict[str, dict]:
    """Les profils déclarés, validés ensemble ; `{}` si le fichier n'existe pas."""
    fichier = chemin(dossier)
    if not fichier.exists():
        return {}
    try:
        donnees = json.loads(fichier.read_text(encoding="utf-8-sig"))
    except OSError as exc:
        raise ErreurEdition(f"profils illisibles : {exc}") from exc
    except (UnicodeError, json.JSONDecodeError) as exc:
        raise ErreurEdition(f"profils illisibles : {exc}") from exc
    if not isinstance(donnees, dict):
        raise ErreurEdition("profils : objet JSON attendu (nom -> profil)")
    return {nom: _valider_profil(nom, profil) for nom, profil in donnees.items()}


def preparer(dossier: Path, reglages: dict, nom: str | None = None,
             mode: str = "run") -> Execution:
    """Applique un profil nommé sans modifier le dictionnaire de base."""
    if nom is None:
        return Execution(reglages=dict(reglages))
    profils = charger(dossier)
    if nom not in profils:
        connus = ", ".join(sorted(profils)) or "aucun"
        raise ErreurEdition(f"profil absent : {nom} (profils connus : {connus})")
    profil = profils[nom]
    effectif = dict(reglages)
    if "destinataire" in profil:
        effectif["recipient_email"] = profil["destinataire"]
    if "fenetre_heures" in profil:
        effectif["window_hours"] = profil["fenetre_heures"]
    if "format" in profil:
        effectif["format_rapport"] = profil["format"]
    etat = dossier_etats(dossier) / nom
    perimetre = None
    perimetre_donnees = None
    if "perimetre" in profil:
        perimetre = etat / "perimetre.json"
        perimetre_donnees = profil["perimetre"]
    return Execution(
        reglages=effectif,
        libelle=profil.get("titre", nom),
        dossier_etat=etat,
        perimetre=perimetre,
        perimetre_donnees=perimetre_donnees,
        apercu=dossier / f"preview-{nom}" if mode == "preview" else None,
    )


def greffer(module, libelle: str) -> None:
    """Préfixe le sujet du moteur avec l'édition, sans modifier ses octets sur disque."""
    libelle = (libelle or "").strip()
    if not libelle:
        return
    original = getattr(module.build_subject, "_sdb_original_sujet", module.build_subject)

    def sujet_edition(now, totals):
        return f"{libelle} · {original(now, totals)}"

    sujet_edition._sdb_original_sujet = original
    module.build_subject = sujet_edition

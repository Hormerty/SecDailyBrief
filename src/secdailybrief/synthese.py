"""Lecture d'une vue compacte du rapport, pour le PDF et l'aperçu HTML local.

Le moteur reste la seule source de vérité : le résumé est dérivé du texte qu'il vient de
rendre, jamais recalculé à partir des flux. Un en-tête inattendu n'invente donc aucun chiffre :
le résumé disparaît et le rapport continue normalement. Le HTML d'aperçu est décoré après
écriture par l'application ; le HTML envoyé par courriel reste le rendu du moteur.
"""
from __future__ import annotations

import html
import re
from dataclasses import dataclass
from pathlib import Path

from . import stockage

_ENTETE = re.compile(
    r"(?m)^(?P<elements>\d+) item\(s\) over (?P<fenetre>\d+) h · "
    r"(?P<actives>\d+)/(?P<total>\d+) sources active · (?P<cves>\d+) CVE · "
    r"critical: (?P<critiques>\d+) · important: (?P<importants>\d+) · "
    r"CVE ransomware: (?P<rancongiciel>\d+) · "
    r"cyberattacks recorded: (?P<attaques>\d+) · "
    r"IBM countries flagged: (?P<pays>\d+)/(?P<pays_total>\d+)$"
)
BALISE_PRIORITES = "##### TOP PRIORITIES TODAY #####"
BANDEAU_APERCU = "LOCAL PREVIEW — NOTHING SENT"
_SECTION_PRIORITES = re.compile(
    r"(?ms)^" + re.escape(BALISE_PRIORITES) + r"\s*$(.*?)(?=^##### |\Z)")
_URL = re.compile(r"https?://[^\s<>\"']+")
_MARQUEUR = 'data-secdailybrief-preview="1"'


@dataclass(frozen=True)
class Priorite:
    """Une ligne de « TOP PRIORITIES TODAY », avec son premier lien sûr s'il existe."""

    titre: str
    lien: str = ""


@dataclass(frozen=True)
class Resume:
    """Les compteurs de l'en-tête du moteur et ses trois premières priorités."""

    elements: int
    fenetre_heures: int
    sources_actives: int
    sources_total: int
    cves: int
    critiques: int
    importants: int
    cves_rancongiciel: int
    attaques: int
    pays: int
    pays_total: int
    priorites: tuple[Priorite, ...] = ()


def _lien_sur(ligne: str) -> str:
    """Le premier lien http(s) d'une ligne de continuation, ou rien."""
    trouve = _URL.search(ligne.strip())
    if not trouve:
        return ""
    url = trouve.group(0)
    # Le texte du moteur colle sa ponctuation apres l'URL. Meme regle que le rendu PDF :
    # on laisse au texte ce qui n'appartient pas au lien, parenthese fermante equilibree incluse.
    while url and url[-1] in ".,;:!?":
        url = url[:-1]
    while url.endswith(")") and url.count(")") > url.count("("):
        url = url[:-1]
    return url


def _priorites(texte: str) -> tuple[Priorite, ...]:
    section = _SECTION_PRIORITES.search(texte)
    if not section:
        return ()
    priorites: list[Priorite] = []
    courant: tuple[str, str] | None = None

    def retenir() -> None:
        nonlocal courant
        if courant is not None:
            priorites.append(Priorite(*courant))
            courant = None

    for ligne in section.group(1).splitlines():
        if ligne.startswith("- "):
            retenir()
            if len(priorites) == 3:
                break
            courant = (ligne[2:].strip(), "")
        elif courant is not None and not courant[1] and ligne.startswith("  "):
            lien = _lien_sur(ligne)
            if lien:
                courant = (courant[0], lien)
    if len(priorites) < 3:
        retenir()
    return tuple(priorites[:3])


def depuis_texte(texte: str) -> Resume | None:
    """Le résumé du rapport, ou None si l'en-tête n'est pas celui attendu."""
    trouve = _ENTETE.search(str(texte or ""))
    if not trouve:
        return None
    nombres = {cle: int(valeur) for cle, valeur in trouve.groupdict().items()}
    return Resume(
        elements=nombres["elements"],
        fenetre_heures=nombres["fenetre"],
        sources_actives=nombres["actives"],
        sources_total=nombres["total"],
        cves=nombres["cves"],
        critiques=nombres["critiques"],
        importants=nombres["importants"],
        cves_rancongiciel=nombres["rancongiciel"],
        attaques=nombres["attaques"],
        pays=nombres["pays"],
        pays_total=nombres["pays_total"],
        priorites=_priorites(str(texte or "")),
    )


def _carte_html(libelle: str, valeur: int | str, accent: str = "#17365d") -> str:
    return (
        '<div style="border:1px solid #d8dee8;border-radius:7px;padding:9px 10px;'
        'background:#ffffff">'
        f'<div style="font-size:19px;font-weight:700;color:{accent}">{html.escape(str(valeur))}</div>'
        f'<div style="font-size:11px;color:#596371;text-transform:uppercase;letter-spacing:.04em">'
        f"{html.escape(libelle)}</div></div>"
    )


def _bloc_html(resume: Resume | None, libelle: str = "", format_prevu: str = "") -> str:
    """Bandeau d'aperçu et vue compacte, en HTML autonome et échappé."""
    e = html.escape
    edition = f" · {e(libelle)}" if libelle else ""
    format_txt = e({"texte": "TEXT", "pdf": "PDF"}.get(
        str(format_prevu).lower(), str(format_prevu).upper())) if format_prevu else ""
    suite = ""
    if resume is not None:
        cartes = "".join((
            _carte_html("Items", resume.elements),
            _carte_html("Distinct CVEs", resume.cves),
            _carte_html("Critical", resume.critiques, "#a62929"),
            _carte_html("Important", resume.importants, "#9a5b00"),
            _carte_html("Sources", f"{resume.sources_actives}/{resume.sources_total}"),
        ))
        ligne = (
            f"Window: {resume.fenetre_heures} h · "
            f"Ransomware-linked CVEs: {resume.cves_rancongiciel} · "
            f"Recorded cyberattacks: {resume.attaques} · "
            f"Countries flagged: {resume.pays}/{resume.pays_total}"
        )
        prio = ""
        if resume.priorites:
            lignes = []
            for item in resume.priorites:
                titre = e(item.titre)
                if item.lien.startswith(("http://", "https://")):
                    titre = (
                        f'<a href="{e(item.lien, quote=True)}" target="_blank" '
                        f'rel="noopener noreferrer" style="color:#17365d">{titre}</a>'
                    )
                lignes.append(f'<li style="margin:3px 0">{titre}</li>')
            prio = (
                '<div style="margin-top:10px;font-size:12px"><b>Top priorities</b>'
                f'<ol style="margin:4px 0 0 19px;padding:0">{"".join(lignes)}</ol></div>'
            )
        suite = (
            '<div style="margin-top:9px;font-size:12px;color:#394558">'
            f"{e(ligne)}</div>{prio}"
        )
    return (
        f'<section {_MARQUEUR} aria-label="Preview overview" '
        'style="font-family:Arial,sans-serif;max-width:900px;margin:16px auto 18px;'
        'color:#1d2733">'
        '<div role="status" style="background:#fff4cf;border:1px solid #d6b656;'
        'border-radius:6px;padding:9px 12px;margin-bottom:10px;font-size:13px">'
        f"<b>{BANDEAU_APERCU}</b>{edition}"
        + (f" · planned delivery format: <b>{format_txt}</b>" if format_txt else "")
        + "</div>"
        '<div style="border:1px solid #ccd6e3;border-radius:8px;padding:12px 14px;'
        'background:#f4f7fb">'
        '<div style="font-size:11px;font-weight:700;letter-spacing:.08em;color:#176b55;'
        'text-transform:uppercase">At a glance · SecDailyBrief</div>'
        + (f'<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(125px,1fr));'
           f'gap:7px;margin-top:8px">{cartes}</div>{suite}' if resume is not None else
           '<div style="margin-top:7px;font-size:12px">Overview unavailable: the full report '
           'is still readable below.</div>')
        + "</div></section>"
    )


def decorer_apercu_html(page: str, resume: Resume | None, libelle: str = "",
                        format_prevu: str = "") -> str:
    """Insère le bandeau compact dans l'aperçu local, sans toucher au gabarit du courriel."""
    if _MARQUEUR in page:
        return page
    bloc = _bloc_html(resume, libelle, format_prevu)
    titre = re.search(r"</h1\s*>", page, flags=re.IGNORECASE)
    if titre:
        return page[:titre.end()] + "\n" + bloc + page[titre.end():]
    corps = re.search(r"<body[^>]*>", page, flags=re.IGNORECASE)
    if corps:
        return page[:corps.end()] + "\n" + bloc + page[corps.end():]
    return bloc + "\n" + page


def decorer_fichier_apercu(chemin_html: Path, chemin_texte: Path, libelle: str = "",
                           format_prevu: str = "") -> bool:
    """Relit l'aperçu écrit par le moteur et le remplace par la version décorée."""
    page = chemin_html.read_text(encoding="utf-8")
    texte = chemin_texte.read_text(encoding="utf-8")
    enrichie = decorer_apercu_html(page, depuis_texte(texte), libelle, format_prevu)
    if enrichie == page:
        return False
    stockage.ecrire_atomique(chemin_html, enrichie)
    return True

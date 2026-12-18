"""Archive locale datée des rapports envoyés, gardée sept jours.

Un fichier JSON par jour est la source de vérité : le HTML du rapport envoyé, son texte, et
les compteurs lus dans ce texte. Les pages datées et la page d'accueil sont des rendus de
ces JSON, refaits au chargement sans relancer le moteur — l'équivalent local de
``--archive-only``. Aucun serveur : des fichiers ouverts dans le navigateur, reliés par des
URL relatives.

La rétention garde les sept dates les plus récentes ; les fichiers des jours sortants sont
retirés. Tout ce qui est relu est validé avant d'être rendu : date réelle, types, taille, et
noms de fichiers construits uniquement à partir d'une date validée (aucun chemin fourni par
le fichier n'est utilisé).
"""
from __future__ import annotations

import html
import json
import re
from datetime import date
from pathlib import Path

from . import stockage, synthese

NOM_DOSSIER = "archive"
NOM_INDEX = "index.json"
NOM_ACCUEIL = "index.html"
JOURS_CONSERVES = 7
VERSION = 1
_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

#: Mesuré le 18 décembre 2026 sur le rapport réel du jour : 228 921 octets de HTML et
#: 130 255 de texte. Ces plafonds laissent plus de dix-sept fois la marge et refusent un
#: fichier de plusieurs gigaoctets relu d'un dossier de données abîmé.
TAILLE_MAX_HTML = 4_000_000
TAILLE_MAX_TEXTE = 2_000_000

_COMPTEURS = ("elements", "critiques", "importants", "cves",
              "sources_actives", "sources_total")

_MOIS_FR = ("janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août",
            "septembre", "octobre", "novembre", "décembre")
_MOIS_EN = ("January", "February", "March", "April", "May", "June", "July", "August",
            "September", "October", "November", "December")

_TEXTES = {
    "fr": {
        "titre": "Archive — SecDailyBrief",
        "intro": ("Les rapports envoyés des sept derniers jours, du plus récent au plus "
                  "ancien. Ouvrez une date pour lire le rapport tel qu'il a été envoyé."),
        "date": "Choisir une date",
        "ouvrir": "Ouvrir",
        "msg": "Aucun rapport archivé pour cette date.",
        "toutes": "Toutes les dates",
        "compteurs": "{e} éléments · {c} critiques · {v} CVE",
        "retour": "Toutes les archives",
        "plus_ancien": "← {date}",
        "plus_recent": "{date} →",
        "dernier": "Dernier rapport envoyé",
        "banniere": "Vous lisez l'archive du <strong>{date}</strong> : le rapport tel qu'il a été envoyé.",
        "pied": "Pages locales — aucun serveur, aucun envoi.",
    },
    "en": {
        "titre": "Archive — SecDailyBrief",
        "intro": ("The reports sent over the last seven days, newest first. Open a date "
                  "to read the report as it was sent."),
        "date": "Choose a date",
        "ouvrir": "Open",
        "msg": "No archived report for this date.",
        "toutes": "All dates",
        "compteurs": "{e} items · {c} critical · {v} CVEs",
        "retour": "All archives",
        "plus_ancien": "← {date}",
        "plus_recent": "{date} →",
        "dernier": "Last report sent",
        "banniere": "You are reading the archived briefing for <strong>{date}</strong>: the report as it was sent.",
        "pied": "Local pages — no server, nothing is sent.",
    },
}


def _langue(code: str | None) -> str:
    return code if code in _TEXTES else "en"


def _t(code: str | None) -> dict[str, str]:
    return _TEXTES[_langue(code)]


def dossier_archive(dossier: Path | str) -> Path:
    """Le dossier de l'archive dans le dossier de données."""
    return Path(dossier) / NOM_DOSSIER


def chemin_index(dossier: Path | str) -> Path:
    return dossier_archive(dossier) / NOM_INDEX


def _date_valide(jour: object) -> bool:
    """Vrai pour une date réelle au format strict AAAA-MM-JJ (pas de chemin)."""
    if not isinstance(jour, str) or not _DATE.fullmatch(jour):
        return False
    try:
        date.fromisoformat(jour)
    except ValueError:
        return False
    return True


def _date_longue(jour: str, langue: str | None) -> str:
    d = date.fromisoformat(jour)
    if _langue(langue) == "fr":
        return f"{d.day} {_MOIS_FR[d.month - 1]} {d.year}"
    return f"{_MOIS_EN[d.month - 1]} {d.day}, {d.year}"


def _mois_long(jour: str, langue: str | None) -> str:
    d = date.fromisoformat(jour)
    if _langue(langue) == "fr":
        return f"{_MOIS_FR[d.month - 1]} {d.year}"
    return f"{_MOIS_EN[d.month - 1]} {d.year}"


def _compteurs(texte: str) -> dict[str, int]:
    """Les compteurs de l'en-tête du rapport, zéro si l'en-tête est absent."""
    resume = synthese.depuis_texte(texte)
    if resume is None:
        return {cle: 0 for cle in _COMPTEURS}
    return {
        "elements": resume.elements,
        "critiques": resume.critiques,
        "importants": resume.importants,
        "cves": resume.cves,
        "sources_actives": resume.sources_actives,
        "sources_total": resume.sources_total,
    }


def _entree(jour: str, texte: str) -> dict:
    return {"date": jour, **_compteurs(texte)}


def _entree_valide(brut: object) -> dict | None:
    """Une entrée d'index relue : date réelle, compteurs entiers positifs ou zéro."""
    if not isinstance(brut, dict):
        return None
    jour = brut.get("date")
    if not _date_valide(jour):
        return None
    entree = {"date": jour}
    for cle in _COMPTEURS:
        valeur = brut.get(cle, 0)
        entree[cle] = (valeur if isinstance(valeur, int) and not isinstance(valeur, bool)
                       and 0 <= valeur < 10**9 else 0)
    return entree


def _lire_jour(base: Path, jour: str) -> dict | None:
    """Le JSON daté, validé, ou None s'il est absent, abîmé ou hors bornes."""
    if not _date_valide(jour):
        return None
    try:
        brut = json.loads((base / f"{jour}.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(brut, dict) or brut.get("date") != jour or not _date_valide(brut.get("date")):
        return None
    page = brut.get("html")
    texte = brut.get("texte")
    if not isinstance(page, str) or not isinstance(texte, str) or not page.strip():
        return None
    if len(page) > TAILLE_MAX_HTML or len(texte) > TAILLE_MAX_TEXTE:
        return None
    return {"date": jour, "html": page, "texte": texte, "compteurs": _compteurs(texte)}


def lire_index(dossier: Path | str) -> list[dict]:
    """Les entrées valides de l'index, de la plus récente à la plus ancienne, sept au plus.

    Un index absent, illisible ou d'une autre version rend une liste vide ; une entrée dont
    le JSON daté manque ou dont la date n'est pas réelle est ignorée.
    """
    base = dossier_archive(dossier)
    try:
        brut = json.loads((base / NOM_INDEX).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    if not isinstance(brut, dict) or brut.get("version") != VERSION:
        return []
    jours = brut.get("jours")
    if not isinstance(jours, list):
        return []
    vus: set[str] = set()
    entrees: list[dict] = []
    for element in jours:
        entree = _entree_valide(element)
        if entree is None or entree["date"] in vus:
            continue
        if not (base / f"{entree['date']}.json").is_file():
            continue
        if _lire_jour(base, entree["date"]) is None:
            continue
        vus.add(entree["date"])
        entrees.append(entree)
    entrees.sort(key=lambda e: e["date"], reverse=True)
    return entrees[:JOURS_CONSERVES]


def _scanner(dossier: Path | str) -> list[dict]:
    """Reconstruire la liste des jours depuis les JSON datés, sans index."""
    base = dossier_archive(dossier)
    try:
        fichiers = list(base.glob("*.json"))
    except OSError:
        return []
    entrees = []
    for fichier in fichiers:
        jour = fichier.stem
        if fichier.name == NOM_INDEX or not _date_valide(jour):
            continue
        donnees = _lire_jour(base, jour)
        if donnees is not None:
            entrees.append({"date": jour, **donnees["compteurs"]})
    entrees.sort(key=lambda e: e["date"], reverse=True)
    return entrees[:JOURS_CONSERVES]


_STYLE = """
:root { color-scheme: light dark; }
* { box-sizing: border-box; }
body { margin: 0 auto; max-width: 840px; padding: 24px 16px 56px;
       font-family: system-ui, -apple-system, "Segoe UI", sans-serif; line-height: 1.5; }
a { color: #1a5fb4; }
h1 { font-size: 1.7rem; margin: 0 0 6px; }
p { margin: 8px 0; }
.jour { display: flex; flex-wrap: wrap; gap: 4px 14px; align-items: baseline;
        justify-content: space-between; border: 1px solid #c9c9c9; border-radius: 8px;
        padding: 10px 14px; margin: 8px 0; list-style: none; }
.jour a { font-weight: 600; }
.compteurs { font-size: 0.9rem; opacity: 0.75; }
.datebar { display: flex; flex-wrap: wrap; gap: 8px 12px; align-items: center; margin: 14px 0; }
.datebar input { font: inherit; padding: 4px 6px; }
.datebar button { font: inherit; padding: 4px 12px; }
.msg { color: #a31515; min-height: 1.2em; }
details { margin-top: 16px; }
.pied { margin-top: 28px; font-size: 0.85rem; opacity: 0.7; }
@media (prefers-color-scheme: dark) {
  body { background: #121212; color: #e6e6e6; }
  a { color: #8ab4f8; }
  .jour { border-color: #444; }
}
"""


def _page_accueil(entrees: list[dict], langue: str | None = "fr") -> str:
    """La page d'accueil de l'archive : sélecteur validé, liste complète sans JavaScript."""
    t = _t(langue)
    dates = [e["date"] for e in entrees]
    elements = []
    for e in entrees:
        texte = t["compteurs"].format(
            e=e["elements"], c=e["critiques"], v=e["cves"])
        elements.append(
            f'<li class="jour"><a href="{e["date"]}.html">'
            f'{html.escape(_date_longue(e["date"], langue))}</a>'
            f'<span class="compteurs">{html.escape(texte)}</span></li>')
    par_mois: dict[str, list[dict]] = {}
    for e in entrees:
        par_mois.setdefault(e["date"][:7], []).append(e)
    mois = []
    for _cle, jours in par_mois.items():
        liens = " · ".join(
            f'<a href="{j["date"]}.html">{html.escape(_date_longue(j["date"], langue))}</a>'
            for j in jours)
        mois.append(f'<p><strong>{html.escape(_mois_long(jours[0]["date"], langue))}</strong>'
                    f' — {liens}</p>')
    dates_js = json.dumps(dates).replace("</", "<\\/")
    message = json.dumps(t["msg"]).replace("</", "<\\/")
    return f"""<!doctype html>
<html lang="{_langue(langue)}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(t["titre"])}</title>
<style>{_STYLE}</style>
</head>
<body>
<h1>{html.escape(t["titre"])}</h1>
<p>{html.escape(t["intro"].format(n=len(entrees)))}</p>
<form class="datebar" id="date-form" data-dates='{dates_js}'>
<label for="date-pick">{html.escape(t["date"])}</label>
<input type="date" id="date-pick" value="{dates[0]}" min="{dates[-1]}" max="{dates[0]}" required>
<button type="submit">{html.escape(t["ouvrir"])}</button>
</form>
<p id="date-msg" class="msg" aria-live="polite"></p>
<ul style="padding:0">{''.join(elements)}</ul>
<details>
<summary>{html.escape(t["toutes"])}</summary>
{''.join(mois)}
</details>
<p class="pied">{html.escape(t["pied"])}</p>
<script>
(function () {{
  var form = document.getElementById("date-form");
  var pick = document.getElementById("date-pick");
  var msg = document.getElementById("date-msg");
  if (!form || !pick) {{ return; }}
  var dates = JSON.parse(form.getAttribute("data-dates"));
  var absent = {message};
  form.addEventListener("submit", function (ev) {{
    ev.preventDefault();
    var d = pick.value;
    if (dates.indexOf(d) === -1) {{ msg.textContent = absent; return; }}
    msg.textContent = "";
    window.location.href = d + ".html";
  }});
}})();
</script>
</body>
</html>
"""


def _bandeau(jour: str, entrees: list[dict], langue: str | None,
             lien_rapport: bool) -> str:
    t = _t(langue)
    dates = [e["date"] for e in entrees]
    plus_ancien = max((d for d in dates if d < jour), default=None)
    plus_recent = min((d for d in dates if d > jour), default=None)
    liens = [f'<a href="{NOM_ACCUEIL}">{html.escape(t["retour"])}</a>']
    if plus_ancien:
        liens.append(f'<a href="{plus_ancien}.html">'
                     f'{html.escape(t["plus_ancien"].format(date=_date_longue(plus_ancien, langue)))}</a>')
    if plus_recent:
        liens.append(f'<a href="{plus_recent}.html">'
                     f'{html.escape(t["plus_recent"].format(date=_date_longue(plus_recent, langue)))}</a>')
    if lien_rapport:
        liens.append(f'<a href="../rapport.html">{html.escape(t["dernier"])}</a>')
    corps = t["banniere"].format(date=html.escape(_date_longue(jour, langue)))
    return (
        '<div id="sdb-archive-banner" role="note" style="border:1px solid #d6b656;'
        'background:#fff7d6;color:#333;border-radius:6px;padding:10px 14px;margin:0 0 16px;'
        'font-size:14px;line-height:1.5">'
        f'<div>{corps}</div>'
        f'<div style="margin-top:4px">{" · ".join(liens)}</div></div>')


def _page_jour(donnees: dict, entrees: list[dict], langue: str | None,
               lien_rapport: bool = False) -> str:
    """Le HTML daté : le rapport du JSON, précédé de sa bannière d'archive."""
    page = donnees["html"]
    bandeau = _bandeau(donnees["date"], entrees, langue, lien_rapport)
    trouve = re.search(r"<body[^>]*>", page, flags=re.IGNORECASE)
    if trouve:
        return page[:trouve.end()] + "\n" + bandeau + page[trouve.end():]
    return bandeau + "\n" + page


def _ecrire_index(dossier: Path | str, entrees: list[dict]) -> None:
    base = dossier_archive(dossier)
    donnees = {"version": VERSION, "jours": entrees}
    stockage.ecrire_atomique(
        base / NOM_INDEX, json.dumps(donnees, ensure_ascii=False, indent=1) + "\n")


def enregistrer(dossier: Path | str, jour: str, page_html: str, texte: str,
                langue: str | None = "fr") -> list[dict] | None:
    """Archive un rapport envoyé sous sa date, puis applique la rétention de sept jours.

    Le JSON daté est écrit d'abord ; les fichiers des dates qui sortent de la fenêtre sont
    retirés ensuite. La page datée, le texte et l'accueil sont reconstruits depuis les JSON
    par `reconstruire`. Rend les entrées conservées, ou None si l'entrée est refusée.
    """
    if not _date_valide(jour):
        raise ValueError(f"date d'archive invalide : {jour!r}")
    if (not isinstance(page_html, str) or not page_html.strip()
            or not isinstance(texte, str)):
        raise ValueError("rapport vide ou de type inattendu")
    if len(page_html) > TAILLE_MAX_HTML or len(texte) > TAILLE_MAX_TEXTE:
        raise ValueError("rapport trop volumineux pour l'archive")
    base = dossier_archive(dossier)
    base.mkdir(parents=True, exist_ok=True)
    donnees = {"version": VERSION, "date": jour, "html": page_html, "texte": texte}
    stockage.ecrire_atomique(
        base / f"{jour}.json", json.dumps(donnees, ensure_ascii=False))

    entrees = {e["date"]: e for e in lire_index(dossier)}
    if not entrees:
        entrees = {e["date"]: e for e in _scanner(dossier)}
    entrees[jour] = _entree(jour, texte)
    gardees = sorted(entrees.values(), key=lambda e: e["date"], reverse=True)[:JOURS_CONSERVES]
    noms = {e["date"] for e in gardees}
    for fichier in base.iterdir():
        if (fichier.suffix in (".json", ".html", ".txt")
                and fichier.stem not in noms and _date_valide(fichier.stem)):
            try:
                fichier.unlink()
            except OSError:   # noqa: BLE001 - fichier verrouille : la retention reessaiera
                pass
    _ecrire_index(dossier, gardees)
    return reconstruire(dossier, langue)


def reconstruire(dossier: Path | str, langue: str | None = "fr") -> list[dict]:
    """Rend les pages datées et l'accueil depuis les JSON, sans relancer le moteur.

    L'index est réécrit après validation. Un JSON daté illisible est ignoré : l'archive
    continue avec les jours valides. Rend les entrées valides, de la plus récente à la plus
    ancienne (liste vide s'il n'y a pas d'archive).
    """
    base = dossier_archive(dossier)
    if not base.is_dir():
        return []
    entrees = lire_index(dossier) or _scanner(dossier)
    valides: list[dict] = []
    jours: dict[str, dict] = {}
    vus: set[str] = set()
    for entree in entrees:
        jour = entree["date"]
        if jour in vus:
            continue
        donnees = _lire_jour(base, jour)
        if donnees is None:
            continue
        vus.add(jour)
        valides.append({"date": jour, **donnees["compteurs"]})
        jours[jour] = donnees
    valides.sort(key=lambda e: e["date"], reverse=True)
    valides = valides[:JOURS_CONSERVES]
    if not valides:
        return []
    _ecrire_index(dossier, valides)
    lien_rapport = (base.parent / "rapport.html").is_file()
    for entree in valides:
        jour = entree["date"]
        donnees = jours[jour]
        stockage.ecrire_atomique(
            base / f"{jour}.html", _page_jour(donnees, valides, langue, lien_rapport))
        stockage.ecrire_atomique(base / f"{jour}.txt", donnees["texte"])
    stockage.ecrire_atomique(base / NOM_ACCUEIL, _page_accueil(valides, langue))
    return valides


def archiver_depuis_rapport(dossier: Path | str, source: Path | str,
                            langue: str | None = "fr") -> str | None:
    """Archive le dernier rapport envoyé, d'après le marqueur écrit par le moteur.

    Le moteur pose `derniere_veille.json` à la date de l'envoi et écrit `rapport.html` /
    `rapport.txt` à côté. Sans marqueur valide ou sans rapport, il n'y a rien à archiver :
    la fonction rend None sans rien créer. Un jour déjà archivé est simplement réécrit.
    """
    source = Path(source)
    try:
        marqueur = json.loads((source / "derniere_veille.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(marqueur, dict):
        return None
    jour = marqueur.get("date")
    if not _date_valide(jour):
        return None
    try:
        page_html = (source / "rapport.html").read_text(encoding="utf-8")
        texte = (source / "rapport.txt").read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return None
    if not page_html.strip():
        return None
    enregistrer(dossier, jour, page_html, texte, langue)
    return jour

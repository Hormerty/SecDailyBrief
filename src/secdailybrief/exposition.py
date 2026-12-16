"""Mode exposition : une version déclarée face aux CVE du NVD.

L'inventaire vit dans `actifs.json`, séparé de `perimetre.json` (le moteur refuse toute
section qu'il ne connaît pas). Pour chaque actif, l'application résout le CPE par l'API
NVD, interroge les CVE de cette version exacte (`cpeName`), lit le statut KEV et la décision
SSVC que NVD reprend du CISA, puis déduit la version corrigée des bornes CPE.
"""
from __future__ import annotations

import json
import logging
import re
from datetime import date, timedelta
from pathlib import Path

from . import stockage

log = logging.getLogger(__name__)

NOM_ACTIFS = "actifs.json"
URL_CPES = "https://services.nvd.nist.gov/rest/json/cpes/2.0"
URL_CVES = "https://services.nvd.nist.gov/rest/json/cves/2.0"
URL_EOL_ALL = "https://endoflife.date/api/all.json"
URL_EOL = "https://endoflife.date/api/{slug}.json"
MAX_ACTIFS = 100
MAX_CVE_AFFICHEES = 15
FENETRE_MOTS_CLES_JOURS = 90

#: Ce qu'un actif doit porter : un nom libre, éditeur, produit, version. `cpe` est optionnel.
CHAMPS_ACTIF = ("nom", "editeur", "produit", "version")


class ErreurExposition(RuntimeError):
    """Une panne ou une réponse inattendue de l'API NVD."""


def chemin_actifs(dossier: Path) -> Path:
    return Path(dossier) / NOM_ACTIFS


def _texte_vide(valeur) -> bool:
    return not isinstance(valeur, str) or not valeur.strip()


def valider_actif(actif) -> list[str]:
    """Les problèmes d'un actif, dans l'ordre des champs. Vide = acceptable."""
    if not isinstance(actif, dict):
        return ["actif : objet attendu"]
    problemes = []
    for champ in CHAMPS_ACTIF:
        if _texte_vide(actif.get(champ)):
            problemes.append(f"{champ} : texte non vide attendu")
    cpe = actif.get("cpe")
    if cpe not in (None, ""):
        if not isinstance(cpe, str) or not cpe.startswith("cpe:2.3:") or cpe.count(":") != 12:
            problemes.append("cpe : un CPE 2.3 complet est attendu")
    return problemes


def _actif_propre(actif: dict) -> dict:
    propre = {champ: str(actif.get(champ) or "").strip() for champ in CHAMPS_ACTIF}
    cpe = actif.get("cpe")
    propre["cpe"] = str(cpe).strip() if isinstance(cpe, str) and cpe.strip() else None
    return propre


def valider_actifs(actifs) -> list[str]:
    if not isinstance(actifs, list):
        return ["actifs : liste attendue"]
    if len(actifs) > MAX_ACTIFS:
        return [f"actifs : {MAX_ACTIFS} au plus"]
    problemes: list[str] = []
    for position, actif in enumerate(actifs):
        for souci in valider_actif(actif):
            problemes.append(f"actifs[{position}] : {souci}")
    return problemes


def charger_actifs(dossier: Path) -> list[dict]:
    chemin = chemin_actifs(dossier)
    try:
        brut = json.loads(chemin.read_text(encoding="utf-8-sig"))
    except FileNotFoundError:
        return []
    except (OSError, ValueError) as exc:
        raise ErreurExposition(f"actifs.json illisible : {exc}") from exc
    if not isinstance(brut, list):
        raise ErreurExposition("actifs.json : liste attendue")
    return [_actif_propre(a) for a in brut if isinstance(a, dict)]


def enregistrer_actifs(dossier: Path, actifs: list[dict]) -> None:
    problemes = valider_actifs(actifs)
    if problemes:
        raise ValueError(" ; ".join(problemes))
    propres = [_actif_propre(a) for a in actifs]
    chemin = chemin_actifs(dossier)
    chemin.parent.mkdir(parents=True, exist_ok=True)
    stockage.ecrire_atomique(chemin, json.dumps(propres, indent=2, ensure_ascii=False) + "\n")


def _get_json(session, url: str, params: dict, nom: str = "NVD"):
    try:
        reponse = session.get(url, params=params, timeout=60)
    except Exception as exc:             # noqa: BLE001 - requests comme les sessions de test
        raise ErreurExposition(f"{nom} injoignable : {exc}") from exc
    code = getattr(reponse, "status_code", 200)
    if code != 200:
        raise ErreurExposition(f"{nom} a répondu {code}")
    try:
        return reponse.json()
    except ValueError as exc:
        raise ErreurExposition(f"{nom} : réponse JSON illisible") from exc


def _normalise_nom(valeur: str) -> str:
    return valeur.strip().lower().replace(" ", "_")


def prefixe_cpe(nom: str) -> str | None:
    """Les cinq premiers champs d'un CPE 2.3 (`cpe:2.3:part:vendor:product`)."""
    morceaux = (nom or "").split(":")
    if len(morceaux) != 13 or morceaux[0] != "cpe" or morceaux[1] != "2.3":
        return None
    return ":".join(morceaux[:5])


def cpe_pour_version(prefixe: str, version: str) -> str:
    return f"{prefixe}:{version}:*:*:*:*:*:*:*"


def trouver_cpes(session, editeur: str, produit: str) -> list[str]:
    """Les préfixes CPE NVD dont le vendeur et le produit sont exactement ceux demandés."""
    donnees = _get_json(session, URL_CPES, {
        "keywordSearch": f"{editeur} {produit}", "resultsPerPage": 100})
    vendu, prod = _normalise_nom(editeur), _normalise_nom(produit)
    prefixes: set[str] = set()
    for element in donnees.get("products") or []:
        cpe = ((element or {}).get("cpe") or {}).get("cpeName")
        if not isinstance(cpe, str):
            continue
        morceaux = cpe.split(":")
        if len(morceaux) != 13:
            continue
        if morceaux[3].replace("\\", "").lower() != vendu:
            continue
        if morceaux[4].replace("\\", "").lower() != prod:
            continue
        prefixes.add(prefixe_cpe(cpe) or ":".join(morceaux[:5]))
    return sorted(prefixes)


def _version_cle(valeur: str) -> tuple:
    morceaux = re.split(r"[.\-_+ ]+", str(valeur).strip().lower())
    return tuple((0, int(m)) if m.isdigit() else (1, m) for m in morceaux if m)


def chercher_slug_eol(session, produit: str) -> str | None:
    """Le slug endoflife.date du produit, s'il est sans ambiguïté."""
    cible = produit.strip().lower().replace("_", "-").replace(" ", "-")
    donnees = _get_json(session, URL_EOL_ALL, {}, nom="endoflife.date")
    if not isinstance(donnees, list):
        raise ErreurExposition("endoflife.date : liste attendue")
    slugs = [str(s) for s in donnees]
    if cible in slugs:
        return cible
    candidats = [s for s in slugs if cible in s or s in cible]
    return candidats[0] if len(candidats) == 1 else None


def cycle_pour_version(cycles: list[dict], version: str) -> dict | None:
    """Le cycle endoflife.date qui contient la version déclarée (le plus long préfixe)."""
    choix, longueur = None, 0
    v = str(version).strip().lower().lstrip("v")
    for cycle in cycles:
        if not isinstance(cycle, dict):
            continue
        nom = str(cycle.get("cycle") or "").strip().lower()
        if nom and (v == nom or v.startswith(nom + ".") or v.startswith(nom + "-")) \
                and len(nom) > longueur:
            choix, longueur = cycle, len(nom)
    return choix


def retard_de_patch(version: str, cycle: dict) -> int | None:
    """Écart du dernier nombre de version dans le même cycle, quand il est numérique."""
    base = str(cycle.get("cycle") or "")
    latest = str(cycle.get("latest") or "")
    v = str(version).strip().lstrip("v")
    if not base or not latest.lower().startswith(base.lower() + "."):
        return None
    queue_v, queue_l = v[len(base):].lstrip(".-"), latest[len(base):].lstrip(".-")
    if not (queue_v.isdigit() and queue_l.isdigit()):
        return None
    return max(0, int(queue_l) - int(queue_v))


def infos_eol(session, actif: dict, aujourd_hui: str | None = None) -> dict:
    """Fin de vie et retard de patch depuis endoflife.date, ou une indication d'absence."""
    slug = chercher_slug_eol(session, actif.get("produit") or "")
    if not slug:
        return {"slug": None, "raison": "produit absent de endoflife.date"}
    cycles = _get_json(session, URL_EOL.format(slug=slug), {}, nom="endoflife.date")
    if not isinstance(cycles, list):
        raise ErreurExposition("endoflife.date : liste de cycles attendue")
    cycle = cycle_pour_version(cycles, actif.get("version") or "")
    if cycle is None:
        return {"slug": slug, "cycle": None, "raison": "cycle introuvable pour cette version"}
    eol = cycle.get("eol")
    eol_date = eol if isinstance(eol, str) else None
    jour = aujourd_hui or date.today().isoformat()
    return {
        "slug": slug,
        "cycle": str(cycle.get("cycle") or ""),
        "derniere_version": cycle.get("latest"),
        "date_derniere_version": cycle.get("latestReleaseDate"),
        "eol": eol_date,
        "en_fin_de_vie": bool(eol_date and eol_date < jour),
        "retard": retard_de_patch(actif.get("version") or "", cycle),
    }


def versions_corrigees(entree: dict, cpe: str) -> list[str]:
    """Les bornes `versionEndExcluding` des configurations qui visent ce produit.

    La borne est la version qui corrige : NVD dit « affected before X ». On retire celles
    qui ne concernent pas le CPE du produit déclaré (autre vendeur, autre produit).
    """
    prefixe = prefixe_cpe(cpe)
    if not prefixe:
        return []
    cible = prefixe.lower()
    bornes: set[str] = set()
    for configuration in entree.get("configurations") or []:
        for noeud in (configuration or {}).get("nodes") or []:
            for morceau in (noeud or {}).get("cpeMatch") or []:
                if not isinstance(morceau, dict):
                    continue
                critere = str(morceau.get("criteria") or "").lower()
                if not critere.startswith(cible + ":"):
                    continue
                fin = morceau.get("versionEndExcluding")
                if isinstance(fin, str) and fin.strip():
                    bornes.add(fin.strip())
    return sorted(bornes, key=_version_cle)


def _cvss(metriques: dict) -> tuple[float | None, str | None]:
    for cle in ("cvssMetricV40", "cvssMetricV31", "cvssMetricV30", "cvssMetricV2"):
        liste = metriques.get(cle) or []
        if not liste:
            continue
        choisi = next((m for m in liste if (m or {}).get("type") == "Primary"), liste[0])
        donnees = (choisi or {}).get("cvssData") or {}
        score = donnees.get("baseScore")
        severite = donnees.get("baseSeverity") or (choisi or {}).get("baseSeverity")
        try:
            score = float(score) if score is not None else None
        except (TypeError, ValueError):
            score = None
        return score, (str(severite).upper() if severite else None)
    return None, None


def _ssvc(metriques: dict) -> dict[str, str] | None:
    """La décision SSVC que NVD reprend du CISA (bloc `ssvcV203`), à plat."""
    bloc = metriques.get("ssvcV203")
    if not isinstance(bloc, dict):
        return None
    options = (bloc.get("ssvcData") or {}).get("options") or []
    resultat: dict[str, str] = {}
    for option in options:
        if isinstance(option, dict):
            resultat.update({str(k): str(v) for k, v in option.items()})
    return resultat or None


def _advisories(entree: dict) -> list[dict]:
    trouves = []
    for reference in entree.get("references") or []:
        if not isinstance(reference, dict):
            continue
        etiquettes = [str(t) for t in reference.get("tags") or []]
        if "Vendor Advisory" not in etiquettes:
            continue
        url = reference.get("url")
        if isinstance(url, str) and url.startswith(("https://", "http://")):
            trouves.append({"url": url, "source": str(reference.get("source") or "")})
    return trouves


def normaliser_cve(entree: dict, cpe: str) -> dict:
    """Une entrée `vulnerabilities[].cve` du NVD, réduite à ce que l'écran affiche."""
    metriques = entree.get("metrics") or {}
    score, severite = _cvss(metriques)
    descriptions = entree.get("descriptions") or []
    resume = next((d.get("value") for d in descriptions
                   if isinstance(d, dict) and d.get("lang") == "en"), "")
    fixes = versions_corrigees(entree, cpe)
    return {
        "id": entree.get("id") or "",
        "cvss": score,
        "severity": severite,
        "summary": resume,
        "published": entree.get("published"),
        "kev": bool(entree.get("cisaExploitAdd")),
        "kev_due": entree.get("cisaActionDue"),
        "fixed_in": fixes,
        "vendor_advisories": _advisories(entree),
        "ssvc": _ssvc(metriques),
    }


def cves_de_la_version(session, cpe: str) -> tuple[list[dict], int]:
    """Toutes les CVE qui touchent ce CPE via `cpeName`, paginées."""
    params = {"cpeName": cpe, "resultsPerPage": 2000}
    entrees: list[dict] = []
    debut = 0
    total = 0
    for _ in range(20):
        params["startIndex"] = debut
        donnees = _get_json(session, URL_CVES, params)
        total = int(donnees.get("totalResults") or 0)
        lot = donnees.get("vulnerabilities") or []
        if not lot:
            break
        for element in lot:
            cve = (element or {}).get("cve") if isinstance(element, dict) else None
            if isinstance(cve, dict):
                entrees.append(normaliser_cve(cve, cpe))
        debut += len(lot)
        if debut >= total:
            break
    return entrees, total


def cves_par_mots_cles(session, produit: str, jours: int = FENETRE_MOTS_CLES_JOURS,
                       aujourd_hui: date | None = None) -> tuple[list[dict], int]:
    """Filet quand aucun CPE n'existe : `keywordSearch` sur les `jours` derniers jours.

    Le résultat n'est PAS une exposition : la requête peut ramener des CVE d'un autre produit
    dont la description cite le même mot. L'appelant marque le résultat `approximatif` et ne
    rend pas de niveau d'exposition.
    """
    fin = aujourd_hui or date.today()
    debut = fin - timedelta(days=jours)
    params = {
        "keywordSearch": produit,
        "pubStartDate": debut.strftime("%Y-%m-%dT%H:%M:%S.000Z"),
        "pubEndDate": fin.strftime("%Y-%m-%dT%H:%M:%S.000Z"),
        "resultsPerPage": 2000,
    }
    entrees: list[dict] = []
    total = 0
    index = 0
    for _ in range(20):
        params["startIndex"] = index
        donnees = _get_json(session, URL_CVES, params)
        total = int(donnees.get("totalResults") or 0)
        lot = donnees.get("vulnerabilities") or []
        if not lot:
            break
        for element in lot:
            cve = (element or {}).get("cve") if isinstance(element, dict) else None
            if isinstance(cve, dict):
                entrees.append(normaliser_cve(cve, ""))
        index += len(lot)
        if index >= total:
            break
    return entrees, total


def analyser(session, actif: dict, *, avec_eol: bool = True) -> dict:
    """Résout le CPE, interroge NVD par CPE ou, si aucun CPE, par mots-clés (approximatif)."""
    actif = _actif_propre(actif)
    cpe = actif.get("cpe")
    approximatif = False
    if not cpe:
        prefixes = trouver_cpes(session, actif["editeur"], actif["produit"])
        if not prefixes:
            approximatif = True
        elif len(prefixes) > 1:
            raise ErreurExposition(
                "plusieurs CPE NVD pour ce produit ; précisez le champ cpe : "
                + ", ".join(prefixes))
        else:
            cpe = cpe_pour_version(prefixes[0], actif["version"])
    if approximatif:
        cves, total = cves_par_mots_cles(session, actif["produit"])
        resultat = {**actif, "cpe": None, "total": total, "cves": cves,
                    "approximatif": True,
                    "recherche": {"mots_cles": actif["produit"],
                                  "fenetre_jours": FENETRE_MOTS_CLES_JOURS}}
    else:
        cves, total = cves_de_la_version(session, cpe)
        resultat = {**actif, "cpe": cpe, "total": total, "cves": cves,
                    "approximatif": False}
    if avec_eol:
        try:
            resultat["eol"] = infos_eol(session, actif)
        except ErreurExposition as exc:
            resultat["eol"] = {"erreur": str(exc)}
    return resultat


def ligne_cve(cve: dict) -> str:
    """Une CVE sur une ligne : score, KEV, correction, résumé court."""
    morceaux = [cve.get("id") or "?", f"CVSS {cve.get('cvss') or '?'}"]
    if cve.get("severity"):
        morceaux.append(cve["severity"])
    if cve.get("kev"):
        morceaux.append("KEV" + (f" avant le {cve['kev_due']}" if cve.get("kev_due") else ""))
    if cve.get("ssvc"):
        morceaux.append("SSVC " + ", ".join(
            f"{k}={v}" for k, v in cve["ssvc"].items()))
    if cve.get("fixed_in"):
        morceaux.append("corrigee dans " + " ou ".join(cve["fixed_in"]))
    else:
        morceaux.append("version corrigee inconnue")
    resume = " ".join(str(cve.get("summary") or "").split())
    if len(resume) > 160:
        resume = resume[:157] + "..."
    return " | ".join(morceaux) + (f" | {resume}" if resume else "")


def classer_cves(cves: list[dict]) -> list[dict]:
    """KEV d'abord, puis CVSS décroissant, puis l'identifiant pour un ordre stable."""
    return sorted(cves, key=lambda c: (not c.get("kev"), -(c.get("cvss") or 0),
                                       str(c.get("id") or "")))


def niveau_exposition(resultat: dict) -> dict:
    """Niveau et raison, dérivés de faits explicites (pas d'avis libre).

    Règle lisible : KEV sur la version -> critique ; cycle en fin de vie, ou CVE de score
    9.0 ou plus -> élevé ; CVE de score 7.0 ou plus -> moyen ; sinon faible.
    """
    if resultat.get("approximatif"):
        return {"niveau": "non évalué",
                "raison": "aucun CPE NVD : recherche par mots-clés approximative, "
                          "pas un verdict d'exposition"}
    cves = resultat.get("cves") or []
    eol = resultat.get("eol") if isinstance(resultat.get("eol"), dict) else {}
    kev = [c for c in cves if c.get("kev")]
    critiques = [c for c in cves if (c.get("cvss") or 0) >= 9.0]
    graves = [c for c in cves if (c.get("cvss") or 0) >= 7.0]
    if kev:
        echeances = sorted(str(c["kev_due"]) for c in kev if c.get("kev_due"))
        suite = f", échéance CISA la plus proche {echeances[0]}" if echeances else ""
        return {"niveau": "critique",
                "raison": f"{len(kev)} CVE de cette version sont dans le CISA KEV{suite}"}
    if eol.get("en_fin_de_vie"):
        return {"niveau": "élevé",
                "raison": f"cycle {eol.get('cycle')} en fin de vie depuis le {eol.get('eol')}"
                          f" ; {len(cves)} CVE connue(s)"}
    if critiques:
        return {"niveau": "élevé", "raison": f"{len(critiques)} CVE de score CVSS 9.0 ou plus"}
    if graves:
        return {"niveau": "moyen", "raison": f"{len(graves)} CVE de score CVSS 7.0 ou plus"}
    if cves:
        return {"niveau": "faible",
                "raison": f"{len(cves)} CVE, aucune de score élevé ou critique"}
    return {"niveau": "faible", "raison": "aucune CVE NVD ne vise cette version"}


def recommandations(resultat: dict) -> list[str]:
    """Actions tirées des faits : KEV, fin de vie, dernière version, corrections connues."""
    if resultat.get("approximatif"):
        actions = ["Aucun CPE NVD : résultat approximatif par mots-clés. Vérifier le produit "
                   "et la version avant toute conclusion."]
        kev = sum(1 for c in resultat.get("cves") or [] if c.get("kev"))
        if kev:
            actions.append(f"{kev} CVE listée(s) sont dans le CISA KEV : à vérifier en priorité.")
        return actions
    actions: list[str] = []
    cves = resultat.get("cves") or []
    eol = resultat.get("eol") if isinstance(resultat.get("eol"), dict) else {}
    kev = [c for c in cves if c.get("kev")]
    if kev:
        echeances = sorted(str(c["kev_due"]) for c in kev if c.get("kev_due"))
        quand = f" avant le {echeances[0]}" if echeances else ""
        actions.append(f"Traiter les {len(kev)} CVE CISA KEV{quand}.")
    version = str(resultat.get("version") or "")
    if eol.get("en_fin_de_vie"):
        dernier = eol.get("derniere_version")
        actions.append(
            f"Le cycle {eol.get('cycle')} est en fin de vie ({eol.get('eol')}) : migrer vers un "
            "cycle soutenu" + (f" (derniere version : {dernier})." if dernier else "."))
    elif eol.get("derniere_version") and str(eol["derniere_version"]) != version:
        retard = eol.get("retard")
        suite = f" ({retard} versions de retard)" if retard is not None else ""
        actions.append(f"Mettre a jour vers {eol['derniere_version']}, derniere version du "
                       f"cycle {eol.get('cycle')}{suite}.")
    if not actions:
        fixes = sorted({f for c in cves for f in (c.get("fixed_in") or [])}, key=_version_cle)
        if fixes:
            actions.append("Mettre a jour vers une version corrigee : " + ", ".join(fixes) + ".")
    if not actions:
        actions.append("Aucune action prioritaire sur la base NVD et endoflife.date.")
    return actions


def resume_executif(resultat: dict) -> str:
    """Quatre à cinq phrases, sans jargon inutile, qui commencent par le constat décisif."""
    verdict = niveau_exposition(resultat)
    nom = resultat.get("nom") or resultat.get("produit") or "actif"
    cves = resultat.get("cves") or []
    kev = sum(1 for c in cves if c.get("kev"))
    if resultat.get("approximatif"):
        recherche = resultat.get("recherche") or {}
        phrases = [f"{nom} ({resultat.get('produit')} {resultat.get('version')}) : aucun CPE "
                   "NVD trouvé, niveau d'exposition non évalué."]
        if cves:
            phrases.append(
                f"Une recherche par mots-clés sur {recherche.get('fenetre_jours', '?')} jours "
                f"ramène {resultat.get('total', len(cves))} CVE, dont {kev} dans le CISA KEV ; "
                "ce n'est pas une preuve d'exposition.")
        return " ".join(phrases)
    phrases = [f"{nom} ({resultat.get('produit')} {resultat.get('version')}) : "
               f"niveau d'exposition {verdict['niveau']}, {verdict['raison']}."]
    if cves:
        phrases.append(f"NVD compte {resultat.get('total', len(cves))} CVE pour cette version, "
                       f"dont {kev} dans le CISA KEV.")
    eol = resultat.get("eol") if isinstance(resultat.get("eol"), dict) else {}
    if eol.get("derniere_version"):
        phrases.append(f"La derniere version du cycle {eol.get('cycle')} est "
                       f"{eol['derniere_version']}"
                       + (f", soit {eol['retard']} versions de retard." if eol.get("retard")
                          else "."))
    if eol.get("eol"):
        phrases.append(f"Fin de vie du cycle : {eol['eol']}"
                       + (" (dépassée)." if eol.get("en_fin_de_vie") else "."))
    actions = recommandations(resultat)
    if actions:
        phrases.append("Priorite : " + actions[0])
    return " ".join(phrases)


def sources_et_methode(resultat: dict) -> list[str]:
    """Les requêtes qui établissent le résultat, pour qu'un lecteur puisse le rejouer."""
    if resultat.get("approximatif"):
        recherche = resultat.get("recherche") or {}
        lignes = [f"NVD : {URL_CVES}?keywordSearch={recherche.get('mots_cles', '')} "
                  f"({resultat.get('total', 0)} resultats sur "
                  f"{recherche.get('fenetre_jours', '?')} jours, pagine jusqu'au total) "
                  "[APPROXIMATIF : aucun CPE trouve ; pas un verdict d'exposition]"]
    else:
        cpe = resultat.get("cpe") or ""
        lignes = [f"NVD : {URL_CVES}?cpeName={cpe} "
                  f"({resultat.get('total', 0)} resultats, pagine jusqu'au total)"]
    eol = resultat.get("eol") if isinstance(resultat.get("eol"), dict) else {}
    if eol.get("slug"):
        lignes.append(f"endoflife.date : {URL_EOL.format(slug=eol['slug'])} "
                      f"(cycle {eol.get('cycle') or '?'})")
    lignes.append("KEV et SSVC : champs cisaExploitAdd, cisaActionDue et ssvcV203 de NVD")
    if eol.get("erreur"):
        lignes.append("endoflife.date indisponible : " + str(eol["erreur"]))
    if eol.get("raison"):
        lignes.append("endoflife.date : " + str(eol["raison"]))
    return lignes


def rendre_texte(resultat: dict) -> str:
    """Le compte rendu lisible d'un actif analysé."""
    verdict = niveau_exposition(resultat)
    lignes = [
        f"{resultat.get('nom') or resultat.get('produit')} : "
        f"{resultat.get('editeur')} {resultat.get('produit')} {resultat.get('version')}",
    ]
    if resultat.get("approximatif"):
        recherche = resultat.get("recherche") or {}
        lignes.append(
            "  MODE APPROXIMATIF : aucun CPE NVD ; recherche par mots-cles "
            f"'{recherche.get('mots_cles', '')}' sur {recherche.get('fenetre_jours', '?')} jours. "
            "Ce n'est pas un verdict d'exposition.")
    else:
        lignes.append(f"  CPE : {resultat.get('cpe')}")
    lignes = lignes + [
        f"  {resultat.get('total', 0)} CVE, dont "
        f"{sum(1 for c in resultat.get('cves', []) if c.get('kev'))} dans CISA KEV",
        f"  Exposition : {verdict['niveau'].upper()} - {verdict['raison']}",
        "  Resume : " + resume_executif(resultat),
    ]
    eol = resultat.get("eol")
    if isinstance(eol, dict) and not eol.get("erreur"):
        if eol.get("derniere_version"):
            lignes.append(
                f"  Derniere version du cycle {eol.get('cycle')} : "
                f"{eol['derniere_version']} ({eol.get('date_derniere_version') or '?'})")
            if eol.get("retard") is not None:
                lignes.append(f"  Retard de patch : {eol['retard']} version(s)")
        if eol.get("eol"):
            etat = "FIN DE VIE" if eol.get("en_fin_de_vie") else "fin de vie annoncee"
            lignes.append(f"  {etat} : {eol['eol']}")
        elif eol.get("cycle"):
            lignes.append("  Fin de vie : aucune date annoncee")
        if eol.get("raison"):
            lignes.append(f"  Fin de vie : {eol['raison']}")
    elif isinstance(eol, dict) and eol.get("erreur"):
        lignes.append(f"  Fin de vie : indisponible ({eol['erreur']})")
    lignes.append("  Actions recommandees :")
    for numero, action in enumerate(recommandations(resultat), 1):
        lignes.append(f"    {numero}. {action}")
    tous = classer_cves(resultat.get("cves", []))
    affiches = tous[:MAX_CVE_AFFICHEES]
    lignes.append(f"  CVE (top {len(affiches)} sur {len(tous)}, KEV puis CVSS) :")
    for cve in affiches:
        lignes.append("  " + ligne_cve(cve))
        for avis in cve.get("vendor_advisories", [])[:3]:
            lignes.append("      avis editeur : " + str(avis.get("url")))
    if len(tous) > len(affiches):
        lignes.append(f"    ... et {len(tous) - len(affiches)} autres CVE non affichees "
                      f"(total {len(tous)}).")
    lignes.append("  Methode et sources :")
    for ligne in sources_et_methode(resultat):
        lignes.append("    " + ligne)
    return "\n".join(lignes)


def executer_cli(dossier: Path, session=None) -> int:
    """Mode `--exposition` : lit actifs.json, interroge NVD et imprime le compte rendu."""
    if session is None:
        import requests

        session = requests.Session()
    try:
        actifs = charger_actifs(dossier)
    except ErreurExposition as exc:
        print(str(exc))
        return 2
    if not actifs:
        print("Aucun actif declare : ajouter au moins un actif dans actifs.json.")
        return 2
    echecs = 0
    for actif in actifs:
        try:
            resultat = analyser(session, actif)
        except ErreurExposition as exc:
            echecs += 1
            print(f"{actif.get('nom') or actif.get('produit')} : ECHEC - {exc}")
            continue
        print(rendre_texte(resultat))
        print()
    return 1 if echecs else 0

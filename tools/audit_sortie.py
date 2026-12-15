"""Sas de sortie : ce qu'il faut avoir regarde avant de publier une version.

Trois questions qu'aucun test ne pose, et qui ont chacune coûte une version :

1. le journal des sept derniers jours contient-il une erreur qui revient ?
2. ce que la documentation affirme est-il encore vrai dans le code ?
3. quelle part de chaque source est retenue ?

    python tools/audit_sortie.py            # tout, sauf le reseau
    python tools/audit_sortie.py --reseau    # verifie aussi que chaque flux repond
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sqlite3
import subprocess
import sys
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from secdailybrief import paths  # noqa: E402

# Le depot du moteur : voisin de celui de l'application par defaut, ou designe par
# SECDAILYBRIEF_MOTEUR. Un chemin code en dur faisait de ce sas un outil qui ne tournait que sur
# le poste de son auteur, donc un sas qui ne gardait rien.
MOTEUR = Path(os.environ.get("SECDAILYBRIEF_MOTEUR")
              or Path(__file__).resolve().parent.parent.parent / "Sec_Daily_report-")
SEUIL_REPETITION = 3
SEUIL_MORT = 45


def _lignes_journal(jours: int = 7) -> list[str]:
    chemin = paths.chemin_journal()
    if not chemin.is_file():
        return []
    limite = datetime.now() - timedelta(days=jours)
    gardees = []
    for ligne in chemin.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            moment = datetime.strptime(ligne[:19], "%Y-%m-%d %H:%M:%S")
        except ValueError:
            continue
        if moment >= limite:
            gardees.append(ligne)
    return gardees


def erreurs_repetees(jours: int = 7) -> list[tuple[str, int, str, bool]]:
    """(message, occurrences, dernière occurrence, est_une_erreur) des messages qui reviennent.

    La date de la dernière occurrence compte autant que le nombre : 83 traces d'un défaut corrigé
    ce matin ne disent pas la même chose que 83 traces encore vivantes ce soir.
    """
    compteur: Counter[str] = Counter()
    derniere: dict[str, str] = {}
    erreur: dict[str, bool] = {}
    for ligne in _lignes_journal(jours):
        if " ERROR " not in ligne and " WARNING " not in ligne:
            continue
        message = re.sub(r"\d+", "N", ligne[24:].strip())[:120]
        compteur[message] += 1
        derniere[message] = ligne[:19]
        erreur[message] = erreur.get(message, False) or " ERROR " in ligne
    return [(m, n, derniere[m], erreur[m])
            for m, n in compteur.most_common() if n >= SEUIL_REPETITION]


def contradictions() -> list[str]:
    """Les affirmations de SOURCES.md que le code contredit."""
    document = MOTEUR / "SOURCES.md"
    if not document.is_file():
        return [f"SOURCES.md introuvable : {document}"]

    # Le moteur voisin peut avoir avancé depuis l'épinglage : comparer sa prose au code d'un
    # autre commit produirait des contradictions qui n'existent pas. Le contrôle passe AVANT
    # l'import, qui exécute du code dont le chemin vient de `SECDAILYBRIEF_MOTEUR`.
    verrou = Path(__file__).resolve().parent.parent / "vendor" / "engine.json"
    epingle = tete = ""
    if verrou.is_file():
        try:
            epingle = json.loads(verrou.read_text(encoding="utf-8-sig")).get("commit", "")
            tete = subprocess.run(["git", "-C", str(MOTEUR), "rev-parse", "HEAD"],
                                  capture_output=True, text=True, check=False).stdout.strip()
        except (OSError, ValueError):
            epingle = tete = ""
    if epingle and tete and tete != epingle:
        return [f"moteur voisin a {tete[:9]}, l'epingle dit {epingle[:9]} : rien n'est compare"]

    if str(MOTEUR) not in sys.path:
        sys.path.insert(0, str(MOTEUR))
    import veille  # noqa: PLC0415 - le moteur vit dans l'autre depot, et seulement ici

    texte = document.read_text(encoding="utf-8")
    noms_sources = {s["name"] for s in veille.RSS_SOURCES}
    collecteurs = {n for n in dir(veille) if n.startswith("collect_")}
    soucis = []

    # Le statut est declare dans la page par un marqueur, pas devine dans la prose : une
    # explication contient forcement le mot « refuse », et une heuristique s'y trompait.
    for trouve in re.finditer(r"\*\*\[([^\]]+)\]\([^)]+\) <!-- statut: (\w+) -->", texte):
        nom, statut = trouve.group(1), trouve.group(2)
        present = nom in noms_sources or any(nom.lower() in n.lower() for n in collecteurs)
        if statut == "refuse" and present:
            soucis.append(f"{nom} : la page dit « refuse », le moteur l'utilise")
        if statut == "integre" and not present:
            soucis.append(f"{nom} : la page dit « integre », le moteur ne le voit pas")
    return soucis


def rendement(jours: int = 30) -> list[tuple[str, int]]:
    """Sources connues de la base mais sans nouvel article depuis longtemps.

    Une base absente ou illisible lève : la confondre avec « aucune source morte » faisait
    dire « aucune » à un outil qui n'avait rien lu.
    """
    base = paths.chemin_etat("stats.db")
    if not base.is_file():
        raise FileNotFoundError(f"statistiques indisponibles : {base}")
    try:
        conn = sqlite3.connect(f"file:{base}?mode=ro", uri=True)
        lignes = list(conn.execute(
            "SELECT nom, dernier_article FROM sources WHERE dernier_article IS NOT NULL"))
    except sqlite3.Error as exc:
        raise RuntimeError("statistiques illisibles") from exc
    limite = (datetime.now() - timedelta(days=jours)).date()
    mortes = []
    for nom, dernier in lignes:
        try:
            date = datetime.fromisoformat(str(dernier)[:10]).date()
        except ValueError:
            continue
        if date < limite:
            mortes.append((str(nom), (datetime.now().date() - date).days))
    return sorted(mortes, key=lambda kv: -kv[1])


def main() -> int:
    parseur = argparse.ArgumentParser(description=__doc__)
    parseur.add_argument("--reseau", action="store_true",
                         help="verifie aussi que chaque source configuree repond")
    arguments = parseur.parse_args()

    blocages = 0

    print("== erreurs repetees (7 jours) ==")
    repetees = erreurs_repetees()
    if not repetees:
        print("  aucune")
    for message, nombre, derniere, est_erreur in repetees[:10]:
        etiquette = "ERREUR" if est_erreur else "avert."
        print(f"  {nombre:3}x {etiquette:6} (derniere {derniere}) {message}")
    # Le comptage porte sur toutes les erreurs repetees, pas seulement sur les dix affichees :
    # l'affichage peut tronquer, le verdict non.
    blocages += sum(1 for _, _, _, est_erreur in repetees if est_erreur)

    print()
    print("== documentation contre code ==")
    soucis = contradictions()
    if not soucis:
        print("  aucune contradiction")
    for ligne in soucis:
        print(f"  {ligne}")
        blocages += 1

    print()
    print("== sources sans nouvel article (30 jours) ==")
    try:
        mortes = rendement()
    except (FileNotFoundError, RuntimeError) as exc:
        print(f"  inconnu : {exc}")
        blocages += 1
    else:
        if not mortes:
            print("  aucune")
        for nom, age in mortes[:12]:
            print(f"  {nom:34} {age:4} jours")
        # Comme pour les erreurs : le comptage porte sur toutes les sources mortes.
        blocages += sum(1 for _, age in mortes if age >= SEUIL_MORT)

    if arguments.reseau:
        print()
        print("== chaque source repond-elle ? ==")
        import feedparser  # noqa: PLC0415
        import requests  # noqa: PLC0415

        import veille  # noqa: PLC0415

        # La session du moteur, pas une session neuve : CISA renvoie 403 a un agent inconnu et
        # NKI laisse tomber la connexion. Le sas signalait deux sources muettes qui repondent
        # parfaitement au moteur lui-meme.
        session = veille.create_session()
        mortes_reseau = 0
        for source in veille.RSS_SOURCES:
            try:
                reponse = veille.fetch_feed(session, source["url"],
                                            plafond=source.get("taille_max"))
                flux = feedparser.parse(reponse.content)
                if not flux.entries:
                    print(f"  sans entree : {source['name']}")
                    mortes_reseau += 1
            except (requests.RequestException, OSError, ValueError):
                print(f"  injoignable : {source['name']}")
                mortes_reseau += 1
        print(f"  {mortes_reseau} source(s) muette(s) sur {len(veille.RSS_SOURCES)}")
        blocages += mortes_reseau

    print()
    print(f"{blocages} point(s) a regarder avant de publier")
    return 1 if blocages else 0


if __name__ == "__main__":
    sys.exit(main())

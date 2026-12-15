"""Récupère le moteur depuis le dépôt public, à un commit épinglé, et vérifie son intégrité.

Le moteur n'est pas copié à la main : il est téléchargé à un SHA de commit précis, son
empreinte est enregistrée dans vendor/engine.json, et `--verify` rejoue le contrôle à tout
moment. Un fichier modifié à la main ne correspond plus au verrou - c'est le garde-fou
contre une retouche accidentelle de vendor/veille.py.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

DEPOT = "Hormerty/Sec_Daily_report-"
URL = "https://raw.githubusercontent.com/{depot}/{sha}/veille.py"
API_COMPARE = "https://api.github.com/repos/{depot}/compare/main...{sha}"
RACINE = Path(__file__).resolve().parent.parent
VENDOR = RACINE / "vendor"
FICHIER = VENDOR / "veille.py"
VERROU = VENDOR / "engine.json"


def empreinte(donnees: bytes) -> str:
    return hashlib.sha256(donnees).hexdigest()


def telecharger(sha: str) -> bytes:
    requete = urllib.request.Request(
        URL.format(depot=DEPOT, sha=sha), headers={"User-Agent": "SecDailyBrief-build"})
    with urllib.request.urlopen(requete, timeout=30) as reponse:
        return reponse.read()


def _entetes_api() -> dict[str, str]:
    """Entetes de l'API GitHub, avec le jeton quand il existe (limite de 60 requetes/heure)."""
    entetes = {"User-Agent": "SecDailyBrief-build", "Accept": "application/vnd.github+json"}
    jeton = os.environ.get("GITHUB_TOKEN", "").strip()
    if jeton:
        entetes["Authorization"] = f"Bearer {jeton}"
    return entetes


def sur_main(sha: str) -> bool:
    """Vrai si `sha` est `main` ou l'un de ses ancetres.

    `raw.githubusercontent.com` sert aussi les tetes de PR et les commits de fork : sans ce
    controle, un couple vendor/ pointant un commit absent de main passait `--reseau` (C-1).
    Le statut de `compare` est `identical` ou `behind` pour un ancetre, `ahead` ou `diverged`
    sinon ; un commit inconnu leve, et l'appelant refuse (echec ferme).
    """
    requete = urllib.request.Request(
        API_COMPARE.format(depot=DEPOT, sha=sha), headers=_entetes_api())
    with urllib.request.urlopen(requete, timeout=30) as reponse:
        donnees = json.loads(reponse.read().decode("utf-8"))
    return donnees.get("status") in ("identical", "behind")


def enregistrer(sha: str, donnees: bytes) -> None:
    VENDOR.mkdir(parents=True, exist_ok=True)
    FICHIER.write_bytes(donnees)
    # Écrit en octets, pas en mode texte : `write_text` traduit `\n` en `\r\n` sous Windows,
    # et le verrou partait alors avec des fins de ligne qui dépendaient du poste.
    VERROU.write_bytes((json.dumps({
        "depot": DEPOT,
        "commit": sha,
        "sha256": empreinte(donnees),
        "octets": len(donnees),
        "recupere_le": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }, indent=2, ensure_ascii=False) + "\n").encode("utf-8"))


def verifier(avec_reseau: bool = False) -> int:
    """Vérifie le fichier présent contre le verrou, puis, si demandé, contre l'amont.

    Sans `--reseau`, le contrôle ne dit rien de l'origine : il compare deux fichiers du même
    commit. Le commit épinglé, lui, est immuable chez GitHub, et c'est la seule ancre qui ne
    soit pas le fichier voisin.
    """
    if not VERROU.exists() or not FICHIER.exists():
        print("vendor/veille.py ou vendor/engine.json manquant : lancer --sha <commit>",
              file=sys.stderr)
        return 1
    verrou = json.loads(VERROU.read_text(encoding="utf-8-sig"))
    attendu = str(verrou.get("sha256", ""))
    epingle = str(verrou.get("commit", ""))
    if not re.fullmatch(r"[0-9a-f]{64}", attendu):
        print("verrou engine.json : sha256 invalide", file=sys.stderr)
        return 1
    if not re.fullmatch(r"[0-9a-f]{40}", epingle):
        print(f"verrou engine.json : commit epingle invalide ({epingle!r})", file=sys.stderr)
        return 1
    reel = empreinte(FICHIER.read_bytes())
    if attendu != reel:
        print(f"Empreinte differente de celle du verrou.\n  attendu : {attendu}\n  reel    : {reel}",
              file=sys.stderr)
        return 1
    taille = FICHIER.stat().st_size
    if verrou.get("octets") != taille:
        print(f"Taille differente du verrou : {verrou.get('octets')} annonces, {taille} sur disque",
              file=sys.stderr)
        return 1
    if avec_reseau:
        try:
            amont = empreinte(telecharger(epingle))
            if not sur_main(epingle):
                print(f"Le commit {epingle} n'est pas sur main de {DEPOT}", file=sys.stderr)
                return 1
        except (OSError, ValueError) as exc:
            # Sans amont, la vérification ne dit rien de l'origine : on échoue plutôt que de
            # laisser croire qu'elle a eu lieu.
            print(f"Reseau indisponible, origine non verifiee : {exc}", file=sys.stderr)
            return 1
        if amont != attendu:
            print(f"Le fichier local ne correspond pas au commit {epingle}.\n"
                  f"  amont  : {amont}\n  verrou : {attendu}", file=sys.stderr)
            return 1
    origine = (" et au contenu du commit sur GitHub" if avec_reseau
               else " ; origine non verifiee (--reseau)")
    print(f"OK: {FICHIER.relative_to(RACINE)} correspond au commit {epingle} "
          f"({taille} octets){origine}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parseur = argparse.ArgumentParser(description=__doc__)
    groupe = parseur.add_mutually_exclusive_group(required=True)
    groupe.add_argument("--sha", help="commit complet (40 caracteres) du depot a epingler")
    groupe.add_argument("--verify", action="store_true", help="verifier le fichier present")
    parseur.add_argument("--reseau", action="store_true",
                         help="avec --verify : recouper le contenu avec le commit epingle sur GitHub")
    parseur.add_argument("--expect",
                         help="empreinte sha256 attendue, issue de la revue independante")
    arguments = parseur.parse_args(argv)

    if arguments.verify:
        if arguments.expect is not None:
            parseur.error("--expect s'utilise avec --sha, pas avec --verify")
        return verifier(avec_reseau=arguments.reseau)
    if arguments.reseau:
        parseur.error("--reseau s'utilise avec --verify, pas avec --sha")

    # Un SHA abrege est ambigu a la resolution, et le verrou enregistrait « main » ou sept
    # caracteres : le commit epingle doit etre complet pour etre reproductible.
    sha = (arguments.sha or "").strip().lower()
    if not re.fullmatch(r"[0-9a-f]{40}", sha):
        print(f"SHA de commit complet attendu (40 caracteres hexadecimaux), recu : "
              f"{arguments.sha!r}", file=sys.stderr)
        return 2

    try:
        if not sur_main(sha):
            print(f"Le commit {sha} n'est pas sur main de {DEPOT} : refusé", file=sys.stderr)
            return 1
    except (OSError, ValueError) as exc:
        print(f"Ascendance non verifiee : {exc}", file=sys.stderr)
        return 1
    donnees = telecharger(sha)
    if arguments.expect is not None:
        attendu = arguments.expect.strip().lower()
        if not re.fullmatch(r"[0-9a-f]{64}", attendu):
            print("--expect attend une empreinte sha256 de 64 caracteres hexadecimaux "
                  "(la chaine vide ne vaut pas absence de controle)", file=sys.stderr)
            return 2
        reelle = empreinte(donnees)
        if reelle != attendu:
            print(f"Empreinte inattendue pour {sha} :\n  revue : {attendu}\n  recue : {reelle}",
                  file=sys.stderr)
            return 1
    enregistrer(sha, donnees)
    print(f"OK: {len(donnees)} octets recuperes au commit {sha} "
          f"-> {FICHIER.relative_to(RACINE)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

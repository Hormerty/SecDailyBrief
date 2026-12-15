"""Pose le tag d'une version avec la confirmation de relecture dans son annotation.

Le workflow `release` refuse un tag sans annotation valide ; ce script est le chemin normal
pour le poser, parce qu'il vérifie avant d'écrire. Il ne remplace pas la relecture : il
enregistre le verdict, l'arbre relu et le commit relu, et refuse tout ce qui ne correspond pas
à `main`.

    python tools/etiqueter.py v1.7.11 --arbre <sha> --relu-sur <sha> --relecteur "agent" --verdict aller

L'arbre est celui que la relecture a lu (`git rev-parse <commit>^{tree}`) ; le commit relu est
la tête de la branche relue, qui doit rester un ancêtre du commit tagué.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent


def _git(*arguments: str, verifier_sortie: bool = True) -> subprocess.CompletedProcess:
    resultat = subprocess.run(["git", "-C", str(RACINE), *arguments], capture_output=True,
                              text=True, check=False)
    if verifier_sortie and resultat.returncode != 0:
        raise SystemExit(f"git {' '.join(arguments)} a échoué : {resultat.stderr.strip()}")
    return resultat


def _version() -> str:
    texte = (RACINE / "src" / "secdailybrief" / "__init__.py").read_text(encoding="utf-8")
    for ligne in texte.splitlines():
        if ligne.startswith("__version__"):
            return ligne.split('"')[1]
    raise SystemExit("version introuvable dans src/secdailybrief/__init__.py")


def controler(tag: str, arbre: str, relu_sur: str) -> str:
    """Les problèmes qui empêchent de poser le tag ; liste vide = on peut taguer."""
    soucis: list[str] = []
    if not tag.startswith("v") or tag[1:] != _version():
        soucis.append(f"le tag {tag} ne correspond pas à la version {_version()}")

    if _git("status", "--porcelain").stdout.strip():
        soucis.append("l'arbre de travail n'est pas propre")
    if _git("rev-parse", "--abbrev-ref", "HEAD").stdout.strip() != "main":
        soucis.append("on ne pose un tag que depuis main")

    _git("fetch", "--quiet", "origin", "main")
    tete = _git("rev-parse", "HEAD").stdout.strip()
    distante = _git("rev-parse", "origin/main").stdout.strip()
    if tete != distante:
        soucis.append("main local et origin/main diffèrent : pousser ou tirer d'abord")

    arbre_tete = _git("rev-parse", f"{tete}^{{tree}}").stdout.strip()
    if arbre != arbre_tete:
        soucis.append("l'arbre donné n'est pas celui de HEAD : la relecture ne couvre pas ce commit")

    if _git("cat-file", "-e", f"{relu_sur}^{{commit}}", verifier_sortie=False).returncode != 0:
        soucis.append(f"le commit relu {relu_sur} est inconnu du dépôt")
    elif _git("merge-base", "--is-ancestor", relu_sur, tete,
              verifier_sortie=False).returncode != 0:
        soucis.append(f"le commit relu {relu_sur} n'est pas un ancêtre de HEAD")
    elif _git("rev-parse", f"{relu_sur}^{{tree}}").stdout.strip() != arbre:
        # Une fusion qui resout un conflit change l'arbre : le commit relu doit porter l'arbre
        # relu, sinon le tag certifie un arbre que personne n'a lu.
        soucis.append(f"l'arbre du commit relu ({relu_sur[:9]}) n'est pas l'arbre relu")
    if _git("tag", "-l", tag).stdout.strip():
        soucis.append(f"le tag {tag} existe déjà")
    return soucis


def annotation(tag: str, arbre: str, relu_sur: str, relecteur: str, verdict: str,
               relu_le: str | None = None) -> str:
    # Par defaut, l'heure du tag : le controle « la relecture suit le commit » ne mesure alors
    # que le temps du tag. Passer --relu-le avec l'heure reelle de la relecture rend le champ
    # verifiable ; il doit rester posterieur au commit relu.
    if relu_le:
        try:
            moment = datetime.fromisoformat(relu_le.replace("Z", "+00:00"))
        except ValueError as exc:
            raise SystemExit(f"--relu-le illisible : {relu_le!r} ({exc})") from exc
        if moment.tzinfo is None:
            raise SystemExit("--relu-le doit porter un fuseau, par exemple 2026-12-01T10:45:13Z")
        horodatage = moment.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    else:
        horodatage = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return "\n".join([
        f"SecDailyBrief {tag[1:]}",
        "",
        f"revue: {verdict}",
        f"arbre: {arbre}",
        f"relu_le: {horodatage}",
        f"relu_sur: {relu_sur}",
        f"relu_par: {relecteur}",
    ])


def main(argv: list[str] | None = None) -> int:
    analyseur = argparse.ArgumentParser(description="Pose le tag d'une version relue.")
    analyseur.add_argument("tag", help="tag de version, par exemple v1.7.11")
    analyseur.add_argument("--arbre", required=True, help="arbre git relu")
    analyseur.add_argument("--relu-sur", required=True, help="commit relu (tête de la branche)")
    analyseur.add_argument("--relecteur", required=True, help="qui a rendu le verdict")
    analyseur.add_argument("--verdict", required=True, choices=("aller", "go"),
                           help="le verdict rendu ; « bloquant » ne se tague pas")
    analyseur.add_argument("--relu-le", default=None,
                           help="heure reelle de la relecture (ISO 8601 avec fuseau) ; "
                                "par defaut, l'heure du tag")
    arguments = analyseur.parse_args(argv)

    soucis = controler(arguments.tag, arguments.arbre, arguments.relu_sur)
    if soucis:
        print(f"Tag refusé pour {arguments.tag} :")
        for souci in soucis:
            print("  -", souci)
        return 1

    message = annotation(arguments.tag, arguments.arbre, arguments.relu_sur,
                         arguments.relecteur, arguments.verdict, arguments.relu_le)
    _git("tag", "-a", arguments.tag, "-m", message)
    controle = subprocess.run([sys.executable, str(RACINE / "tools" / "verifier_revue.py"),
                               "--tag", arguments.tag, "--depot", str(RACINE)], check=False)
    if controle.returncode != 0:
        _git("tag", "-d", arguments.tag)
        print("Le contrôle après écriture a échoué : le tag a été retiré.")
        return 1

    print(f"Tag {arguments.tag} posé, relecture enregistrée sur l'arbre {arguments.arbre[:9]}.")
    print(f"  git push origin {arguments.tag}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

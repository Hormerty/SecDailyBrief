"""Verifie le rapport `--doctor --json` d'une archive de publication.

Usage :
    python tools/verifier_archive.py <rapport.json> [portable|fixe]

Trois exigences, dans cet ordre :
  1. le rapport est un JSON lisible avec la liste `verifications` ;
  2. `Moteur` et `Moteur importable` sont `ok` — l'empreinte seule ne suffit pas : une archive
     dont une dependance manque passe la verification d'empreinte et echoue a l'import, c'est le
     defaut livre en 1.8.30 ;
  3. quand l'archive annonce le mode portable, le dossier de donnees le dit.

Le code de sortie du docteur n'est pas lu : sans configuration il vaut 1, et il vaudrait aussi 1
pour une panne reseau. Ce sont les deux lignes du moteur qui decident.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

MOTEUR = ("Moteur", "Moteur importable")


def verifier(rapport: dict, mode: str = "fixe") -> list[str]:
    """Les reproches faits au rapport, vide quand il est conforme."""
    if not isinstance(rapport, dict):
        return ["rapport qui n'est pas un objet JSON"]
    verifications = rapport.get("verifications")
    if not isinstance(verifications, list):
        return ["rapport sans liste de verifications"]
    statuts = {}
    for verification in verifications:
        if isinstance(verification, dict):
            statuts[verification.get("nom")] = verification.get("statut")
    reproches = [f"{nom} : {statuts.get(nom)!r}, attendu 'ok'" for nom in MOTEUR
                 if statuts.get(nom) != "ok"]
    if mode == "portable":
        detail = next((v.get("detail") for v in verifications
                       if isinstance(v, dict) and v.get("nom") == "Dossier de donnees"), "")
        if "(portable)" not in str(detail):
            reproches.append("archive annoncee portable, dossier de donnees non portable")
    return reproches


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print(__doc__)
        return 2
    chemin = Path(argv[1])
    mode = argv[2] if len(argv) > 2 else "fixe"
    try:
        # `utf-8-sig` : sous Windows, le fichier est ecrit par PowerShell, qui pose un BOM.
        rapport = json.loads(chemin.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as exc:
        print(f"rapport illisible : {exc}", file=sys.stderr)
        return 2
    reproches = verifier(rapport, mode)
    if reproches:
        for reproche in reproches:
            print(f"ECHEC : {reproche}", file=sys.stderr)
        return 1
    print(f"archive conforme ({mode}) : moteur verifie et importable")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))

"""Monte la version d'un cran, partout où elle est écrite.

Trois fichiers portent la version — le paquet, les propriétés Windows du fichier .exe, et
`pyproject.toml` — plus les titres des deux README d'archive. Cinq endroits, donc cinq
occasions de se tromper : la 1.2.0 est partie avec un README qui annonçait 1.1.0.

La règle de numérotation est celle du propriétaire du dépôt, et elle a changé le 28 novembre
2026 : **seul le dernier chiffre monte**, quelle que soit l'importance du changement. 1.2.1
devient 1.2.2, une nouvelle fonctionnalité comprise, et ainsi de suite jusqu'à nouvelle
instruction.

Usage :
    python tools/bump_version.py patch        # 1.4.0 -> 1.4.1
    python tools/bump_version.py patch --dry-run

Les anciens crans `minor` et `major` existent encore en argument pour qu'un appel se trompe
avec un message qui explique la règle, pas avec une erreur d'argparse : ils sont refusés.
"""
from __future__ import annotations

import argparse
import re
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
INIT = RACINE / "src" / "secdailybrief" / "__init__.py"
PYPROJECT = RACINE / "pyproject.toml"
VERSION_TXT = RACINE / "build" / "version.txt"
README_TXT = RACINE / "build" / "README.txt"
README_LINUX = RACINE / "build" / "README-linux.txt"


def version_actuelle() -> str:
    texte = INIT.read_text(encoding="utf-8")
    trouve = re.search(r'__version__ = "([^"]+)"', texte)
    if not trouve:
        raise SystemExit("version introuvable dans src/secdailybrief/__init__.py")
    return trouve.group(1)


def suivante(version: str) -> str:
    """La version suivante : seul le dernier chiffre monte.

    La règle ne dépend pas de l'importance du changement : 1.7.9 devient 1.7.10, une
    nouvelle fonctionnalité comprise. Les crans mineur et majeur ont existé ; ils sont
    refusés depuis le 28 novembre 2026, voir main().
    """
    majeur, mineur, correctif = (int(partie) for partie in version.split("."))
    return f"{majeur}.{mineur}.{correctif + 1}"


def _remplacer(chemin: Path, motif: str, remplacement: str, texte: str) -> str:
    # re.MULTILINE : sans lui, un motif ancré par ^ ne trouve que le début du fichier, et
    # « ^version = … » manquait la ligne au milieu de pyproject.toml.
    nouveau, compte = re.subn(motif, remplacement, texte, flags=re.MULTILINE)
    if compte != 1:
        # Deux correspondances signifient deux versions dans un fichier : en remplacer une
        # seule laisserait l'autre en place, et le build partirait avec deux vérités.
        raise SystemExit(
            f"{chemin.relative_to(RACINE)} : une correspondance attendue pour {motif!r}, "
            f"{compte} trouvée(s)")
    return nouveau


def appliquer(nouvelle: str, essai: bool = False) -> list[str]:
    """Écrit la version partout ; renvoie la liste des fichiers touchés."""
    ancienne = version_actuelle()
    majeur, mineur, correctif = nouvelle.split(".")
    modifs: list[str] = []

    init = INIT.read_text(encoding="utf-8")
    init = _remplacer(INIT, r'__version__ = "[^"]+"', f'__version__ = "{nouvelle}"', init)
    modifs.append(str(INIT.relative_to(RACINE)))

    projet = PYPROJECT.read_text(encoding="utf-8")
    projet = _remplacer(PYPROJECT, r'^version = "[^"]+"', f'version = "{nouvelle}"',
                        projet, )
    modifs.append(str(PYPROJECT.relative_to(RACINE)))

    ressources = VERSION_TXT.read_text(encoding="utf-8")
    tuple_version = f"({majeur}, {mineur}, {correctif}, 0)"
    ressources = _remplacer(VERSION_TXT, r"filevers=\([^)]+\)", f"filevers={tuple_version}",
                            ressources)
    ressources = _remplacer(VERSION_TXT, r"prodvers=\([^)]+\)", f"prodvers={tuple_version}",
                            ressources)
    ressources = _remplacer(VERSION_TXT, r"StringStruct\('FileVersion', '[^']+'\)",
                            f"StringStruct('FileVersion', '{nouvelle}.0')", ressources)
    ressources = _remplacer(VERSION_TXT, r"StringStruct\('ProductVersion', '[^']+'\)",
                            f"StringStruct('ProductVersion', '{nouvelle}.0')", ressources)
    modifs.append(str(VERSION_TXT.relative_to(RACINE)))

    # Les README des archives annoncent la version dans leur titre, souligné par des « = » de
    # la même longueur : les deux lignes doivent suivre ensemble, dans les deux archives.
    titre = f"SecDailyBrief {nouvelle}"
    readmes: dict[Path, str] = {}
    for modele in (README_TXT, README_LINUX):
        brut = modele.read_text(encoding="utf-8")
        readmes[modele] = _remplacer(modele, r"SecDailyBrief \d+\.\d+\.\d+\n=+",
                                     f"{titre}\n{'=' * len(titre)}", brut)
        modifs.append(str(modele.relative_to(RACINE)))

    if not essai:
        for chemin, contenu in ((INIT, init), (PYPROJECT, projet),
                                (VERSION_TXT, ressources), *readmes.items()):
            chemin.write_text(contenu, encoding="utf-8")
    print(f"{ancienne} -> {nouvelle}" + (" (essai, rien écrit)" if essai else ""))
    return modifs


def verifier() -> list[str]:
    """Écarts entre les cinq emplacements de version, sans rien écrire.

    Les deux builds ne comparaient qu'une partie des emplacements — Linux le paquet et
    pyproject, Windows trois champs — et un README pouvait annoncer une autre version que
    le paquet. Ce contrôle lit les cinq et ne pardonne aucun écart.
    """
    attendue = version_actuelle()
    soucis: list[str] = []
    trouve = re.findall(r'^version = "([^"]+)"',
                        PYPROJECT.read_text(encoding="utf-8"), flags=re.MULTILINE)
    if trouve != [attendue]:
        soucis.append(f"pyproject.toml : {trouve} au lieu de ['{attendue}']")
    ressources = VERSION_TXT.read_text(encoding="utf-8")
    tuple_attendue = ", ".join(attendue.split(".")) + ", 0"
    for etiquette, motif, attendu in (
            ("filevers", r"filevers=\(([^)]+)\)", tuple_attendue),
            ("prodvers", r"prodvers=\(([^)]+)\)", tuple_attendue),
            ("FileVersion", r"StringStruct\('FileVersion', '([^']+)'\)", attendue + ".0"),
            ("ProductVersion", r"StringStruct\('ProductVersion', '([^']+)'\)", attendue + ".0")):
        trouve = re.findall(motif, ressources)
        if len(trouve) != 1:
            soucis.append(f"build/version.txt : {etiquette} trouvé {len(trouve)} fois")
        elif trouve[0].replace(" ", "") != attendu.replace(" ", ""):
            soucis.append(
                f"build/version.txt : {etiquette} = {trouve[0]!r} au lieu de {attendu!r}")
    titre = f"SecDailyBrief {attendue}"
    for modele in (README_TXT, README_LINUX):
        lignes = modele.read_text(encoding="utf-8").splitlines()
        if len(lignes) < 2 or lignes[0] != titre or lignes[1] != "=" * len(titre):
            soucis.append(
                f"{modele.relative_to(RACINE)} : titre {lignes[0] if lignes else '?'!r}")
    return soucis


def main() -> int:
    analyseur = argparse.ArgumentParser(description="Monte la version du projet.")
    analyseur.add_argument("cran", nargs="?", choices=("patch", "minor", "major"),
                           help="seul « patch » est accepte : le dernier chiffre seul monte")
    analyseur.add_argument("--dry-run", action="store_true", help="afficher sans écrire")
    analyseur.add_argument("--check", action="store_true",
                           help="verifier les cinq emplacements, sans ecrire")
    arguments = analyseur.parse_args()

    if arguments.check:
        soucis = verifier()
        for souci in soucis:
            print(f"  - {souci}")
        if soucis:
            print(f"{len(soucis)} ecart(s) de version")
            return 1
        print(f"versions coherentes : {version_actuelle()} aux cinq emplacements")
        return 0

    # Refus explicite plutot qu'une erreur d'argparse : un appel a « minor » doit apprendre la
    # regle, pas seulement echouer. C'est celle du proprietaire du depot, fixee le
    # 28 novembre 2026, et elle tient jusqu'a nouvelle instruction.
    if arguments.cran != "patch":
        raise SystemExit(
            "Refusé : depuis le 28 novembre 2026, seul le dernier chiffre monte "
            "(1.2.1 -> 1.2.2), même pour une mise à jour importante. Utilisez « patch »."
        )

    nouvelle = suivante(version_actuelle())
    for chemin in appliquer(nouvelle, essai=arguments.dry_run):
        print(f"  {chemin}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

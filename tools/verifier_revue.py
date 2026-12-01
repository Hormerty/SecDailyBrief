"""Vérifie qu'une version a été relue avant d'être publiée.

Le tag annoté porte la confirmation : une ligne `revue: aller`, l'arbre git relu, la date de
la relecture et le nom du relecteur. Le workflow `release` appelle ce script avant toute
construction ; sans annotation valide, aucune archive n'est construite et rien n'est publié,
même si le tag a été poussé à la main.

Le contrôle porte sur l'**arbre**, pas sur le SHA : une fusion crée un nouveau commit mais
garde l'arbre relu, et toute modification, même d'un octet, l'altère. La relecture doit être
postérieure au commit qu'elle nomme (`relu_sur`), et ce commit doit porter l'arbre déclaré :
une fusion qui résout un conflit change l'arbre et invalide donc la confirmation.

    python tools/verifier_revue.py --tag v1.7.11
    python tools/verifier_revue.py --tag v1.7.11 --depot .
"""

from __future__ import annotations

import argparse
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path

CHAMPS = ("revue", "arbre", "relu_le", "relu_sur", "relu_par")
VERDICTS = ("aller", "go")


def lire_annotation(texte: str) -> dict[str, str]:
    """Champs `clé: valeur` de l'annotation du tag ; la première occurrence gagne."""
    champs: dict[str, str] = {}
    for ligne in texte.splitlines():
        cle, _, valeur = ligne.partition(":")
        cle = cle.strip().lower()
        if cle in CHAMPS and cle not in champs:
            champs[cle] = valeur.strip()
    return champs


def problemes(annotation: str, arbre: str, date_relu: datetime,
              maintenant: datetime | None = None) -> list[str]:
    """Ce qui empêche de publier ce tag ; liste vide = la relecture est valide.

    `date_relu` est la date du commit **relu** (`relu_sur`) : la relecture doit lui être
    postérieure. Comparer à la date du commit tagué rendait `--relu-le` inutilisable, puisque
    la fusion est créée après la relecture, par construction.
    """
    champs = lire_annotation(annotation)
    manquants = [cle for cle in CHAMPS if not champs.get(cle)]
    if manquants:
        return ["annotation sans " + ", ".join(f"« {cle} »" for cle in manquants)]

    soucis: list[str] = []
    if champs["revue"].lower() not in VERDICTS:
        soucis.append(f"relecture non confirmée : {champs['revue']!r}")
    if champs["arbre"] != arbre:
        soucis.append("l'arbre relu n'est pas celui du tag")
    try:
        relu = datetime.fromisoformat(champs["relu_le"].replace("Z", "+00:00"))
    except ValueError:
        return soucis + [f"date de relecture illisible : {champs['relu_le']!r}"]
    if relu.tzinfo is None:
        relu = relu.replace(tzinfo=timezone.utc)
    if relu <= date_relu:
        soucis.append("la relecture précède le commit relu : elle ne l'a pas vu")
    maintenant = maintenant or datetime.now(timezone.utc)
    if relu > maintenant + timedelta(minutes=5):
        # Une date dans le futur passerait le contrôle « relu après le commit » sans avoir eu
        # lieu : c'est le trou le plus simple à exploiter par accident (horloge fausse).
        soucis.append("date de relecture dans le futur")
    return soucis


def _git(depot: Path, *arguments: str) -> str:
    resultat = subprocess.run(["git", "-C", str(depot), *arguments], capture_output=True,
                              text=True, check=False)
    if resultat.returncode != 0:
        raise SystemExit(f"git {' '.join(arguments)} a échoué : {resultat.stderr.strip()}")
    return resultat.stdout.strip()


def verifier(tag: str, depot: Path = Path(".")) -> list[str]:
    """Les problèmes du tag ; liste vide = publication autorisée."""
    if not tag.startswith("v"):
        return [f"tag inattendu : {tag!r} (attendu vX.Y.Z)"]
    if subprocess.run(["git", "-C", str(depot), "rev-parse", "--verify", "--quiet", tag],
                      capture_output=True, check=False).returncode != 0:
        return [f"tag {tag} introuvable dans ce dépôt"]
    # Un tag léger ne porte aucune annotation : c'est le cas d'un `git tag vX` sans `-a`, et
    # celui d'une copie qui n'a récupéré que le commit. Le workflow récupère explicitement
    # l'objet du tag avant d'appeler ce script ; s'il manque ici, il n'y a rien à lire.
    if _git(depot, "cat-file", "-t", tag) != "tag":
        return [f"tag {tag} léger : aucune annotation de relecture"]
    commit = _git(depot, "rev-parse", f"{tag}^{{}}")
    arbre = _git(depot, "rev-parse", f"{commit}^{{tree}}")
    date_commit = datetime.fromisoformat(_git(depot, "show", "-s", "--format=%cI", commit))
    annotation = _git(depot, "tag", "-l", "--format=%(contents)", tag)
    if not annotation:
        return ["tag sans annotation : aucune relecture enregistrée"]

    # La date de reference est celle du commit relu, pas celle du commit tagué : la fusion est
    # creee apres la relecture, par construction, et le controle « la relecture suit le commit »
    # la refusait donc toujours. Ce que la relecture couvre est l'arbre, et l'arbre du commit
    # relu doit etre celui que le tag declare — une fusion qui resout un conflit en change
    # l'arbre, et certifierait alors un arbre que personne n'a lu.
    date_relu = date_commit
    champs = lire_annotation(annotation)
    arbre_relu_sur = None
    relu_sur = champs.get("relu_sur", "")
    if relu_sur and subprocess.run(
            ["git", "-C", str(depot), "cat-file", "-e", f"{relu_sur}^{{commit}}"],
            capture_output=True, check=False).returncode == 0:
        arbre_relu_sur = _git(depot, "rev-parse", f"{relu_sur}^{{tree}}")
        date_relu = datetime.fromisoformat(
            _git(depot, "show", "-s", "--format=%cI", f"{relu_sur}^{{commit}}"))

    soucis = problemes(annotation, arbre, date_relu)
    if not all(champs.get(cle) for cle in CHAMPS):
        return soucis
    if arbre_relu_sur is not None and arbre_relu_sur != champs["arbre"]:
        soucis.append("l'arbre du commit relu n'est pas l'arbre relu : "
                      "la fusion a change ce que la relecture a vu")

    # Le commit relu doit appartenir à l'histoire du tag : une fusion le garde comme ancêtre,
    # un commit réécrit après la relecture ne trompe donc pas ce contrôle.
    verifie = subprocess.run(["git", "-C", str(depot), "merge-base", "--is-ancestor",
                              relu_sur, commit], capture_output=True, text=True, check=False)
    if verifie.returncode != 0:
        soucis.append(f"le commit relu ({relu_sur[:9]}) n'est pas dans l'histoire du tag")

    # Le tag doit désigner un commit de main : un tag posé sur une branche latérale ne doit pas
    # pouvoir publier. `origin/main` doit exister (le workflow fait un fetch explicite).
    if subprocess.run(["git", "-C", str(depot), "rev-parse", "--verify", "--quiet",
                       "origin/main"], capture_output=True, check=False).returncode != 0:
        soucis.append("origin/main introuvable : impossible de vérifier que le tag est sur main")
    elif subprocess.run(["git", "-C", str(depot), "merge-base", "--is-ancestor", commit,
                         "origin/main"], capture_output=True, check=False).returncode != 0:
        soucis.append("le tag n'est pas sur main")
    return soucis


def main(argv: list[str] | None = None) -> int:
    analyseur = argparse.ArgumentParser(description="Vérifie la relecture d'un tag de version.")
    analyseur.add_argument("--tag", required=True, help="tag de version, par exemple v1.7.11")
    analyseur.add_argument("--depot", default=".", help="dépôt git à contrôler")
    arguments = analyseur.parse_args(argv)

    soucis = verifier(arguments.tag, Path(arguments.depot))
    if soucis:
        print(f"Publication refusée pour {arguments.tag} :")
        for souci in soucis:
            print("  -", souci)
        return 1
    print(f"Relecture confirmée pour {arguments.tag}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

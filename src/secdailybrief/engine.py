"""Accès au moteur embarqué, chargé depuis les octets vérifiés, une seule fois.

Depuis 1.8.45, importer `veille.py` ne lit plus la configuration : le périmètre est appliqué
par `charger_perimetre()` au démarrage du run, depuis la constante `CONFIG_FILE` posée ici
**avant** l'exécution. L'import ne peut donc plus mourir sur un fichier de périmètre, et le
module n'est chargé que lorsqu'on a réellement besoin de ses valeurs par défaut.

Le fichier est lu **une fois** : ces octets servent au contrôle d'empreinte et à
l'exécution. Lire, vérifier, puis laisser `import veille` relire le fichier ouvrait une
fenêtre entre le contrôle et l'exécution - le lanceur faisait exactement cela.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys
import types
from pathlib import Path

from . import config as configuration
from . import paths

_module = None


def dossier() -> Path:
    """Où vit veille.py : à côté du programme en développement, dans le bundle une fois figé."""
    bundle = getattr(sys, "_MEIPASS", None)
    if bundle:
        return Path(bundle) / "vendor"
    return paths.dossier_executable() / "vendor"


def verrou() -> dict:
    """Le contenu validé de `engine.json` ; RuntimeError s'il est absent ou mal formé.

    Un seul validateur pour le lanceur, le diagnostic et le chargeur : le doctor avait sa
    propre copie, plus stricte, et `verifier()` faisait `.get()` sur une liste quand le
    fichier avait été remplacé par un tableau JSON.
    """
    fichier = dossier() / "engine.json"
    if not fichier.is_file():
        raise RuntimeError("engine.json introuvable")
    try:
        # `utf-8-sig` comme tout le reste du dépôt : un verrou réenregistré par le Bloc-notes
        # porte un BOM, et c'est le fichier dont l'absence bloque le démarrage.
        donnees = json.loads(fichier.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as exc:
        # `ValueError` couvre le JSON invalide et les octets non UTF-8 : sans lui, un verrou
        # binaire faisait remonter `UnicodeDecodeError` jusqu'à la fenêtre « À propos », qui
        # n'attrape que `RuntimeError`.
        raise RuntimeError(f"verrou illisible : {exc}") from exc
    if not isinstance(donnees, dict):
        raise RuntimeError(
            f"verrou engine.json : objet attendu, {type(donnees).__name__} trouvé")
    manquants = [cle for cle in ("sha256", "commit", "octets") if cle not in donnees]
    if manquants:
        raise RuntimeError(f"verrou engine.json : {', '.join(manquants)} manquant(s)")
    if not isinstance(donnees["sha256"], str) or not re.fullmatch(
            r"[0-9a-f]{64}", donnees["sha256"]):
        raise RuntimeError("verrou engine.json : sha256 invalide")
    # Un commit abrégé, vide ou inventé ne peut pas être retéléchargé : il ne prouve rien.
    # Le contrôle de forme vaut pour le lanceur, le diagnostic et le chargeur.
    if not isinstance(donnees["commit"], str) or not re.fullmatch(
            r"[0-9a-f]{40}", donnees["commit"]):
        raise RuntimeError("verrou engine.json : commit epingle invalide")
    if not isinstance(donnees["octets"], int) or donnees["octets"] <= 0:
        raise RuntimeError("verrou engine.json : octets invalide")
    return donnees


def module(dossier_donnees: Path | None = None):
    """Le module `veille`, exécuté depuis les octets vérifiés, au premier appel."""
    global _module
    if _module is not None:
        return _module
    # Dans un binaire fige, le PYZ embarque une copie compilee du moteur : un `import veille`
    # prealable executerait des octets que l'empreinte ne couvre pas. Ce chemin ne doit pas
    # exister ; s'il apparait, mieux vaut refuser que verifier pour rien.
    if getattr(sys, "frozen", False) and sys.modules.get("veille") is not None:
        raise RuntimeError("module veille deja importe hors du chargeur verifie")
    fichier = dossier() / "veille.py"
    if not fichier.is_file():
        raise RuntimeError("veille.py introuvable")
    attendu = verrou()
    try:
        source = fichier.read_bytes()
    except OSError as exc:
        raise RuntimeError(f"veille.py illisible : {exc}") from exc
    if hashlib.sha256(source).hexdigest() != attendu["sha256"]:
        raise RuntimeError(f"empreinte différente du verrou ({attendu.get('commit', '?')})")
    # Le moteur lit `CONFIG_FILE` au moment de son exécution et garde la valeur dans une
    # constante : la variable d'environnement peut donc être rendue à son état précédent dès
    # que `exec` a rendu la main. La laisser derrière soi faisait hériter le chemin d'un
    # appel au suivant, sans que rien ne le dise.
    precedent_config = os.environ.get("CONFIG_FILE")
    if dossier_donnees is not None:
        os.environ["CONFIG_FILE"] = str(configuration.chemin_perimetre(dossier_donnees))
    moteur = types.ModuleType("veille")
    moteur.__file__ = str(fichier)
    precedent = sys.modules.get("veille")
    sys.modules["veille"] = moteur
    try:
        exec(compile(source, str(fichier), "exec"), moteur.__dict__)
    except BaseException:
        # Restaurer ce qui etait la, pas retirer a l'aveugle : le module precedent peut
        # appartenir a un test ou a un autre chargeur.
        if precedent is None:
            sys.modules.pop("veille", None)
        else:
            sys.modules["veille"] = precedent
        raise
    finally:
        if dossier_donnees is not None:
            if precedent_config is None:
                os.environ.pop("CONFIG_FILE", None)
            else:
                os.environ["CONFIG_FILE"] = precedent_config
    _module = moteur
    return _module


def verifier() -> str | None:
    """None si veille.py correspond au verrou, sinon la raison de la divergence."""
    try:
        attendu = verrou()
    except RuntimeError as exc:
        return str(exc)
    fichier = dossier() / "veille.py"
    if not fichier.is_file():
        return "veille.py introuvable"
    try:
        reel = hashlib.sha256(fichier.read_bytes()).hexdigest()
    except OSError as exc:
        return f"veille.py illisible : {exc}"
    if reel != attendu["sha256"]:
        return f"empreinte différente du verrou ({attendu.get('commit', '?')})"
    try:
        taille = fichier.stat().st_size
    except OSError as exc:
        return f"veille.py illisible : {exc}"
    if taille != attendu["octets"]:
        # Une empreinte juste et une taille fausse ne peuvent venir que d'un verrou
        # incohérent : le diagnostic affichait la taille annoncée, jamais lue.
        return (f"taille différente du verrou ({taille} au lieu de {attendu['octets']})")
    return None


def stack_par_defaut(dossier_donnees: Path | None = None) -> dict[str, list[str]]:
    """La stack livrée avec le moteur - celle de l'auteur, proposée comme exemple."""
    return {nom: list(mots) for nom, mots in module(dossier_donnees).STACK_PRODUCTS.items()}

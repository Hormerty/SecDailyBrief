"""Point d'entrée : interface graphique, exécution, ou moteur embarqué.

Trois modes, et une règle : **le mode par défaut ouvre l'interface**. Une tâche planifiée
appelle `--run`, l'aperçu `--preview`, et le mode `--moteur` n'existe que pour
l'exécutable figé, qui n'a pas d'interpréteur Python séparé à relancer.
"""
from __future__ import annotations

import argparse
import json
import logging
import os
import sys
from . import config as configuration
from . import engine, logging_setup, paths, runner, secrets


_CLES_SECRETES = ("EMAIL_PASSWORD", "WEBHOOKS", "NVD_API_KEY",
                  "RANSOMWARE_API_KEY", "GITHUB_TOKEN")


def _recevoir_secrets() -> None:
    """Lit les secrets JSON sur l'entrée standard ; ignore un terminal ou un tube muet.

    Le parent les écrit sur le tube plutôt que dans l'environnement : celui-ci est lisible par
    un autre processus du même compte (`/proc/<pid>/environ`) et part dans un vidage mémoire.
    Seules les cinq clés attendues sont posées : un tube non fiable ne doit pas pouvoir
    réécrire `CONFIG_FILE` ou l'ancre TLS.
    """
    entree = sys.stdin
    if entree is not None:
        try:
            if entree.isatty():
                return
        except (AttributeError, OSError, ValueError):
            return
    flux = getattr(entree, "buffer", None)
    if flux is None:
        # Binaire fenêtré : `sys.stdin` peut être None alors que le descripteur 0 est le tube.
        # Un descripteur 0 resté terminal ne doit pas être lu : on y bloquerait.
        try:
            if os.isatty(0):
                return
            flux = os.fdopen(0, "rb", closefd=False)
        except (OSError, ValueError):
            return
    try:
        brut = flux.read(64 * 1024)       # les cinq secrets tiennent largement dedans
    except (OSError, ValueError):
        return
    if not brut:
        return
    try:
        donnees = json.loads(brut)
    except ValueError:
        return
    if not isinstance(donnees, dict):
        return
    for cle, valeur in donnees.items():
        if cle in _CLES_SECRETES and isinstance(valeur, str):
            os.environ[cle] = valeur


def executer_moteur(mode: str = "rapport") -> int:
    """Exécute le moteur dans le processus courant (chemin de l'exécutable figé).

    Le moteur aiguille lui-même entre le rapport et l'alerte dans son bloc `__main__`, que
    l'exécutable figé ne traverse pas : c'est donc à nous de choisir la fonction. L'oublier
    faisait envoyer un rapport complet à chaque passage d'alerte — constaté le 26 novembre.

    Toute exception est journalisée et transformée en code de sortie : sans ça, une erreur
    du moteur fait apparaître la boîte « Unhandled exception in script » de PyInstaller, qui
    ne dit rien d'utile à l'utilisateur et ferme l'application.

    Ce processus n'ouvre **pas** le journal de l'application : dans le binaire figé, le parent
    tient déjà `journal.log` avec un `RotatingFileHandler`, et deux gestionnaires sur le même
    fichier faisaient échouer la rotation — la ligne était perdue (M-8). Le parent draine
    notre sortie et la journalise, ligne par ligne.
    """
    try:
        module = engine.module()
        # Le moteur expose ses vérifications dans son bloc `__main__` : `--check-feeds` et
        # `--check-links` n'y sont traités que là. En appelant ses fonctions directement, c'est
        # à nous de faire le tri — sinon les boutons « Sources » et « Liens » du panneau
        # tombaient sur « unrecognized arguments ».
        if mode == "sources":
            return module.check_feeds()
        if mode == "liens":
            return module.check_links()
        if mode == "alerte":
            return module.main_alert()
        if mode == "preview":
            # `--moteur` appelle main() directement : sans ce contexte, l'aperçu écrirait
            # dans le vrai stats.db au lieu de la copie jetable.
            with module._preview_state():
                return module.main()
        return module.main()
    except Exception as exc:      # noqa: BLE001 - on rapporte, on ne laisse pas mourir
        logging.getLogger(__name__).exception("Echec du moteur : %s", exc)
        return 1


def _executer(mode: str, origine: str = "ligne de commande") -> int:
    dossier = paths.s_assurer_dossier()
    journal = logging_setup.journaliser(paths.chemin_journal())
    try:
        reglages = configuration.charger(dossier)
    except ValueError as exc:
        journal.error("Reglages illisibles : %s", exc)
        return 2

    problemes = configuration.valider(reglages)
    if problemes:
        journal.error("Configuration incomplete : %s", ", ".join(problemes))
        return 2

    jetons = secrets.charger_jetons(paths.chemin_secret())
    mot_de_passe = jetons.get("smtp_password", "")
    # Seuls les modes qui envoient ont besoin du mot de passe, exactement comme dans l'interface :
    # « --preview » refuse de s'exécuter sans lui alors que le bouton « Voir un aperçu » s'en
    # passe. La règle vit dans runner.exige_mot_de_passe, une seule fois.
    if not mot_de_passe and runner.exige_mot_de_passe(mode):
        journal.error("Aucun mot de passe enregistre : ouvrez l'interface et enregistrez-le.")
        return 2

    resultat = runner.executer(reglages, mot_de_passe, journal, mode=mode,
                                dossier=dossier, jetons=jetons, origine=origine)
    return 0 if resultat.statut == "ok" else 1


def _signaler(erreur: Exception) -> None:
    """Dit à l'utilisateur que l'application s'est arrêtée, sans lui montrer une trace.

    PyInstaller affiche sinon sa propre boîte « Unhandled exception in script », qui aligne
    trente lignes de frames et se termine par un chemin interne — illisible pour qui voulait
    juste lancer un rapport.
    """
    message = (
        "SecDailyBrief s'est arrete sur une erreur inattendue.\n\n"
        f"{type(erreur).__name__} : {erreur}\n\n"
        f"Le detail est dans le journal :\n{paths.chemin_journal()}"
    )
    try:
        import tkinter as tk
        import tkinter.messagebox as messagebox

        racine = tk.Tk()
        racine.withdraw()
        messagebox.showerror("SecDailyBrief", message)
        racine.destroy()
    except Exception:            # noqa: BLE001 - pas d'affichage : la console suffira
        print(message, file=sys.stderr)


def main(argv: list[str] | None = None) -> int:
    try:
        return _main(argv)
    except SystemExit:
        raise
    except Exception as exc:     # noqa: BLE001 - filet global : rien ne doit sortir en trace
        try:
            logging_setup.journaliser(paths.chemin_journal()).exception(
                "Echec inattendu : %s", exc)
        except Exception:        # noqa: BLE001 - journaliser ne doit pas masquer l'erreur
            pass
        _signaler(exc)
        return 1


def _main(argv: list[str] | None = None) -> int:
    parseur = argparse.ArgumentParser(prog="SecDailyBrief", add_help=True)
    parseur.add_argument("--run", action="store_true", help="executer la veille et envoyer")
    parseur.add_argument("--alerte", action="store_true", help="alerte immediate si faille majeure")
    parseur.add_argument("--preview", action="store_true", help="ecrire un apercu sans envoyer")
    parseur.add_argument("--moteur", action="store_true", help=argparse.SUPPRESS)
    parseur.add_argument("--doctor", action="store_true", help="diagnostic complet")
    parseur.add_argument("--json", action="store_true",
                         help="sortie JSON, avec --doctor (script, SSH, CI)")
    # Les deux vérifications du moteur, atteignables depuis le panneau. Sans ces arguments,
    # l'exécutable figé les rejetait : « unrecognized arguments ».
    # Pose par la tache planifiee : sans cela, rien ne distingue un envoi automatique
    # d un lancement manuel.
    parseur.add_argument("--planifie", action="store_true", help=argparse.SUPPRESS)
    parseur.add_argument("--check-feeds", action="store_true", help=argparse.SUPPRESS)
    parseur.add_argument("--check-links", action="store_true", help=argparse.SUPPRESS)
    arguments = parseur.parse_args(argv)

    if arguments.json and not arguments.doctor:
        # `--json` n'a de sens qu'avec le diagnostic : le rapport texte est le seul autre
        # consommateur de la sortie, et un drapeau muet se découvrirait en production.
        parseur.error("--json s'utilise avec --doctor")

    if arguments.moteur:
        _recevoir_secrets()
        if arguments.check_feeds:
            return executer_moteur("sources")
        if arguments.check_links:
            return executer_moteur("liens")
        if arguments.preview:
            return executer_moteur("preview")
        return executer_moteur("alerte" if arguments.alerte else "rapport")
    if arguments.doctor:
        from . import doctor

        return doctor.executer(en_json=arguments.json)
    if arguments.alerte:
        return _executer("alerte", "planificateur" if arguments.planifie else "ligne de commande")
    if arguments.preview:
        return _executer("preview", "planificateur" if arguments.planifie else "ligne de commande")
    if arguments.run:
        return _executer("run", "planificateur" if arguments.planifie else "ligne de commande")

    from . import app  # interface : importée seulement si on en a besoin

    return app.lancer()


if __name__ == "__main__":
    raise SystemExit(main())

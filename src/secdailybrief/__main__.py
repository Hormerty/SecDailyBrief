"""Point d'entrée : interface graphique, exécution, ou moteur embarqué.

Trois modes, et une règle : **le mode par défaut ouvre l'interface**. Une tâche planifiée
appelle `--run`, l'aperçu `--preview`, et le mode `--moteur` n'existe que pour
l'exécutable figé, qui n'a pas d'interpréteur Python séparé à relancer.

`--verifier-tube` n'est pas un mode pour l'utilisateur : il rend un code de sortie qui dit si
les six secrets sont arrivés par le tube, seul moyen d'observer depuis l'extérieur qu'un
binaire fenêtré lit son descripteur 0.
"""
from __future__ import annotations

import argparse
import json
import logging
import os
import sys
from pathlib import Path
from . import config as configuration
from . import editions, engine, logging_setup, paths, runner, secrets


_CLES_SECRETES = ("EMAIL_PASSWORD", "WEBHOOKS", "NVD_API_KEY",
                  "RANSOMWARE_API_KEY", "GITHUB_TOKEN", "VULNCHECK_API_KEY")

# Le tube n'est pas un canal general : les six secrets tiennent en quelques centaines d'octets.
# La lecture est bornee : au-dela, le JSON lu est tronque, donc invalide, et rien n'est pose.
# Le plafond borne la lecture, pas la charge - un flux plus long dont les premiers octets forment
# un document complet serait lu entierement, et c'est sans consequence : le parent n'ecrit qu'un
# document, puis ferme.
TAILLE_MAX_TUBE = 64 * 1024

# Windows refuse un couple nom+valeur au-dela de 32 767 *unites UTF-16*, et `os.environ[...]`
# leve alors `ValueError` au milieu de la boucle : le lot restait a moitie pose. La borne garde la
# marge du plus long nom (18 unites) pour que le refus soit le meme sur toutes les plateformes.
LONGUEUR_MAX_VALEUR = 32_000


def _unites_utf16(valeur: str) -> int | None:
    """La longueur que Windows mesure pour une variable d'environnement, ou None si incodable.

    Ce sont des unites UTF-16, pas des points de code : un caractere hors BMP en occupe deux, et
    compter les points de code laisserait passer une valeur au-dela de la borne. Un surrogate
    isole n'a pas d'encodage UTF-8 : Windows l'accepte, un environnement POSIX le refuse en
    levant. Rendre None le fait ecarter comme les autres valeurs refusees, sur les deux systemes.
    """
    try:
        valeur.encode("utf-8")
    except UnicodeEncodeError:
        return None
    return len(valeur.encode("utf-16-le")) // 2


def _valeur_refusee(valeur: str) -> bool:
    """Vrai quand `os.environ[...] = valeur` leverait, sur l'une ou l'autre plateforme.

    Trois causes, toutes verifiees avant la moindre affectation : une valeur plus longue que la
    borne, un octet NUL, ou un encodage impossible. Le lot entier est alors ecarte, sinon
    l'environnement resterait a moitie rempli - c'est le defaut que la 1.8.30 ferme.
    """
    unites = _unites_utf16(valeur)
    return "\x00" in valeur or unites is None or unites > LONGUEUR_MAX_VALEUR


def _recevoir_secrets() -> int:
    """Lit les secrets JSON sur l'entrée standard ; ignore un terminal ou un tube muet.

    Le parent les écrit sur le tube plutôt que dans l'environnement : celui-ci est lisible par
    un autre processus du même compte (`/proc/<pid>/environ`) et part dans un vidage mémoire.
    Seules les six clés attendues sont posées : un tube non fiable ne doit pas pouvoir
    réécrire `CONFIG_FILE` ou l'ancre TLS. Le lot est posé ensemble ou pas du tout : la charge
    est lue jusqu'à `TAILLE_MAX_TUBE`, et une valeur refusée - plus longue que
    `LONGUEUR_MAX_VALEUR`, comptée en unités UTF-16 comme Windows ; porteuse d'un octet NUL ;
    ou impossible à encoder - écarte la charge entière plutôt que de laisser l'environnement à
    moitié rempli.

    Renvoie le nombre de clés posées : zéro quand le tube n'a rien donné, et c'est ce compte
    qui distingue, pour `--verifier-tube`, un tube lu d'un environnement qui portait déjà les
    six noms.
    """
    entree = sys.stdin
    if entree is not None:
        try:
            if entree.isatty():
                return 0
        except (AttributeError, OSError, ValueError):
            return 0
    flux = getattr(entree, "buffer", None)
    if flux is None:
        # Binaire fenêtré : `sys.stdin` peut être None alors que le descripteur 0 est le tube.
        # Un descripteur 0 resté terminal ne doit pas être lu : on y bloquerait.
        try:
            if os.isatty(0):
                return 0
            flux = os.fdopen(0, "rb", closefd=False)
        except (OSError, ValueError):
            return 0
    try:
        # Un octet de plus pour distinguer « exactement le plafond » d'une troncature.
        brut = flux.read(TAILLE_MAX_TUBE + 1)
    except (OSError, ValueError):
        return 0
    if not brut:
        return 0
    if len(brut) > TAILLE_MAX_TUBE:
        logging.getLogger(__name__).warning(
            "Tube : charge plus longue que %d octets, lot ecarte", TAILLE_MAX_TUBE)
        return 0
    try:
        donnees = json.loads(brut)
    except ValueError:
        logging.getLogger(__name__).warning("Tube : charge illisible, lot ecarte")
        return 0
    if not isinstance(donnees, dict):
        return 0
    retenues = {cle: valeur for cle, valeur in donnees.items()
                if cle in _CLES_SECRETES and isinstance(valeur, str)}
    # Trois valeurs que `os.environ[...]` refuse en levant : au-dela de la borne, un octet NUL,
    # et un encodage impossible (surrogate isole). Dans les trois cas le lot entier est ecarte,
    # sinon l'environnement resterait a moitie rempli.
    # La longueur se mesure en unites UTF-16, comme Windows : un caractere hors BMP en occupe deux,
    # et la compter en points de code laisserait passer une valeur que le systeme refuse.
    refusees = [cle for cle, valeur in retenues.items() if _valeur_refusee(valeur)]
    if refusees:
        logging.getLogger(__name__).warning(
            "Tube : valeur refusee pour %s, lot ecarte", ", ".join(refusees))
        return 0
    for cle, valeur in retenues.items():
        os.environ[cle] = valeur
    return len(retenues)


def _verifier_tube() -> int:
    """Code de sortie du tube : 0 si les six clés sont arrivées, 3 sinon.

    Le binaire figé est construit en `--windowed` : `sys.stdin` y vaut `None`, et rien dans le
    programme ne dit si le tube a été lu. La CI lui passe une charge connue sur l'entrée
    standard et lit ce code ; aucune valeur ne sort, ni sur la sortie standard ni au journal.
    """
    return 0 if _recevoir_secrets() == len(_CLES_SECRETES) else 3


def _deplacer_secrets(module) -> None:
    """Retire les secrets de l'environnement du processus, apres le chargement du moteur.

    Le tube les y a poses pour que les constantes lues a l'import (`NVD_API_KEY`,
    `VULNCHECK_API_KEY`...) les voient. Une fois le module charge, ils vivent dans
    `SECRETS_RECUS`, et l'environnement ne les montre plus : c'est la duree du run - trois a
    six minutes de collecte et de parsing de flux non fiables - que l'audit du 12 decembre
    designait (S-05). Un moteur plus ancien, sans `SECRETS_RECUS`, garde l'ancien chemin.
    """
    recus = getattr(module, "SECRETS_RECUS", None)
    if recus is None:
        return
    for cle in _CLES_SECRETES:
        valeur = os.environ.pop(cle, None)
        if valeur:
            recus[cle] = valeur


def executer_moteur(mode: str = "rapport") -> int:
    """Exécute le moteur dans le processus courant (chemin de l'exécutable figé).

    Le moteur aiguille lui-même entre le rapport et l'alerte dans son bloc `__main__`, que
    l'exécutable figé ne traverse pas : c'est donc à nous de choisir la fonction. L'oublier
    faisait envoyer un rapport complet à chaque passage d'alerte - constaté le 26 novembre.

    Toute exception est journalisée et transformée en code de sortie : sans ça, une erreur
    du moteur fait apparaître la boîte « Unhandled exception in script » de PyInstaller, qui
    ne dit rien d'utile à l'utilisateur et ferme l'application.

    Ce processus n'ouvre **pas** le journal de l'application : dans le binaire figé, le parent
    tient déjà `journal.log` avec un `RotatingFileHandler`, et deux gestionnaires sur le même
    fichier faisaient échouer la rotation - la ligne était perdue (M-8). Le parent draine
    notre sortie et la journalise, ligne par ligne.
    """
    try:
        module = engine.module()
        if mode in ("rapport", "preview") and os.environ.get("EDITION_LABEL"):
            editions.greffer(module, os.environ["EDITION_LABEL"])
        if (mode == "rapport"
                and os.environ.get("REPORT_FORMAT", "").strip().lower() == "pdf"):
            from . import pdf_rapport

            pdf_rapport.installer(module)
        # Les secrets ont ete poses dans l'environnement pour l'import ; le moteur les reprend
        # ici et l'environnement est nettoye avant la premiere seconde de collecte (S-05).
        _deplacer_secrets(module)
        # Le moteur expose ses vérifications dans son bloc `__main__` : `--check-feeds` et
        # `--check-links` n'y sont traités que là. En appelant ses fonctions directement, c'est
        # à nous de faire le tri - sinon les boutons « Sources » et « Liens » du panneau
        # tombaient sur « unrecognized arguments ».
        if mode == "sources":
            return module.check_feeds()
        if mode == "liens":
            return module.check_country_links()
        if mode == "alerte":
            return module.main_alert()
        if mode == "preview":
            # `--moteur` appelle main() directement : sans ce contexte, l'aperçu écrirait
            # dans le vrai stats.db au lieu de la copie jetable.
            with module._preview_state():
                code = module.main()
            if code == 0:
                sortie = getattr(module, "PREVIEW_OUT", None)
                if sortie:
                    from . import synthese

                    try:
                        synthese.decorer_fichier_apercu(
                            Path(str(sortie) + ".html"), Path(str(sortie) + ".txt"),
                            os.environ.get("EDITION_LABEL", ""),
                            os.environ.get("REPORT_FORMAT", ""))
                    except (OSError, UnicodeError, ValueError) as exc:
                        logging.getLogger(__name__).warning(
                            "Aperçu non décoré, le fichier du moteur reste lisible : %s", exc)
            return code
        return module.main()
    except Exception as exc:      # noqa: BLE001 - on rapporte, on ne laisse pas mourir
        logging.getLogger(__name__).exception("Echec du moteur : %s", exc)
        return 1


def _executer(mode: str, origine: str = "ligne de commande",
              edition: str | None = None) -> int:
    dossier = paths.s_assurer_dossier()
    journal = logging_setup.journaliser(paths.chemin_journal())

    def echec_validation(message: str) -> int:
        journal.error("%s", message)
        # Une tâche planifiée n'a pas de terminal : ne pas y ajouter de bruit. Un opérateur
        # qui lance la commande, lui, doit lire la raison de son code 2 sans ouvrir le journal.
        if origine == "ligne de commande" and sys.stderr is not None:
            print(message, file=sys.stderr)
        return 2

    try:
        reglages = configuration.charger(dossier)
    except ValueError as exc:
        return echec_validation(f"Reglages illisibles : {exc}")

    try:
        execution = editions.preparer(dossier, reglages, edition, mode=mode)
    except editions.ErreurEdition as exc:
        return echec_validation(f"Edition invalide : {exc}")
    reglages = execution.reglages
    problemes = configuration.valider(reglages, exiger_envoi=runner.exige_mot_de_passe(mode))
    if problemes:
        return echec_validation(f"Configuration incomplete : {', '.join(problemes)}")

    try:
        jetons = secrets.charger_jetons(paths.chemin_secret())
    except (OSError, ValueError) as exc:      # binascii.Error est une ValueError
        return echec_validation(
            f"Magasin de secrets illisible, mot de passe a ressaisir : {exc}")
    mot_de_passe = jetons.get("smtp_password", "")
    # Seuls les modes qui envoient ont besoin du mot de passe, exactement comme dans l'interface :
    # « --preview » refuse de s'exécuter sans lui alors que le bouton « Voir un aperçu » s'en
    # passe. La règle vit dans runner.exige_mot_de_passe, une seule fois.
    if not mot_de_passe and runner.exige_mot_de_passe(mode):
        return echec_validation(
            "Aucun mot de passe enregistre : ouvrez l'interface et enregistrez-le.")

    resultat = runner.executer(reglages, mot_de_passe, journal, mode=mode,
                                dossier=dossier, jetons=jetons, origine=origine,
                                dossier_etat=execution.dossier_etat,
                                perimetre=execution.perimetre,
                                perimetre_donnees=execution.perimetre_donnees,
                                preview_out=execution.apercu,
                                edition_titre=execution.libelle)
    return 0 if resultat.statut == "ok" else 1


def _signaler(erreur: Exception) -> None:
    """Dit à l'utilisateur que l'application s'est arrêtée, sans lui montrer une trace.

    PyInstaller affiche sinon sa propre boîte « Unhandled exception in script », qui aligne
    trente lignes de frames et se termine par un chemin interne - illisible pour qui voulait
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
        # Dans un binaire fenêtré, `sys.stderr` vaut None : `print(..., file=None)` lève une
        # seconde exception dans le gestionnaire d'exception, et le message est perdu.
        if sys.stderr is not None:
            print(message, file=sys.stderr)


# Les modes qui viennent d'un script ou d'une tâche planifiée : personne n'est devant
# l'écran pour fermer une boîte de dialogue. `--planifie` est le marqueur que pose la tâche.
MODES_SANS_INTERFACE = ("--run", "--alerte", "--preview", "--moteur", "--doctor",
                        "--exposition", "--verifier-tube", "--check-feeds", "--check-links",
                        "--planifie")


def _sans_personne_devant_l_ecran(arguments) -> bool:
    """Vrai si l'appel vient d'une tâche planifiée ou d'un script, pas d'un double-clic."""
    return any(argument in MODES_SANS_INTERFACE for argument in (arguments or ()))


def _forcer_utf8() -> None:
    """Aligne la sortie du programme sur ses fichiers.

    Hors terminal, Python encode `stdout` avec la page de code locale : `--doctor` redirigé
    vers un fichier échouait sur un chemin accentué, et rendait un fichier vide. Le moteur,
    lui, reçoit déjà `PYTHONIOENCODING` de `runner.environnement` ; ceci fait la même chose
    pour le parent. Sur une vraie console Windows, Python écrit déjà en UTF-8 : c'est un
    sans-effet.
    """
    for flux in (sys.stdout, sys.stderr):
        try:
            flux.reconfigure(encoding="utf-8", errors="backslashreplace")
        except (AttributeError, ValueError, OSError):
            # Un flux sans `reconfigure` (binaire fenêtré, objet de test) garde son encodage :
            # ce n'est pas une panne, et il n'y a rien à journaliser ici.
            continue


def main(argv: list[str] | None = None) -> int:
    arguments = list(sys.argv[1:] if argv is None else argv)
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
        # Une tâche planifiée n'a personne pour fermer une boîte de dialogue : elle
        # bloquerait le processus jusqu'à ExecutionTimeLimit, et IgnoreNew ferait taire
        # les déclenchements suivants.
        if _sans_personne_devant_l_ecran(arguments):
            if sys.stderr is not None:
                print(f"{type(exc).__name__} : {exc}", file=sys.stderr)
        else:
            _signaler(exc)
        return 1


def _main(argv: list[str] | None = None) -> int:
    _forcer_utf8()
    parseur = argparse.ArgumentParser(prog="SecDailyBrief", add_help=True)
    parseur.add_argument("--run", action="store_true", help="executer la veille et envoyer")
    parseur.add_argument("--alerte", action="store_true", help="alerte immediate si faille majeure")
    parseur.add_argument("--preview", action="store_true", help="ecrire un apercu sans envoyer")
    parseur.add_argument("--edition", metavar="NOM",
                         help="profil d'edition de editions.json (avec --run ou --preview)")
    parseur.add_argument("--moteur", action="store_true", help=argparse.SUPPRESS)
    parseur.add_argument("--doctor", action="store_true", help="diagnostic complet")
    parseur.add_argument("--exposition", action="store_true",
                         help="verifier les versions declarees dans actifs.json")
    parseur.add_argument("--json", action="store_true",
                         help="sortie JSON, avec --doctor (script, SSH, CI)")
    # Les deux vérifications du moteur, atteignables depuis le panneau. Sans ces arguments,
    # l'exécutable figé les rejetait : « unrecognized arguments ».
    # Pose par la tache planifiee : sans cela, rien ne distingue un envoi automatique
    # d un lancement manuel.
    parseur.add_argument("--planifie", action="store_true", help=argparse.SUPPRESS)
    parseur.add_argument("--check-feeds", action="store_true", help=argparse.SUPPRESS)
    parseur.add_argument("--check-links", action="store_true", help=argparse.SUPPRESS)
    parseur.add_argument("--verifier-tube", action="store_true", help=argparse.SUPPRESS)
    arguments = parseur.parse_args(argv)

    if arguments.edition and (arguments.moteur or arguments.alerte
                              or not (arguments.run or arguments.preview)):
        parseur.error("--edition s'utilise uniquement avec --run ou --preview")

    if arguments.json and not arguments.doctor:
        # `--json` n'a de sens qu'avec le diagnostic : le rapport texte est le seul autre
        # consommateur de la sortie, et un drapeau muet se découvrirait en production.
        parseur.error("--json s'utilise avec --doctor")

    # Avant tout le reste : ce mode ne lit ni configuration, ni réseau, ni moteur. C'est ce qui
    # permet de l'appeler sur un poste nu, et sur le binaire figé dans la CI de publication.
    if arguments.verifier_tube:
        return _verifier_tube()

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
    if arguments.exposition:
        from . import exposition
        from . import paths as chemins

        return exposition.executer_cli(chemins.s_assurer_dossier())
    if arguments.alerte:
        return _executer("alerte", "planificateur" if arguments.planifie else "ligne de commande")
    if arguments.preview:
        return _executer("preview", "planificateur" if arguments.planifie else "ligne de commande",
                         arguments.edition)
    if arguments.run:
        return _executer("run", "planificateur" if arguments.planifie else "ligne de commande",
                         arguments.edition)

    from . import app  # interface : importée seulement si on en a besoin

    return app.lancer()


if __name__ == "__main__":
    raise SystemExit(main())

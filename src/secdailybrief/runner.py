"""Lanceur : pré-vol réseau, environnement du moteur, sous-processus, journal.

C'est la pièce qui transforme un fichier de configuration en une exécution. Trois choix
y sont volontaires :

* **les secrets passent par l'entrée standard de l'enfant (`secrets_enfant`), jamais par son
  environnement ni par la ligne de commande** - les arguments sont visibles dans le
  gestionnaire de tâches, et l'environnement est lisible par un autre processus du compte ;
* **le moteur tourne dans le dossier de données**, pas dans celui du programme : ses
  fichiers d'état (seen.json, stats.db…) y vivent, et un dossier en lecture seule échoue
  au démarrage plutôt qu'au milieu d'un run ;
* **le pré-vol répond à une question simple** - le réseau est-il joignable ? - et non
  « les sources sont-elles saines ? ». Une source en panne est un problème du moteur ; un
  réseau absent est un problème de moment, et le créneau suivant réessaiera.
"""
from __future__ import annotations

import contextlib
import json
import logging
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from collections import deque
from dataclasses import dataclass, field
from pathlib import Path

import requests

from . import archive
from . import config as configuration
from . import engine, historique, lock, paths, stockage

URLS_TEMOIN = (
    "https://cert.cyber.gouv.fr/feed/",
    "https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json",
)
DELAI_SONDE = 5
ESSAIS_SONDE = 2
#: Un moteur qui ne rend jamais la main ne doit pas figer l'application jusqu'à la fermeture.
#: Un run complet dure trois à six minutes ; vingt minutes couvrent un réseau lent sans
#: laisser une fenêtre bloquée une après-midi.
DELAI_MAX = 20 * 60
DELAI_GRACE = 10

#: Le journal garde toute la sortie du moteur ; le résultat n'en garde que la fin. Un run
#: bavard produit des milliers de lignes, et l'interface ne lit jamais ce champ : les tests
#: s'en servent. Deux cents lignes suffisent a tenir une trace Python entiere et bornent la
#: memoire a quelques dizaines de Ko, meme sur un moteur qui ecrit sans s'arreter.
LIGNES_MAX = 200

_NIVEAUX = {
    "DEBUG": logging.DEBUG, "INFO": logging.INFO, "WARNING": logging.WARNING,
    "WARN": logging.WARNING, "ERROR": logging.ERROR, "CRITICAL": logging.CRITICAL,
}


@dataclass
class Resultat:
    """Ce qu'une exécution a produit, pour que le panneau puisse le dire en une phrase.

    `lignes` est la fin de la sortie du moteur, bornée par `LIGNES_MAX` : le journal, lui,
    garde tout. C'est ce qui permet de rapporter une erreur sans retenir un run entier.
    """

    statut: str                     # ok | deja_en_cours | reseau | moteur | delai | erreur
    code: int | None = None
    duree: float = 0.0
    lignes: list[str] = field(default_factory=list)


def _sonde(url: str, delai: int) -> bool:
    """Une requête témoin : le code de statut suffit, le corps ne sert à rien.

    Sans `stream=True`, `requests` téléchargeait le corps entier - 1,9 Mo de JSON pour la
    CISA - à chaque exécution, et le flux du CERT-FR mettait 4,7 s au lieu de 0,55 s. On ferme
    dès les en-têtes : la sonde ne lit jamais le corps. Ne pas retirer ce paramètre.
    """
    try:
        reponse = requests.get(url, timeout=delai, stream=True,
                               headers={"User-Agent": "SecDailyBrief"})
    except (requests.RequestException, OSError):
        # OSError couvre le cas où le paquet de certificats manque : ssl lève un OSError, pas
        # une RequestException, et la sonde faisait tomber l'application entière.
        return False
    try:
        return reponse.status_code < 400
    finally:
        reponse.close()


def reseau_disponible(urls=URLS_TEMOIN, delai: int = DELAI_SONDE,
                      essais: int = ESSAIS_SONDE) -> bool:
    """Vrai dès qu'une des URLs témoins répond : le réseau existe, les sources feront leur vie.

    Deux essais restent nécessaires : un serveur peut hoqueter une fois. Le pire cas borne
    l'attente à `essais × len(urls) × delai`, hors du fil d'interface.
    """
    for _ in range(essais):
        for url in urls:
            if _sonde(url, delai):
                return True
    return False


def canaux_alerte(config: dict, jetons: dict[str, str] | None = None) -> list[dict]:
    """Canaux de discussion actifs, sous la forme attendue par le moteur (variable WEBHOOKS).

    Le webhook *est* le secret : l'URL suffit à publier. Il est donc rangé avec le mot de
    passe SMTP, chiffré par DPAPI, et jamais dans config.json.
    """
    jetons = jetons or {}
    cibles: list[dict] = []
    if config.get("alerte_slack") and jetons.get("slack_webhook"):
        cibles.append({"type": "slack", "url": jetons["slack_webhook"]})
    if config.get("alerte_discord") and jetons.get("discord_webhook"):
        cibles.append({"type": "discord", "url": jetons["discord_webhook"]})
    if config.get("alerte_telegram") and jetons.get("telegram_token") and jetons.get("telegram_chat"):
        cibles.append({"type": "telegram", "token": jetons["telegram_token"],
                       "chat": jetons["telegram_chat"]})
    return cibles


def environnement(config: dict, mot_de_passe: str, dossier: Path,
                  jetons: dict[str, str] | None = None,
                  journal: logging.Logger | None = None,
                   mode: str = "run", *,
                   perimetre: Path | None = None,
                   preview_out: Path | None = None,
                   edition_titre: str = "") -> dict[str, str]:
    """Environnement du processus enfant, construit par liste blanche.

    Seules les variables de service (PATH, TEMP, profil, langue) sont reprises de l'hote ;
    tout ce qui touche au courriel ou au mode du moteur est pose explicitement. Une variable
    EMAIL_*, SMTP_*, FORCE_VEILLE ou SSL_CERT_FILE heritee ne peut donc plus changer le run ni
    l'ancre TLS. **Les secrets n'y figurent pas** : ils partent par le tube, `secrets_enfant`.
    """
    # Sans ce repli, `journal.warning` levait un NameError dans le chemin de secours des
    # certificats : le message d'aide devenait une panne. Le defaut est le journal du module,
    # et `executer` passe le sien.
    journal = journal or logging.getLogger(__name__)
    # L'environnement de l'enfant est construit par liste blanche, pas par liste noire : une
    # variable oubliee (FORCE_VEILLE, PREVIEW_OUT, MODE_ALERTE, SSL_CERT_FILE, PYTHONPATH)
    # changerait le comportement du run ou l'ancre TLS du processus qui detient le mot de passe.
    heritees = (
        "PATH", "SYSTEMROOT", "SYSTEMDRIVE", "WINDIR", "TEMP", "TMP", "TMPDIR",
        "USERPROFILE", "HOMEDRIVE", "HOMEPATH", "HOME", "APPDATA", "LOCALAPPDATA",
        "COMSPEC", "PATHEXT", "LANG", "LC_ALL", "USER", "LOGNAME", "XDG_RUNTIME_DIR",
        # Les proxys : sur un reseau qui n'a pas d'acces direct, le parent les utilise (le
        # pre-vol passe) et l'enfant ne les voyait plus, donc aucun flux n'etait joignable.
        # `requests` lit les deux casses ; les deux sont reprises.
        "HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "NO_PROXY",
        "http_proxy", "https_proxy", "all_proxy", "no_proxy",
    )
    env = {cle: os.environ[cle] for cle in heritees if cle in os.environ}
    # « requests » cherche son paquet de certificats dans l'environnement. Dans un binaire fige,
    # il ne le trouve pas toujours seul : « Could not find a suitable TLS CA certificate
    # bundle », une execution morte en 0,1 s et aucun rapport envoye. On le lui donne.
    try:
        import certifi

        cacert = certifi.where()
        if Path(cacert).is_file():
            env["REQUESTS_CA_BUNDLE"] = cacert
            env["SSL_CERT_FILE"] = cacert
        else:
            journal.warning("cacert.pem absent : %s", cacert)
    except Exception as exc:                 # noqa: BLE001 - certifi absent : on continue
        journal.warning("Paquet de certificats introuvable : %s", exc)
    env.update({
        # Le fils demarre avec `cwd` = dossier de donnees : sans ce garde-fou, CPython y
        # place `sys.path[0]` et un `requests.py` depose la serait execute avant le tube.
        "PYTHONSAFEPATH": "1",
        # L'exception http est explicite dans l'environnement du parent ; le fils doit la voir
        # pour appliquer la meme regle que l'interface (https par defaut).
        # Une seule regle, partagee avec l'interface : `config._http_autorise` (m-2).
        **({"WEBHOOKS_HTTP": "1"} if configuration._http_autorise(config) else {}),
        "PYTHONUTF8": "1",
        "PYTHONIOENCODING": "utf-8",
        "TZ": config.get("timezone") or configuration.FUSEAU_PAR_DEFAUT,
        "CONFIG_FILE": str(perimetre or dossier / "perimetre.json"),
        "EMAIL_USER": config["email_user"],
        "RECIPIENT_EMAIL": config.get("recipient_email") or config["email_user"],
        "SMTP_HOST": config.get("smtp_host") or "smtp.gmail.com",
        "SMTP_SECURITY": config.get("smtp_security") or "ssl",
        "ALERT_MAIL": "1" if config.get("alerte_mail", True) else "0",
        "REPORT_FORMAT": configuration.formats_vers_env(config.get("format_rapport")),
    })
    if config.get("smtp_port"):
        env["SMTP_PORT"] = str(config["smtp_port"])
    if config.get("window_hours"):
        env["WINDOW_HOURS"] = str(config["window_hours"])
    if mode == "preview":
        # L'apercu doit produire un fichier meme si le rapport du jour est deja parti : le
        # garde « un seul rapport par jour » du moteur ne connait pas le mode apercu.
        env["FORCE_VEILLE"] = "1"
    if preview_out is not None:
        # Chemin explicite pour un aperçu d'édition : sans lui, le moteur écrirait dans le
        # dossier d'état de l'édition et l'utilisateur ne verrait pas le fichier à la racine.
        env["PREVIEW_OUT"] = str(preview_out)
    if edition_titre:
        env["EDITION_LABEL"] = edition_titre
    # `Popen` n'accepte que des chaines : un `config.json` edite a la main (`"timezone": 42`,
    # `"email_user": 5`) levait un TypeError dans le fil de travail, apres le pre-vol, au lieu
    # du message « configuration incomplete » qui existe deja. Le panneau valide desormais
    # avant de lancer ; cette contrainte reste la ceinture, pour les modes de diagnostic qui,
    # eux, restent ouverts.
    env = {cle: (valeur if isinstance(valeur, str) else str(valeur))
           for cle, valeur in env.items() if valeur is not None}
    return env


def secrets_enfant(config: dict, mot_de_passe: str, jetons: dict[str, str] | None,
                   journal: logging.Logger | None = None) -> dict[str, str]:
    """Les secrets remis à l'enfant par le tube, jamais par son environnement.

    L'environnement d'un processus est lisible par un autre processus du même compte qui en a
    les droits (`/proc/<pid>/environ` sous Linux) et se retrouve dans un vidage mémoire ;
    l'entrée standard ne laisse rien dans le bloc d'environnement hérité à l'exécution.
    """
    journal = journal or logging.getLogger(__name__)
    secrets: dict[str, str] = {}
    if mot_de_passe:
        secrets["EMAIL_PASSWORD"] = mot_de_passe
    cibles = canaux_alerte(config, jetons)
    if cibles:
        secrets["WEBHOOKS"] = json.dumps(cibles, ensure_ascii=False)
    for cle_config, cle_env in (("nvd_api_key", "NVD_API_KEY"),
                                ("ransomware_api_key", "RANSOMWARE_API_KEY"),
                                ("github_token", "GITHUB_TOKEN"),
                                ("vulncheck_api_key", "VULNCHECK_API_KEY")):
        # Une clé d'API est un secret : elle vit dans le magasin chiffré. La lire dans
        # config.json la laissait en clair sur le disque, alors que le mot de passe SMTP et les
        # webhooks sont rangés ailleurs. L'ancien emplacement reste lu, en le signalant.
        valeur = (jetons or {}).get(cle_config)
        if not valeur and config.get(cle_config):
            journal.warning(
                "%s trouvee dans config.json : deplacez-la dans le magasin chiffre.", cle_config)
            valeur = config[cle_config]
        # `Popen` n'accepte que des chaines : une valeur non textuelle (`"nvd_api_key": 123`,
        # editee a la main) faisait echouer chaque execution au demarrage du moteur.
        if isinstance(valeur, str) and valeur:
            secrets[cle_env] = valeur
    return secrets


def _remettre_secrets(processus, secrets: dict[str, str]) -> None:
    """Écrit les secrets sur l'entrée standard de l'enfant, puis ferme le tube.

    Un enfant qui meurt avant de lire fait échouer l'écriture : ce n'est pas une erreur du
    lanceur, le drainer rapportera sa sortie.

    A15-L1 : l'écriture se fait dans un fil. Un enfant qui ne lit pas, ou plus, alors que la
    charge dépasse la capacité du tube faisait bloquer `write` avant `wait(timeout=DELAI_MAX)` :
    le délai de vingt minutes ne démarrait jamais.
    """
    flux = processus.stdin
    if flux is None:
        return

    def ecrire() -> None:
        try:
            if secrets:
                flux.write(json.dumps(secrets, ensure_ascii=False).encode("utf-8"))
        except (BrokenPipeError, OSError, ValueError):  # noqa: BLE001 - l'enfant peut etre mort
            pass
        finally:
            try:
                flux.close()
            except (BrokenPipeError, OSError, ValueError):  # noqa: BLE001 - tube deja ferme
                pass

    threading.Thread(target=ecrire, name="secrets-enfant", daemon=True).start()


MODES = {
    "run": [],
    "alerte": ["--alerte"],
    "preview": ["--preview"],
    "sources": ["--check-feeds"],
    "liens": ["--check-links"],
}

#: Modes qui envoient quelque chose. Eux seuls ont besoin du mot de passe : l'exiger pour
#: « tester les sources » fermait deux boutons qui n'envoient rien, avec un message de
#: courriel en échec.
MODES_ENVOI = frozenset({"run", "alerte"})


def exige_mot_de_passe(mode: str) -> bool:
    return mode in MODES_ENVOI


def commande_moteur(mode: str = "run") -> list[str]:
    """Comment lancer le moteur, selon qu'on est en développement ou dans l'exécutable figé."""
    if getattr(sys, "frozen", False):
        # PyInstaller : pas d'interpréteur séparé, c'est l'exécutable qui se relance.
        base = [sys.executable, "--moteur"]
    else:
        # Passer par le point d'entrée, pas par le fichier : `--moteur` charge les octets
        # vérifiés (engine.module) au lieu d'exécuter vendor/veille.py tel quel. Un fichier
        # modifié entre le contrôle du lanceur et l'exécution était lancé sans contrôle.
        base = [sys.executable, "-m", "secdailybrief", "--moteur"]
    return base + MODES.get(mode, [])


def commande_application(mode: str = "run") -> list[str]:
    """Comment lancer l'application elle-même, et non le moteur nu.

    C'est ce que la tâche planifiée doit exécuter : passer par `--run` garantit le pré-vol
    réseau, le verrou mono-instance, le journal et le bon répertoire de travail. Appeler
    `--moteur` court-circuite tout cela - la première tâche créée le faisait, et le rapport
    de 06:00 serait parti dans le vide.
    """
    if getattr(sys, "frozen", False):
        return [sys.executable, f"--{mode}"]
    return [sys.executable, "-m", "secdailybrief", f"--{mode}"]


def commande_tache(mode: str = "run") -> list[str]:
    """Commande d'une tâche planifiée : la même, mais sans fenêtre sous Windows.

    Depuis les sources, `sys.executable` est `python.exe`, un programme console : chaque
    déclenchement ouvrait une fenêtre, et deux au démarrage quand les deux tâches rattrapaient
    leur créneau manqué. `pythonw.exe`, à côté, n'en ouvre aucune, et le reste ne change pas :
    la sortie du moteur passe par un tube, pas par la console. Dans l'exécutable figé, il n'y
    a rien à changer - la construction est en `--windowed`.
    """
    commande = commande_application(mode)
    if getattr(sys, "frozen", False):
        return commande
    sans_fenetre = Path(sys.executable).with_name("pythonw.exe")
    if sans_fenetre.is_file():
        commande = [str(sans_fenetre), *commande[1:]]
    return commande


_TRACEBACK = "Traceback (most recent call last):"


def _secrets_a_masquer(config: dict, mot_de_passe: str,
                       jetons: dict[str, str] | None) -> tuple[str, ...]:
    """Les valeurs qui ne doivent jamais réapparaître dans une ligne journalisée."""
    valeurs = [mot_de_passe, *list((jetons or {}).values())]
    valeurs.extend(config.get(cle) for cle in ("nvd_api_key", "ransomware_api_key", "github_token", "vulncheck_api_key"))
    return tuple(sorted({v for v in valeurs if isinstance(v, str) and v}))


def _masquer(ligne: str, secrets: tuple[str, ...]) -> str:
    """Retire les secrets connus d'une ligne du moteur avant de la journaliser.

    Le parent connait le mot de passe et les jetons qu'il a passes a l'enfant ; une erreur
    du moteur peut les contenir (une URL de webhook apparait dans un message de requests).
    Toutes les valeurs sont masquees, meme courtes : un mot de passe de sept caracteres
    reflete par un serveur SMTP se retrouvait sinon en clair dans le journal (C-101) ;
    une ligne mutilee est moins grave qu'un secret persistant.
    """
    for secret in secrets:
        if len(secret) >= 4:
            ligne = ligne.replace(secret, "***")
        elif secret in ligne:
            # Un secret de un a trois caracteres remplacerait presque chaque mot : la ligne
            # entiere disparait, ce qui protege le secret sans rendre le journal illisible.
            return "[ligne masquee : secret court]"
    return ligne


def _drainer(flux, lignes: deque[str], journal: logging.Logger,
             secrets: tuple[str, ...] = ()) -> None:
    """Lit la sortie du moteur ligne à ligne, la journalise et garde la fin pour le résultat."""
    for brut in flux:
        ligne = _masquer(_decoder(brut).rstrip("\r\n"), secrets)
        if not ligne:
            continue
        lignes.append(ligne)
        # Le moteur préfixe déjà ses lignes d'un niveau : le garder donnerait
        # « INFO INFO score 4 … ». On le retire, le journal remet le sien.
        tete, _, reste = ligne.partition(" ")
        if tete.upper() in _NIVEAUX:
            journal.log(_NIVEAUX[tete.upper()], "%s", reste.lstrip())
        else:
            journal.log(_niveau(ligne), "%s", ligne)


def _niveau(ligne: str) -> int:
    """Niveau de la ligne : celui qu'elle annonce, ou ERROR pour une trace Python.

    Sans ça, une exception du moteur - qui n'écrit pas « ERROR » avant sa trace - se
    retrouverait en INFO, et le panneau la noierait dans le flot du rapport.
    """
    if ligne.startswith(_TRACEBACK):
        return logging.ERROR
    return _NIVEAUX.get(ligne.split(" ", 1)[0].upper(), logging.INFO)


def _decoder(brut: bytes) -> str:
    """Décode une ligne du moteur, en UTF-8 ou, à défaut, dans le code page de Windows.

    Le journal affichait « NVD (�diteurs) » : l'accent du moteur arrivait dans un encodage que
    le décodage UTF-8 strict ne reconnaissait pas, et le remplacement muet produisait U+FFFD.
    On essaie l'UTF-8 d'abord - c'est ce que PYTHONIOENCODING demande - puis on retombe sur
    cp1252, qui est ce que Windows écrit quand la consigne n'est pas suivie.
    """
    try:
        return brut.decode("utf-8")
    except UnicodeDecodeError:
        return brut.decode("cp1252", "replace")


def executer(config: dict, mot_de_passe: str, journal: logging.Logger, *,
             mode: str = "run", dossier: Path | None = None,
             preflight: bool = True,
             jetons: dict[str, str] | None = None,
             origine: str = "",
             dossier_etat: Path | None = None,
             perimetre: Path | None = None,
             perimetre_donnees: dict | None = None,
             preview_out: Path | None = None,
             edition_titre: str = "") -> Resultat:
    """Une exécution complète : verrou, pré-vol, moteur, journal.

    `preflight=False` sert aux diagnostics - « tester les sources » doit pouvoir tourner
    précisément quand le réseau est douteux, sinon il ne sert à rien.
    """
    dossier = dossier or paths.s_assurer_dossier()

    # `lock.instance_unique` est un `@contextmanager` : son corps (mutex nomme, dossier de
    # verrou) ne s'execute qu'a `__enter__`, donc le `with` doit etre dans le `try`. Le
    # lancement du moteur, lui, a le sien : un interpreteur disparu n'est pas un « verrou
    # indisponible » (S-21).
    pile = contextlib.ExitStack()
    try:
        seule = pile.enter_context(lock.instance_unique())
    except OSError as exc:
        journal.error("Verrou indisponible : %s", exc)
        return Resultat("erreur")

    with pile:
        if not seule:
            journal.warning("Une autre execution est deja en cours.")
            # M-9 : sans cette ligne, une alerte tombee pendant un rapport disparaissait
            # sans trace - le panneau ne montrait que le run en cours, et rien ne disait
            # qu'une execution avait ete refusee.
            try:
                historique.enregistrer("deja_en_cours", 0.0, mode, origine=origine)
            except OSError as exc:
                journal.warning("Historique non enregistre : %s", exc)
            return Resultat("deja_en_cours")

        # Le pre-vol est une sonde fixe : deux URL connues, pas le perimetre de l'utilisateur
        # (ce sont deux sources du rapport, mais toujours les memes). Il est journalise avec sa
        # duree, parce qu'une journee « sans rapport » doit pouvoir se distinguer d'un reseau
        # absent sans rouvrir le journal du moteur (issue #93).
        if preflight:
            debut_prevol = time.monotonic()
            disponible = reseau_disponible()
            duree_prevol = time.monotonic() - debut_prevol
            journal.info("Prevol reseau : %s en %.1f s",
                         "joignable" if disponible else "injoignable", duree_prevol)
            if not disponible:
                journal.warning(
                    "Reseau injoignable : execution reportee, la journee reste ouverte.")
                return Resultat("reseau")

        # L'empreinte du moteur, avant de l'executer. Le diagnostic la controlait deja, mais
        # aucun chemin d'execution ne le faisait : un fichier modifie sur disque partait sans
        # controle, alors que l'application annonce l'avoir epingle.
        souci = engine.verifier()
        if souci:
            journal.error("Moteur refuse : %s", souci)
            # Le refus d'executer est precisement l'evenement que l'historique doit
            # montrer : sans cette ligne, le panneau affichait « aucune execution »
            # alors que le programme venait de refuser de travailler.
            try:
                historique.enregistrer("moteur", 0.0, mode, origine=origine)
            except OSError as exc:
                journal.warning("Historique non enregistre : %s", exc)
            return Resultat("moteur")

        # Le perimetre d'une edition est un etat derive : il n'est ecrit qu'apres acquisition
        # du verrou. Un apercu travaille dans une copie temporaire, sans creer ni modifier le
        # dossier durable de l'edition (son historique est ensuite enregistre comme avant).
        dossier_courant = dossier_etat or dossier
        perimetre_effectif = perimetre
        try:
            if dossier_etat is not None:
                if mode == "preview":
                    provisoire = pile.enter_context(tempfile.TemporaryDirectory(
                        prefix="secdailybrief-preview-"))
                    dossier_courant = Path(provisoire)
                    if dossier_etat.is_dir():
                        shutil.copytree(dossier_etat, dossier_courant, dirs_exist_ok=True)
                    if perimetre_donnees is not None:
                        perimetre_effectif = dossier_courant / "perimetre.json"
                else:
                    dossier_etat.mkdir(parents=True, exist_ok=True)
                    dossier_courant = dossier_etat
                    if perimetre_donnees is not None:
                        perimetre_effectif = perimetre or dossier_etat / "perimetre.json"
                if perimetre_donnees is not None:
                    stockage.ecrire_atomique(
                        perimetre_effectif,
                        json.dumps(perimetre_donnees, indent=2, ensure_ascii=False) + "\n")
                elif mode != "preview" and perimetre is None:
                    # Le profil a retire "perimetre" : ne pas laisser l'ancien fichier orphelin.
                    (dossier_etat / "perimetre.json").unlink(missing_ok=True)
        except OSError as exc:
            journal.error("Etat d'edition non prepare : %s", exc)
            try:
                historique.enregistrer("erreur", 0.0, mode, origine=origine)
            except OSError as autre:
                journal.warning("Historique non enregistre : %s", autre)
            return Resultat("erreur")

        env = environnement(config, mot_de_passe, dossier, jetons, journal, mode=mode,
                            perimetre=perimetre_effectif, preview_out=preview_out,
                            edition_titre=edition_titre)
        secrets = secrets_enfant(config, mot_de_passe, jetons, journal)
        masques = _secrets_a_masquer(config, mot_de_passe, jetons)
        debut = time.monotonic()
        try:
            processus = subprocess.Popen(
                commande_moteur(mode), cwd=str(dossier_courant), env=env,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        except (OSError, ValueError, subprocess.SubprocessError) as exc:
            journal.error("Moteur non lance : %s", exc)
            try:
                historique.enregistrer("erreur", 0.0, mode, origine=origine)
            except OSError as autre:
                journal.warning("Historique non enregistre : %s", autre)
            return Resultat("erreur")
        _remettre_secrets(processus, secrets)

        lignes: deque[str] = deque(maxlen=LIGNES_MAX)
        assert processus.stdout is not None
        # La lecture et l'attente sont séparées : lire la sortie dans le fil courant rendrait
        # tout délai maximal inopérant, un moteur muet bloquant la lecture pour toujours.
        lecteur = threading.Thread(target=_drainer,
                                   args=(processus.stdout, lignes, journal, masques),
                                   daemon=True)
        lecteur.start()
        try:
            code = processus.wait(timeout=DELAI_MAX)
        except subprocess.TimeoutExpired:
            # Arrêt : on demande la fin, puis on tue après dix secondes. Sous Windows
            # `terminate()` est TerminateProcess - il n'y a pas de fermeture propre pour un
            # enfant -, mais l'état du moteur s'écrit par `os.replace`, donc aucun fichier n'est
            # laissé à moitié. Sans cette borne, une fenêtre restait désarmée jusqu'à sa
            # fermeture, et rien ne disait pourquoi.
            journal.error("Moteur sans reponse apres %d s : arret demande", DELAI_MAX)
            processus.terminate()
            try:
                code = processus.wait(timeout=DELAI_GRACE)
            except subprocess.TimeoutExpired:
                processus.kill()
                try:
                    code = processus.wait(timeout=DELAI_GRACE)
                except subprocess.TimeoutExpired:
                    # Processus non interruptible (E/S disque, pilote réseau) : on le
                    # constate et on rend la main, plutot que de figer la fenetre une
                    # seconde fois.
                    journal.error("Moteur toujours vivant apres kill : abandon")
                    code = None
            lecteur.join(timeout=5)
            duree = time.monotonic() - debut
            journal.error("Moteur arrete : code=%s, duree=%.1fs, mode=%s", code, duree, mode)
            try:
                historique.enregistrer("delai", duree, mode, origine=origine)
            except OSError as exc:              # disque plein, dossier en lecture seule…
                journal.warning("Historique non enregistre : %s", exc)
            return Resultat("delai", code, duree, list(lignes))
        lecteur.join(timeout=5)
        duree = time.monotonic() - debut
        statut = "ok" if code == 0 else "erreur"
        if code == 0:
            journal.info("Moteur termine : code=%s, duree=%.1fs, mode=%s", code, duree, mode)
        else:
            journal.error("Moteur termine en erreur : code=%s, duree=%.1fs, mode=%s",
                          code, duree, mode)
        # Une ligne pour l'historique : c'est ce qui permet de repondre « le rapport est-il
        # parti hier ? » sans ouvrir le journal.
        try:
            historique.enregistrer(statut, duree, mode, origine=origine)
        except OSError as exc:                  # disque plein, dossier en lecture seule…
            journal.warning("Historique non enregistre : %s", exc)
        # L'archive locale : une copie datée du rapport envoyé. Une édition nommée a son
        # propre dossier d'état et n'entre pas dans l'archive de l'édition par défaut.
        # Un jour déjà archivé est réécrit sans bruit ; une panne d'archive ne change pas
        # le résultat du run (le rapport est parti, lui).
        if statut == "ok" and mode == "run" and dossier_etat is None:
            try:
                jour = archive.archiver_depuis_rapport(dossier, dossier_courant)
                if jour:
                    journal.info("Archive locale : rapport du %s enregistre.", jour)
            except (OSError, ValueError) as exc:
                journal.warning("Archive locale non ecrite : %s", exc)
        return Resultat(statut, code, duree, list(lignes))

"""Diagnostic : ce qui remplace le support quand l'outil est distribué à des inconnus.

Chaque vérification répond à une question qu'un utilisateur se poserait, et le rapport se
copie-colle dans un ticket. La règle : **ne jamais envoyer de message** - vérifier les
identifiants SMTP ne doit pas remplir la boîte de quelqu'un.
"""
from __future__ import annotations

import base64
import binascii
import json
import logging
import os
import shutil
import sys
from dataclasses import dataclass
from pathlib import Path
from zoneinfo import ZoneInfo

import requests

from . import config as configuration
from . import engine, logging_setup, mail, paths, plateforme, runner, schedule, secrets

OK = "ok"
AVERTISSEMENT = "avertissement"
ECHEC = "echec"


@dataclass
class Verification:
    nom: str
    statut: str
    detail: str


def verifier_moteur() -> Verification:
    """Le fichier épinglé est-il celui que le verrou décrit ?"""
    # Un seul validateur : `engine.verifier()` vérifie le verrou, l'empreinte et la taille,
    # et le diagnostic ne refait pas le calcul de son côté. Il en hérite les contrôles de
    # forme du commit et des octets, que sa copie ignorait.
    souci = engine.verifier()
    if souci:
        return Verification("Moteur", ECHEC, souci)
    attendu = engine.verrou()
    fichier = engine.dossier() / "veille.py"
    try:
        taille = fichier.stat().st_size
    except OSError as exc:
        return Verification("Moteur", ECHEC, f"veille.py illisible : {exc}")
    return Verification("Moteur", OK,
                        f"commit {attendu['commit']}, {taille} octets, empreinte verifiee")


def verifier_import_moteur(dossier: Path | None = None) -> Verification:
    """Le moteur s'importe-t-il vraiment ? Un fichier présent ne suffit pas.

    C'est la vérification qui aurait attrapé le premier exe livré : `vendor/veille.py` était
    là, son empreinte était bonne, et il était inimportable - `feedparser` manquait dans le
    binaire. Le symptôme visible était une stack vide.
    """
    try:
        module = engine.module()
        # Depuis 1.8.45 l'import ne lit plus le perimetre : sans ce chargement, le diagnostic
        # compterait la pile par defaut (sept produits) au lieu de celle du poste, et ferait
        # croire que la configuration est ignoree. Un perimetre illisible est signale par la
        # verification « Configuration » ; ici on garde alors les valeurs par defaut.
        try:
            dossier = dossier or paths.s_assurer_dossier()
            module.CONFIG_FILE = str(configuration.chemin_perimetre(dossier))
            module.charger_perimetre()
        except Exception as exc:  # noqa: BLE001 - un perimetre illisible ne tue pas le docteur
            # Sans trace, une panne reelle du chargement ressemblait au passage antivirus.
            logging.getLogger(__name__).warning(
                "Perimetre non charge par le docteur : %s", exc)
        produits = len(module.STACK_PRODUCTS)
    except Exception as exc:      # noqa: BLE001 - l'exception est le résultat
        return Verification("Moteur importable", ECHEC, f"{type(exc).__name__}: {exc}")
    return Verification("Moteur importable", OK,
                        f"{produits} produits, dependances presentes")


def verifier_certificats() -> Verification:
    """Les racines TLS sont-elles dans le binaire ?

    PyInstaller embarque le paquet `certifi` mais pas toujours son `cacert.pem` : le
    dossier existe, vide, et la première requête HTTPS échoue avec « Could not find a
    suitable TLS CA certificate bundle ». C'est arrivé au premier vrai rapport.
    """
    try:
        import certifi
    except Exception as exc:                 # noqa: BLE001 - binaire sans certifi
        # Une exception non rattrapee ici annulait les autres verifications (douze sous
        # Windows, treize sous Linux) : le diagnostic entier disparaissait pour un paquet absent.
        return Verification("Certificats TLS", ECHEC, f"certifi introuvable : {exc}")

    chemin = Path(certifi.where())
    if not chemin.exists():
        return Verification("Certificats TLS", ECHEC, f"cacert.pem introuvable : {chemin}")
    taille = chemin.stat().st_size
    if taille < 10_000:
        return Verification("Certificats TLS", ECHEC, f"cacert.pem suspect : {taille} octets")
    return Verification("Certificats TLS", OK, f"{chemin.name}, {taille} octets")


def verifier_dossier(dossier: Path) -> Verification:
    # Le mode est lu AVANT `s_assurer_dossier`, qui corrige le dossier en 0700 : sans cela,
    # un dossier 0777 deja en place produisait un « ok » silencieux.
    mode_avant = _droits_du_fichier(dossier) if os.name == "posix" else None
    try:
        # Le dossier argument, pas `paths.dossier_donnees()` : le diagnostic doit inspecter
        # celui qu'on lui donne (tests, mode portable).
        paths.s_assurer_dossier(dossier)
    except OSError as exc:
        return Verification("Dossier de donnees", ECHEC, str(exc))
    # `s_assurer_dossier` corrige le mode, mais peut echouer sans lever (dossier appartenant a
    # un autre compte) : on relit le mode au lieu d'annoncer une correction qui n'a pas eu lieu.
    mode_apres = _droits_du_fichier(dossier) if os.name == "posix" else None
    # Le mode compte : en portable, les donnees voyagent avec le programme et disparaissent
    # si l'on efface le dossier. Le dire evite de croire qu'une sauvegarde est faite ailleurs.
    if paths.est_portable():
        mode = "portable"
    elif sys.platform == "win32":
        mode = "profil Windows"
    else:
        mode = "profil utilisateur"
    if mode_avant is not None and mode_avant & 0o077:
        if mode_apres is None or mode_apres & 0o077:
            return Verification("Dossier de donnees", AVERTISSEMENT,
                                f"{dossier} ({mode}) : mode {mode_avant:04o} trop ouvert, "
                                "toujours trop ouvert apres la correction")
        return Verification("Dossier de donnees", AVERTISSEMENT,
                            f"{dossier} ({mode}) : mode {mode_avant:04o} trop ouvert, "
                            f"corrige a {mode_apres:04o}")
    return Verification("Dossier de donnees", OK, f"{dossier} ({mode})")


def _adresse_masquee(valeur) -> str:
    """Une adresse lisible pour son auteur, inutilisable pour un lecteur de ticket.

    Le rapport est fait pour être copié hors de la machine ; l'adresse d'envoi y garde sa
    forme (domaine et début du local) mais pas de quoi la collecter.
    """
    texte = str(valeur or "").strip()
    local, arobase, domaine = texte.partition("@")
    if not arobase or not local:
        return texte or "(vide)"
    return f"{local[:2]}***@{domaine}"


def verifier_configuration(reglages: dict, dossier: Path | None = None) -> Verification:
    """Réglages et périmètre : deux fichiers, un seul verdict.

    Le périmètre n'était contrôlé qu'à l'enregistrement, par l'interface : un fichier abîmé à
    la main ne se voyait qu'au run suivant, dans le journal du moteur.
    """
    problemes = configuration.valider(reglages)
    detail = (f"{_adresse_masquee(reglages.get('email_user'))} -> "
              f"{_adresse_masquee(reglages.get('recipient_email'))}")
    absent = False
    if dossier is not None:
        chemin = configuration.chemin_perimetre(dossier)
        if not chemin.is_file():
            absent = True
            detail += " ; perimetre absent"
        else:
            try:
                # `utf-8-sig` comme le moteur et `config._lire` : un perimetre enregistre par
                # le Bloc-notes de Windows porte un BOM, et le declarer illisible alors que le
                # moteur l'accepte ferait voir une panne qui n'existe pas.
                perimetre = json.loads(chemin.read_text(encoding="utf-8-sig"))
            except (OSError, ValueError) as exc:
                problemes.append(f"perimetre illisible : {exc}")
            else:
                problemes.extend(configuration.valider_perimetre(perimetre))
                if not problemes:
                    detail += " ; perimetre valide"
    if problemes:
        return Verification("Configuration", ECHEC, ", ".join(problemes))
    if absent:
        # Sans fichier, le moteur retombe sur ses valeurs par defaut : ce n'est pas une panne,
        # mais le diagnostic le dit plutot que de laisser croire que le perimetre est lu.
        return Verification("Configuration", AVERTISSEMENT, detail)
    return Verification("Configuration", OK, detail)


def verifier_cles_en_clair(reglages: dict) -> Verification:
    """Une clé du moteur restée dans config.json est un secret lisible sur disque."""
    presentes = [cle for cle in configuration.CLES_MOTEUR
                 if str(reglages.get(cle) or "").strip()]
    if not presentes:
        return Verification("Cles d'API", OK, "aucune cle en clair dans config.json")
    return Verification(
        "Cles d'API", AVERTISSEMENT,
        ", ".join(presentes) + " encore dans config.json : la ressaisir dans Reglages")


def _droits_du_fichier(chemin: Path) -> int | None:
    """Le mode réel du fichier secret, ou None quand `stat` échoue."""
    try:
        return chemin.stat().st_mode & 0o777
    except OSError:
        return None


def _texte_fichier_secret(chemin: Path, mode: int | None) -> str:
    """La phrase exacte du cas « fichier » : ce qu'il contient, et qui peut le lire."""
    if mode is None:
        return (f"base64 dans {chemin}, droits illisibles : non chiffré, "
                "lisible par ce compte et par root")
    detail = (f"base64 dans {chemin}, fichier {mode:04o} : non chiffré, "
              "lisible par ce compte et par root")
    if mode & 0o077:
        detail += " ; d'autres comptes peuvent le lire, chmod 600"
    return detail


def verifier_secret(jetons: dict, systeme: str | None = None,
                    erreur: Exception | None = None,
                    dossier: Path | None = None) -> Verification:
    """Le mot de passe est-il là, et protégé par quoi ?

    Sous Linux, deux cas très différents se ressemblent vus du fichier : le trousseau du bureau
    garde le secret et le fichier ne porte qu'un marqueur, ou il n'y a pas de trousseau et le
    fichier contient du base64 lisible par son propriétaire. Annoncer « l'un ou l'autre » ne
    répond à aucune des deux questions, alors que `docs/ALERTES.md` promet que le diagnostic dit
    dans quel cas la machine se trouve.

    Le fichier porte du base64, marqueur compris (`secrets.enregistrer` encode tout) : comparer
    les octets bruts au marqueur ne reconnaissait donc jamais le trousseau.
    """
    if erreur is not None:
        # Le chargement a déjà échoué : le dire ici plutôt que de conclure « aucun mot de passe »,
        # qui enverrait l'utilisateur ressaisir un secret dont le fichier est seulement abîmé.
        return Verification("Mot de passe", ECHEC, f"fichier secret illisible : {erreur}")
    if not jetons.get("smtp_password"):
        return Verification("Mot de passe", ECHEC, "aucun mot de passe enregistre")
    systeme = systeme or sys.platform
    if systeme == "win32":
        return Verification("Mot de passe", OK, "chiffre DPAPI, dechiffrable par ce compte")
    chemin = Path(dossier) / "secret.dpapi" if dossier is not None else paths.chemin_secret()
    try:
        brut = chemin.read_bytes()
    except OSError as exc:
        return Verification("Mot de passe", AVERTISSEMENT,
                            f"fichier secret illisible : {exc}")
    try:
        contenu = base64.b64decode(brut, validate=True)
    except (binascii.Error, ValueError):
        return Verification("Mot de passe", AVERTISSEMENT,
                            f"{chemin} n'est pas du base64 : fichier abime, a ressaisir")
    if contenu == b"secret-service":
        return Verification(
            "Mot de passe", OK,
            "dans le trousseau du bureau (Secret Service), le fichier ne garde qu'un marqueur")
    mode = _droits_du_fichier(chemin)
    detail = _texte_fichier_secret(chemin, mode)
    if shutil.which("secret-tool") is None:
        detail += " ; secret-tool absent, installer libsecret-tools pour le trousseau"
    # Un fichier lisible par d'autres, ou dont les droits ne se lisent pas, est un
    # avertissement : la protection par les droits n'est alors pas démontrée.
    if mode is None or mode & 0o077:
        return Verification("Mot de passe", AVERTISSEMENT, detail)
    # Un fichier en clair, même en 0600, n'est pas chiffré : le diagnostic le dit et le
    # classe en avertissement, pas en succès.
    return Verification("Mot de passe", AVERTISSEMENT, detail)


VULNCHECK_URL = "https://api.vulncheck.com/v3/backup/vulncheck-kev"
#: Mesure du 15/12/2026 : reponse reelle de la sonde, 9 072 octets en deux blocs (gzip).
TAILLE_MAX_SONDE_VULNCHECK = 65536


def verifier_vulncheck(jetons: dict, session=None) -> Verification:
    """Le jeton VulnCheck est-il accepte ? Un appel leger, sans telecharger le catalogue.

    Le catalogue complet pese ~24 Mo ; le diagnostic n'a pas a le telecharger. L'API rend
    d'abord un petit JSON qui annonce l'archive (URL pre-signee et empreinte) : un GET borne
    prouve que le jeton est accepte. Un 401/403 est un echec ; un autre code, une reponse
    illisible ou une panne reseau est un avertissement, la collecte restant possible au run
    suivant.
    """
    jeton = str((jetons or {}).get("vulncheck_api_key") or "").strip()
    if not jeton:
        return Verification("VulnCheck", AVERTISSEMENT,
                            "aucune cle : la source est ignoree (console.vulncheck.com)")
    client = session or requests
    try:
        reponse = client.get(VULNCHECK_URL, timeout=10, stream=True, allow_redirects=False,
                             headers={"Accept": "application/json",
                                      "Authorization": f"Bearer {jeton}"})
        try:
            code = int(reponse.status_code)
            if code in (401, 403):
                return Verification("VulnCheck", ECHEC, f"jeton refuse (HTTP {code})")
            if code >= 400:
                return Verification("VulnCheck", AVERTISSEMENT,
                                    f"HTTP {code} : reessayer plus tard")
            # Une reponse HTTP chunked arrive en plusieurs blocs : `next()` ne lisait que le
            # premier et un JSON valide passait pour illisible. On accumule, plafonne.
            morceau = bytearray()
            for bloc in reponse.iter_content(8192):
                morceau.extend(bloc)
                if len(morceau) >= TAILLE_MAX_SONDE_VULNCHECK:
                    del morceau[TAILLE_MAX_SONDE_VULNCHECK:]
                    break
            morceau = bytes(morceau)
        finally:
            reponse.close()
    except requests.RequestException as exc:
        return Verification("VulnCheck", AVERTISSEMENT, f"reseau : {type(exc).__name__}")
    try:
        meta = json.loads(morceau or b"{}")
    except ValueError:
        return Verification("VulnCheck", AVERTISSEMENT,
                            "reponse illisible (portail captif ?)")
    data = meta.get("data") if isinstance(meta, dict) else None
    if not isinstance(data, list) or not data:
        return Verification("VulnCheck", AVERTISSEMENT, "reponse sans catalogue annonce")
    return Verification("VulnCheck", OK, "jeton accepte, catalogue annonce")


def verifier_fuseau(reglages: dict) -> Verification:
    nom = reglages.get("timezone")
    try:
        fuseau = ZoneInfo(nom)
    except Exception as exc:      # noqa: BLE001 - fuseau inconnu : c'est le diagnostic
        return Verification("Fuseau horaire", ECHEC, f"{nom} introuvable ({exc})")
    if str(fuseau) == "UTC" and nom != "UTC":
        return Verification("Fuseau horaire", AVERTISSEMENT,
                            f"{nom} resolu en UTC : tzdata manque ?")
    return Verification("Fuseau horaire", OK, str(fuseau))


def verifier_reseau(tester=None) -> Verification:
    """Le reseau existe-t-il ? La question porte sur les deux sondes fixes, pas sur les sources.

    Dire « aucune source joignable » alors qu'on n'a teste que deux temoins faisait croire a
    une panne de toutes les sources, et a un rapport qui ne pourrait pas partir.
    """
    tester = tester or runner.reseau_disponible
    return (Verification("Reseau", OK, "au moins une sonde temoin repond")
            if tester() else
            Verification("Reseau", ECHEC, "aucune sonde temoin ne repond"))


def verifier_smtp(reglages: dict, mot_de_passe: str, tester=None) -> Verification:
    if not mot_de_passe:
        return Verification("SMTP", AVERTISSEMENT, "verification impossible sans mot de passe")
    tester = tester or mail.verifier_connexion
    try:
        tester(reglages, mot_de_passe)
    except Exception as exc:      # noqa: BLE001 - tout echec se rapporte tel quel
        return Verification("SMTP", ECHEC, f"{type(exc).__name__}: {exc}")
    return Verification("SMTP", OK, "connexion et authentification acceptees")


def verifier_planificateur(existe=None, prochaine=None, existe_alerte=None) -> Verification:
    existe = existe or schedule.existe
    prochaine = prochaine or schedule.prochaine_execution
    existe_alerte = existe_alerte or (
        lambda: schedule.existe(schedule.NOM_TACHE_ALERTE))
    try:
        if not existe():
            return Verification("Planificateur", AVERTISSEMENT, "aucune tache enregistree")
        moment = prochaine()
        # La tache d'alerte est optionnelle : son absence n'est pas un defaut, mais son etat
        # merite d'etre dit, sinon un utilisateur croit recevoir des alertes qui n'existent pas.
        try:
            alerte = "alertes actives" if existe_alerte() else "alertes inactives"
        except Exception:         # noqa: BLE001
            alerte = "etat des alertes inconnu"
    except Exception as exc:      # noqa: BLE001 - planificateur indisponible
        return Verification("Planificateur", AVERTISSEMENT, f"{type(exc).__name__}: {exc}")
    return Verification("Planificateur", OK,
                        f"prochaine execution : {moment or 'inconnue'} · {alerte}")


def verifier_session_linux(linger=None, wsl=None) -> Verification:
    """Les timers systemd ne partent que si le gestionnaire utilisateur tourne.

    Sous Linux, `systemctl --user` arrête son gestionnaire dès qu'aucune session n'est ouverte.
    Un timer de 06:00 ne se déclenche alors jamais, sans que rien ne le signale : la tâche
    existe, elle est active, et elle ne part pas. `loginctl enable-linger` corrige cela.

    Dans WSL, la distribution s'arrête d'elle-même après quelques secondes d'inactivité : aucun
    réglage ne rend la planification fiable. Le dire vaut mieux que de le laisser découvrir.
    """
    linger = linger if linger is not None else plateforme.linger_actif
    wsl = wsl if wsl is not None else plateforme.dans_wsl
    try:
        dans_wsl = bool(wsl())
        actif = bool(linger())
    except Exception as exc:              # noqa: BLE001 - systemd absent ou refusant
        return Verification("Session systemd", AVERTISSEMENT, f"{type(exc).__name__}: {exc}")
    if dans_wsl:
        return Verification("Session systemd", AVERTISSEMENT,
                            "WSL arrete la distribution quand rien ne tourne : "
                            "les timers ne partiront pas seuls")
    if actif:
        return Verification("Session systemd", OK,
                            "linger actif : les timers partent sans session ouverte")
    utilisateur = os.environ.get("USER") or os.environ.get("LOGNAME") or "<utilisateur>"
    return Verification("Session systemd", AVERTISSEMENT,
                        f"linger inactif : les timers ne partiront pas sans session "
                        f"ouverte (loginctl enable-linger {utilisateur})")


def collecter(dossier: Path | None = None, *, reglages: dict | None = None,
              jetons: dict | None = None, tester_reseau=None,
              tester_smtp=None, tache_existe=None, prochaine=None) -> list[Verification]:
    dossier = dossier or paths.dossier_donnees()
    configuration_erreur = None
    if reglages is None:
        try:
            reglages = configuration.charger(dossier)
        except (OSError, ValueError) as exc:
            # Le diagnostic sert précisément quand un fichier édité à la main est cassé. Une
            # configuration illisible ne doit pas court-circuiter les autres sondes ni vider
            # la sortie machine de --doctor --json.
            configuration_erreur = exc
            reglages = dict(configuration.DEFAUTS)
    # Un fichier secret abime leve ici (base64 invalide, DPAPI refuse, droits retires). Le
    # diagnostic est justement ce qu'on lance quand quelque chose ne va pas : le laisser mourir
    # sur cette lecture supprimait le seul outil qui pouvait nommer la panne.
    secret_erreur = None
    if jetons is None:
        try:
            jetons = secrets.charger_jetons(dossier / "secret.dpapi")
        except Exception as exc:        # noqa: BLE001 - frontiere : le rapport doit se produire
            secret_erreur = exc
            jetons = {}
    mot_de_passe = jetons.get("smtp_password", "")
    moteur = verifier_moteur()
    # Ne jamais importer un moteur dont l'empreinte a échoué : l'import exécute du code.
    import_moteur = (verifier_import_moteur(dossier) if moteur.statut == OK
                     else Verification("Moteur importable", ECHEC,
                                       "import refusé : intégrité non vérifiée"))
    configuration_verifiee = verifier_configuration(reglages, dossier)
    if configuration_erreur is not None:
        configuration_verifiee = Verification(
            "Configuration", ECHEC, f"Configuration illisible : {configuration_erreur}")
    return [
        moteur,
        import_moteur,
        verifier_certificats(),
        verifier_dossier(dossier),
        configuration_verifiee,
        verifier_cles_en_clair(reglages),
        verifier_secret(jetons, erreur=secret_erreur, dossier=dossier),
        verifier_vulncheck(jetons),
        verifier_fuseau(reglages),
        verifier_reseau(tester_reseau),
        verifier_smtp(reglages, mot_de_passe, tester_smtp),
        verifier_planificateur(tache_existe, prochaine),
        *([verifier_session_linux()] if sys.platform != "win32" else []),
    ]


def rapport(verifications: list[Verification]) -> str:
    symboles = {OK: "[ok]   ", AVERTISSEMENT: "[!]    ", ECHEC: "[echec]"}
    lignes = [f"{symboles.get(v.statut, '[?]')} {v.nom:<20} {v.detail}" for v in verifications]
    echecs = sum(1 for v in verifications if v.statut == ECHEC)
    avertissements = sum(1 for v in verifications if v.statut == AVERTISSEMENT)
    lignes.append("")
    lignes.append(f"{len(verifications)} verifications, {echecs} echec(s), "
                  f"{avertissements} avertissement(s)")
    return "\n".join(lignes)


def rapport_json(verifications: list[Verification]) -> str:
    """Le même rapport en JSON stable : un script, une session SSH ou une CI le lisent.

    Les clés sont celles du rapport en texte (`nom`, `statut`, `detail`), et le résumé reprend
    les trois compteurs de la dernière ligne. Le schéma ne dépend pas de la plateforme : le
    nombre de vérifications, lui, varie (treize sous Linux, douze ailleurs).
    """
    from . import __version__

    echecs = sum(1 for v in verifications if v.statut == ECHEC)
    avertissements = sum(1 for v in verifications if v.statut == AVERTISSEMENT)
    donnees = {
        "version": __version__,
        "verifications": [
            {"nom": v.nom, "statut": v.statut, "detail": v.detail} for v in verifications
        ],
        "resume": {
            "total": len(verifications),
            "echecs": echecs,
            "avertissements": avertissements,
        },
    }
    return json.dumps(donnees, ensure_ascii=False, indent=2)


def executer(en_json: bool = False) -> int:
    """Mode `--doctor` : imprime le rapport et sort en erreur s'il y a un échec.

    `--json` ne change pas le mode : c'est le même `collecter()`, sérialisé au lieu d'être mis
    en tableau. Le journal reçoit toujours le texte lisible, jamais la sortie machine.
    """
    verifications = collecter()
    texte = rapport_json(verifications) if en_json else rapport(verifications)
    print(texte)
    journal = logging_setup.journaliser(paths.chemin_journal())
    journal.info("Diagnostic\n%s", rapport(verifications))
    return 1 if any(v.statut == ECHEC for v in verifications) else 0

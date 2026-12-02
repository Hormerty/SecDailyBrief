"""Configuration de l'application : réglages d'un côté, périmètre de l'autre.

Deux fichiers, et c'est volontaire :

* `config.json` porte les réglages de l'application — adresses, SMTP, fuseau, heure,
  fenêtre. C'est l'application qui le lit, personne d'autre ;
* `perimetre.json` contient exactement les trois sections que le moteur accepte
  (`countries`, `stack`, `targets`) et lui est passé par `CONFIG_FILE`. Le moteur refuse
  toute section inconnue, et c'est une qualité : on ne la dilue pas en y versant les
  réglages de l'interface.

**Un seul secret peut encore s'écrire ici**, et il est signalé : une clé du moteur héritée
d'une version antérieure à 1.7.9 garde sa copie lisible tant que la migration n'a pas eu
lieu, parce que l'effacer à la première sauvegarde la faisait disparaître sans un mot. Le
diagnostic la signale, et le journal la nomme à chaque réécriture. Tout le reste — mot de
passe SMTP, webhooks, jetons — vit dans le fichier chiffré par DPAPI.
"""
from __future__ import annotations

import contextlib
import json
import logging
import os
import re
import tempfile
from pathlib import Path

from . import plateforme

FUSEAU_PAR_DEFAUT = "Europe/Brussels"
#: Une adresse doit avoir un domaine et un point : « @ » seul et « a@b » ne recoivent rien.
#: `fullmatch` et non `match` : sans ancrage, « a@b.co, other@c.de » passait pour une adresse,
#: et le moteur la refusait quatre minutes plus tard, au run de 06:00. La virgule, le point-virgule
#: et le deux-points sont exclus : deux adresses collees ne doivent pas en former une.
ADRESSE_VALIDE = re.compile(r"[^@\s,;:]+@[^@\s,;:]+\.[^@\s,;:]{2,}")
HEURE_VALIDE = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")
SECURITES_SMTP = ("ssl", "starttls")
SECTIONS_PERIMETRE = ("countries", "stack", "targets")

DEFAUTS: dict = {
    "langue": None,                 # None = suivre Windows au premier lancement
    "email_user": "",
    "recipient_email": "",
    "smtp_host": "smtp.gmail.com",
    "smtp_port": None,
    "smtp_security": "ssl",
    "timezone": FUSEAU_PAR_DEFAUT,
    "window_hours": 27,
    "heure": "06:00",
    # Alerte immediate toutes les trois heures, en plus du rapport quotidien.
    "alertes_immediates": True,
    # Canaux de l'alerte : le courriel par defaut, les discussions sur demande.
    "alerte_mail": True,
    "alerte_slack": False,
    "alerte_discord": False,
    "alerte_telegram": False,
    "taille_texte": 10,
    # Un consentement donné une fois n'a pas à être redemandé à chaque retour sur la page.
    "consentement": False,
}


def chemin_config(dossier: Path) -> Path:
    return dossier / "config.json"


def chemin_perimetre(dossier: Path) -> Path:
    return dossier / "perimetre.json"


def _lire(chemin: Path) -> dict:
    """Contenu du fichier, ou ValueError si sa forme n'est pas celle attendue.

    L'appelant ne rattrape que `ValueError` : un fichier en lecture refusée (`OSError`) ou un
    JSON qui n'est pas un objet (`[]`, `null`, `"x"`) doivent donc arriver ici sous cette forme,
    sinon la fenêtre ne s'ouvre pas — exactement ce que le repli de `reglages_initiaux` promet
    d'éviter.
    """
    if not chemin.exists():
        return {}
    try:
        donnees = json.loads(chemin.read_text(encoding="utf-8-sig"))
    except OSError as exc:
        raise ValueError(f"{chemin.name} illisible ({exc.strerror or exc})") from exc
    except json.JSONDecodeError as exc:
        raise ValueError(f"{chemin.name} illisible (JSON invalide, ligne {exc.lineno})") from exc
    if not isinstance(donnees, dict):
        raise ValueError(f"{chemin.name} : objet JSON attendu, {type(donnees).__name__} trouve")
    return donnees


def _ecrire(chemin: Path, donnees: dict) -> None:
    """Écrit par fichier temporaire puis remplace : jamais de configuration à moitié écrite.

    `mkstemp` donne un nom imprevisible, une creation exclusive et le mode 0600 : le
    provisoire previsible d'avant pouvait etre detourne par un lien symbolique, et deux
    ecrivains simultanes (reglages et migration) se perdaient l'un l'autre.
    """
    chemin.parent.mkdir(parents=True, exist_ok=True)
    contenu = json.dumps(donnees, indent=2, ensure_ascii=False) + "\n"
    verrou = chemin.with_name(chemin.name + ".lock")
    with plateforme.verrou_fichier(verrou):
        descripteur, temporaire = tempfile.mkstemp(
            dir=str(chemin.parent), prefix=chemin.name + ".", suffix=".tmp")
        try:
            with os.fdopen(descripteur, "w", encoding="utf-8") as fichier:
                descripteur = None
                fichier.write(contenu)
                fichier.flush()
                os.fsync(fichier.fileno())
            os.replace(temporaire, chemin)
        except BaseException:
            # Disque plein, dossier en lecture seule, ou contenu non encodable : le provisoire
            # ne doit pas rester. `BaseException` comme dans `secrets.enregistrer`, sinon un
            # `UnicodeEncodeError` laissait un `config.json.<rand>.tmp` derriere lui.
            if descripteur is not None:
                os.close(descripteur)
            with contextlib.suppress(OSError):
                Path(temporaire).unlink()
            raise


def charger(dossier: Path) -> dict:
    """Réglages enregistrés, complétés par les valeurs par défaut."""
    config = dict(DEFAUTS)
    config.update(_lire(chemin_config(dossier)))
    return config


#: Clés lues par le moteur, rangées dans le magasin chiffré. Elles ne sont donc pas dans
#: DEFAUTS, mais `charger()` les rend quand elles ont été écrites à la main dans config.json :
#: les effacer à la première sauvegarde depuis l'interface faisait disparaître une clé sans un mot.
CLES_MOTEUR = ("nvd_api_key", "ransomware_api_key", "github_token")

#: Formes minimales des clés d'API. Elles sont facultatives ; ce qui est refusé, c'est ce qui ne
#: peut pas être une clé — guillemets collés avec, espace au milieu, valeur tronquée. Une faute
#: de frappe ici ne se voit qu'au run de 06:00 : NVD repasse à dix analyses et GitHub répond en
#: anonyme, sans que rien ne le dise. Ransomware.live ne publie pas de format stable : on n'y
#: exige qu'une forme de credential, jamais une longueur précise.
FORMES_CLES = {
    "nvd_api_key": re.compile(r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-"
                              r"[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$"),
    "github_token": re.compile(r"^(?:ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}"
                               r"|[0-9a-f]{40})$"),
    "ransomware_api_key": re.compile(r"^[A-Za-z0-9._~+/=-]{16,128}$"),
}


def enregistrer(dossier: Path, config: dict) -> None:
    reglages = {cle: valeur for cle, valeur in config.items() if cle in DEFAUTS}
    for cle in CLES_MOTEUR:
        if config.get(cle):
            reglages[cle] = config[cle]
            # La copie de compatibilité est un secret lisible : le journal la nomme, plutôt
            # que de laisser croire que ce fichier n'en contient jamais.
            logging.getLogger(__name__).warning(
                "%s ecrite en clair dans config.json : la ressaisir dans Reglages pour "
                "qu'elle rejoigne le magasin chiffre.", cle)
    _ecrire(chemin_config(dossier), reglages)


def _adresse_valide(valeur: str | None) -> bool:
    """Vrai si la valeur entiere est une adresse : `fullmatch`, jamais `match`."""
    return ADRESSE_VALIDE.fullmatch((valeur or "").strip()) is not None


def _entier(valeur) -> int | None:
    """Un réglage entier, ou None.

    `int()` accepte `True` (1) et `27.5` (27), alors que le moteur reçoit « True » ou « 27.5 »
    et retombe silencieusement sur son défaut : un réglage non entier doit être refusé ici, pas
    remplacé plus loin par une valeur que personne n'a écrite.
    """
    if isinstance(valeur, (bool, float)):
        return None
    try:
        return int(valeur)
    except (TypeError, ValueError):
        return None


def valider(config: dict) -> list[str]:
    """Liste des problèmes, en clair et dans l'ordre de l'écran. Vide = tout va bien."""
    problemes: list[str] = []
    # Une valeur non-chaine (`"heure": 600`, `"email_user": 5`) faisait lever `.strip()`
    # ou `.lower()` : la validation doit rendre un probleme, pas fermer l'application.
    expediteur = str(config.get("email_user") or "").strip()
    if not _adresse_valide(expediteur):
        problemes.append("courriel.expediteur")
    destinataire = str(config.get("recipient_email") or "").strip()
    if destinataire and not _adresse_valide(destinataire):
        problemes.append("courriel.destinataire")
    if not HEURE_VALIDE.match(str(config.get("heure") or "").strip()):
        problemes.append("planif.heure")
    heures = _entier(config.get("window_hours"))
    if heures is None or not 1 <= heures <= 168:
        problemes.append("planif.fenetre")
    if str(config.get("smtp_security") or "").lower() not in SECURITES_SMTP:
        # Ce n'est pas le mot de passe qui est en cause : afficher « Mot de passe d'application »
        # envoyait l'utilisateur corriger un champ qui n'avait rien de faux.
        problemes.append("courriel.securite")
    port = config.get("smtp_port")
    if port not in (None, ""):
        # `mail.port_effectif` fait `int(...)` : une valeur non numérique ne levait qu'au moment
        # du test d'envoi, avec un message qui ne nommait pas le port.
        numero = _entier(port)
        if numero is None or not 1 <= numero <= 65535:
            problemes.append("courriel.port")
    if not _fuseau_valide(config.get("timezone")):
        problemes.append("planif.fuseau")
    return problemes


def _fuseau_valide(nom: str | None) -> bool:
    from zoneinfo import ZoneInfo

    if not nom:
        return False
    try:
        ZoneInfo(nom)
    except Exception:       # noqa: BLE001 - nom de fuseau invalide, c'est le cas à traiter
        return False
    return True


#: Sentinelle du périmètre : `dict.get` ne distingue pas une section absente — le moteur prend
#: alors son défaut — d'une section présente et nulle, qu'il refuse à l'import. Les deux
#: passaient pour saines ici, et la faute n'arrivait qu'au run.
ABSENT = object()


def valider_perimetre(perimetre) -> list[str]:
    """Contrôle strict du fichier de périmètre, avant que le moteur ne le découvre.

    Le moteur refuse ce qu'il ne comprend pas, mais son message arrive au moment du run —
    quatre minutes après le clic, dans le journal. Ici, on le dit à l'ouverture, en nommant
    la section fautive.
    """
    if not isinstance(perimetre, dict):
        return ["le fichier doit contenir un objet JSON"]

    problemes: list[str] = []
    for cle in perimetre:
        if cle.startswith("_"):
            continue                    # commentaire libre, toléré
        if cle not in SECTIONS_PERIMETRE:
            problemes.append(f"section inconnue : {cle}")

    pays = perimetre.get("countries", ABSENT)
    if pays is not ABSENT and not isinstance(pays, dict):
        problemes.append("countries : objet attendu (code -> fiche)")

    stack = perimetre.get("stack", ABSENT)
    if stack is not ABSENT:
        if not isinstance(stack, dict):
            problemes.append("stack : objet attendu (nom -> liste de mots-clés)")
        else:
            for nom, mots in stack.items():
                if not isinstance(nom, str) or not nom.strip():
                    problemes.append("stack : nom de produit vide")
                # `null` est la suppression explicite d'un produit pour le moteur : la refuser
                # ici rendait impossible un fichier que le moteur, lui, accepte.
                if mots is None:
                    continue
                if (not isinstance(mots, list) or not mots
                        or not all(isinstance(mot, str) and mot.strip() for mot in mots)):
                    problemes.append(f"stack.{nom} : liste de mots-clés non vide attendue")

    cibles = perimetre.get("targets", ABSENT)
    if cibles is not ABSENT:
        if not isinstance(cibles, list):
            problemes.append("targets : liste attendue")
        elif not cibles:
            # Le moteur refuse une liste vide (`_liste_textes`) : l'accepter ici faisait
            # declarer sain un fichier qui echouait a 06:00.
            problemes.append("targets : liste non vide attendue")
        else:
            for position, cible in enumerate(cibles):
                if not isinstance(cible, str) or not cible.strip():
                    problemes.append(f"targets[{position}] : texte non vide attendu")

    return problemes


def charger_perimetre(dossier: Path) -> dict:
    """Périmètre enregistré, ou {} : le moteur retombera alors sur ses valeurs par défaut.

    Le fichier est rendu tel quel : filtrer les sections inconnues ici les rendait invisibles
    a `valider_perimetre`, qui declarait alors sain un fichier que le moteur refuse. C'est
    `enregistrer_perimetre` qui n'ecrit que les sections reconnues.
    """
    chemin = chemin_perimetre(dossier)
    if not chemin.exists():
        return {}
    return _lire(chemin)


def enregistrer_perimetre(dossier: Path, perimetre: dict) -> None:
    """N'écrit que les sections reconnues par le moteur ; une faute ici serait refusée au run."""
    propre = {cle: valeur for cle, valeur in perimetre.items() if cle in SECTIONS_PERIMETRE}
    _ecrire(chemin_perimetre(dossier), propre)


def canaux_invalides(actifs: dict[str, bool], valeurs: dict[str, str]
                     ) -> tuple[str, str] | None:
    """Premier canal actif qui ne peut pas fonctionner : ``(canal, raison)``, sinon ``None``.

    Un webhook et un jeton sont des secrets qu'on ne peut pas deviner : une faute de frappe ne se
    voit pas, elle se traduit par une alerte qui ne part jamais. Ces cas se refusent au moment de
    l'enregistrement, pas trois jours plus tard devant un silence.

    Seuls les canaux **actifs** sont contrôlés : une URL restée dans un champ décoché ne
    bloquait l'enregistrement que parce que la condition regardait la valeur sans regarder la
    case. Et le canal est rendu par la fonction, pour que le message le nomme sans le deviner.

    Telegram demande deux valeurs : le jeton dit qui parle, l'identifiant de conversation dit à
    qui. `runner.canaux_alerte` exige les deux et écarte le canal en silence quand l'un manque :
    un identifiant vide laissait donc un canal coché, muet, et sans le moindre message.
    """
    for nom in ("slack", "discord"):
        if not actifs.get(nom):
            continue
        valeur = (valeurs.get(nom) or "").strip()
        if not valeur:
            return (nom, "vide")
        # On refuse une adresse sans schema, pas une adresse en http : un webhook auto-heberge
        # (Mattermost, proxy interne) est legitimement en http, et le refuser casserait une
        # installation qui marche. La regle sert a attraper une faute de frappe, pas a imposer
        # une politique que le canal distant decide de toute facon.
        if not valeur.startswith(("http://", "https://")):
            return (nom, "url")
    if actifs.get("telegram"):
        jeton = (valeurs.get("telegram") or "").strip()
        if not jeton:
            return ("telegram", "vide")
        if ":" not in jeton or len(jeton) < 20:
            return ("telegram", "jeton")
        # L'identifiant de conversation : un nombre (toi), un nombre negatif (un groupe) ou
        # @nom_de_canal. On verifie la forme, pas l'existence : un identifiant bien forme mais
        # inconnu ne se detecte qu'a l'envoi, faute d'un bouton pour tester le canal.
        chat = (valeurs.get("telegram_chat") or "").strip()
        if not chat:
            return ("telegram", "vide")
        if not re.fullmatch(r"@\w+|-\d+|\d+", chat):
            return ("telegram", "chat")
    return None


def cle_api_invalide(nom: str, valeur: str) -> str | None:
    """None si la cle est vide ou plausible, sinon la raison (« cle »).

    Les trois cles sont facultatives : vide n'est pas une faute. Une valeur non vide doit avoir
    la forme du service, parce que c'est la seule chose verifiable sans appel reseau — NVD, GitHub
    et Ransomware.live ne disent qu'a l'usage qu'un jeton est faux, et ce sera au run de 06:00.
    """
    valeur = (valeur or "").strip()
    if not valeur:
        return None
    forme = FORMES_CLES.get(nom)
    if forme is None or forme.fullmatch(valeur) is None:
        return "cle"
    return None

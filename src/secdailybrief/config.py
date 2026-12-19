"""Configuration de l'application : réglages d'un côté, périmètre de l'autre.

Deux fichiers, et c'est volontaire :

* `config.json` porte les réglages de l'application - adresses, SMTP, fuseau, heure,
  fenêtre. C'est l'application qui le lit, personne d'autre ;
* `perimetre.json` contient exactement les trois sections que le moteur accepte
  (`countries`, `stack`, `targets`) et lui est passé par `CONFIG_FILE`. Le moteur refuse
  toute section inconnue, et c'est une qualité : on ne la dilue pas en y versant les
  réglages de l'interface.

**Un seul secret peut encore s'écrire ici**, et il est signalé : une clé du moteur héritée
d'une version antérieure à 1.7.9 garde sa copie lisible tant que la migration n'a pas eu
lieu, parce que l'effacer à la première sauvegarde la faisait disparaître sans un mot. Le
diagnostic la signale, et le journal la nomme à chaque réécriture. Tout le reste - mot de
passe SMTP, webhooks, jetons - passe par `secrets` : DPAPI sous Windows, trousseau du bureau
sous Linux, et à défaut un fichier 0600 en base64 non chiffré (voir docs/PROTECTION.md).
"""
from __future__ import annotations

import ipaddress
import json
import logging
import os
import re
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit

from . import plateforme, stockage
from .fuseau import FUSEAU_PAR_DEFAUT

#: Un hote est un nom DNS (labels alphanumeriques, tirets a l'interieur, point final tolere) ou un
#: litteral IPv6. Meme expression que `veille.HOTE_DNS` : une adresse sans hote ne livre rien, et
#: l'accepter ici faisait sauter le repli courriel cote moteur.
HOTE_DNS = re.compile(
    r"(?:[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?\.)*"
    r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?\.?")
#: Une adresse doit avoir un domaine et un point : « @ » seul et « a@b » ne recoivent rien.
#: `fullmatch` et non `match` : sans ancrage, « a@b.co, other@c.de » passait pour une adresse,
#: et le moteur la refusait quatre minutes plus tard, au run de 06:00. La virgule, le point-virgule
#: et le deux-points sont exclus : deux adresses collees ne doivent pas en former une.
ADRESSE_VALIDE = re.compile(r"[^@\s,;:]+@[^@\s,;:]+\.[^@\s,;:]{2,}")
HEURE_VALIDE = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")
SECURITES_SMTP = ("ssl", "starttls")
FORMATS_RAPPORT = ("texte", "html", "pdf", "jpg")
FORMATS_RAPPORT_DEFAUT = ("texte", "html")
SECTIONS_PERIMETRE = ("countries", "stack", "targets")
#: Messages qui ne concernent que la remise du courriel. L'aperçu local les ignore : il
#: doit pouvoir être généré avant toute configuration d'envoi, sans affaiblir le contrôle
#: des réglages qui changent réellement le rapport (fenêtre, fuseau, format).
MESSAGES_ENVOI = frozenset({
    "courriel.expediteur", "courriel.destinataire", "courriel.securite",
    "courriel.port", "courriel.serveur",
})


def _adresse_valide(valeur: str | None) -> bool:
    """Vrai si la valeur entiere est une adresse : `fullmatch`, jamais `match`."""
    texte = (valeur or "").strip()
    # Un octet NUL traverse le motif mais fait lever `Popen` (ou `putenv` sous Windows) plus
    # tard, hors de tout message nommant le champ : refuse ici, ou l'adresse est dite valide.
    if "\x00" in texte:
        return False
    # Un expediteur non ASCII n'est pas accepte par le chemin SMTP : le refuser ici plutot
    # que de laisser echouer l'envoi a 06:00 sur un UnicodeEncodeError.
    if not texte.isascii():
        return False
    return ADRESSE_VALIDE.fullmatch(texte) is not None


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


def _fuseau_valide(nom: str | None) -> bool:
    from zoneinfo import ZoneInfo

    if not nom:
        return False
    try:
        ZoneInfo(nom)
    except Exception:       # noqa: BLE001 - nom de fuseau invalide, c'est le cas à traiter
        return False
    return True


def _adresse_obligatoire(valeur) -> bool:
    return _adresse_valide(str(valeur or "").strip())


def _adresse_ou_vide(valeur) -> bool:
    texte = str(valeur or "").strip()
    return not texte or _adresse_valide(texte)


def _heure_valide(valeur) -> bool:
    return HEURE_VALIDE.match(str(valeur or "").strip()) is not None


def _securite_valide(valeur) -> bool:
    return str(valeur or "").lower() in SECURITES_SMTP


def formats_valides(valeur) -> bool:
    """Un format historique, un nom seul, ou une liste non vide de formats sans doublon."""
    if valeur is None:
        return True
    if isinstance(valeur, str):
        return valeur.strip().lower() in FORMATS_RAPPORT
    if isinstance(valeur, (list, tuple)):
        if not valeur:
            return False
        tries = []
        for element in valeur:
            if not isinstance(element, str) or element.strip().lower() not in FORMATS_RAPPORT:
                return False
            tries.append(element.strip().lower())
        return len(set(tries)) == len(tries)
    return False


def formats_effectifs(valeur) -> tuple[str, ...]:
    """Les formats réellement livrés.

    Les anciens réglages texte et pdf restent lisibles : ``texte`` était le courriel
    multipart texte + HTML, ``pdf`` le PDF seul. Une liste est une sélection explicite
    (par exemple ``["texte"]`` pour le seul texte brut).
    """
    if valeur is None:
        valeur = FORMATS_RAPPORT_DEFAUT
    if isinstance(valeur, str):
        choisi = valeur.strip().lower()
        if choisi == "texte":
            return ("texte", "html")
        return (choisi,) if choisi in FORMATS_RAPPORT else ()
    if isinstance(valeur, (list, tuple)):
        tries = {str(x).strip().lower() for x in valeur if isinstance(x, str)}
        return tuple(choisi for choisi in FORMATS_RAPPORT if choisi in tries)
    return ()


def formats_vers_env(valeur) -> str:
    """Sérialise la sélection pour la variable REPORT_FORMAT du moteur.

    Une liste est marquée par une virgule finale : ``["texte"]`` (texte seul) ne doit pas
    être relu comme l'ancienne valeur ``"texte"`` qui valait texte + HTML.
    """
    texte = ",".join(formats_effectifs(valeur))
    return texte + ("," if isinstance(valeur, (list, tuple)) else "")


def formats_depuis_env(brut: str | None) -> tuple[str, ...]:
    """Relit REPORT_FORMAT, y compris les anciennes valeurs texte/pdf."""
    texte = str(brut or "").strip()
    if not texte:
        return FORMATS_RAPPORT_DEFAUT
    if "," not in texte:
        return formats_effectifs(texte)
    return formats_effectifs([element for element in texte.split(",") if element.strip()])


def _format_valide(valeur) -> bool:
    # `None` est l'absence du champ dans un brouillon ou un ancien fichier : le defaut s'applique.
    return formats_valides(valeur)


def _booleen(valeur) -> bool:
    """Un consentement doit être un vrai booléen JSON, pas une chaîne.

    `None` est l'absence du champ, donc le défaut (False) : les dictionnaires partiels
    des tests et les anciens fichiers restent valides. Une chaîne, même `"false"`, est refusée.
    """
    return valeur is None or isinstance(valeur, bool)


def _entier_borne(mini: int, maxi: int, *, vide_permis: bool = False):
    """Un contrôle d'entier borné ; `vide_permis` accepte None et la chaîne vide."""
    def controle(valeur) -> bool:
        if vide_permis and valeur in (None, ""):
            return True
        nombre = _entier(valeur)
        return nombre is not None and mini <= nombre <= maxi
    return controle


@dataclass(frozen=True)
class Champ:
    """Un réglage déclaré une fois : son défaut, sa règle, et le message qui le nomme.

    `DEFAUTS` et `valider` se dérivent de cette liste, pour que les trois ne puissent plus
    diverger - c'est l'écart entre les défauts, la validation et ce que le moteur attend qui a
    produit A1 et A2. `controle` à None veut dire « déclaré, pas jugé » : l'interface contraint
    déjà la valeur, et le moteur a son propre défaut.
    """
    cle: str
    defaut: object
    controle: Callable[[object], bool] | None = None
    message: str = ""

    def problemes(self, valeur) -> str | None:
        """Le message du problème, ou None quand la valeur passe."""
        if self.controle is None or self.controle(valeur):
            return None
        return self.message


#: L'ordre est celui de l'écran : la boîte « réglages invalides » liste les champs ainsi.
CHAMPS: tuple[Champ, ...] = (
    Champ("langue", None),
    Champ("email_user", "", _adresse_obligatoire, "courriel.expediteur"),
    Champ("recipient_email", "", _adresse_ou_vide, "courriel.destinataire"),
    Champ("heure", "06:00", _heure_valide, "planif.heure"),
    Champ("window_hours", 27, _entier_borne(1, 168), "planif.fenetre"),
    # Ce n'est pas le mot de passe qui est en cause : afficher « Mot de passe d'application »
    # envoyait l'utilisateur corriger un champ qui n'avait rien de faux.
    Champ("smtp_security", "ssl", _securite_valide, "courriel.securite"),
    # `mail.port_effectif` fait `int(...)` : une valeur non numérique ne levait qu'au moment du
    # test d'envoi, avec un message qui ne nommait pas le port.
    Champ("smtp_port", None, _entier_borne(1, 65535, vide_permis=True), "courriel.port"),
    Champ("timezone", FUSEAU_PAR_DEFAUT, _fuseau_valide, "planif.fuseau"),
    Champ("smtp_host", "smtp.gmail.com",
          lambda v: v in (None, "") or _hote_valide(str(v).strip()), "courriel.serveur"),
    # Le rapport quotidien : plusieurs cases (corps texte/HTML et pieces PDF/JPG).
    Champ("format_rapport", FORMATS_RAPPORT_DEFAUT, _format_valide, "courriel.format"),
    # Alerte immédiate toutes les trois heures, en plus du rapport quotidien.
    Champ("alertes_immediates", True),
    # Canaux de l'alerte : le courriel par défaut, les discussions sur demande.
    Champ("alerte_mail", True),
    Champ("alerte_slack", False),
    Champ("alerte_discord", False),
    Champ("alerte_telegram", False),
    Champ("taille_texte", 10),
    # Un consentement donné une fois n'a pas à être redemandé à chaque retour sur la page.
    Champ("consentement", False),
    # Consentement explicite au webhook en clair : sans lui, la tâche planifiée perdait
    # WEBHOOKS_HTTP et le canal http devenait inutilisable hors du processus parent.
    Champ("webhooks_http", False, _booleen, "reglages.booleen"),
)

DEFAUTS: dict = {champ.cle: champ.defaut for champ in CHAMPS}


def chemin_config(dossier: Path) -> Path:
    return dossier / "config.json"


def chemin_perimetre(dossier: Path) -> Path:
    return dossier / "perimetre.json"


def _lire(chemin: Path) -> dict:
    """Contenu du fichier, ou ValueError si sa forme n'est pas celle attendue.

    L'appelant ne rattrape que `ValueError` : un fichier en lecture refusée (`OSError`) ou un
    JSON qui n'est pas un objet (`[]`, `null`, `"x"`) doivent donc arriver ici sous cette forme,
    sinon la fenêtre ne s'ouvre pas - exactement ce que le repli de `reglages_initiaux` promet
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

    Le geste lui-même (provisoire privé, `fsync`, renommage, reprise sous Windows) vit dans
    `stockage.ecrire_atomique`, comme pour les secrets et l'historique. Le verrou reste ici : il
    couvre aussi la relecture qui précède certaines écritures.
    """
    chemin.parent.mkdir(parents=True, exist_ok=True)
    contenu = json.dumps(donnees, indent=2, ensure_ascii=False) + "\n"
    verrou = chemin.with_name(chemin.name + ".lock")
    with plateforme.verrou_fichier(verrou):
        stockage.ecrire_atomique(chemin, contenu)


def charger(dossier: Path) -> dict:
    """Réglages enregistrés, complétés par les valeurs par défaut."""
    config = dict(DEFAUTS)
    config.update(_lire(chemin_config(dossier)))
    return config


#: Clés lues par le moteur, rangées dans le magasin chiffré. Elles ne sont donc pas dans
#: DEFAUTS, mais `charger()` les rend quand elles ont été écrites à la main dans config.json :
#: les effacer à la première sauvegarde depuis l'interface faisait disparaître une clé sans un mot.
CLES_MOTEUR = ("nvd_api_key", "ransomware_api_key", "github_token", "vulncheck_api_key")

#: Formes minimales des clés d'API. Elles sont facultatives ; ce qui est refusé, c'est ce qui ne
#: peut pas être une clé - guillemets collés avec, espace au milieu, valeur tronquée. Une faute
#: de frappe ici ne se voit qu'au run de 06:00 : NVD repasse à dix analyses et GitHub répond en
#: anonyme, sans que rien ne le dise. Ransomware.live ne publie pas de format stable : on n'y
#: exige qu'une forme de credential, jamais une longueur précise.
FORMES_CLES = {
    "nvd_api_key": re.compile(r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-"
                              r"[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$"),
    "github_token": re.compile(r"^(?:ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}"
                               r"|[0-9a-f]{40})$"),
    "ransomware_api_key": re.compile(r"^[A-Za-z0-9._~+/=-]{16,128}$"),
    # Jeton Community VulnCheck : chaine opaque d'une soixantaine de caracteres. On n'exige
    # qu'une forme de credential, comme pour Ransomware.live : le service ne documente pas
    # de format stable, et une longueur fausse refuserait un jeton valide.
    "vulncheck_api_key": re.compile(r"^[A-Za-z0-9._~+/=-]{20,200}$"),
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


def valider(config: dict, *, exiger_envoi: bool = True) -> list[str]:
    """Liste des problèmes, dans l'ordre de l'écran. Vide = tout va bien.

    Les règles viennent de `CHAMPS` : un réglage déclaré sans contrôle est accepté tel quel, et
    un contrôle sans message est une erreur de déclaration - le test le vérifie. Une valeur
    non-chaîne (`"email_user": 5`, `"heure": 600`) doit rendre un problème, pas fermer
    l'application : chaque contrôle convertit avant de juger. `exiger_envoi=False` réserve
    les erreurs de remise à l'aperçu local, qui n'ouvre ni SMTP ni boîte de réception.
    """
    problemes: list[str] = []
    for champ in CHAMPS:
        souci = champ.problemes(config.get(champ.cle))
        if souci is not None and (exiger_envoi or souci not in MESSAGES_ENVOI):
            problemes.append(souci)
    return problemes


#: Sentinelle du périmètre : `dict.get` ne distingue pas une section absente - le moteur prend
#: alors son défaut - d'une section présente et nulle, qu'il refuse à l'import. Les deux
#: passaient pour saines ici, et la faute n'arrivait qu'au run.
ABSENT = object()


def valider_perimetre(perimetre) -> list[str]:
    """Contrôle strict du fichier de périmètre, avant que le moteur ne le découvre.

    Le moteur refuse ce qu'il ne comprend pas, mais son message arrive au lancement du run,
    dans le journal. Ici, on le dit à l'ouverture, en nommant la section fautive.

    Les règles sont celles de `veille.valider_configuration` : une fiche pays sans `links`,
    un lien en http, des mots-clés vides ou une section inconnue étaient acceptés ici et
    refusés au run de 06:00 (A15-M3).
    """
    if not isinstance(perimetre, dict):
        return ["le fichier doit contenir un objet JSON"]

    problemes: list[str] = []
    for cle in perimetre:
        if cle not in SECTIONS_PERIMETRE:
            problemes.append(f"section inconnue : {cle}")

    pays = perimetre.get("countries", ABSENT)
    if pays is not ABSENT:
        if not isinstance(pays, dict):
            problemes.append("countries : objet attendu (code -> fiche)")
        else:
            for code, fiche in pays.items():
                if fiche is None:       # suppression explicite, comme le moteur
                    continue
                ou = f"countries.{code}"
                if not isinstance(fiche, dict):
                    problemes.append(f"{ou} : objet attendu")
                    continue
                manquants = {"flag", "name", "links", "keywords"} - set(fiche)
                if manquants:
                    problemes.append(
                        f"{ou} : champ(s) manquant(s) : {', '.join(sorted(manquants))}")
                    continue
                for champ in ("flag", "name"):
                    if not isinstance(fiche[champ], str) or not fiche[champ].strip():
                        problemes.append(f"{ou}.{champ} : texte non vide attendu")
                liens = fiche["links"]
                if not isinstance(liens, list) or not liens:
                    problemes.append(f"{ou}.links : liste de [libelle, url https] attendue")
                else:
                    for position, lien in enumerate(liens):
                        valide = (isinstance(lien, list) and len(lien) == 2
                                  and all(isinstance(x, str) for x in lien)
                                  and lien[1].startswith("https://"))
                        if not valide:
                            problemes.append(
                                f"{ou}.links[{position}] : [libelle, url https] attendu")
                mots = fiche["keywords"]
                if not isinstance(mots, list) or not mots:
                    problemes.append(f"{ou}.keywords : liste non vide attendue")
                else:
                    for position, mot in enumerate(mots):
                        if not isinstance(mot, str) or not mot.strip():
                            problemes.append(
                                f"{ou}.keywords[{position}] : texte non vide attendu")

    stack = perimetre.get("stack", ABSENT)
    if stack is not ABSENT:
        if not isinstance(stack, dict):
            problemes.append("stack : objet attendu (nom -> liste de mots-clés)")
        else:
            for nom, mots in stack.items():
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


def _hote_valide(hote: str) -> bool:
    """Vrai pour un nom DNS ou un litteral IPv6, faux pour tout le reste.

    Meme regle que `veille._hote_valide` : un espace, un label vide ou un `%` n'est pas un hote.
    """
    if not hote:
        return False
    if "%" in hote:                       # zone ID IPv6 (`fe80::1%eth0`) : pas un hote de webhook
        return False
    if ":" in hote:                       # IPv6 : urlsplit a retire les crochets
        try:
            ipaddress.ip_address(hote)
        except ValueError:
            return False
        return True
    if len(hote.rstrip(".")) > 253:       # longueur maximale d'un nom DNS
        return False
    return HOTE_DNS.fullmatch(hote) is not None


def _http_autorise(reglages: dict | None = None) -> bool:
    """Exception explicite pour un webhook auto-heberge en http (Mattermost, reseau interne).

    Le consentement se donne dans l'assistant et se conserve dans config.json : la tache
    planifiee ne recoit pas l'environnement du parent. WEBHOOKS_HTTP reste lu pour les
    installations existantes et les executions en ligne de commande.
    """
    if reglages and reglages.get("webhooks_http") is True:
        return True
    return os.environ.get("WEBHOOKS_HTTP", "").strip() == "1"


def _webhook_utilisable(url: str, reglages: dict | None = None) -> bool:
    """Vrai si l'URL est en https (ou en http avec l'exception explicite) et bien formee.

    `startswith` acceptait `http://:8080` : le webhook ne peut rien livrer, l'utilisateur croit
    le canal configuré, et le moteur le refuse désormais à l'envoi. La règle est la même que
    `veille._cible_utilisable`. Le http est refusé par défaut : l'URL du webhook *est* le
    secret, et le texte des alertes la suit ; il faut poser WEBHOOKS_HTTP=1.
    """
    try:
        morceaux = urlsplit(url.strip())
        port = morceaux.port
    except ValueError:
        return False
    if morceaux.netloc.endswith(":"):     # port vide : `http://host:`
        return False
    schema_ok = morceaux.scheme == "https" or (
        morceaux.scheme == "http" and _http_autorise(reglages))
    return (schema_ok
            and _hote_valide(morceaux.hostname or "")
            and (port is None or 0 < port < 65536))


def canaux_invalides(actifs: dict[str, bool], valeurs: dict[str, str],
                     reglages: dict | None = None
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
        if not _webhook_utilisable(valeur, reglages):
            if webhook_non_chiffre(valeur) and not _http_autorise(reglages):
                return (nom, "non_chiffre")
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


def webhook_non_chiffre(url: str) -> bool:
    """Vrai si l'URL du webhook est en http : le secret et le contenu voyagent en clair.

    L'usage est permis (Mattermost ou proxy interne auto-hébergé), mais il mérite une
    confirmation explicite : l'URL *est* le secret, et le texte des alertes la suit.
    """
    try:
        return urlsplit((url or "").strip()).scheme.lower() == "http"
    except ValueError:
        # `urlsplit("http://[::1")` lève : une adresse malformée n'est pas un webhook http.
        return False


def webhooks_en_clair(actifs: dict[str, bool], valeurs: dict[str, str]) -> bool:
    """Vrai si un webhook Slack ou Discord actif est en http (logique pure, sans tkinter)."""
    return any(
        bool(actifs.get(canal)) and webhook_non_chiffre(valeurs.get(canal) or "")
        for canal in ("slack", "discord")
    )


def cle_api_invalide(nom: str, valeur: str) -> str | None:
    """None si la cle est vide ou plausible, sinon la raison (« cle »).

    Les trois cles sont facultatives : vide n'est pas une faute. Une valeur non vide doit avoir
    la forme du service, parce que c'est la seule chose verifiable sans appel reseau - NVD, GitHub
    et Ransomware.live ne disent qu'a l'usage qu'un jeton est faux, et ce sera au run de 06:00.
    """
    valeur = (valeur or "").strip()
    if not valeur:
        return None
    forme = FORMES_CLES.get(nom)
    if forme is None or forme.fullmatch(valeur) is None:
        return "cle"
    return None

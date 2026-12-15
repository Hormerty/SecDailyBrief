"""Implémentation Linux : trousseau du bureau, verrou de fichier, XDG.

Le chiffrement n'a pas d'équivalent exact de DPAPI. Trois cas, du meilleur au plus modeste :

* **Secret Service** (`secret-tool`, paquet `libsecret-tools`) : le secret est rangé dans le
  trousseau de la session, déverrouillé avec la connexion. C'est le bon cas.
* **Fichier en 0600** : sans trousseau - machine sans bureau, conteneur, serveur - le secret
  est écrit lisible par le seul propriétaire. C'est plus faible que DPAPI, et le diagnostic
  doit le dire plutôt que de laisser croire à l'équivalent.
* **Aucun des deux** : le fichier est écrit quand même, avec les mêmes droits, mais un
  avertissement est journalisé.

Le format de fichier reste base64 du secret, comme sous Windows : un même fichier de données
reste lisible des deux côtés, à ceci près que le contenu n'est plus chiffré par le système.
"""
from __future__ import annotations

import contextlib
import fcntl
import logging
import os
import shutil
import stat
import subprocess
import tempfile
from pathlib import Path

log = logging.getLogger(__name__)

NOM = "trousseau du bureau (Secret Service)"
ATTRIBUTS = ("service", "SecDailyBrief")

#: Vrai si `secret-tool` est présent : le diagnostic s'en sert pour être honnête.
TROUSSEAU_DISPONIBLE = shutil.which("secret-tool") is not None

#: Mesure du 15/12/2026 : `loginctl show-user -p Linger -- <utilisateur>` repond en 4 a 4,6 ms.
#: 5 s couvre un bus systemd charge sans transformer une panne en gel de l'interface.
DELAI_LOGINCTL = 5


def _secret_tool(*arguments: str, entree: str | None = None) -> subprocess.CompletedProcess:
    """Appelle secret-tool. Le secret passe par l'entrée standard, jamais par la ligne de
    commande : un argument serait lisible dans ps par tout utilisateur de la machine.

    store attend le secret sur son entrée standard ; le passer en argument levait de toute
    façon un TypeError, relevé par CodeQL le 27 novembre 2026.
    """
    return subprocess.run(["secret-tool", *arguments], capture_output=True, check=False,
                          timeout=5,
                          input=None if entree is None else entree.encode("utf-8"))


def _cle() -> list[str]:
    utilisateur = os.environ.get("USER") or os.environ.get("LOGNAME") or "utilisateur"
    attributs: list[str] = []
    for etiquette, valeur in (ATTRIBUTS, ("account", utilisateur)):
        attributs.extend([etiquette, valeur])
    return attributs


def chiffrer(texte: str) -> bytes:
    """Range le secret dans le trousseau s'il existe, sinon le rend tel quel.

    Le fichier appelant fait `base64(chiffrer(...))` : sans trousseau, il contient donc du
    base64 de clair, protégé par les droits du fichier (0600) - ce que le diagnostic annonce.
    """
    if TROUSSEAU_DISPONIBLE:
        try:
            resultat = _secret_tool("store", "--label=SecDailyBrief", *_cle(), entree=texte)
        except (OSError, subprocess.TimeoutExpired) as exc:
            log.warning("Trousseau : secret-tool store impossible (%s) ; repli en clair", exc)
        else:
            if resultat.returncode == 0:
                # Le trousseau a le secret ; le fichier ne garde qu'un marqueur.
                return b"secret-service"
            log.warning("Trousseau : secret-tool store a echoue (code %s) ; repli en clair",
                        resultat.returncode)
    else:
        log.warning("Trousseau : secret-tool absent ; le secret est ecrit en clair (0600)")
    return texte.encode("utf-8")


def dechiffrer(chiffre: bytes) -> str:
    # Le trousseau n'est consulte que s'il est le depositaire, c'est-a-dire si le fichier ne
    # contient que le marqueur. Le consulter des que secret-tool existe laissait une entree
    # perimee l'emporter sur le contenu du fichier : mot de passe SMTP refuse sans explication.
    if chiffre == b"secret-service":
        try:
            resultat = _secret_tool("lookup", *_cle())
        except (OSError, subprocess.TimeoutExpired) as exc:
            # `_secret_tool` a un delai : un trousseau verrouille ne repond pas. Sans cette
            # conversion, l'exception remontait telle quelle - `TimeoutExpired` n'est pas un
            # `OSError` - jusqu'au demarrage, qui ne l'attendait pas : la fenetre ne s'ouvrait
            # plus. Les appelants rattrapent `OSError` pour proposer de ressaisir le secret.
            raise OSError(f"trousseau injoignable (session verrouillee ?) : {exc}") from exc
        if resultat.returncode == 0 and resultat.stdout:
            return resultat.stdout.decode("utf-8")
        raise OSError("secret absent du trousseau (session verrouillee ?)")
    return chiffre.decode("utf-8")


def oublier_secret() -> None:
    """Retire le secret du trousseau, s'il y est.

    Sans cela, « supprimer toutes mes données » effaçait le fichier et laissait le mot de
    passe dans le trousseau, où il restait lisible par la session ouverte.
    """
    if not TROUSSEAU_DISPONIBLE:
        return
    try:
        resultat = _secret_tool("clear", *_cle())
    except (OSError, subprocess.TimeoutExpired) as exc:
        # On leve : l'appelant (« supprimer toutes mes donnees ») rapporte ce qui reste au lieu
        # de laisser croire que le mot de passe est parti du trousseau.
        raise OSError(f"trousseau injoignable : {exc}") from exc
    if resultat.returncode != 0:
        # Un code non nul ne distingue pas une entree absente (cas normal) d'un refus : un
        # `lookup` tranche. S'il rend encore le secret, « supprimer mes donnees » doit le dire
        # au lieu de laisser le mot de passe dans le trousseau.
        try:
            reste = _secret_tool("lookup", *_cle())
        except (OSError, subprocess.TimeoutExpired) as exc:
            raise OSError(f"trousseau : etat inconnu apres un clear en echec ({exc})") from exc
        if reste.returncode == 0 and reste.stdout:
            raise OSError("trousseau : le secret n'a pas pu etre retire")
        if reste.stderr.strip():
            # Un `lookup` qui echoue en s'expliquant (D-Bus absent, session verrouillee) ne dit
            # pas « pas d'entree » : on ne peut pas conclure, et le taire laisserait le mot de
            # passe dans le trousseau sans un mot a l'utilisateur.
            raise OSError("trousseau : etat inconnu, verifiez que le mot de passe n'y est plus")
        # Code non nul, aucune sortie, aucun message : c'etait bien « rien a supprimer ».
        log.warning("Trousseau : secret-tool clear a rendu %s, aucune entree restante",
                    resultat.returncode)


@contextlib.contextmanager
def verrou_fichier(chemin: Path):
    """Verrou exclusif pris par le système, relâché à la mort du processus.

    Contrairement à un verrou par création de fichier, il ne peut pas rester orphelin : le
    noyau le libère quand le processus disparaît, même tué. Deux écrivains attendent donc
    vraiment leur tour, et personne n'a à reprendre le verrou d'un autre.
    """
    chemin.parent.mkdir(parents=True, exist_ok=True)
    drapeaux = os.O_CREAT | os.O_RDWR
    if hasattr(os, "O_NOFOLLOW"):
        drapeaux |= os.O_NOFOLLOW          # un lien symbolique ne detourne pas le verrou
    descripteur = os.open(chemin, drapeaux, 0o600)
    try:
        fcntl.flock(descripteur, fcntl.LOCK_EX)
        yield
    finally:
        with contextlib.suppress(OSError):
            fcntl.flock(descripteur, fcntl.LOCK_UN)
        os.close(descripteur)


def _dossier_verrou_repli() -> Path:
    """Repli deterministe et prive quand le dossier de /tmp a ete prepare par un autre compte.

    `mkdtemp` donnait un dossier unique par appel : deux processus prenaient deux verrous et
    repartaient tous deux avec True. Un chemin fixe sous le domicile de l'utilisateur rend
    l'exclusion a nouveau possible.
    """
    base = Path(os.environ.get("XDG_STATE_HOME") or (Path.home() / ".local" / "state"))
    dossier = base / "SecDailyBrief"
    if not dossier.is_symlink():
        dossier.mkdir(mode=0o700, parents=True, exist_ok=True)
    # `mkdir` ne change rien a un dossier existant : un repli deja la, et trop ouvert, laissait
    # un autre compte detourner le verrou. On le resserre, puis on verifie ; si ce n'est pas
    # possible (dossier d'un autre compte), on refuse plutot que de courir sans exclusion.
    info = dossier.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid():
        raise OSError(f"dossier de verrou non prive : {dossier}")
    if info.st_mode & 0o077:
        with contextlib.suppress(OSError):
            os.chmod(dossier, 0o700)
        info = dossier.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid():
        raise OSError(f"dossier de verrou non prive : {dossier}")
    if info.st_mode & 0o077:
        raise OSError(f"dossier de verrou non prive : {dossier}")
    return dossier


@contextlib.contextmanager
def verrou_instance(nom: str = "SecDailyBrief"):
    """Verrou de fichier : `flock` le relâche à la mort du processus, même tué.

    Le nom Windows (`Local\\SecDailyBrief`) est réduit à un nom de fichier portable, et placé
    dans le dossier temporaire de l'utilisateur.
    """
    propre = nom.replace("\\", "_").replace("/", "_").strip("_") or "SecDailyBrief"
    # Un verrou partage dans /tmp : le second utilisateur ne peut pas ouvrir le fichier 0600 du
    # premier (PermissionError non rattrapee au demarrage), et les deux se disputent le meme
    # verrou. On le range donc dans un dossier propre a l'utilisateur.
    dossier = os.environ.get("XDG_RUNTIME_DIR") or tempfile.gettempdir()
    propre_dossier = Path(dossier) / f"sdb-{os.getuid()}"
    # `mode=0o700` ne s'applique qu'a la creation : un dossier prepare par un autre compte
    # dans un /tmp partage garde ses droits, et le nom est previsible. On le verifie, puis on
    # se replie sur un dossier prive que personne n'a pu preparer.
    try:
        propre_dossier.mkdir(mode=0o700, parents=True, exist_ok=True)
        info = propre_dossier.lstat()
    except OSError:
        propre_dossier = _dossier_verrou_repli()
    else:
        if (not stat.S_ISDIR(info.st_mode)
                or info.st_uid != os.getuid()
                or info.st_mode & 0o077):
            propre_dossier = _dossier_verrou_repli()
    chemin = propre_dossier / f".{propre}.lock"
    drapeaux = os.O_CREAT | os.O_RDWR
    if hasattr(os, "O_NOFOLLOW"):
        drapeaux |= os.O_NOFOLLOW          # un lien symbolique ne detourne pas le verrou
    descripteur = os.open(chemin, drapeaux, 0o600)
    try:
        try:
            fcntl.flock(descripteur, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            yield False
            return
        try:
            yield True
        finally:
            fcntl.flock(descripteur, fcntl.LOCK_UN)
    finally:
        os.close(descripteur)


def dossier_donnees() -> Path | None:
    """XDG : `~/.local/share/SecDailyBrief`, ou `$XDG_DATA_HOME` s'il est défini."""
    base = os.environ.get("XDG_DATA_HOME")
    racine = Path(base) if base else Path.home() / ".local" / "share"
    return racine / "SecDailyBrief"


def dans_wsl() -> bool:
    """Vrai si l'on tourne dans WSL : la distribution s'arrete quand rien ne tourne."""
    try:
        return "microsoft" in Path("/proc/version").read_text(encoding="utf-8").lower()
    except OSError:
        return False


def _appel_loginctl(utilisateur: str) -> subprocess.CompletedProcess:
    """Interroge loginctl avec une echeance ; le test reel passe par le meme chemin."""
    return subprocess.run(
        ["loginctl", "show-user", "-p", "Linger", "--", utilisateur],
        capture_output=True, text=True, check=False, timeout=DELAI_LOGINCTL,
    )


def linger_actif() -> bool:
    """Vrai si le gestionnaire systemd de l'utilisateur survit a la fermeture de session."""
    import pwd

    utilisateur = os.environ.get("USER") or os.environ.get("LOGNAME") or ""
    if not utilisateur:
        with contextlib.suppress(KeyError):
            utilisateur = pwd.getpwuid(os.getuid()).pw_name
    if not utilisateur or utilisateur.startswith("-"):
        return False
    try:
        resultat = _appel_loginctl(utilisateur)
    except (OSError, subprocess.TimeoutExpired):
        return False
    return resultat.stdout.strip().lower() == "linger=yes"

"""Inscription dans le Planificateur de tâches de Windows.

La tâche n'est pas créée par `schtasks /Create /SC DAILY` mais par un XML complet, pour
deux raisons qu'aucune option de ligne de commande ne couvre :

* **StartWhenAvailable** : si le PC était éteint à 06:00, la tâche quotidienne se déclenche au
  premier réveil. Sans ça, un portable fermé le matin ne produit aucun rapport. La tâche
  d'alerte, elle, ne rattrape pas : au démarrage, le rapport qui vient de partir tient le
  verrou, et l'alerte n'ouvrirait une fenêtre que pour se faire refuser.
* **Repetition** : une relance toutes les 15 minutes pendant deux heures. C'est la fenêtre
  de reprise qui rattrape un réseau pas encore monté au réveil ; le garde-fou « un seul
  rapport par jour » du moteur rend ces relances inoffensives.
"""
from __future__ import annotations

import ntpath
import os
import subprocess
import sys
import tempfile
from datetime import datetime, timedelta
from pathlib import Path
from xml.etree import ElementTree
from xml.sax.saxutils import escape

from . import noms

NOM_TACHE = "SecDailyBrief"
NOM_TACHE_ALERTE = "SecDailyBrief-Alerte"
#: Le nom part dans une commande PowerShell et dans les unites systemd : le controle est
#: partage avec `planificateur_linux` dans `noms.py`.
NOM_VALIDE = noms.NOM_VALIDE
HEURES_ALERTE = 3   # même cadence que le workflow `alerte.yml` du dépôt du moteur
XML_VERSION = "1.2"
NS = "http://schemas.microsoft.com/windows/2004/02/mit/task"
DECLARATION = '<?xml version="1.0" encoding="UTF-16"?>\n'
DRAPEAUX = 0x08000000  # CREATE_NO_WINDOW : pas de console qui clignote
#: Mesure du 15/12/2026 sur ce poste : /Query /TN 32 a 40 ms, /Query complet 523 a 534 ms.
#: 15 s laisse une large marge a la creation et a la suppression, qui portent le meme XML.
DELAI_SCHTASKS = 15


def _prochaine_heure(heure: str, maintenant: datetime | None = None) -> datetime:
    """La prochaine occurrence de cette heure locale, jamais dans le passé.

    L'ancien calcul prenait aujourd'hui quelle que soit l'heure : choisir 06:00 à 14:00 posait
    une borne passée, et `StartWhenAvailable` pouvait lancer un envoi à l'installation.
    """
    maintenant = maintenant or datetime.now()
    debout = maintenant.replace(hour=int(heure.split(":")[0]),
                                minute=int(heure.split(":")[1]), second=0, microsecond=0)
    if debout <= maintenant:
        debout += timedelta(days=1)
    return debout


def _prochain_creneau(minute: int = 17, maintenant: datetime | None = None) -> datetime:
    """La prochaine occurrence de `minute` minutes après l'heure, jamais dans le passé.

    Une borne passée sur la tâche d'alerte pouvait déclencher un passage immédiat ; un premier
    créneau dans l'heure qui suit garde la cadence sans envoyer d'alerte à l'installation.
    """
    maintenant = maintenant or datetime.now()
    debout = maintenant.replace(minute=minute, second=0, microsecond=0)
    if debout <= maintenant:
        debout += timedelta(hours=1)
    return debout


def construire_xml(executable: Path, heure: str = "06:00", arguments: str = "--run",
                   repetition_minutes: int = 15, duree_reprise_minutes: int = 120,
                   debut: datetime | None = None) -> str:
    """Corps XML de la tâche quotidienne, avec reprise et relances.

    La déclaration `<?xml …?>` n'est pas incluse : elle est ajoutée à l'écriture, avec
    l'encodage réellement utilisé par le fichier. Une déclaration qui ne correspond pas à
    l'encodage du fichier est refusée par le Planificateur, et c'est exactement l'erreur
    qu'on a eue la première fois.
    """
    # L'heure est celle de la machine, pas celle du fuseau choisi dans l'assistant : le
    # planificateur Windows ne connait que l'heure locale du poste. Le fuseau, lui, part au
    # moteur et decide de ce qu'est « aujourd'hui » (journee, fenetre de 27 h, dates du rapport).
    # Choisir Asia/Tokyo ne deplace donc pas le declencheur, seulement la journee du moteur.
    debut = debut or _prochaine_heure(heure)
    return f"""<Task version="{XML_VERSION}" xmlns="{NS}">
  <RegistrationInfo>
    <Description>SecDailyBrief - rapport de veille quotidien</Description>
  </RegistrationInfo>
  <Triggers>
    <CalendarTrigger>
      <StartBoundary>{debut:%Y-%m-%dT%H:%M:%S}</StartBoundary>
      <Enabled>true</Enabled>
      <ScheduleByDay>
        <DaysInterval>1</DaysInterval>
      </ScheduleByDay>
      <Repetition>
        <Interval>PT{repetition_minutes}M</Interval>
        <Duration>PT{duree_reprise_minutes}M</Duration>
        <StopAtDurationEnd>true</StopAtDurationEnd>
      </Repetition>
    </CalendarTrigger>
  </Triggers>
  <Principals>
    <Principal id="Author">
      <LogonType>InteractiveToken</LogonType>
      <RunLevel>LeastPrivilege</RunLevel>
    </Principal>
  </Principals>
  <Settings>
    <MultipleInstancesPolicy>IgnoreNew</MultipleInstancesPolicy>
    <DisallowStartIfOnBatteries>false</DisallowStartIfOnBatteries>
    <StopIfGoingOnBatteries>false</StopIfGoingOnBatteries>
    <StartWhenAvailable>true</StartWhenAvailable>
    <RunOnlyIfNetworkAvailable>true</RunOnlyIfNetworkAvailable>
    <ExecutionTimeLimit>PT30M</ExecutionTimeLimit>
    <Enabled>true</Enabled>
  </Settings>
  <Actions Context="Author">
    <Exec>
      <Command>{escape(f'"{executable}"')}</Command>
      <Arguments>{escape(arguments)}</Arguments>
    </Exec>
  </Actions>
</Task>
"""


def construire_xml_alerte(executable: Path, heures: int = HEURES_ALERTE,
                          arguments: str = "--alerte",
                          debut: datetime | None = None) -> str:
    """Corps XML de la tâche d'alerte immédiate, relancée toutes les `heures`.

    Distincte de la tâche quotidienne : celle-ci porte un rapport à 06:00 avec une fenêtre de
    reprise, celle-là tourne en boucle et n'écrit que si une faille dépasse le seuil d'alerte.
    `MultipleInstancesPolicy` à IgnoreNew évite qu'un passage lent se superpose au suivant.
    """
    debut = debut or _prochain_creneau(17)
    return f"""<Task version="{XML_VERSION}" xmlns="{NS}">
  <RegistrationInfo>
    <Description>SecDailyBrief - alerte immediate toutes les {heures} heures</Description>
  </RegistrationInfo>
  <Triggers>
    <TimeTrigger>
      <StartBoundary>{debut:%Y-%m-%dT%H:%M:%S}</StartBoundary>
      <Enabled>true</Enabled>
      <!-- Aucune duree de repetition, volontairement. Mesure sur Windows le 28/11/2026 : avec
           une duree d'un jour, la tache s'executait huit fois puis affichait « Prochaine
           execution : N/A ». Un TimeTrigger ne se declenche qu'une fois, et sa duree borne la
           seule serie qu'il lancera jamais. Les alertes mouraient apres 24 heures ; sans
           duree, la repetition continue indefiniment. -->
      <Repetition>
        <Interval>PT{heures}H</Interval>
      </Repetition>
    </TimeTrigger>
  </Triggers>
  <Principals>
    <Principal id="Author">
      <LogonType>InteractiveToken</LogonType>
      <RunLevel>LeastPrivilege</RunLevel>
    </Principal>
  </Principals>
  <Settings>
    <MultipleInstancesPolicy>IgnoreNew</MultipleInstancesPolicy>
    <DisallowStartIfOnBatteries>false</DisallowStartIfOnBatteries>
    <StopIfGoingOnBatteries>false</StopIfGoingOnBatteries>
    <!-- La tache d'alerte ne rattrape pas son creneau manque, la ou la tache quotidienne
         le fait exprès : au demarrage, le rapport rattrape le sien, tient le verrou, et
         l'alerte se ferait refuser apres avoir ouvert une seconde fenetre. Elle reprend
         simplement au creneau suivant. -->
    <StartWhenAvailable>false</StartWhenAvailable>
    <RunOnlyIfNetworkAvailable>true</RunOnlyIfNetworkAvailable>
    <ExecutionTimeLimit>PT30M</ExecutionTimeLimit>
    <Enabled>true</Enabled>
  </Settings>
  <Actions Context="Author">
    <Exec>
      <Command>{escape(f'"{executable}"')}</Command>
      <Arguments>{escape(arguments)}</Arguments>
    </Exec>
  </Actions>
</Task>
"""


def _sortie_lisible(octets: bytes) -> str:
    """Décode la sortie d'un outil système : UTF-8 d'abord, puis page OEM, puis cp850.

    `schtasks` écrit dans la page de code OEM du poste (0xFF pour l'espace insécable, 0x82
    pour « é »), pas en UTF-8. Décodée en UTF-8, cette sortie faisait mourir le fil lecteur
    de `subprocess` : `stderr` revenait à `None`, et `installer()` levait « creation de la
    tache impossible : » sans aucun détail. Le codec « oem » n'existe que sous Windows ;
    cp850 sert de repli déterministe ailleurs, puisque la suite tourne aussi sous Linux.
    """
    for codec in ("utf-8", "oem", "cp850"):
        try:
            return octets.decode(codec)
        except (UnicodeDecodeError, LookupError):
            continue
    return octets.decode("utf-8", "replace")


def _schtasks(*arguments: str) -> subprocess.CompletedProcess:
    """Interroge le planificateur et rend une sortie texte, quel que soit son encodage."""
    try:
        brut = subprocess.run(["schtasks", *arguments], capture_output=True,
                              creationflags=DRAPEAUX, check=False, timeout=DELAI_SCHTASKS)
    except subprocess.TimeoutExpired as exc:
        raise OSError("delai depasse lors de l'appel a schtasks") from exc
    return subprocess.CompletedProcess(
        brut.args, brut.returncode,
        _sortie_lisible(brut.stdout or b""), _sortie_lisible(brut.stderr or b""))


def _linux():
    from . import planificateur_linux
    return planificateur_linux


def installer(xml: str, nom: str = NOM_TACHE) -> None:
    """Crée ou remplace la tâche : schtasks sous Windows, unités systemd ailleurs.

    Le XML reste la description commune ; le planificateur Linux le convertit plutôt que de
    maintenir deux définitions qui divergeraient.
    """
    noms.verifier_nom(nom)
    if sys.platform != "win32":
        _linux().installer(xml, nom)
        return
    with tempfile.NamedTemporaryFile("w", suffix=".xml", encoding="utf-16",
                                     delete=False) as fichier:
        fichier.write(DECLARATION + xml)
        chemin = fichier.name
    try:
        resultat = _schtasks("/Create", "/TN", nom, "/XML", chemin, "/F")
    finally:
        Path(chemin).unlink(missing_ok=True)
    if resultat.returncode != 0:
        raise OSError(f"creation de la tache impossible : {resultat.stderr or resultat.stdout}")


def supprimer(nom: str = NOM_TACHE) -> None:
    noms.verifier_nom(nom)
    if sys.platform != "win32":
        _linux().supprimer(nom)
        return
    if not existe(nom):
        return                          # rien a retirer : ne pas signaler une panne
    resultat = _schtasks("/Delete", "/TN", nom, "/F")
    if resultat.returncode != 0:
        raise OSError(f"suppression de la tache impossible : {resultat.stderr or resultat.stdout}")


def existe(nom: str = NOM_TACHE) -> bool:
    noms.verifier_nom(nom)
    if sys.platform != "win32":
        return _linux().existe(nom)
    return _schtasks("/Query", "/TN", nom).returncode == 0


def commande_installee(nom: str = NOM_TACHE) -> tuple[str, str] | None:
    """La commande que la tâche installée exécute, ou None si elle est absente ou illisible.

    Sert à la migration : une tâche créée avant 1.7.15 lance `python.exe` (console visible), et
    certaines versions anciennes appelaient `--moteur`. `schtasks` rend l'XML de la tâche, que
    l'on relit avec le même espace de noms que `planificateur_linux`.
    """
    noms.verifier_nom(nom)
    if sys.platform != "win32":
        return _linux().commande_installee(nom)
    resultat = _schtasks("/Query", "/TN", nom, "/XML")
    if resultat.returncode != 0 or not (resultat.stdout or "").strip():
        return None
    try:
        racine = ElementTree.fromstring(resultat.stdout)
    except ElementTree.ParseError:
        return None
    execution = racine.find(f"{{{NS}}}Actions/{{{NS}}}Exec")
    if execution is None:
        return None
    commande = (execution.findtext(f"{{{NS}}}Command") or "").strip().strip('"')
    arguments = (execution.findtext(f"{{{NS}}}Arguments") or "").strip()
    return (commande, arguments) if commande else None


def _chemin_normalise(commande: str) -> str:
    """Le chemin comparable d'un exécutable : absolu, sans casse ni séparateurs mêlés.

    `ntpath` plutôt qu'`os.path` : la commande installée vient de `schtasks`, sous Windows, et
    la normalisation doit être la même dans la suite, qui tourne aussi sous Linux. Effet de
    bord assumé : sous Linux, deux chemins qui ne diffèrent que par la casse sont vus comme
    égaux ; la migration ne verrait pas ce déménagement-là, ce qui reste mieux qu'avant
    1.8.21, où aucun changement de dossier n'était vu.
    """
    return ntpath.normcase(ntpath.abspath(commande))


def meme_commande(installee: tuple[str, str], attendue: list[str]) -> bool:
    """La tâche installée lance-t-elle la commande attendue ?

    On compare le **nom** de l'interpréteur (`python.exe` contre `pythonw.exe`), le **chemin
    complet** et les arguments. Comparer le seul nom laissait une mise à jour dans un nouveau
    dossier (les archives portent la version dans le nom du dossier) sur l'ancien binaire, sans
    rien signaler : 1.8.2 a vécu ce cas, les tâches pointaient encore sur 1.8.1. Le chemin est
    comparé normalisé ; `schtasks` rend désormais son XML décodé (1.8.1), donc un chemin
    accentué n'est plus une raison de se contenter du nom. Une tâche absente (None) ne se migre
    pas : elle a peut-être été supprimée exprès.
    """
    commande, arguments = installee
    if not commande or not attendue:
        return False
    if os.path.basename(commande).lower() != os.path.basename(attendue[0]).lower():
        return False
    if _chemin_normalise(commande) != _chemin_normalise(attendue[0]):
        return False
    veut = " ".join(attendue[1:] + ["--planifie"]).split()
    return arguments.split() == veut


def prochaine_execution(nom: str = NOM_TACHE) -> str | None:
    """Prochaine exécution, lue par PowerShell pour ne pas dépendre de la langue du système.

    `schtasks /Query` renvoie des libellés traduits (« Prochaine exécution » en français) :
    les analyser serait fragile. Les propriétés PowerShell, elles, ne changent pas.
    """
    noms.verifier_nom(nom)
    if sys.platform != "win32":
        return _linux().prochaine_execution(nom)
    commande = ["powershell", "-NoProfile", "-NonInteractive", "-Command",
                f"(Get-ScheduledTaskInfo -TaskName '{nom}').NextRunTime.ToString('o')"]
    try:
        resultat = subprocess.run(commande, capture_output=True, text=True,
                                  creationflags=DRAPEAUX, check=False, timeout=10)
    except subprocess.TimeoutExpired:
        return None                     # PowerShell bloque : l'interface ne doit pas geler
    if resultat.returncode != 0 or not resultat.stdout.strip():
        return None
    return resultat.stdout.strip()

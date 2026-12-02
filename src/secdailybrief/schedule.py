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

import subprocess
import sys
import tempfile
from datetime import datetime, timedelta
from pathlib import Path
from xml.sax.saxutils import escape

NOM_TACHE = "SecDailyBrief"
NOM_TACHE_ALERTE = "SecDailyBrief-Alerte"
HEURES_ALERTE = 3   # même cadence que le workflow `alerte.yml` du dépôt du moteur
XML_VERSION = "1.2"
NS = "http://schemas.microsoft.com/windows/2004/02/mit/task"
DECLARATION = '<?xml version="1.0" encoding="UTF-16"?>\n'
DRAPEAUX = 0x08000000  # CREATE_NO_WINDOW : pas de console qui clignote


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


def _schtasks(*arguments: str) -> subprocess.CompletedProcess:
    return subprocess.run(["schtasks", *arguments], capture_output=True, text=True,
                          creationflags=DRAPEAUX, check=False)


def _linux():
    from . import planificateur_linux
    return planificateur_linux


def installer(xml: str, nom: str = NOM_TACHE) -> None:
    """Crée ou remplace la tâche : schtasks sous Windows, unités systemd ailleurs.

    Le XML reste la description commune ; le planificateur Linux le convertit plutôt que de
    maintenir deux définitions qui divergeraient.
    """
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
    if sys.platform != "win32":
        _linux().supprimer(nom)
        return
    if not existe(nom):
        return                          # rien a retirer : ne pas signaler une panne
    resultat = _schtasks("/Delete", "/TN", nom, "/F")
    if resultat.returncode != 0:
        raise OSError(f"suppression de la tache impossible : {resultat.stderr or resultat.stdout}")


def existe(nom: str = NOM_TACHE) -> bool:
    if sys.platform != "win32":
        return _linux().existe(nom)
    return _schtasks("/Query", "/TN", nom).returncode == 0


def prochaine_execution(nom: str = NOM_TACHE) -> str | None:
    """Prochaine exécution, lue par PowerShell pour ne pas dépendre de la langue du système.

    `schtasks /Query` renvoie des libellés traduits (« Prochaine exécution » en français) :
    les analyser serait fragile. Les propriétés PowerShell, elles, ne changent pas.
    """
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

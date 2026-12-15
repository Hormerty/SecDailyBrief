"""Génération des unités systemd (mode utilisateur) à partir du même XML que Windows.

Le XML reste la description unique des deux tâches : le convertir en unités évite de faire
diverger les deux planificateurs, et laisse `app.py` appeler la même fonction des deux côtés.
"""
from __future__ import annotations

import os
import subprocess
from pathlib import Path
from xml.etree import ElementTree

from . import noms

NS = "{http://schemas.microsoft.com/windows/2004/02/mit/task}"


def _echapper_systemd(texte: str) -> str:
    """Echappe une valeur pour ExecStart : `%` est un specificateur systemd.

    Un saut de ligne dans un chemin injecterait une directive ; on le refuse plutot que de
    tenter de l'echapper.
    """
    texte = str(texte)
    if any(caractere in texte for caractere in "\r\n\x00\"\\"):
        raise ValueError("caractere de controle ou guillemet dans le chemin de la tache")
    return texte.replace("%", "%%")


def _dossier_unites() -> Path:
    base = os.environ.get("XDG_CONFIG_HOME") or str(Path.home() / ".config")
    return Path(base) / "systemd" / "user"


def unites(xml: str, nom: str) -> tuple[str, str]:
    """(service, timer) déduits du XML de tâche.

    Deux déclencheurs possibles, ceux que produisent `construire_xml` : quotidien avec heure,
    ou relance périodique (`Repetition/Interval`) pour la tâche d'alerte.
    """
    noms.verifier_nom(nom)
    racine = ElementTree.fromstring(xml)
    execution = racine.find(f"{NS}Actions/{NS}Exec")
    commande = (execution.findtext(f"{NS}Command") or "").strip().strip('"')
    arguments = (execution.findtext(f"{NS}Arguments") or "").strip()
    description = (racine.findtext(f"{NS}RegistrationInfo/{NS}Description")
                   or nom).strip()
    debut = (racine.findtext(f"{NS}Triggers/{NS}CalendarTrigger/{NS}StartBoundary")
             or racine.findtext(f"{NS}Triggers/{NS}TimeTrigger/{NS}StartBoundary") or "")
    repetition = (
        racine.findtext(f"{NS}Triggers/{NS}CalendarTrigger/{NS}Repetition/{NS}Interval")
        or racine.findtext(f"{NS}Triggers/{NS}TimeTrigger/{NS}Repetition/{NS}Interval") or "")
    # La tâche quotidienne porte elle aussi une `Repetition` (PT15M pendant deux heures) :
    # c'est la fenêtre de reprise de Windows, pas la cadence. Seul un `TimeTrigger` décrit une
    # relance périodique ; `ScheduleByDay` reste un rendez-vous quotidien, et c'est
    # `Persistent=true` qui rattrape une exécution manquée.
    periodique = racine.find(f"{NS}Triggers/{NS}TimeTrigger") is not None

    if periodique and repetition.endswith("H"):
        # Relance périodique : OnUnitActiveSec repart après chaque exécution, ce qui évite
        # les rafales quand la machine se réveille après une longue veille. systemd veut une
        # durée (« 3h »), pas la forme ISO du XML (« PT3H »).
        duree = "3h"
        chiffres = repetition[2:-1] if repetition.startswith("PT") else repetition[:-1]
        if chiffres.isdigit():
            duree = f"{chiffres}h"
        cadence = f"OnBootSec=5min\nOnUnitActiveSec={duree}"
    else:
        heure = debut[11:16] if len(debut) >= 16 else "06:00"
        cadence = f"OnCalendar=*-*-* {heure}:00\nPersistent=true"

    service = f"""[Unit]
Description={description}
# Une panne reseau a 06:00 ne doit pas perdre la journee : systemd retente dans la fenetre
# de reprise, comme la tache Windows qui se relance toutes les 15 minutes pendant 2 heures.
StartLimitIntervalSec=2h
StartLimitBurst=8

[Service]
Type=oneshot
Restart=on-failure
RestartSec=15min
ExecStart="{_echapper_systemd(commande)}" {_echapper_systemd(arguments)}
"""
    timer = f"""[Unit]
Description={description}

[Timer]
{cadence}

[Install]
WantedBy=timers.target
"""
    return service, timer


def _systemctl(*arguments: str) -> subprocess.CompletedProcess:
    return subprocess.run(["systemctl", "--user", *arguments], capture_output=True,
                          text=True, check=False, timeout=15)


def installer(xml: str, nom: str) -> None:
    """Écrit les unités, recharge systemd et active le timer."""
    noms.verifier_nom(nom)
    service, timer = unites(xml, nom)
    dossier = _dossier_unites()
    dossier.mkdir(parents=True, exist_ok=True)
    (dossier / f"{nom}.service").write_text(service, encoding="utf-8")
    (dossier / f"{nom}.timer").write_text(timer, encoding="utf-8")
    _systemctl("daemon-reload")
    resultat = _systemctl("enable", "--now", f"{nom}.timer")
    if resultat.returncode != 0:
        raise OSError(f"activation du timer impossible : {resultat.stderr or resultat.stdout}")


def existe(nom: str) -> bool:
    noms.verifier_nom(nom)
    if not (_dossier_unites() / f"{nom}.timer").exists():
        return False
    return _systemctl("is-enabled", f"{nom}.timer").returncode == 0


def commande_installee(nom: str) -> tuple[str, str] | None:
    """La commande de l'unité installée, ou None si elle est absente ou illisible.

    `ExecStart="{commande}" {arguments}` : le chemin est entre guillemets, le reste est la ligne
    d'arguments. `%%` est l'échappement systemd d'un `%` littéral, posé par
    `_echapper_systemd` ; on le défait ici pour comparer avec la commande courante.
    """
    noms.verifier_nom(nom)
    service = _dossier_unites() / f"{nom}.service"
    try:
        lignes = service.read_text(encoding="utf-8").splitlines()
    except OSError:
        return None
    for ligne in lignes:
        if not ligne.startswith("ExecStart="):
            continue
        corps = ligne[len("ExecStart="):].strip()
        if corps.startswith('"'):
            fin = corps.find('"', 1)
            if fin == -1:
                return None
            commande = corps[1:fin]
            arguments = corps[fin + 1:].strip()
        else:
            morceaux = corps.split(maxsplit=1)
            commande = morceaux[0] if morceaux else ""
            arguments = morceaux[1].strip() if len(morceaux) > 1 else ""
        if not commande:
            return None
        return commande.replace("%%", "%"), arguments.replace("%%", "%")
    return None


def supprimer(nom: str) -> None:
    noms.verifier_nom(nom)
    if not (_dossier_unites() / f"{nom}.timer").exists():
        return                          # rien a retirer : ne pas signaler une panne
    resultat = _systemctl("disable", "--now", f"{nom}.timer")
    for suffixe in (".timer", ".service"):
        (_dossier_unites() / f"{nom}{suffixe}").unlink(missing_ok=True)
    _systemctl("daemon-reload")
    if resultat.returncode != 0:
        raise OSError(f"desactivation du timer impossible : {resultat.stderr or resultat.stdout}")


def prochaine_execution(nom: str) -> str | None:
    """L'heure de la prochaine execution, ou None.

    systemd repond en microsecondes depuis l'epoque (NextElapseUSecRealtime). L'interface en
    affichait donc un entier de seize chiffres ; on le convertit ici, une fois.
    """
    noms.verifier_nom(nom)
    try:
        resultat = _systemctl("show", f"{nom}.timer", "-p", "NextElapseUSecRealtime",
                              "--value")
    except subprocess.TimeoutExpired:
        return None                     # service bloque : l'interface ne doit pas geler
    valeur = (resultat.stdout or "").strip()
    if not valeur:
        return None
    try:
        secondes = int(valeur) / 1_000_000
    except ValueError:
        return valeur                       # deja une date lisible, on la garde
    if secondes == 0:
        # systemd rend 0 quand aucun prochain passage n'est calcule. L'interface affichait
        # « 1970-01-01 » ; None dit « inconnue ».
        return None
    from datetime import datetime

    return datetime.fromtimestamp(secondes).isoformat(timespec="seconds")


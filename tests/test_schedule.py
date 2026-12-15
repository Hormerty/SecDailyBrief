"""Tests de la tâche planifiée : ce qui doit figurer dans le XML, et rien de plus."""
from __future__ import annotations

import subprocess
from datetime import datetime
from pathlib import Path, PurePosixPath
from xml.etree import ElementTree

import pytest

from secdailybrief import planificateur_linux, schedule

NS = {"t": schedule.NS}


def _xml(executable=Path(r"C:\Program Files\SecDailyBrief\SecDailyBrief.exe")):
    return schedule.construire_xml(executable, heure="06:00", arguments="--run",
                                   debut=datetime(2026, 11, 24, 6, 0, 0))


def test_xml_valide_et_racine():
    racine = ElementTree.fromstring(_xml())
    assert racine.tag.endswith("Task")
    assert racine.get("version") == schedule.XML_VERSION


def test_reprise_apres_absence():
    """Le point qui compte : un PC éteint à 06:00 doit rattraper au réveil."""
    racine = ElementTree.fromstring(_xml())
    assert racine.findtext("t:Settings/t:StartWhenAvailable", namespaces=NS) == "true"


def test_relances_pendant_deux_heures():
    racine = ElementTree.fromstring(_xml())
    repetition = racine.find("t:Triggers/t:CalendarTrigger/t:Repetition", NS)
    assert repetition is not None
    assert repetition.findtext("t:Interval", namespaces=NS) == "PT15M"
    assert repetition.findtext("t:Duration", namespaces=NS) == "PT120M"


def test_heure_de_declenchement():
    racine = ElementTree.fromstring(_xml())
    debut = racine.findtext("t:Triggers/t:CalendarTrigger/t:StartBoundary", namespaces=NS)
    assert debut == "2026-11-24T06:00:00"


def test_commande_et_arguments():
    racine = ElementTree.fromstring(_xml())
    exec_ = racine.find("t:Actions/t:Exec", NS)
    commande = exec_.findtext("t:Command", namespaces=NS).strip('"')
    assert commande.endswith("SecDailyBrief.exe")
    assert exec_.findtext("t:Arguments", namespaces=NS) == "--run"


def test_chemin_avec_espaces_reste_executable():
    racine = ElementTree.fromstring(_xml())
    commande = racine.findtext("t:Actions/t:Exec/t:Command", namespaces=NS)
    assert commande.startswith('"') and commande.endswith('"')


def test_une_seule_instance_a_la_fois():
    racine = ElementTree.fromstring(_xml())
    politique = racine.findtext("t:Settings/t:MultipleInstancesPolicy", namespaces=NS)
    assert politique == "IgnoreNew"


def test_pas_de_demarrage_sur_batterie_bloque():
    racine = ElementTree.fromstring(_xml())
    assert racine.findtext(
        "t:Settings/t:DisallowStartIfOnBatteries", namespaces=NS) == "false"


# --- Alerte immédiate : seconde tâche, toutes les trois heures ------------------------------

def test_la_tache_d_alerte_se_relance_toutes_les_trois_heures():
    xml = schedule.construire_xml_alerte(Path(r"C:\Program Files\SecDailyBrief\SecDailyBrief.exe"),
                                         debut=datetime(2026, 11, 26, 9, 17))

    assert "<TimeTrigger>" in xml
    assert "<Interval>PT3H</Interval>" in xml
    # Ce test verifiait la borne qui tuait la tache au bout d'un jour. Mesure du 28/11/2026 :
    # avec une duree, le Planificateur affiche « Prochaine execution : N/A » apres la serie.
    assert "<Duration>" not in xml
    assert "<Arguments>--alerte</Arguments>" in xml
    # Une seule instance à la fois : un passage lent ne doit pas se superposer au suivant.
    assert "<MultipleInstancesPolicy>IgnoreNew</MultipleInstancesPolicy>" in xml
    assert "2026-11-26T09:17:00" in xml


def test_la_tache_d_alerte_porte_un_nom_distinct():
    assert schedule.NOM_TACHE_ALERTE == "SecDailyBrief-Alerte"
    assert schedule.NOM_TACHE_ALERTE != schedule.NOM_TACHE
    assert schedule.HEURES_ALERTE == 3


# --- Planificateur Linux : unités systemd --------------------------------------------------

def test_la_tache_quotidienne_devient_un_timer_quotidien():
    """Le XML quotidien porte aussi une Repetition (PT15M) : c'est la reprise Windows, pas
    la cadence. systemd doit voir un rendez-vous à 06:00, pas une relance toutes les 15 min."""
    xml = schedule.construire_xml(PurePosixPath("/opt/SecDailyBrief/SecDailyBrief"),
                                  heure="06:00", arguments="--run")

    service, timer = planificateur_linux.unites(xml, "SecDailyBrief")

    assert "OnCalendar=*-*-* 06:00:00" in timer
    assert "Persistent=true" in timer
    assert "PT15M" not in timer
    assert 'ExecStart="/opt/SecDailyBrief/SecDailyBrief" --run' in service


def test_la_tache_d_alerte_devient_une_relance_de_trois_heures():
    xml = schedule.construire_xml_alerte(PurePosixPath("/opt/SecDailyBrief/SecDailyBrief"),
                                         arguments="--alerte")

    service, timer = planificateur_linux.unites(xml, "SecDailyBrief-Alerte")

    assert "OnUnitActiveSec=3h" in timer
    assert "OnBootSec=5min" in timer
    assert "--alerte" in service


def test_les_unites_s_inspectent_sans_systemd():
    """La génération est pure : elle doit être vérifiable depuis Windows comme depuis Linux."""
    xml = schedule.construire_xml(PurePosixPath("/opt/SecDailyBrief/SecDailyBrief"), heure="07:30")

    _, timer = planificateur_linux.unites(xml, "Tache")

    assert "OnCalendar=*-*-* 07:30:00" in timer
    assert "[Install]" in timer and "WantedBy=timers.target" in timer


def test_la_tache_d_alerte_ne_borne_pas_sa_repetition():
    """Mesure du 28/11/2026 : avec une durée d'un jour, la tâche s'arrêtait après 8 exécutions.

    Un TimeTrigger ne se déclenche qu'une fois ; sa durée borne donc la seule série qu'il lancera
    jamais, et le Planificateur affichait ensuite « Prochaine exécution : N/A ».
    """
    from pathlib import Path

    from secdailybrief import schedule

    xml = schedule.construire_xml_alerte(Path("SecDailyBrief.exe"))

    assert "<TimeTrigger>" in xml
    assert "<Duration>" not in xml            # sinon la répétition meurt au bout d'un jour
    assert "<StopAtDurationEnd>" not in xml
    assert "<Interval>PT%dH</Interval>" % schedule.HEURES_ALERTE in xml


def test_la_tache_d_alerte_ne_rattrape_pas_son_creneau_manque():
    """Au démarrage, le rapport rattrape le sien et tient le verrou : l'alerte serait refusée.

    Et depuis les sources, chaque tâche qui rattrape ouvrait sa fenêtre au démarrage.
    """
    from pathlib import Path

    from secdailybrief import schedule

    alerte = schedule.construire_xml_alerte(Path("SecDailyBrief.exe"))
    quotidienne = schedule.construire_xml(Path("SecDailyBrief.exe"), heure="07:00")

    assert "<StartWhenAvailable>false</StartWhenAvailable>" in alerte
    assert "<StartWhenAvailable>true</StartWhenAvailable>" in quotidienne


def test_la_tache_quotidienne_garde_sa_fenetre_de_reprise():
    """Elle, au contraire, doit borner sa reprise : un CalendarTrigger la relance chaque jour."""
    from pathlib import Path

    from secdailybrief import schedule

    xml = schedule.construire_xml(Path("SecDailyBrief.exe"), heure="07:00")

    assert "<CalendarTrigger>" in xml
    assert "<Duration>" in xml                # la fenêtre de reprise de 2 h
    assert "<ScheduleByDay>" in xml           # et le déclenchement quotidien qui la renouvelle

def test_le_planificateur_est_inerte_pendant_la_suite():
    """Le garde-fou de conftest : il constate que le planificateur est bouchonné, rien de plus.

    Il ne prouve pas que la machine n'a jamais été touchée : il prouve que le bouchon est en
    place et que l'appeler ne fait rien. Si la fixture disparaît, `installer` reçoit ici un XML
    invalide, échoue proprement, et le test tombe - sans installer de tâche au passage.
    """
    assert schedule.installer("<Task/>") is None
    assert schedule.existe(schedule.NOM_TACHE) is False


def test_une_heure_deja_passee_vise_le_lendemain():
    """Choisir 06:00 a 14:00 posait une borne passee : StartWhenAvailable pouvait envoyer.

    Le calcul est isole de l'horloge pour que le test ne depende pas de l'heure a laquelle on
    le lance.
    """
    maintenant = datetime(2026, 11, 24, 14, 30)
    assert schedule._prochaine_heure("06:00", maintenant) == datetime(2026, 11, 25, 6, 0)


def test_une_heure_a_venir_reste_aujourd_hui():
    maintenant = datetime(2026, 11, 24, 5, 0)
    assert schedule._prochaine_heure("06:00", maintenant) == datetime(2026, 11, 24, 6, 0)


def test_le_creneau_d_alerte_passe_a_l_heure_suivante():
    """Une borne d'alerte deja passee declenchait un passage a l'installation."""
    maintenant = datetime(2026, 11, 24, 14, 30)
    assert schedule._prochain_creneau(17, maintenant) == datetime(2026, 11, 24, 15, 17)


def test_la_borne_quotidienne_vient_du_calcul_de_prochaine_heure(monkeypatch):
    quand = datetime(2026, 11, 30, 6, 0)
    monkeypatch.setattr(schedule, "_prochaine_heure", lambda heure: quand)

    xml = schedule.construire_xml(Path("SecDailyBrief.exe"), heure="06:00")

    assert "2026-11-30T06:00:00" in xml


def test_la_borne_d_alerte_vient_du_calcul_de_prochain_creneau(monkeypatch):
    quand = datetime(2026, 11, 30, 15, 17)
    monkeypatch.setattr(schedule, "_prochain_creneau", lambda minute: quand)

    xml = schedule.construire_xml_alerte(Path("SecDailyBrief.exe"))

    assert "2026-11-30T15:17:00" in xml


def test_la_limite_de_la_tache_laisse_le_lanceur_arreter_le_moteur():
    """La tache doit laisser le lanceur abandonner le premier.

    Le Planificateur compte depuis le lancement, le lanceur depuis le demarrage du moteur,
    apres le pre-vol : a limite egale, la tache tuait le run avant que le statut « delai » ne
    soit ecrit. La marge doit rester positive dans les deux XML.
    """
    from secdailybrief import runner

    for xml in (schedule.construire_xml(Path("SecDailyBrief.exe")),
                schedule.construire_xml_alerte(Path("SecDailyBrief.exe"))):
        import re
        minutes = int(re.search(r"<ExecutionTimeLimit>PT(\d+)M<", xml).group(1))
        assert minutes * 60 > runner.DELAI_MAX


def test_un_chemin_avec_esperluette_est_echappe():
    """Un chemin contenant & rendait le XML invalide (et permettait d'injecter un Exec)."""
    xml = _xml(PurePosixPath("/opt/A & B/SecDailyBrief"))
    assert "A &amp; B" in xml
    assert "A & B" not in xml


def test_exec_start_double_le_pourcent():
    """`%` est un specificateur systemd : il doit etre double dans ExecStart."""
    xml = _xml(PurePosixPath("/opt/100%/SecDailyBrief"))
    service, _ = planificateur_linux.unites(xml, "T")
    assert "100%%" in service


def test_un_saut_de_ligne_dans_le_chemin_est_refuse():
    """Un saut de ligne injecterait une directive dans l'unite : on refuse."""
    import pytest

    xml = _xml(Path("/opt/x\nExecStart=/bin/false"))
    with pytest.raises(ValueError):
        planificateur_linux.unites(xml, "T")

# --- Commande installee et migration ------------------------------------------------------


def test_meme_commande_compare_le_nom_de_l_interpreteur_et_les_arguments():
    attendue = [r"C:\Python\Scripts\pythonw.exe", "-m", "secdailybrief", "--run"]

    assert schedule.meme_commande(
        (r"C:\Python\Scripts\pythonw.exe", "-m secdailybrief --run --planifie"), attendue)
    assert not schedule.meme_commande(
        (r"C:\Python\Scripts\python.exe", "-m secdailybrief --run --planifie"), attendue)
    assert not schedule.meme_commande(
        (r"C:\Python\Scripts\pythonw.exe", "-m secdailybrief --moteur --planifie"), attendue)
    assert not schedule.meme_commande(("", ""), attendue)


def test_une_version_dans_un_autre_dossier_declenche_la_migration():
    """1.8.2 installee dans un nouveau dossier laissait les taches sur 1.8.1.

    Les archives portent la version dans le nom du dossier : comparer le seul nom de
    l'executable faisait croire que la commande n'avait pas change.
    """
    installee = (r"D:\Apps\SecDailyBrief-1.8.1-win64\SecDailyBrief.exe", "--run --planifie")
    attendue = [r"D:\Apps\SecDailyBrief-1.8.2-win64\SecDailyBrief.exe", "--run"]

    assert not schedule.meme_commande(installee, attendue)


def test_le_meme_chemin_avec_une_autre_casse_est_la_meme_commande():
    installee = (r"d:\apps\SECDAILYBRIEF-1.8.2-WIN64\secdailybrief.EXE", "--run --planifie")
    attendue = [r"D:\Apps\SecDailyBrief-1.8.2-win64\SecDailyBrief.exe", "--run"]

    assert schedule.meme_commande(installee, attendue)


def test_la_commande_installee_est_relue_depuis_l_unite(tmp_path, monkeypatch):
    monkeypatch.setattr(planificateur_linux, "_dossier_unites", lambda: tmp_path)
    (tmp_path / "T.service").write_text(
        '[Service]\nExecStart="/usr/bin/python3" -m secdailybrief --run --planifie\n',
        encoding="utf-8")

    assert planificateur_linux.commande_installee("T") == (
        "/usr/bin/python3", "-m secdailybrief --run --planifie")


def test_la_commande_installee_defait_l_echappement_systemd(tmp_path, monkeypatch):
    monkeypatch.setattr(planificateur_linux, "_dossier_unites", lambda: tmp_path)
    (tmp_path / "T.service").write_text(
        '[Service]\nExecStart="/opt/100%%/python" -m secdailybrief --run\n', encoding="utf-8")

    assert planificateur_linux.commande_installee("T") == (
        "/opt/100%/python", "-m secdailybrief --run")


def test_une_unite_absente_rend_none(tmp_path, monkeypatch):
    monkeypatch.setattr(planificateur_linux, "_dossier_unites", lambda: tmp_path)

    assert planificateur_linux.commande_installee("Absent") is None


# --- La sortie de schtasks est en page de code OEM ----------------------------------------


class _SubprocessFactice:
    """Remplace `schedule.subprocess` : le vrai `CompletedProcess`, un `run` simulé."""

    CompletedProcess = subprocess.CompletedProcess

    def __init__(self, resultat):
        self.resultat = resultat
        self.commandes = []

    def run(self, *arguments, **options):
        # La cause du defaut etait `text=True` : le faux doit la refuser, sinon le test
        # passerait encore si quelqu'un la reintroduisait.
        if options.get("text"):
            raise AssertionError("text=True : la sortie doit etre lue en octets puis decodee")
        self.commandes.append(arguments[0])
        return self.resultat


def test_la_sortie_de_schtasks_est_decodee_dans_la_page_de_code(monkeypatch):
    """`schtasks` écrit en page OEM : 0xFF pour l'espace insécable, 0x82 pour « é ».

    Décodée en UTF-8, cette sortie faisait mourir le fil lecteur de `subprocess` : `stderr`
    revenait à `None`, et `installer()` levait « creation de la tache impossible : » sans
    aucun détail. Le message doit être lisible, pas vide ni couvert de caractères de
    remplacement.
    """
    echoue = subprocess.CompletedProcess(
        ["schtasks"], 1, b"", b"Erreur\xff: Le fichier sp\x82cifi\x82 est introuvable.\r\n")
    monkeypatch.setattr(schedule, "subprocess", _SubprocessFactice(echoue))

    resultat = schedule._schtasks("/Delete", "/TN", "X", "/F")

    assert "introuvable" in resultat.stderr
    assert "\ufffd" not in resultat.stderr
    assert resultat.stderr.startswith("Erreur\u00a0:")


def test_la_commande_installee_lit_un_chemin_accentue(monkeypatch):
    """Un chemin d'installation accentué ne doit pas faire perdre la migration de 1.7.15."""
    # Sur Linux, `commande_installee` lit les unités systemd : on force la branche Windows,
    # celle du parsing XML de schtasks, qui doit passer sous Linux aussi (la suite y tourne).
    monkeypatch.setattr(schedule.sys, "platform", "win32")
    executable = Path(r"C:\Utilisateurs\Jérôme\SecDailyBrief.exe")
    document = schedule.DECLARATION + schedule.construire_xml(
        executable, heure="06:00", arguments="-m secdailybrief --run --planifie")
    installe = subprocess.CompletedProcess(["schtasks"], 0, document.encode("cp850"), b"")
    monkeypatch.setattr(schedule, "subprocess", _SubprocessFactice(installe))

    assert schedule.commande_installee("SecDailyBrief") == (
        r"C:\Utilisateurs\Jérôme\SecDailyBrief.exe", "-m secdailybrief --run --planifie")


@pytest.mark.parametrize("appel", [
    lambda nom: schedule.installer("<Task/>", nom),
    schedule.supprimer,
    schedule.existe,
    schedule.commande_installee,
    schedule.prochaine_execution,
])
@pytest.mark.planificateur_reel
def test_un_nom_de_tache_invalide_est_refuse_par_toutes_les_portes(appel, monkeypatch):
    """B-2 (audit du 14 decembre) : seul `prochaine_execution` controlait le nom."""
    class LinuxInterdit:
        def __getattr__(self, _nom):
            def refuse(*_arguments, **_options):
                raise AssertionError("le planificateur Linux ne doit pas etre appele")
            return refuse

    monkeypatch.setattr(schedule, "_schtasks",
                        lambda *a: subprocess.CompletedProcess(a, 0, "", ""))
    monkeypatch.setattr(schedule, "_linux", lambda: LinuxInterdit())

    with pytest.raises(ValueError):
        appel("SecDailyBrief;calc")


@pytest.mark.parametrize("appel", [
    lambda nom: planificateur_linux.installer(
        schedule.construire_xml(Path("SecDailyBrief.exe")), nom),
    planificateur_linux.supprimer,
    planificateur_linux.existe,
    planificateur_linux.commande_installee,
    planificateur_linux.prochaine_execution,
])
def test_le_planificateur_linux_refuse_un_nom_de_tache_invalide(appel, tmp_path, monkeypatch):
    """B-2 : le nom partait tel quel dans `nom.service` et `nom.timer`."""
    monkeypatch.setattr(planificateur_linux, "_dossier_unites", lambda: tmp_path / "units")
    monkeypatch.setattr(planificateur_linux, "_systemctl",
                        lambda *a: subprocess.CompletedProcess(a, 0, "", ""))

    with pytest.raises(ValueError):
        appel("SecDailyBrief;calc")

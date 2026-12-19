"""Test de fumée de l'interface : elle se construit, elle se parcourt, elle se ferme.

Ce n'est pas un test d'apparence - c'est un filet. Une faute de nom d'option, un widget
mal placé ou un rappel qui lève à la construction sont exactement ce qui casse une
interface sans qu'aucun test unitaire ne le voie.

Une seule fenêtre Tk est créée par test, jamais une à l'import puis une autre dans la
fixture : cette double initialisation casse Tcl, et le symptôme (« can't find a usable
init.tcl ») n'a rien à voir avec l'installation.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import pytest

if not os.environ.get("CI"):
    pytest.importorskip("tkinter")
import tkinter as tk   # noqa: E402

from secdailybrief import __version__, app, config, historique, paths, secrets, theme

pied_attendu = "Developed by Hormerty · © 2026"


@pytest.fixture(scope="module")
def racine():
    """Une seule racine Tk pour tous les tests : la détruire et la recréer casse Tcl."""
    # Initialisé avant le try : CodeQL ne sait pas que pytest.skip lève, et signalait la
    # variable comme peut-être non initialisée à la ligne suivante.
    fenetre = None
    try:
        fenetre = tk.Tk()
    except tk.TclError as exc:      # runtime allégé, ou pas de session graphique
        pytest.skip(f"Tk indisponible : {exc}")
    fenetre.withdraw()
    yield fenetre
    fenetre.destroy()


@pytest.fixture
def application(racine, tmp_path, monkeypatch):
    monkeypatch.setenv(paths.VARIABLE_DONNEES, str(tmp_path))
    dossier = paths.s_assurer_dossier()
    # Les boîtes de dialogue sont modales : un test qui en ouvre une ne rend jamais la main.
    monkeypatch.setattr(app.messagebox, "showinfo", lambda *a, **k: "ok")
    monkeypatch.setattr(app.messagebox, "showerror", lambda *a, **k: "ok")
    monkeypatch.setattr(app.messagebox, "askyesno", lambda *a, **k: False)

    instance = app.Application(racine, dossier)
    try:
        yield instance
    finally:
        instance.corps.destroy()
        instance.pied.destroy()


@pytest.fixture(autouse=True)
def verrou_d_instance_libre(monkeypatch):
    """Aucun test ne prend le verrou d'instance de la machine.

    « Supprimer toutes mes donnees » prend desormais le verrou du lanceur ; sur un poste ou une
    execution planifiee tourne au meme moment, les six tests d'effacement echouaient donc selon
    l'heure. Un test qui veut observer le refus remplace lui-meme `lock.instance_unique`.
    """
    import contextlib

    @contextlib.contextmanager
    def libre(*arguments, **options):
        yield True

    monkeypatch.setattr(app.lock, "instance_unique", libre)


def test_assistant_se_construit_et_le_pied_est_visible(application):
    assert application.pied.cget("text") == pied_attendu
    assert application.pied.winfo_manager() == "pack"
    # Empilé en bas, et avec une hauteur naturelle : dans pack(), le premier arrivé reçoit
    # sa place. Un widget peut exister, être packé, et n'avoir aucun pixel.
    assert application.pied.pack_info()["side"] == "bottom"
    assert application.pied.winfo_reqheight() > 10
    assert application.corps.pack_info()["side"] == "top"


def test_parcours_des_pages_ne_leve_pas(application):
    application.page_consentement()
    application.page_courriel()
    application.page_planification()
    application.afficher_panneau()


def test_la_planification_coche_plusieurs_formats_de_rapport(application):
    application.page_planification()

    assert list(application.vars_format) == ["texte", "html", "pdf", "jpg"]
    choisisf = {"html", "pdf", "jpg"}
    for cle, variable in application.vars_format.items():
        variable.set(cle in choisisf)
    application._collecter_canaux()

    assert application.brouillon["format_rapport"] == ["html", "pdf", "jpg"]


def test_le_consentement_conditionne_le_bouton(application):
    """Une case à cocher qui ne bloque rien ne demande rien."""
    application.page_consentement()
    assert application.bouton_consentement.instate(["disabled"])

    application.consentement.set(True)
    application._maj_bouton_consentement()
    assert application.bouton_consentement.instate(["!disabled"])

    application.consentement.set(False)
    application._maj_bouton_consentement()
    assert application.bouton_consentement.instate(["disabled"])


def test_le_consentement_coche_enregistre_le_reglage(application, monkeypatch):
    """La case doit ecrire le consentement : sans cela, « Terminer » bouclait sur la page.

    Le test ne touche pas a `brouillon` : c'est le clic sur la case qui doit produire la
    valeur, comme le fait l'utilisateur.
    """
    monkeypatch.setattr(application, "_programmer", lambda: None)
    application.page_consentement()
    application.consentement.set(True)
    application._maj_bouton_consentement()
    assert application.brouillon["consentement"] is True

    application.page_courriel()
    application.var_expediteur.set("bot@example.com")
    application.var_destinataire.set("bot@example.com")
    application.var_mot_de_passe.set("abcd efgh ijkl mnop")
    application._courriel_suivant()
    application.page_planification()
    application.var_heure.set("06:00")
    application.var_fenetre.set("27")
    application.var_fuseau.set("Europe/Brussels")
    application._terminer()

    assert config.charger(application.dossier)["consentement"] is True


def test_la_langue_choisie_est_enregistree(application, monkeypatch):
    """`_terminer` enregistre le brouillon, puis ecrase `reglages` par ce brouillon."""
    monkeypatch.setattr(application, "_programmer", lambda: None)
    application._basculer_langue("fr")
    # Le brouillon porte la langue des le choix : c'est lui que `_terminer` enregistre, et
    # n'ecrire que dans `reglages` (l'ancien defaut) laissait la valeur se perdre.
    assert application.brouillon["langue"] == "fr"
    application.page_courriel()
    application.var_expediteur.set("bot@example.com")
    application.var_destinataire.set("bot@example.com")
    application.var_mot_de_passe.set("abcd efgh ijkl mnop")
    application._courriel_suivant()
    application.page_planification()
    application.var_heure.set("06:00")
    application.var_fenetre.set("27")
    application.var_fuseau.set("Europe/Brussels")
    application.brouillon["consentement"] = True
    application._terminer()

    assert config.charger(application.dossier)["langue"] == "fr"


def test_un_destinataire_distinct_n_est_pas_ecrase(application):
    """« Recevoir a la meme adresse » ne se coche pas d'office quand les deux diffèrent."""
    application.brouillon["email_user"] = "bot@example.com"
    application.brouillon["recipient_email"] = "autre@example.com"
    application.page_courriel()
    assert application.var_meme.get() is False
    application.var_destinataire.set("autre@example.com")
    application._synchroniser_adresses()
    assert application.var_destinataire.get() == "autre@example.com"


def test_une_stack_vide_reste_vide(application):
    """Une stack volontairement vide ne doit pas etre remplacee par les exemples du moteur."""
    application.page_stack()
    application.perimetre["stack"] = {}
    application._charger_stack()
    assert application.stack == {}


def test_un_produit_null_reste_supprime_apres_un_passage_dans_l_assistant(application):
    """`"stack": {"Belden": null}` est la suppression explicite du moteur, pas un vide a refaire.

    `_rafraichir_stack` reecrit `perimetre["stack"]` : si le `null` n'y est pas repris, le
    produit revient a sa valeur par defaut a l'enregistrement.
    """
    application.page_stack()
    application.perimetre["stack"] = {"Belden": None, "Box": ["kaspersky"]}
    application._charger_stack()

    assert application.perimetre["stack"]["Belden"] is None
    noms = [application.arbre.item(ligne, "text") for ligne in application.arbre.get_children()]
    assert "Belden" not in noms
    assert "Box" in noms

    # Et l'enregistrement ne doit pas le perdre non plus : c'est ce que le moteur relit a 06:00.
    config.enregistrer_perimetre(application.dossier, application.perimetre)
    assert config.charger_perimetre(application.dossier)["stack"]["Belden"] is None


def test_retirer_un_produit_ecrit_une_suppression_explicite(application):
    """Une cle absente laisse le produit actif : « Retirer » doit ecrire `null`, pas oublier la cle.

    Le moteur part de sa table par defaut et la fusionne avec le fichier : `null` est sa
    suppression explicite, et une cle qui disparait fait revenir le produit au run suivant.
    """
    application.page_stack()
    application.perimetre["stack"] = {"Belden": None, "Box": ["kaspersky"]}
    application._charger_stack()
    lignes = application.arbre.get_children()
    box = [ligne for ligne in lignes
           if application.arbre.item(ligne, "text") == "Box"]
    assert box
    application.arbre.selection_set(box[0])

    application._stack_supprimer()

    assert application.perimetre["stack"]["Box"] is None
    config.enregistrer_perimetre(application.dossier, application.perimetre)
    assert config.charger_perimetre(application.dossier)["stack"]["Box"] is None


def test_effacer_donnees_refuse_si_un_run_planifie_tourne(application, monkeypatch):
    """Le verrou d'instance est celui du lanceur : le tenir refuse un run d'un autre processus."""
    import contextlib

    @contextlib.contextmanager
    def pris():
        yield False

    monkeypatch.setattr(app.lock, "instance_unique", pris)
    vus = []
    monkeypatch.setattr(app.messagebox, "showwarning",
                        lambda titre, texte: vus.append(texte))
    monkeypatch.setattr(app.messagebox, "askyesno",
                        lambda *a, **k: pytest.fail("aucune confirmation ne doit être demandée"))

    application._effacer_donnees()

    assert vus == [application._texte("panneau.effacer.occupe")]


def test_effacer_donnees_signale_un_verrou_indisponible(application, monkeypatch):
    """Un verrou qui echoue avant d'exister affichait une trace Tk et n'effacait rien."""
    class _Casse:
        def __enter__(self):
            raise OSError("dossier de verrou non prive")

        def __exit__(self, *_arguments):
            return False

    monkeypatch.setattr(app.lock, "instance_unique", lambda *a, **k: _Casse())
    vus = []
    monkeypatch.setattr(app.messagebox, "showerror",
                        lambda titre, texte: vus.append(texte))

    application._effacer_donnees()      # ne leve pas

    assert vus and "non prive" in vus[0]


def test_effacer_donnees_refuse_pendant_un_test_d_envoi(application, monkeypatch):
    """Un test SMTP en cours est un lancement de l'interface, comme un run."""
    vus = []
    monkeypatch.setattr(app.messagebox, "showwarning",
                        lambda titre, texte: vus.append(texte))
    application._test_en_cours = True

    application._effacer_donnees()

    assert vus == [application._texte("panneau.effacer.occupe")]


def test_page_stack_remplie_avec_les_defauts_du_moteur(application):
    application.page_stack()
    lignes = application.arbre.get_children()
    assert lignes, "la stack d'exemple doit être proposée"
    noms = [application.arbre.item(ligne, "text") for ligne in lignes]
    assert "Box" in noms


def test_fuseau_propose_dans_une_liste(application):
    """Un champ vide sans liste ne laisse aucun moyen de choisir."""
    application.page_planification()
    # La zone vient de la détection, plus d'une constante : la liste doit donc la contenir.
    assert application.var_fuseau.get() == application.brouillon["timezone"]
    assert application.var_fuseau.get() in application.fuseaux_proposes
    # Éditable : la liste complète fait six cents entrées, elle ne peut pas y être.
    assert str(application.combo_fuseau.cget("state")) != "readonly"


def test_ajout_d_un_produit_a_la_stack(application):
    application.page_stack()
    application.var_stack_nom.set("GitLab")
    application.var_stack_mots.set("gitlab, gitlab runner")
    application._stack_enregistrer()

    assert application.stack["GitLab"] == ["gitlab", "gitlab runner"]
    assert "GitLab" in [application.arbre.item(l, "text")
                        for l in application.arbre.get_children()]
    assert application.perimetre["stack"]["GitLab"] == ["gitlab", "gitlab runner"]


def test_les_suggestions_de_stack_sont_cliquables_sans_remplacer_la_saisie(application):
    application.page_stack()
    avant = len(application.arbre.get_children())
    deja = list(application.stack["QRadar"])
    application.var_stack_nom.set("QRadar")
    application.var_stack_mots.set("qradar")
    application._stack_maj_suggestions()

    cadre = application.cadre_suggestions_stack
    boutons = [enfant for enfant in cadre.winfo_children()
               if enfant.winfo_class() == "TButton"]
    textes = [bouton.cget("text") for bouton in boutons]
    assert "qradar siem" in textes
    assert "qradar" not in textes             # déjà saisi, donc pas reproposé
    assert any(enfant.cget("text") == application._texte("stack.suggestions")
               for enfant in cadre.winfo_children() if enfant.winfo_class() == "TLabel")

    bouton = boutons[textes.index("qradar siem")]
    bouton.invoke()

    assert application.var_stack_mots.get() == "qradar, qradar siem"
    assert application.stack["QRadar"] == deja
    assert len(application.arbre.get_children()) == avant
    assert "qradar siem" not in [
        enfant.cget("text") for enfant in cadre.winfo_children()
        if enfant.winfo_class() == "TButton"]


def test_une_suggestion_inconnue_normalisee_est_ajoutee_au_champ(application):
    application.page_stack()
    application.var_stack_nom.set("Acme Sécurité")
    application._stack_maj_suggestions()
    boutons = [enfant for enfant in application.cadre_suggestions_stack.winfo_children()
               if enfant.winfo_class() == "TButton"]

    assert [bouton.cget("text") for bouton in boutons] == ["acme securite"]
    boutons[0].invoke()
    assert application.var_stack_mots.get() == "acme securite"


def test_suppression_d_un_produit(application):
    """Le produit quitte la liste, et sa suppression est ecrite (`null`) pour le moteur."""
    application.page_stack()
    premiere = application.arbre.get_children()[0]
    nom = application.arbre.item(premiere, "text")
    application.arbre.selection_set(premiere)
    application._stack_supprimer()

    assert application.stack[nom] is None
    restants = [application.arbre.item(ligne, "text")
                for ligne in application.arbre.get_children()]
    assert nom not in restants


def test_retour_a_la_stack_d_exemple(application):
    application.page_stack()
    application.var_stack_nom.set("Produit perso")
    application.var_stack_mots.set("produit perso")
    application._stack_enregistrer()
    assert "Produit perso" in application.stack

    application._stack_reinitialiser()
    assert "Produit perso" not in application.stack
    assert "Box" in application.stack


def test_terminer_enregistre_le_mot_de_passe_et_rafraichit_le_diagnostic(application, monkeypatch):
    """Le diagnostic lisait l'état en mémoire : il annonçait « aucun mot de passe » après
    l'avoir enregistré. C'est exactement le rapport qu'a reçu l'utilisateur."""
    monkeypatch.setattr(application, "_programmer", lambda: None)  # pas de tâche en test
    application.page_courriel()
    application.var_expediteur.set("bot@example.com")
    application.var_destinataire.set("bot@example.com")
    application.var_mot_de_passe.set("abcd efgh ijkl mnop")
    application._courriel_suivant()          # le chemin réel : « Suivant », sans test d'envoi
    application.page_planification()         # les champs de planification n'existent qu'ici
    application.var_heure.set("06:00")
    application.var_fenetre.set("27")
    application.var_fuseau.set("Europe/Brussels")

    application.brouillon["consentement"] = True    # l'assistant exige un accord reel
    application._terminer()

    assert secrets.charger_jetons(paths.chemin_secret())["smtp_password"] == \
        "abcd efgh ijkl mnop"
    assert application.jetons["smtp_password"] == "abcd efgh ijkl mnop"


def test_un_webhook_http_refuse_n_ecrit_rien(application, monkeypatch):
    """Refuser l'avertissement http doit annuler l'écriture, pas seulement la retarder."""
    monkeypatch.delenv("WEBHOOKS_HTTP", raising=False)
    monkeypatch.setattr(application, "_programmer", lambda: None)
    appels = []
    monkeypatch.setattr("secdailybrief.assistant.messagebox.askyesno",
                        lambda *a, **k: appels.append(a) or False)
    avant = secrets.charger_jetons(paths.chemin_secret())
    chemin_config = application.dossier / "config.json"
    avant_config = chemin_config.read_bytes() if chemin_config.exists() else None
    chemin_perimetre = config.chemin_perimetre(application.dossier)
    avant_perimetre = chemin_perimetre.read_bytes() if chemin_perimetre.exists() else None

    application.page_courriel()
    application.var_expediteur.set("bot@example.com")
    application.var_destinataire.set("bot@example.com")
    application.var_mot_de_passe.set("abcd efgh ijkl mnop")
    application._courriel_suivant()
    application.page_planification()
    application.var_heure.set("06:00")
    application.var_fenetre.set("27")
    application.var_fuseau.set("Europe/Brussels")
    application.var_slack.set("http://mattermost.interne/hooks/x")
    application.var_slack_on.set(True)
    application.brouillon["consentement"] = True

    application._terminer()

    assert appels, "la confirmation http doit avoir ete posee"
    assert any(appel[1] == application._texte("canaux.http") for appel in appels), \
        "c'est l'avertissement http qui a ete pose, pas une autre question"
    assert secrets.charger_jetons(paths.chemin_secret()) == avant
    apres_config = chemin_config.read_bytes() if chemin_config.exists() else None
    assert apres_config == avant_config
    apres_perimetre = chemin_perimetre.read_bytes() if chemin_perimetre.exists() else None
    assert apres_perimetre == avant_perimetre


def test_un_webhook_http_sans_env_demande_confirmation_et_persiste(application, monkeypatch):
    """M-1 : sans WEBHOOKS_HTTP, la confirmation doit etre posee et le consentement ecrit."""
    monkeypatch.delenv("WEBHOOKS_HTTP", raising=False)
    monkeypatch.setattr(application, "_programmer", lambda: None)
    appels = []
    monkeypatch.setattr("secdailybrief.assistant.messagebox.askyesno",
                        lambda *a, **k: appels.append(a) or True)

    application.page_courriel()
    application.var_expediteur.set("bot@example.com")
    application.var_destinataire.set("bot@example.com")
    application.var_mot_de_passe.set("abcd efgh ijkl mnop")
    application._courriel_suivant()
    application.page_planification()
    application.var_heure.set("06:00")
    application.var_fenetre.set("27")
    application.var_fuseau.set("Europe/Brussels")
    application.var_slack.set("http://mattermost.interne/hooks/x")
    application.var_slack_on.set(True)
    application.brouillon["consentement"] = True

    application._terminer()

    assert any(appel[1] == application._texte("canaux.http") for appel in appels)
    assert application.brouillon["webhooks_http"] is True
    assert config.charger(application.dossier)["webhooks_http"] is True


def test_le_panneau_refuse_une_configuration_invalide_avant_de_lancer(application, monkeypatch):
    """Le panneau executait sans valider : un `config.json` edite a la main donnait une TypeError."""
    application.afficher_panneau()
    application.mot_de_passe = "motdepasse"
    application.reglages["email_user"] = "pas-une-adresse"
    vus = []
    monkeypatch.setattr(app.messagebox, "askyesno", lambda *a, **k: vus.append(a) or False)
    monkeypatch.setattr(app.runner, "executer",
                        lambda *a, **k: pytest.fail("aucune execution ne doit partir"))

    application._lancer("run")

    assert vus, "l'utilisateur doit etre averti"


def test_le_panneau_laisse_le_diagnostic_des_sources_ouvert(application, monkeypatch):
    """« Verifier les sources » sert quand quelque chose est douteux : la validation ne le ferme pas."""
    application.afficher_panneau()
    application.reglages["email_user"] = "pas-une-adresse"
    lance = []
    monkeypatch.setattr(application, "_en_arriere_plan",
                        lambda travail, suite, delai=0: lance.append(1))

    application._lancer("sources", preflight=False)

    assert lance


def test_pendant_un_lancement_les_boutons_sont_desactives(application, monkeypatch):
    """Un clic sur « Lancer maintenant » doit dire qu'il travaille, et fermer les autres portes."""
    import threading
    import time as _time

    porte = threading.Event()

    def bloque(*arguments, **options):
        porte.wait(3)
        return app.runner.Resultat("ok", 0, 0.1, [])

    monkeypatch.setattr(app.runner, "executer", bloque)
    application.afficher_panneau()
    application.mot_de_passe = "motdepasse"
    application.reglages["email_user"] = "bot@example.com"

    application._lancer("run")

    assert application._en_cours is True
    assert all(bouton.instate(["disabled"]) for bouton in application.boutons_action)
    assert application.var_activite.get() == application._texte("panneau.en_cours")

    porte.set()
    for _ in range(100):
        application.racine.update()
        if not application._en_cours:
            break
        _time.sleep(0.02)

    assert application._en_cours is False
    assert all(bouton.instate(["!disabled"]) for bouton in application.boutons_action)


def test_le_panneau_transmet_les_jetons_au_moteur(application, monkeypatch):
    """Sans eux, canaux_alerte() recoit {} et WEBHOOKS n'est jamais pose : canaux muets."""
    import time as _time

    vus = {}

    def note(*arguments, **options):
        vus.update(options)
        return app.runner.Resultat("ok", 0, 0.1, [])

    monkeypatch.setattr(app.runner, "executer", note)
    application.afficher_panneau()
    application.mot_de_passe = "motdepasse"
    application.reglages["email_user"] = "bot@example.com"
    application.jetons = {"slack_webhook": "https://hooks.slack.com/x"}

    application._lancer("preview")

    for _ in range(100):
        if vus:
            break
        _time.sleep(0.02)

    assert vus.get("jetons", {}).get("slack_webhook") == "https://hooks.slack.com/x"


def test_la_tache_planifiee_lance_l_application_pas_le_moteur(application, monkeypatch):
    """`--moteur` court-circuite pré-vol, verrou, journal et dossier de travail : la tâche
    doit appeler `--run`. La première tâche créée appelait `--moteur`."""
    xmls = []
    monkeypatch.setattr(app.schedule, "installer", lambda xml, nom=None: xmls.append(xml))
    application.page_planification()
    application.var_heure.set("06:00")
    application.var_fenetre.set("27")
    application.var_fuseau.set("Europe/Brussels")

    application._programmer()

    assert xmls, "aucune tâche n'a été installée"
    # En développement la commande est « python -m secdailybrief --run », dans l'exe figé
    # c'est « SecDailyBrief.exe --run » : l'invariant est --run, jamais --moteur.
    assert "--run" in xmls[0]
    assert "--moteur" not in xmls[0]
    # A3 : depuis les sources, la tâche doit lancer `pythonw.exe` quand il existe, sinon chaque
    # déclenchement ouvre une console. Sans cette assertion, revenir à `commande_application`
    # laissait la suite verte alors que la fenêtre revenait.
    sans_fenetre = Path(sys.executable).with_name("pythonw.exe")
    if sans_fenetre.is_file():
        assert str(sans_fenetre) in xmls[0]


def test_le_consentement_est_memorise_et_ne_bloque_plus_au_retour(application, monkeypatch):
    """Revenir sur la page langue pour la changer ne doit pas redemander le consentement."""
    monkeypatch.setattr(application, "_programmer", lambda: None)
    application.page_courriel()
    application.var_expediteur.set("bot@example.com")
    application.var_destinataire.set("bot@example.com")
    application.var_mot_de_passe.set("abcd efgh ijkl mnop")
    application._courriel_suivant()
    application.page_planification()
    application.var_heure.set("06:00")
    application.var_fenetre.set("27")
    application.var_fuseau.set("Europe/Brussels")
    application.brouillon["consentement"] = True    # l'assistant exige un accord reel
    application._terminer()

    enregistre = config.charger(application.dossier)
    assert enregistre["consentement"] is True

    # Au retour sur la page, l'état enregistré pré-remplit la case : « Suivant » reste
    # disponible, donc le chemin vers la page langue est praticable.
    application.brouillon["consentement"] = enregistre["consentement"]
    application.page_consentement()
    assert application.consentement.get() is True
    assert application.bouton_consentement.instate(["!disabled"])


def test_changer_de_langue_change_les_boutons_du_panneau(application):
    """Le panneau est reconstruit à chaque affichage : les libellés doivent suivre."""
    application.page_courriel()
    application._basculer_langue("nl")
    application.afficher_panneau()

    assert application._texte("panneau.lancer") == "Nu uitvoeren"
    libelles = []

    def parcourir(widget):
        for enfant in widget.winfo_children():
            try:
                libelles.append(str(enfant.cget("text")))
            except Exception:       # noqa: BLE001 - tous les widgets n'ont pas de texte
                pass
            parcourir(enfant)

    parcourir(application.corps)
    assert "Nu uitvoeren" in libelles
    assert "Lancer maintenant" not in libelles


def test_les_trois_langues_traduisent_les_memes_boutons(application):
    for code, attendu in (("fr", "Lancer maintenant"), ("en", "Run now"),
                          ("nl", "Nu uitvoeren")):
        application._basculer_langue(code)
        assert application._texte("panneau.lancer") == attendu


def test_la_fenetre_d_historique_liste_les_executions(application):
    historique.enregistrer("ok", 42.0, "run")
    application.afficher_panneau()

    application._ouvrir_historique()

    fenetres = [w for w in application.racine.winfo_children() if isinstance(w, tk.Toplevel)]
    assert fenetres, "aucune fenêtre d'historique ouverte"
    fenetres[-1].destroy()


def test_la_fenetre_d_historique_dit_un_fichier_illisible(application, monkeypatch):
    """Une table vide dirait « aucun historique » alors que le fichier existe et se refuse."""

    def illisible(*a, **k):
        raise OSError("droits refuses")

    monkeypatch.setattr(app.historique, "recentes", illisible)
    application.afficher_panneau()

    application._ouvrir_historique()

    fenetres = [w for w in application.racine.winfo_children() if isinstance(w, tk.Toplevel)]
    assert fenetres, "aucune fenêtre d'historique ouverte"
    textes = []

    def parcourir(widget):
        for enfant in widget.winfo_children():
            try:
                textes.append(str(enfant.cget("text")))
            except tk.TclError:
                pass  # un widget sans texte : on continue la descente
            parcourir(enfant)

    parcourir(fenetres[-1])
    assert application._texte("histo.illisible") in textes
    fenetres[-1].destroy()


def test_un_perimetre_fautif_est_signale_et_restaure(application, monkeypatch):
    """Le fichier fautif doit être nommé à l'ouverture, pas découvert au run."""
    mauvais = config.chemin_perimetre(application.dossier)
    mauvais.write_text('{"stack": ["box drive"]}', encoding="utf-8")
    monkeypatch.setattr(app.messagebox, "askyesno", lambda *a, **k: True)

    application._perimetre_en_attente = ["stack : objet attendu"]
    application._signaler_perimetre()

    assert config.charger_perimetre(application.dossier) == {}
    assert (mauvais.with_name(mauvais.name + ".invalide")).exists()


def test_des_reglages_fautifs_sont_signales_sans_effacer_l_adresse(application, monkeypatch):
    """Corriger, pas réinitialiser : effacer les réglages effacerait l'adresse."""
    monkeypatch.setattr(app.messagebox, "askyesno", lambda *a, **k: False)
    application.reglages["email_user"] = "quelquun@example.com"
    avant = dict(application.reglages)
    application._reglages_en_attente = ["heure : format attendu HH:MM"]

    application._signaler_reglages()

    assert application._reglages_en_attente == []
    assert application.reglages == avant, "les réglages ne doivent pas être réinitialisés"


def test_le_bouton_de_mise_a_jour_annonce_une_version_plus_recente(application, monkeypatch):
    """La requête part hors du fil UI, puis le résultat revient par le fil principal."""
    import time as _time

    monkeypatch.setattr(app.updates, "derniere_release",
                        lambda *a, **k: {"tag": "v9.9.9", "empreintes": {}})
    vus = []
    monkeypatch.setattr(application, "_afficher_maj",
                        lambda publiee, empreintes: vus.append((publiee, empreintes)))
    application.afficher_panneau()
    statut_avant = application.var_statut.get()

    application._verifier_maj()
    for _ in range(200):
        application.racine.update()
        if not application._maj_en_cours:
            break
        _time.sleep(0.02)

    assert vus, "aucune fenêtre annonçant la nouvelle version"
    assert vus[0][0] == "v9.9.9"
    assert application.var_statut.get() == statut_avant, "la ligne d'état doit être restaurée"


def test_le_panneau_donne_acces_aux_reglages(application):
    """Sans cette porte, une configuration déjà enregistrée n'était plus modifiable."""
    application.afficher_panneau()
    textes = []

    def parcourir(widget):
        for enfant in widget.winfo_children():
            try:
                textes.append(str(enfant.cget("text")))
            except Exception:       # noqa: BLE001 - tous les widgets n'ont pas de texte
                pass
            parcourir(enfant)

    parcourir(application.corps)
    assert application._texte("panneau.reglages") in textes


def test_adresse_outlook_refusee(application):
    application.page_courriel()
    application.var_expediteur.set("quelquun@outlook.com")
    application.var_destinataire.set("quelquun@outlook.com")
    assert application._collecter_courriel() is False


def test_domaines_contactes_lus_depuis_le_moteur():
    from secdailybrief.etat import domaines_contactes

    domaines = domaines_contactes()
    assert "cert.cyber.gouv.fr" in domaines
    assert all(" " not in domaine for domaine in domaines)

# --- Navigation : on ne reste jamais prisonnier d'un écran ---------------------------------

def test_precedent_depuis_reglages_revient_au_panneau(application, monkeypatch):
    """Ouvert par « Réglages », « Précédent » remontait vers le consentement puis la langue :
    impossible de revenir au panneau, et les canaux d'alerte inatteignables."""
    application.reglages["email_user"] = "bot@example.com"
    appels = []
    monkeypatch.setattr(application, "afficher_panneau", lambda: appels.append("panneau"))
    monkeypatch.setattr(application, "page_consentement", lambda: appels.append("consentement"))

    application._precedent_courriel()

    assert appels == ["panneau"]


def test_precedent_au_premier_lancement_remonte_l_assistant(application, monkeypatch):
    """Sans configuration enregistrée, il n'y a pas de panneau où revenir."""
    application.reglages.pop("email_user", None)
    appels = []
    monkeypatch.setattr(application, "afficher_panneau", lambda: appels.append("panneau"))
    monkeypatch.setattr(application, "page_consentement", lambda: appels.append("consentement"))

    application._precedent_courriel()

    assert appels == ["consentement"]


def test_le_panneau_ouvre_les_canaux_en_un_clic(application):
    """Les canaux vivaient au bout de l'assistant, sans porte une fois la configuration faite."""
    application.reglages["email_user"] = "bot@example.com"
    application.afficher_panneau()

    application.page_planification()                  # ce que fait le bouton « Alertes »

    for nom in ("var_mail", "var_slack_on", "var_discord_on", "var_telegram_on",
                "var_discord", "var_telegram_token"):
        assert hasattr(application, nom), nom


def test_revenir_des_canaux_ne_perd_pas_les_webhooks(application):
    """« Précédent » puis « Suivant » vidait l'adresse Discord : elle était relue du fichier
    de secrets, qui n'avait pas encore été écrit."""
    application.reglages["email_user"] = "bot@example.com"
    application.page_planification()
    application.var_discord.set("https://discord.com/api/webhooks/123/abc")
    application.var_discord_on.set(True)
    application.var_telegram_token.set("123456:jeton")
    application.var_telegram_chat.set("-100999")

    application._precedent_planification()
    application.page_planification()

    assert application.var_discord.get() == "https://discord.com/api/webhooks/123/abc"
    assert application.var_discord_on.get() is True
    assert application.var_telegram_token.get() == "123456:jeton"
    assert application.var_telegram_chat.get() == "-100999"

# --- Fenêtre « À propos » ----------------------------------------------------------------

def test_about_affiche_la_version_du_paquet(application):
    """La fenêtre annonçait « 1.0.0 » en dur, six versions durant, pendant que le panneau et
    le badge des versions disaient autre chose."""
    lignes = application._lignes_about()

    assert lignes[0] == f"SecDailyBrief {__version__}"
    assert "1.0.0" not in "\n".join(lignes)
    assert any(ligne.endswith(": Apache-2.0") for ligne in lignes)


def test_about_suit_une_version_differente(application, monkeypatch):
    """La vérification porte sur le paquet, pas sur la valeur du jour."""
    monkeypatch.setattr(app, "version_actuelle", "9.9.9")

    assert application._lignes_about()[0] == "SecDailyBrief 9.9.9"

# --- Aide des canaux : le « ? » a côté de Discord, Slack et Telegram ----------------------

def test_chaque_canal_a_son_aide(application):
    """Les champs ne disaient pas quoi y coller : un « ? » par canal, qui mène à sa section."""
    application.reglages["email_user"] = "bot@example.com"
    application.page_planification()

    assert set(application.aides_canaux) == {"slack", "discord", "telegram"}
    for ancre, aide in application.aides_canaux.items():
        assert application._url_aide(ancre).endswith(f"docs/ALERTES.md#{ancre}")
        # Le « ? » est dans la troisieme colonne, a droite du champ.
        assert aide.grid_info()["column"] == 2


def test_l_aide_survolee_existe_dans_les_neuf_langues():
    """Le test de parité verifie la presence des cles ; celui-ci verifie qu'elles disent
    quelque chose, et que la traduction n'est pas restee vide."""
    from secdailybrief import i18n

    for code in i18n.TEXTES:
        textes = i18n.textes(code)
        for cle in ("alertes.aide.discord", "alertes.aide.slack", "alertes.aide.telegram"):
            assert textes[cle].strip(), f"{code} : {cle} vide"

def test_l_infobulle_indique_qu_on_peut_cliquer(application, monkeypatch):
    """Le survol dit quoi coller ; il doit aussi dire qu'un clic mène plus loin."""
    textes = []
    monkeypatch.setattr(application, "_info_bulle",
                        lambda widget, texte: textes.append(texte))
    application.reglages["email_user"] = "bot@example.com"

    application.page_planification()

    assert len(textes) == 4
    for texte in textes:
        assert application._texte("alertes.aide.clic") in texte
        assert "\n" in texte

def test_la_fenetre_de_mise_a_jour_montre_l_empreinte(application):
    """Une boîte de dialogue ne laisse pas copier son texte : l'empreinte est dans un champ."""
    attendu = app.updates.nom_archive("9.9.9", portable=app.paths.est_portable())

    application._afficher_maj("v9.9.9", {attendu: "abc123def456"})

    champs = []

    def parcourir(widget):
        for enfant in widget.winfo_children():
            if enfant.winfo_class() in ("TEntry", "Entry"):
                champs.append(enfant.get())
            parcourir(enfant)

    parcourir(application.racine)
    assert "abc123def456" in champs

    # On referme la fenetre ouverte par le test : une fenetre par test, pas une de plus.
    for enfant in application.racine.winfo_children():
        if isinstance(enfant, tk.Toplevel):
            enfant.destroy()


def test_la_fenetre_de_mise_a_jour_sans_empreinte_le_dit(application):
    """Si l'empreinte manque, on renvoie vers SHA256SUMS plutot que d'afficher un champ vide."""
    application._afficher_maj("v9.9.9", {})

    textes = []

    def parcourir(widget):
        for enfant in widget.winfo_children():
            try:
                textes.append(str(enfant.cget("text")))
            except tk.TclError:
                # Un widget detruit pendant le parcours n'a plus de texte a lire.
                pass
            parcourir(enfant)

    parcourir(application.racine)
    assert any("SHA256SUMS" in texte for texte in textes)

    for enfant in application.racine.winfo_children():
        if isinstance(enfant, tk.Toplevel):
            enfant.destroy()

def test_about_lit_le_commit_du_moteur_epingle(application):
    """Le binaire figé posait vendor/ sous _internal : la fenêtre affichait « Engine: ? »."""

    verrou = json.loads((app.engine.dossier() / "engine.json").read_text(encoding="utf-8"))

    lignes = application._lignes_about()

    assert verrou["commit"] in lignes[1]
    assert "?" not in lignes[1]


def test_about_efface_la_ligne_engine_si_le_verrou_manque(application, monkeypatch,
                                                      tmp_path):
    """Une ligne qui annonce « inconnu » est un defaut deguise : elle disparait."""
    monkeypatch.setattr(app.engine, "dossier", lambda: tmp_path)

    lignes = application._lignes_about()

    assert lignes[0].startswith("SecDailyBrief ")
    assert not any(application._texte("about.moteur") in ligne for ligne in lignes)
    assert "?" not in "".join(lignes)

def test_la_fenetre_about_n_a_pas_de_libelle_anglais_en_francais():
    """L'interface francaise affichait « About », « Engine », « License », « Repository » :
    le titre et les libelles n'avaient jamais ete traduits."""
    from secdailybrief import i18n

    fr = i18n.textes("fr")
    en = i18n.textes("en")

    for cle in ("about.titre", "about.moteur", "about.licence", "about.depot"):
        assert fr[cle] != en[cle], f"{cle} n'est pas traduit"


def test_une_erreur_du_fil_de_travail_debloque_la_fenetre(application, monkeypatch):
    """Sans cela, « Rapport en cours… » tournait indéfiniment, boutons désactivés."""
    vues = []
    monkeypatch.setattr(application, "_signaler_erreur_travail", vues.append)
    suite_appelee = []
    # monkeypatch, et non affectation directe : sinon la racine reste modifiee pour
    # tous les tests suivants, et leurs rappels after() deviennent recursifs.
    monkeypatch.setattr(application.racine, "after", lambda delai, rappel: rappel())

    def travail():
        raise RuntimeError("panne simulee")

    application._en_arriere_plan(travail, suite_appelee.append, delai=1)

    for _ in range(50):                 # le fil de travail est asynchrone
        if vues:
            break
        import time

        time.sleep(0.02)

    assert vues and isinstance(vues[0], RuntimeError)
    assert not suite_appelee            # le résultat n'est jamais utilisé quand il n'y en a pas


def test_le_mode_preview_n_exige_pas_de_mot_de_passe():
    """L'interface s'en passait, la ligne de commande non : même règle pour les deux."""
    from secdailybrief import runner

    assert runner.exige_mot_de_passe("preview") is False
    assert runner.exige_mot_de_passe("sources") is False
    assert runner.exige_mot_de_passe("run") is True
    assert runner.exige_mot_de_passe("alerte") is True


def test_les_erreurs_de_reglages_sont_affichees_en_clair(application):
    """« courriel.expediteur » au lieu d'« Adresse d'envoi » : illisible au moment où l'on est bloqué."""
    from secdailybrief import config

    problemes = config.valider({})
    libelles = application._libelles(problemes)

    assert "courriel.expediteur" not in libelles
    # Le libellé attendu vient de la langue de l'application, pas d'une chaîne française écrite
    # ici : sur une machine anglaise, la version codée en dur faisait échouer la CI.
    assert application._texte("courriel.expediteur") in libelles
    assert len(libelles) == len(problemes)


def test_les_phrases_du_perimetre_traversent_sans_etre_traduites(application):
    """valider_perimetre() renvoie des phrases, pas des clés : elles doivent rester intactes."""
    phrase = "le fichier doit contenir un objet JSON"

    assert application._libelles([phrase]) == [phrase]


def test_le_test_d_envoi_ne_bloque_pas_le_fil_de_l_interface(application, monkeypatch):
    """Vingt secondes sans fenêtre, c'est Windows qui écrit « Ne répond pas » au bout de cinq."""
    from secdailybrief import mail

    application.page_courriel()          # la page construit var_mot_de_passe
    application.var_mot_de_passe.set("motdepasse")
    application._collecter_courriel = lambda: True
    application._synchroniser_adresses = lambda: None
    ordre = []

    def lent(config, mot_de_passe):
        ordre.append("debut")
        import time

        time.sleep(0.3)                     # simule la connexion SMTP
        ordre.append("fin")

    monkeypatch.setattr(mail, "tester_envoi", lent)

    application._tester_envoi()

    # Le libellé « en cours » est posé avant l'appel, et le fil UI a déjà rendu la main.
    assert application.var_test.get() in (
        application._texte("courriel.test.encours"),
        application._texte("courriel.test.ok"),
    )

    for _ in range(200):
        application.racine.update()      # laisse Tk executer les rappels after()
        if application.var_test.get() == application._texte("courriel.test.ok"):
            break
        import time

        time.sleep(0.01)

    assert ordre == ["debut", "fin"]
    assert application.var_test.get() == application._texte("courriel.test.ok")
    assert application.mot_de_passe == "motdepasse"


def test_un_test_d_envoi_rate_affiche_l_echec(application, monkeypatch):
    from secdailybrief import mail

    application.page_courriel()          # la page construit var_mot_de_passe
    application.var_mot_de_passe.set("motdepasse")
    application._collecter_courriel = lambda: True
    application._synchroniser_adresses = lambda: None

    def echoue(config, mot_de_passe):
        raise OSError("SMTP refuse")

    monkeypatch.setattr(mail, "tester_envoi", echoue)

    application._tester_envoi()

    import time

    for _ in range(200):
        application.racine.update()
        if application.var_test.get() == application._texte("courriel.test.echec"):
            break
        time.sleep(0.01)

    assert application.var_test.get() == application._texte("courriel.test.echec")

def test_terminer_sans_consentement_ne_sauvegarde_rien(application, monkeypatch):
    """Arriver par « Reglages » ne vaut pas accord : la trace d'un consentement doit etre vraie."""
    appels = []
    monkeypatch.setattr(app.configuration, "enregistrer", lambda *a, **k: appels.append(a))
    pages = []
    monkeypatch.setattr(application, "page_consentement", lambda: pages.append(True))

    # Les champs de la page de planification, sans construire la page entiere.
    application.var_heure = tk.StringVar(value="07:00")
    application.var_alertes = tk.BooleanVar(value=False)
    application.var_fenetre = tk.StringVar(value="27")
    application.var_fuseau = tk.StringVar(value="Europe/Brussels")
    monkeypatch.setattr(application, "_collecter_canaux", lambda: None)

    application.brouillon["consentement"] = False
    application._terminer()

    assert pages == [True]      # renvoye a la page qui demande l'accord
    assert appels == []         # et rien n'a ete enregistre

def test_les_cles_d_api_sont_saisies_et_rangees_dans_le_magasin(application, monkeypatch):
    """La fonctionnalite existait cote moteur, aucune page ne permettait de la saisir."""
    ranges = {}
    monkeypatch.setattr(app.secrets, "enregistrer_jetons", lambda chemin, jetons: ranges.update(jetons))
    monkeypatch.setattr(app.configuration, "enregistrer", lambda *a, **k: None)
    monkeypatch.setattr(app.configuration, "enregistrer_perimetre", lambda *a, **k: None)
    monkeypatch.setattr(application, "page_courriel", lambda: None)

    application.page_planification()
    application.mot_de_passe = "motdepasse"
    application.brouillon.update({"consentement": True, "email_user": "a@b.fr",
                                "recipient_email": "a@b.fr", "smtp_security": "ssl"})
    application.var_nvd.set("3f1c2a9e-1b2c-4d5e-8f90-1234567890ab")
    application.var_github.set("ghp_" + "a" * 36)
    application.var_heure.set("07:00")
    application.var_fenetre.set("27")
    application.var_fuseau.set("Europe/Brussels")

    application._terminer()

    assert ranges.get("nvd_api_key") == "3f1c2a9e-1b2c-4d5e-8f90-1234567890ab"
    assert ranges.get("github_token") == "ghp_" + "a" * 36


def test_une_cle_d_api_mal_formee_bloque_l_enregistrement(application, monkeypatch):
    """Une clé qui ne peut pas en être une doit être refusée au moment où on la saisit."""
    vus = []
    monkeypatch.setattr(app.messagebox, "showerror",
                        lambda titre, texte: vus.append(texte))
    monkeypatch.setattr(app.configuration, "enregistrer",
                        lambda *a, **k: pytest.fail("rien ne doit être enregistré"))
    monkeypatch.setattr(app.configuration, "enregistrer_perimetre", lambda *a, **k: None)
    monkeypatch.setattr(app.secrets, "enregistrer_jetons", lambda *a, **k: None)
    monkeypatch.setattr(application, "page_courriel", lambda: None)

    application.page_planification()
    application.mot_de_passe = "motdepasse"
    application.brouillon.update({"consentement": True, "email_user": "a@b.fr",
                                  "recipient_email": "a@b.fr", "smtp_security": "ssl"})
    application.var_nvd.set("pas-un-uuid")
    application.var_heure.set("07:00")
    application.var_fenetre.set("27")
    application.var_fuseau.set("Europe/Brussels")

    application._terminer()

    assert vus, "l'utilisateur doit savoir quelle clé est refusée"
    assert "NVD" in vus[0]


def test_les_cles_en_clair_de_config_json_migrent_au_demarrage(racine, tmp_path, monkeypatch):
    """Une clé écrite dans config.json avant 1.7.9 ne doit pas y rester en clair.

    `config.enregistrer` réécrit exprès les clés du moteur quand les réglages les portent : sans
    migration, un utilisateur qui avait édité `config.json` gardait une copie lisible de sa clé
    à côté de celle du magasin.
    """
    monkeypatch.setenv(paths.VARIABLE_DONNEES, str(tmp_path))
    dossier = paths.s_assurer_dossier()
    cle = "3f1c2a9e-1b2c-4d5e-8f90-1234567890ab"
    (dossier / "config.json").write_text(
        json.dumps({"timezone": "Europe/Brussels", "nvd_api_key": cle}), encoding="utf-8")
    monkeypatch.setattr(app.messagebox, "showinfo", lambda *a, **k: "ok")
    monkeypatch.setattr(app.messagebox, "showerror", lambda *a, **k: "ok")

    instance = app.Application(racine, dossier)
    try:
        enregistre = json.loads((dossier / "config.json").read_text(encoding="utf-8"))
        assert "nvd_api_key" not in enregistre
        assert secrets.charger_jetons(paths.chemin_secret()).get("nvd_api_key") == cle
        assert instance.jetons.get("nvd_api_key") == cle
    finally:
        instance.corps.destroy()
        instance.pied.destroy()


def test_une_migration_ratee_laisse_la_cle_dans_config_json(racine, tmp_path, monkeypatch):
    """Sans magasin disponible, mieux vaut une clé lisible qu'une clé perdue."""
    monkeypatch.setenv(paths.VARIABLE_DONNEES, str(tmp_path))
    dossier = paths.s_assurer_dossier()
    cle = "3f1c2a9e-1b2c-4d5e-8f90-1234567890ab"
    (dossier / "config.json").write_text(
        json.dumps({"timezone": "Europe/Brussels", "nvd_api_key": cle}), encoding="utf-8")
    monkeypatch.setattr(app.messagebox, "showinfo", lambda *a, **k: "ok")
    monkeypatch.setattr(app.messagebox, "showerror", lambda *a, **k: "ok")

    def refuse(*a, **k):
        raise OSError("magasin indisponible")

    monkeypatch.setattr(app.secrets, "enregistrer_jetons", refuse)

    instance = app.Application(racine, dossier)
    try:
        enregistre = json.loads((dossier / "config.json").read_text(encoding="utf-8"))
        assert enregistre.get("nvd_api_key") == cle
    finally:
        instance.corps.destroy()
        instance.pied.destroy()


def test_un_echec_de_programmation_au_premier_terminer_est_affiche(application, monkeypatch):
    """Le premier « Terminer » ne doit pas mourir quand la tâche ne peut pas être posée.

    Sur un Linux sans bus systemd, `systemctl --user` échoue après que la configuration a été
    écrite. L'utilisateur doit lire la raison ; il doit surtout ne pas subir une AttributeError
    venue d'une ligne d'état que seul le panneau crée. Seul le planificateur est forcé en échec,
    tout le reste suit le chemin réel de l'assistant.
    """
    monkeypatch.setattr(app.configuration, "enregistrer", lambda *a, **k: None)
    monkeypatch.setattr(app.configuration, "enregistrer_perimetre", lambda *a, **k: None)
    monkeypatch.setattr(app.secrets, "enregistrer_jetons", lambda *a, **k: None)
    monkeypatch.setattr(application, "page_courriel", lambda: None)

    def refuse(*a, **k):
        raise OSError("systemctl --user: no bus")

    monkeypatch.setattr(app.schedule, "installer", refuse)

    application.page_planification()
    application.mot_de_passe = "motdepasse"
    application.brouillon.update({"consentement": True, "email_user": "a@b.fr",
                                  "recipient_email": "a@b.fr", "smtp_security": "ssl"})
    application.var_heure.set("07:00")
    application.var_fenetre.set("27")
    application.var_fuseau.set("Europe/Brussels")

    application._terminer()                       # ne doit pas lever

    assert "OSError" in application.var_statut.get()


def test_la_ligne_d_etat_vide_suit_la_langue(application):
    """Elle est créée une fois, dans la langue de démarrage : la bascule doit la reprendre."""
    autre = "en" if application.langue != "en" else "fr"

    application._basculer_langue(autre)

    assert application.var_statut.get() == application._texte("panneau.jamais")


def test_un_message_d_echec_survit_au_changement_de_langue(application):
    """Un échec de programmation n'est pas une valeur par défaut : il ne se retraduit pas."""
    message = "Planification impossible (OSError)"
    application._afficher_statut(message)
    autre = "en" if application.langue != "en" else "fr"

    application._basculer_langue(autre)

    assert application.var_statut.get() == message


def test_les_cles_d_api_sont_masquees_a_l_ecran(application):
    """Un champ de clé lisible à l'écran est un secret montré à qui regarde.

    Le garde mécanique de `test_relecture` lit les lignes qui nomment le secret ; ces trois
    champs-là sont construits dans une boucle, avec `textvariable=variable`, donc il ne les voit
    pas. Ce test interroge les widgets réels : chaque champ de clé doit porter un masque.
    """
    import tkinter.ttk as ttk

    application.page_planification()

    def entrees(widget):
        for enfant in widget.winfo_children():
            if isinstance(enfant, ttk.Entry):
                yield enfant
            yield from entrees(enfant)

    masques = {str(entree.cget("textvariable")): str(entree.cget("show"))
               for entree in entrees(application.corps)}

    for variable in (application.var_nvd, application.var_ransomware,
                     application.var_github):
        assert masques.get(str(variable)), "champ de clé sans masque"


def test_la_page_des_cles_montre_celles_deja_rangees(application):
    """Chemin de lecture : la page affiche ce que le magasin contient.

    Un champ qui repart vide a chaque visite oblige a ressaisir une cle deja rangee, et la
    sauvegarde suivante l'efface. Le test vise ce seul chemin : il reste vert si la collecte
    disparait, et rougit si l'affichage cesse de lire self.jetons.
    """
    # À l'ouverture, le dictionnaire de travail est une copie du magasin : c'est lui que la page
    # relit, pour qu'une saisie refusée ne remplace pas les jetons en service.
    application.jetons_saisis["nvd_api_key"] = "cle-rangee-nvd"
    application.jetons_saisis["github_token"] = "jeton-range-github"

    application.page_planification()

    assert application.var_nvd.get() == "cle-rangee-nvd"
    assert application.var_github.get() == "jeton-range-github"


def test_revenir_en_arriere_garde_les_cles_saisies(application):
    """Chemin de collecte : quitter la page puis y revenir ne doit rien perdre.

    La page relit ses champs dans self.jetons, que seul _collecter_canaux remplit. Sans cet
    appel, le retour arriere perd les cles saisies : c'est le defaut corrige pour les webhooks,
    et la raison d'etre de ce test. Il observe le magasin, pas l'affichage, pour que la panne
    de l'un ne fasse pas rougir le test de l'autre.
    """
    application.page_planification()
    application.var_nvd.set("cle-saisie-nvd")
    application.var_github.set("jeton-saisi-github")

    application._precedent_planification()      # collecte, puis page « stack »

    assert application.jetons_saisis.get("nvd_api_key") == "cle-saisie-nvd"
    assert application.jetons_saisis.get("github_token") == "jeton-saisi-github"
    # Et les jetons en service n'ont pas bougé : c'est la garantie apportée par C2.
    assert "nvd_api_key" not in application.jetons
    assert "github_token" not in application.jetons


def test_effacer_donnees_ferme_le_journal_avant_de_le_supprimer(application, monkeypatch):
    """Sur Windows, un journal encore ouvert ne se supprime pas : la promesse doit tenir.

    Le gestionnaire de rotation garde le fichier ouvert. Sans fermeture prealable, unlink
    echoue et « supprimer toutes mes donnees » laissait le journal derriere lui.
    """
    journal = paths.chemin_journal()
    app.logging_setup.journaliser(journal)
    assert journal.exists()

    monkeypatch.setattr(app.messagebox, "askyesno", lambda *a, **k: True)
    monkeypatch.setattr(app.messagebox, "showwarning",
                        lambda titre, texte: pytest.fail("rien ne devrait resister : " + texte))
    monkeypatch.setattr(application.racine, "destroy", lambda: None)

    try:
        application._effacer_donnees()
    finally:
        app.logging_setup.fermer()

    assert not journal.exists()


def test_effacer_donnees_signale_ce_qui_resiste(application, monkeypatch, tmp_path):
    """Un fichier qui resiste doit etre nomme, pas avale par un « except: pass »."""
    (tmp_path / "config.json").mkdir()          # unlink echoue sur un dossier

    monkeypatch.setattr(app.messagebox, "askyesno", lambda *a, **k: True)
    monkeypatch.setattr(application.racine, "destroy", lambda: None)
    vus = []
    monkeypatch.setattr(app.messagebox, "showwarning",
                        lambda titre, texte: vus.append((titre, texte)))

    application._effacer_donnees()

    assert vus, "l'utilisateur doit savoir ce qui reste"
    assert "config.json" in vus[0][1]


def test_effacer_donnees_retire_aussi_le_secret_du_trousseau(application, monkeypatch):
    """Le fichier ne porte pas toujours le secret : le trousseau doit être vidé aussi.

    La substitution porte sur `plateforme.oublier_secret`, un cran sous `secrets` : le test
    couvre ainsi le panneau, la délégation de `secrets.oublier_trousseau` et la couche système,
    au lieu de s'arrêter juste avant la ligne à prouver.
    """
    appels = []
    monkeypatch.setattr(app.secrets.plateforme, "oublier_secret",
                        lambda: appels.append(True))
    monkeypatch.setattr(app.messagebox, "askyesno", lambda *a, **k: True)
    monkeypatch.setattr(app.messagebox, "showwarning", lambda *a, **k: None)
    monkeypatch.setattr(application.racine, "destroy", lambda: None)

    application._effacer_donnees()

    assert appels == [True]


def test_effacer_donnees_refuse_pendant_une_execution(application, monkeypatch):
    """Un moteur qui tourne réécrirait l'état après la remise à zéro, et pourrait envoyer."""
    vus = []
    monkeypatch.setattr(app.messagebox, "showwarning",
                        lambda titre, texte: vus.append(texte))
    monkeypatch.setattr(app.messagebox, "askyesno",
                        lambda *a, **k: pytest.fail("aucune confirmation ne doit être demandée"))
    application._en_cours = True

    application._effacer_donnees()

    assert vus == [application._texte("panneau.effacer.occupe")]


def test_effacer_donnees_retire_le_verrou_et_le_provisoire_de_l_historique(application,
                                                                          monkeypatch):
    """Deux fichiers voisins de l'historique survivaient à la remise à zéro."""
    verrou = paths.chemin_etat("historique.verrou")
    provisoire = paths.chemin_etat("historique.tmp")
    for chemin in (verrou, provisoire):
        chemin.parent.mkdir(parents=True, exist_ok=True)
        chemin.write_text("x", encoding="utf-8")
    monkeypatch.setattr(app.messagebox, "askyesno", lambda *a, **k: True)
    monkeypatch.setattr(app.messagebox, "showwarning", lambda *a, **k: None)
    monkeypatch.setattr(application.racine, "destroy", lambda: None)

    application._effacer_donnees()

    assert not verrou.exists()
    assert not provisoire.exists()


def test_un_echec_des_secrets_n_applique_rien_et_le_dit(application, monkeypatch):
    """C2 : config.json portait les nouvelles adresses, le secret les anciennes, sans un mot."""
    monkeypatch.setattr(application, "_programmer", lambda: None)
    messages = []
    monkeypatch.setattr(app.messagebox, "showerror",
                        lambda titre, texte: messages.append(texte))

    def refuse(*arguments, **options):
        raise OSError("disque plein")

    monkeypatch.setattr(app.secrets, "enregistrer_jetons", refuse)
    application.page_courriel()
    application.var_expediteur.set("bot@example.com")
    application.var_destinataire.set("bot@example.com")
    application.var_mot_de_passe.set("abcd efgh ijkl mnop")
    application._courriel_suivant()
    application.page_planification()
    application.var_heure.set("06:00")
    application.var_fenetre.set("27")
    application.var_fuseau.set("Europe/Brussels")
    application.brouillon["consentement"] = True

    application._terminer()                 # ne doit pas lever

    assert messages, "l'echec doit etre annonce"
    assert "disque plein" in messages[0]
    # Les secrets d'abord : rien n'a ete ecrit, donc les anciens jetons restent en service.
    assert "smtp_password" not in application.jetons
    assert config.charger(application.dossier)["email_user"] == ""


def test_effacer_donnees_retire_les_provisoires(application, monkeypatch):
    """C12 : `secret.dpapi.tmp` porte le secret complet ; l'effacement l'ignorait."""
    provisoires = [application.dossier / "secret.dpapi.tmp",
                   application.dossier / "config.json.tmp"]
    for chemin in provisoires:
        chemin.write_text("x", encoding="utf-8")
    monkeypatch.setattr(app.messagebox, "askyesno", lambda *a, **k: True)
    monkeypatch.setattr(app.messagebox, "showwarning", lambda *a, **k: None)
    monkeypatch.setattr(application.racine, "destroy", lambda: None)

    application._effacer_donnees()

    assert not any(chemin.exists() for chemin in provisoires)


def test_effacer_donnees_retire_l_apercu_texte_et_le_perimetre_mis_de_cote(application,
                                                                          monkeypatch):
    """C12, deuxième passe : le texte du rapport et l'ancien périmètre survivaient.

    `preview.txt` est le rapport complet en clair, et `perimetre.json.invalide` porte les pays,
    la stack et les cibles d'avant la restauration. La confirmation promet que tout est
    supprimé : ces deux fichiers du dossier de données doivent partir avec le reste.
    """
    restes = [application.dossier / "preview.txt",
              application.dossier / "perimetre.json.invalide"]
    for chemin in restes:
        chemin.write_text("x", encoding="utf-8")
    monkeypatch.setattr(app.messagebox, "askyesno", lambda *a, **k: True)
    monkeypatch.setattr(app.messagebox, "showwarning", lambda *a, **k: None)
    monkeypatch.setattr(application.racine, "destroy", lambda: None)

    application._effacer_donnees()

    assert not any(chemin.exists() for chemin in restes)


def test_effacer_donnees_retire_le_marqueur_le_rapport_texte_et_le_verrou_du_moteur(application,
                                                                                    monkeypatch):
    """H-1 (audit du 14 decembre) : trois fichiers du moteur survivaient a l'effacement."""
    restes = [application.dossier / "derniere_veille.json",
              application.dossier / "rapport.txt",
              application.dossier / ".moteur.verrou"]
    for chemin in restes:
        chemin.write_text("x", encoding="utf-8")
    monkeypatch.setattr(app.messagebox, "askyesno", lambda *a, **k: True)
    monkeypatch.setattr(app.messagebox, "showwarning", lambda *a, **k: None)
    monkeypatch.setattr(application.racine, "destroy", lambda: None)

    application._effacer_donnees()

    assert not any(chemin.exists() for chemin in restes)


def test_effacer_donnees_retire_aussi_l_etat_orca(application, monkeypatch):
    """Le collecteur Orca cree son propre etat : l'effacement doit le retirer comme seen.json."""
    etat_orca = application.dossier / "orca_state.json"
    etat_orca.write_text('{"schema": 1, "vus": {}}', encoding="utf-8")
    monkeypatch.setattr(app.messagebox, "askyesno", lambda *a, **k: True)
    monkeypatch.setattr(app.messagebox, "showwarning", lambda *a, **k: None)
    monkeypatch.setattr(application.racine, "destroy", lambda: None)

    application._effacer_donnees()

    assert not etat_orca.exists()


def test_effacer_donnees_retire_les_journaux_sqlite(application, monkeypatch):
    """m-4 : SQLite laisse -wal, -shm et -journal a cote de la base."""
    restes = [application.dossier / f"stats.db{suffixe}"
              for suffixe in ("-wal", "-shm", "-journal")]
    for chemin in restes:
        chemin.write_text("x", encoding="utf-8")
    monkeypatch.setattr(app.messagebox, "askyesno", lambda *a, **k: True)
    monkeypatch.setattr(app.messagebox, "showwarning", lambda *a, **k: None)
    monkeypatch.setattr(application.racine, "destroy", lambda: None)

    application._effacer_donnees()

    assert not any(chemin.exists() for chemin in restes)


def test_une_taille_de_texte_invalide_ne_bloque_pas_l_ouverture(racine, tmp_path, monkeypatch):
    """`"12px"` faisait lever int() dans __init__ : l'application ne s'ouvrait plus."""
    monkeypatch.setenv(paths.VARIABLE_DONNEES, str(tmp_path))
    (tmp_path / "config.json").write_text(json.dumps({
        "email_user": "a@b.fr", "heure": "06:00", "window_hours": "27",
        "smtp_security": "ssl", "timezone": "Europe/Brussels", "taille_texte": "12px",
    }), encoding="utf-8")
    fenetre = tk.Toplevel(racine)
    fenetre.withdraw()
    try:
        instance = app.Application(fenetre, tmp_path)
        assert instance.taille == 10
    finally:
        fenetre.destroy()


def test_la_migration_des_cles_ne_bloque_pas_l_ouverture(application, monkeypatch):
    """Une ecriture impossible de config.json ne doit pas sortir de __init__."""
    application.reglages["nvd_api_key"] = "cle-heritee"
    application.jetons = {}
    monkeypatch.setattr(app.secrets, "enregistrer_jetons", lambda *a, **k: None)

    def refuse(*args, **kwargs):
        raise OSError("disque plein")

    monkeypatch.setattr(app.configuration, "enregistrer", refuse)

    application._migrer_cles_anciennes()      # ne leve pas

    assert application.jetons["nvd_api_key"] == "cle-heritee"


def test_une_cle_moteur_qui_n_est_pas_du_texte_ne_bloque_pas_l_ouverture(application,
                                                                        monkeypatch):
    """`"nvd_api_key": 123` faisait lever `.strip()` dans __init__ : la fenetre ne s'ouvrait pas.

    La valeur n'est pas migree (ce n'est pas une cle, c'est une faute de saisie) : elle reste
    dans config.json, ou le diagnostic la signale.
    """
    application.reglages["nvd_api_key"] = 123
    application.jetons = {}
    monkeypatch.setattr(app.secrets, "enregistrer_jetons", lambda *a, **k: None)

    application._migrer_cles_anciennes()      # ne leve pas

    assert "nvd_api_key" not in application.jetons
    assert application.reglages["nvd_api_key"] == 123


def test_la_barre_d_activite_detruite_ne_leve_pas(application):
    """Quitter le panneau pendant un run detruisait la barre ; le statut final etait perdu."""
    application.afficher_panneau()
    application.cadre_activite.destroy()

    application._afficher_activite(False)     # ne leve pas


# --- B-14 : le rapport le plus recent ------------------------------------------------------


def _ecrire_avec_date(chemin: Path, contenu: str, date: float) -> None:
    chemin.write_text(contenu, encoding="utf-8")
    os.utime(chemin, (date, date))


def test_le_rapport_le_plus_recent_est_ouvert(application, monkeypatch):
    """L'aperçu était ouvert même quand la copie du dernier envoi était plus récente."""
    _ecrire_avec_date(application.dossier / "preview.html", "apercu", 1_000_000)
    _ecrire_avec_date(application.dossier / "rapport.html", "rapport", 2_000_000)
    ouverts = []
    monkeypatch.setattr(app.webbrowser, "open", ouverts.append)

    application._ouvrir_rapport()

    assert ouverts and ouverts[0].endswith("rapport.html")


def test_l_apercu_est_ouvert_quand_il_est_le_plus_recent(application, monkeypatch):
    _ecrire_avec_date(application.dossier / "preview.html", "apercu", 2_000_000)
    _ecrire_avec_date(application.dossier / "rapport.html", "rapport", 1_000_000)
    ouverts = []
    monkeypatch.setattr(app.webbrowser, "open", ouverts.append)

    application._ouvrir_rapport()

    assert ouverts and ouverts[0].endswith("preview.html")
# --- Migration des taches installees ------------------------------------------------------


def test_une_tache_ancienne_est_migree_au_demarrage(application, monkeypatch):
    """Une tache creee avant `pythonw` (python.exe, voire --moteur) doit etre reecrite."""
    monkeypatch.setattr(app.schedule, "commande_installee",
                        lambda nom: ("python.exe", "-m secdailybrief --run --planifie"))
    monkeypatch.setattr(app.schedule, "meme_commande", lambda installee, attendue: False)
    appels = []
    monkeypatch.setattr(application, "_programmer",
                        lambda reglages=None, signaler=True: appels.append((reglages, signaler)))

    application._migrer_taches()

    assert appels == [(application.reglages, False)]


def test_une_tache_a_jour_n_est_pas_reinstallee(application, monkeypatch):
    monkeypatch.setattr(app.schedule, "commande_installee",
                        lambda nom: ("pythonw.exe", "-m secdailybrief --run --planifie"))
    monkeypatch.setattr(app.schedule, "meme_commande", lambda installee, attendue: True)
    appels = []
    monkeypatch.setattr(application, "_programmer", lambda *a, **k: appels.append(1))

    application._migrer_taches()

    assert appels == []


def test_une_tache_absente_n_est_pas_creee(application, monkeypatch):
    """Une tache supprimee par l'utilisateur ne doit pas revenir au demarrage."""
    monkeypatch.setattr(app.schedule, "commande_installee", lambda nom: None)
    appels = []
    monkeypatch.setattr(application, "_programmer", lambda *a, **k: appels.append(1))

    application._migrer_taches()

    assert appels == []


def test_la_migration_echoue_sans_ouvrir_de_boite(application, monkeypatch):
    """La migration tourne hors du fil Tk : son echec va au journal, pas a l'ecran."""

    def refuse(*a, **k):
        raise OSError("refus du planificateur")

    monkeypatch.setattr(app.schedule, "installer", refuse)
    monkeypatch.setattr(app.messagebox, "showerror",
                        lambda *a, **k: pytest.fail("aucune boite ne doit s'ouvrir"))
    monkeypatch.setattr(application, "_afficher_statut",
                        lambda *a, **k: pytest.fail("aucun statut Tk hors du fil Tk"))

    application._programmer(application.reglages, signaler=False)

def test_la_cle_vulncheck_a_une_aide(application):
    """Le « ? » de la cle VulnCheck : sa procedure ne va pas de soi, les autres si."""
    application.page_planification()
    aide = application.aide_cle_vulncheck

    assert aide.cget("text") == "?"
    assert theme.URL_CLE_VULNCHECK.endswith("#api-keys-all-optional")
    rangee = aide.master
    assert any(str(widget.cget("textvariable")) == str(application.var_vulncheck)
               for widget in rangee.winfo_children() if widget.winfo_class() == "TEntry")
    # L'ancre du « ? » doit exister dans le README, sinon le clic tombe sur la page nue.
    assert "## API keys (all optional)" in \
        (Path(__file__).resolve().parent.parent / "README.md").read_text(encoding="utf-8")


def test_la_fenetre_mes_versions_liste_les_actifs(application):
    """La page « Mes versions » se construit et relit actifs.json sans erreur."""
    from secdailybrief import exposition

    exposition.enregistrer_actifs(application.dossier, [{
        "nom": "Tomcat prod", "editeur": "apache", "produit": "tomcat",
        "version": "9.0.85"}])
    application._ouvrir_versions()
    fenetres = [w for w in application.racine.winfo_children() if isinstance(w, tk.Toplevel)]
    fenetre = next(w for w in fenetres if w.title() == application._texte("panneau.versions"))

    def descendants(widget):
        for enfant in widget.winfo_children():
            yield enfant
            yield from descendants(enfant)

    table = next(w for w in descendants(fenetre) if w.winfo_class() == "Treeview")
    lignes = table.get_children()
    assert len(lignes) == 1
    assert table.item(lignes[0], "values")[0] == "Tomcat prod"
    fenetre.destroy()


def test_effacer_donnees_retire_l_inventaire_actifs(application, monkeypatch):
    """m-1 (audit passe 3) : « Effacer toutes les donnees locales » oubliait actifs.json."""
    from secdailybrief import exposition

    exposition.enregistrer_actifs(application.dossier, [{
        "nom": "Serveur interne", "editeur": "apache", "produit": "tomcat",
        "version": "9.0.85"}])
    chemin = exposition.chemin_actifs(application.dossier)
    assert chemin.exists()
    monkeypatch.setattr(app.messagebox, "showwarning", lambda *a, **k: None)
    monkeypatch.setattr(application.racine, "destroy", lambda: None)

    application._effacer_fichiers()

    assert not chemin.exists()


def test_un_echec_apres_ecriture_des_secrets_restaure_les_anciens_jetons(application,
                                                                          monkeypatch):
    """m-3 (audit passe 3) : l'echec de config.json laissait le nouveau magasin de secrets."""
    monkeypatch.setattr(application, "_programmer", lambda: None)
    magasin = {"smtp_password": "OLD_PASSWORD",
               "nvd_api_key": "00000000-0000-0000-0000-000000000000"}
    anciens = dict(magasin)
    application.jetons = dict(anciens)
    application.jetons_saisis = dict(anciens)

    def enregistrer(chemin, jetons):
        magasin.clear()
        magasin.update(jetons)

    def refuse(*a, **k):
        raise OSError("disque plein")

    monkeypatch.setattr(app.secrets, "enregistrer_jetons", enregistrer)
    monkeypatch.setattr(app.configuration, "enregistrer", refuse)
    application.page_courriel()
    application.var_expediteur.set("bot@example.com")
    application.var_destinataire.set("bot@example.com")
    application.var_mot_de_passe.set("abcd efgh ijkl mnop")
    application._courriel_suivant()
    application.page_planification()
    application.var_heure.set("06:00")
    application.var_fenetre.set("27")
    application.var_fuseau.set("Europe/Brussels")
    application.brouillon["consentement"] = True

    application._terminer()

    assert magasin == anciens


def test_effacer_donnees_retire_les_profils_et_etats_d_edition(application, monkeypatch):
    """Une remise à zéro ne doit pas laisser les destinataires ni l'état d'anciennes éditions."""
    dossier = application.dossier
    (dossier / "editions.json").write_text('{"direction": {"titre": "Direction"}}',
                                            encoding="utf-8")
    etat = dossier / "etats-editions" / "direction"
    etat.mkdir(parents=True)
    (etat / "seen.json").write_text("[]", encoding="utf-8")
    (etat / "rapport.html").write_text("<html></html>", encoding="utf-8")
    (dossier / "preview-direction.html").write_text("<html></html>", encoding="utf-8")
    (dossier / "preview-direction.txt").write_text("rapport", encoding="utf-8")

    monkeypatch.setattr(app.messagebox, "showwarning", lambda *a, **k: None)
    monkeypatch.setattr(application.racine, "destroy", lambda: None)

    application._effacer_fichiers()

    assert not (dossier / "editions.json").exists()
    assert not (dossier / "etats-editions").exists()
    assert not (dossier / "preview-direction.html").exists()
    assert not (dossier / "preview-direction.txt").exists()


def test_le_panneau_offre_l_archive_et_les_tendances(application):
    application.afficher_panneau()
    textes = [bouton.cget("text") for bouton in application.boutons_action]
    assert application._texte("panneau.archive") in textes
    assert application._texte("panneau.tendances") in textes


def test_ouvrir_archive_et_tendances_sans_donnees_ne_leve_pas(application):
    application._ouvrir_archive()
    application._ouvrir_tendances()


def test_ouvrir_archive_existante_ouvre_l_accueil_dans_le_navigateur(application, monkeypatch):
    from secdailybrief import archive

    archive.enregistrer(application.dossier, "2026-12-18",
                        "<html><body><h1>Rapport</h1></body></html>", "42 item(s) over 27 h")
    vues = []
    monkeypatch.setattr(app.webbrowser, "open", lambda url: vues.append(url))

    application._ouvrir_archive()

    assert len(vues) == 1
    assert vues[0].endswith("archive/index.html")
    assert (application.dossier / "archive" / "2026-12-18.html").is_file()


def test_ouvrir_tendances_dessine_les_barres_avec_des_donnees(application, monkeypatch):
    from secdailybrief import tendances

    donnees = {
        "jour": "2026-12-18",
        "statistiques": {
            "current": {"articles": 3, "critical": 1},
            "part_rouges": 0.3, "mediane_recente": 2.0,
            "top": [("Source A", 3)], "cruciales": [("Source B", 1)],
        },
        "serie": [{"date": f"2026-12-{jour:02d}", "articles": jour,
                   "critiques": 1} for jour in range(11, 18)],
        "tendance": "3 items · 🔴 1", "sources": "Most critical sources: Source B (1)",
    }
    monkeypatch.setattr(tendances, "charger", lambda dossier: donnees)

    application._ouvrir_tendances()

    fenetres = [w for w in application.racine.winfo_children()
                if isinstance(w, tk.Toplevel)
                and w.title() == application._texte("panneau.tendances")]
    assert len(fenetres) == 1
    fenetres[0].destroy()

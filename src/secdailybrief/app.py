"""Interface graphique : assistant de premier lancement et panneau de contrôle.

Choix assumés pour cette version :

* **thème natif ttk uniquement**, clair - un mode sombre serait un thème complet à
  maintenir, et il n'apporte rien à un outil qu'on ouvre une fois par jour ;
* **le pied de fenêtre ne se traduit pas** : « Developed by Hormerty · © 2026 » reste en
  anglais et reste visible en permanence ;
* **aucune action longue sur le fil de l'interface** : le moteur tourne dans un fil, et le
  panneau ne se fige pas pendant une collecte de quatre minutes.
"""
from __future__ import annotations


import os
import shutil
import threading
import webbrowser
import tkinter as tk
import tkinter.messagebox as messagebox
import tkinter.ttk as ttk
from pathlib import Path

from . import config as configuration
from . import __version__ as version_actuelle
from . import (archive, editions, engine, historique, i18n, lock, logging_setup, mail, paths,
               runner, schedule, secrets, tendances, updates)
from .assistant import AssistantMixin
from .etat import (jetons_surs, journaliser_sans_lever,
                   langue_du_systeme, perimetre_sur, reglages_initiaux)
from .theme import (TAILLE_MIN, URL_DEPOT,
                    URL_SOUTIEN, ThemeMixin)


def _modification(chemin: Path) -> float:
    """Date de modification d'un fichier, 0 s'il a disparu entre l'existence et la lecture."""
    try:
        return chemin.stat().st_mtime
    except OSError:
        return 0.0


class Application(AssistantMixin, ThemeMixin):
    """Une fenêtre, deux visages : l'assistant au premier lancement, le panneau ensuite."""

    def __init__(self, racine: tk.Tk, dossier: Path) -> None:
        self.racine = racine
        self.dossier = dossier
        self.reglages = reglages_initiaux(dossier)
        self.jetons = jetons_surs(paths.chemin_secret())
        self.perimetre = perimetre_sur(dossier)
        # Une clé écrite à la main dans config.json avant 1.7.9 y resterait en clair : elle part
        # dans le magasin avant que le reste de l'interface ne lise les réglages.
        self._migrer_cles_anciennes()
        # Les valeurs saisies dans l'assistant attendent ici qu'un enregistrement réussisse :
        # une saisie refusée ne doit pas devenir le jeton que « Lancer maintenant » enverra.
        self.jetons_saisis = dict(self.jetons)

        self.langue = self.reglages.get("langue") or i18n.apparier_langue_systeme(
            langue_du_systeme())
        self.textes = i18n.textes(self.langue)
        self.mot_de_passe = self.jetons.get("smtp_password", "")
        self.brouillon = dict(self.reglages)
        # Les « ? » posés à côté des canaux, pour que les tests les retrouvent.
        self.aides_canaux: dict[str, tk.Widget] = {}
        # Un `config.json` edite a la main peut porter `"12px"` : `int()` levait alors avant
        # que la fenetre n'existe, contre la promesse de 1.7.12. La taille retombe sur 10.
        try:
            self.taille = int(self.reglages.get("taille_texte") or 10)
        except (TypeError, ValueError):
            self.taille = 10
        # La ligne d'état existe dès la construction : un échec de programmation pendant
        # l'assistant doit pouvoir l'écrire, alors que le panneau n'est pas encore affiché.
        # Créée dans `afficher_panneau`, elle manquait au premier « Terminer » et l'échec
        # remontait en AttributeError au lieu du message prévu.
        self.var_statut = tk.StringVar(master=self.racine,
                                       value=self.textes["panneau.jamais"])
        self._maj_verifiee = False
        self._perimetre_en_attente = configuration.valider_perimetre(self.perimetre)
        # Les réglages ne sont contrôlés au démarrage que s'il y en a : sur une première
        # exécution, c'est l'assistant qui les recueille, pas une boîte d'erreur.
        self._reglages_en_attente = (configuration.valider(self.reglages)
                                     if self.reglages.get("email_user") else [])

        self.racine.title(self.textes["app.titre"])
        self.racine.minsize(*TAILLE_MIN)
        self.racine.protocol("WM_DELETE_WINDOW", self.racine.destroy)
        self.racine.bind("<Escape>", lambda _event: self.racine.destroy())
        self._appliquer_taille(self.taille)

        # Le pied est empilé AVANT la zone centrale : dans pack(), le premier arrivé reçoit
        # sa place. Empilé après, il se retrouve avec zéro pixel quand le centre s'étend -
        # et la mention « Developed by Hormerty » disparaît, ce qui est exactement ce
        # qu'elle ne doit jamais faire.
        self.pied = ttk.Label(self.racine, text=self.textes["app.pied"], anchor="w",
                              padding=(12, 6), relief="groove")
        self.pied.pack(side="bottom", fill="x")

        self.corps = ttk.Frame(self.racine, padding=16)
        self.corps.pack(side="top", fill="both", expand=True)

        if self.reglages.get("email_user"):
            self.afficher_panneau()
        else:
            self.page_langue()

        # Pour les captures d'écran et la documentation : ouvrir directement une page.
        # Sans cette variable, rien ne change pour un utilisateur.
        # SDB_PAGE : les variables du programme sont en majuscules. L ancien nom reste lu,
        # pour ne pas casser les scripts qui l utilisent deja.
        page = os.environ.get("SDB_PAGE") or os.environ.get("SECDailyBrief_PAGE")
        if page == "panneau":
            self.afficher_panneau()
        elif page and hasattr(self, f"page_{page}"):
            getattr(self, f"page_{page}")()

        # Après l'affichage : un fichier fautif doit se dire une fois la fenêtre visible,
        # sinon la boîte de dialogue apparaît sur un écran vide.
        if self._perimetre_en_attente or self._reglages_en_attente:
            self.racine.after(200, self._signaler_etat)

    def _signaler_etat(self) -> None:
        if self._perimetre_en_attente:
            self._signaler_perimetre()
        if self._reglages_en_attente:
            self._signaler_reglages()

    def _signaler_reglages(self) -> None:
        """Nomme les réglages fautifs et propose de les corriger.

        Les remettre à zéro serait plus simple, mais effacerait l'adresse de l'utilisateur :
        on ouvre la page qui permet de les corriger, et c'est lui qui décide.
        """
        problemes = self._reglages_en_attente
        self._reglages_en_attente = []
        logging_setup.journaliser(paths.chemin_journal()).error(
            "Reglages invalides : %s", "; ".join(problemes))
        details = "\n".join(f"• {probleme}" for probleme in self._libelles(problemes))
        question = self._texte("reglages.invalide").format(details=details)
        if messagebox.askyesno(self._texte("commun.information"), question):
            self.page_courriel()

    def _signaler_perimetre(self) -> None:
        """Nomme la faute du fichier de périmètre, et propose de repartir de l'exemple.

        Le moteur, lui, ne la découvre qu'au lancement du run, dans le journal. À l'ouverture,
        elle est encore réparable.
        """
        problemes = self._perimetre_en_attente
        self._perimetre_en_attente = []
        message = "; ".join(problemes)
        logging_setup.journaliser(paths.chemin_journal()).error(
            "Perimetre invalide : %s", message)
        details = "\n".join(f"• {probleme}" for probleme in self._libelles(problemes))
        question = self._texte("perimetre.invalide").format(details=details)
        if messagebox.askyesno(self._texte("commun.information"), question):
            self._restaurer_perimetre()

    def _restaurer_perimetre(self) -> None:
        """Met le fichier fautif de côté et repart des valeurs d'exemple du moteur."""
        chemin = configuration.chemin_perimetre(self.dossier)
        if chemin.exists():
            try:
                chemin.replace(chemin.with_name(chemin.name + ".invalide"))
            except OSError:                 # fichier verrouillé : on l'écrasera de toute façon
                pass
        self.perimetre = {}
        configuration.enregistrer_perimetre(self.dossier, {})

    # --- utilitaires -------------------------------------------------------


    def _vider(self) -> ttk.Frame:
        for enfant in self.corps.winfo_children():
            enfant.destroy()
        return ttk.Frame(self.corps)

    def _texte(self, cle: str) -> str:
        return self.textes.get(cle, cle)

    def _libelles(self, problemes: list[str]) -> list[str]:
        """Traduit les clés de validation ; laisse passer ce qui est déjà une phrase.

        `config.valider()` renvoie des clés (`courriel.expediteur`), `valider_perimetre()` des
        phrases. Les deux finissent dans la même boîte : traduire les unes et pas les autres
        affichait « courriel.expediteur, planif.heure » à un utilisateur bloqué, alors que les
        traductions existaient dans les neuf langues. `_texte` rend la clé telle quelle quand
        elle est absente du dictionnaire, donc les phrases traversent sans dommage.
        """
        return [self._texte(probleme) for probleme in problemes]

    def _migrer_cles_anciennes(self) -> None:
        """Range dans le magasin les clés que `config.json` portait en clair avant 1.7.9.

        `config.enregistrer` réécrit exprès les clés du moteur quand les réglages les portent :
        effacer une clé à la première sauvegarde la faisait disparaître sans un mot. Depuis que
        la page des clés existe, cette copie n'est plus qu'un doublon lisible ; on l'écrit dans
        le magasin d'abord, et on ne retire celle du fichier qu'une fois l'écriture réussie.
        """
        # Une valeur non-chaine (`"nvd_api_key": 123`, saisie a la main) faisait lever
        # `.strip()` ici, avant que la fenetre n'existe : on ne migre que du texte. Le reste
        # demeure dans config.json, ou le diagnostic le signale.
        heritees: dict[str, str] = {}
        for cle in configuration.CLES_MOTEUR:
            valeur = self.reglages.get(cle)
            if isinstance(valeur, str) and valeur.strip():
                heritees[cle] = valeur.strip()
        if not heritees:
            return
        jetons = dict(self.jetons)
        for cle, valeur in heritees.items():
            jetons.setdefault(cle, valeur)
        try:
            secrets.enregistrer_jetons(paths.chemin_secret(), jetons)
        except Exception as exc:      # noqa: BLE001 - sans magasin, la copie lisible reste
            # Silencieux, l'échec laissait une clé en clair sans que personne ne le sache ;
            # l'écriture est atomique, donc le fichier précédent est intact.
            logging_setup.journaliser(paths.chemin_journal()).warning(
                "Migration des cles impossible, la copie de config.json est conservee : %s", exc)
            return
        self.jetons = jetons
        for cle in heritees:
            self.reglages.pop(cle, None)
        # L'ecriture peut echouer (disque plein, dossier en lecture seule). Elle ne doit pas
        # empecher l'application de s'ouvrir : la cle reste dans config.json et sera reprise
        # au prochain demarrage, comme le dit le commentaire ci-dessus.
        try:
            configuration.enregistrer(self.dossier, self.reglages)
        except OSError as exc:
            journaliser_sans_lever(
                "Migration des cles : config.json non reecrit (%s), la copie reste", exc)

    def _basculer_langue(self, code: str) -> None:
        # La ligne d'état naît avec la langue de démarrage : sans cette reprise, elle afficherait
        # encore « No run yet. » dans l'ancienne langue après le choix de l'assistant. Un message
        # d'échec, lui, n'est pas une valeur par défaut : il n'est remplacé que s'il l'est encore.
        defaut_avant = self.textes["panneau.jamais"]
        self.langue = code
        self.textes = i18n.textes(code)
        if self.var_statut.get() == defaut_avant:
            self.var_statut.set(self.textes["panneau.jamais"])
        self.reglages["langue"] = code
        # `_terminer` enregistre le brouillon, puis remplace `reglages` par ce meme brouillon :
        # n'ecrire que dans `reglages` perdait la langue choisie des la sortie de l'assistant.
        self.brouillon["langue"] = code
        self.pied.configure(text=self._texte("app.pied"))


    # --- panneau -----------------------------------------------------------


    def afficher_panneau(self) -> None:
        page = self._vider()
        page.pack(fill="both", expand=True)

        self._bandeau(page, hauteur=74)

        # Bandeau de mise à jour : rempli seulement si une version plus récente existe.
        self.var_maj = tk.StringVar(value="")
        self.lbl_maj = ttk.Label(page, textvariable=self.var_maj, foreground="#8a6d3b")
        self.lbl_maj.pack(anchor="w", padx=14, pady=(8, 0))

        bas = ttk.Frame(page)
        bas.pack(side="bottom", fill="x", padx=14, pady=(0, 10))
        ttk.Button(bas, text=self._texte("panneau.effacer"),
                   command=self._effacer_donnees).pack(side="right")
        ttk.Button(bas, text=self._texte("about.titre"),
                   command=self._ouvrir_about).pack(side="left")
        # Retour dans l'assistant : sans cette porte, changer de mot de passe ou d'adresse
        # était impossible une fois la configuration enregistrée - le panneau n'offrait
        # rien, et l'assistant ne s'affiche plus quand une adresse existe déjà.
        ttk.Button(bas, text=self._texte("panneau.reglages"),
                   command=self.page_courriel).pack(side="left", padx=(8, 0))
        # Les canaux d'alerte vivaient au bout de l'assistant, sans autre porte une fois la
        # configuration enregistree : un clic depuis le panneau vaut mieux qu'un parcours.
        ttk.Button(bas, text=self._texte("panneau.alertes"),
                   command=self.page_planification).pack(side="left", padx=(8, 0))
        ttk.Button(bas, text=self._texte("panneau.don"),
                   command=self._ouvrir_don).pack(side="left", padx=(8, 0))

        cadre, contenu = self._carte(page)
        # La carte épouse son contenu : étirée sur toute la hauteur, elle laissait un
        # grand vide gris dans un cadre, ce qui ressemble à un bug d'affichage.
        cadre.pack(fill="x", padx=14, pady=10)

        # `var_statut` est créée une fois, dans __init__ : la recréer ici effaçait le message
        # d'un échec de programmation posé par l'assistant juste avant l'affichage du panneau.
        ttk.Label(contenu, textvariable=self.var_statut,
                  font=self._titre(11)).pack(anchor="w", padx=14, pady=(14, 2))

        self.var_prochaine = tk.StringVar(value="")
        ttk.Label(contenu, textvariable=self.var_prochaine).pack(anchor="w", padx=14,
                                                                 pady=(0, 10))
        self._afficher_prochaine()

        boutons = ttk.Frame(contenu)
        boutons.pack(anchor="w", padx=14)
        self.boutons_action = []

        def bouton(parent, texte, commande, ligne, colonne, marge=(8, 8)):
            widget = ttk.Button(parent, text=texte, command=commande)
            widget.grid(row=ligne, column=colonne, padx=marge, pady=4)
            self.boutons_action.append(widget)
            return widget

        bouton(boutons, self._texte("panneau.lancer"), lambda: self._lancer("run"), 0, 0)
        bouton(boutons, self._texte("panneau.apercu"), lambda: self._lancer("preview"), 0, 1)
        bouton(boutons, self._texte("panneau.rapport"), self._ouvrir_rapport, 0, 2)
        bouton(boutons, self._texte("panneau.sources"),
               lambda: self._lancer("sources", preflight=False), 1, 0)
        bouton(boutons, self._texte("panneau.liens"),
               lambda: self._lancer("liens", preflight=False), 1, 1)
        bouton(boutons, self._texte("panneau.journal"), self._ouvrir_journal, 1, 2)
        bouton(boutons, self._texte("panneau.diagnostic"), self._ouvrir_diagnostic, 2, 0)
        bouton(boutons, self._texte("panneau.historique"), self._ouvrir_historique, 2, 1)
        bouton(boutons, self._texte("panneau.verifier_maj"), self._verifier_maj, 2, 2)
        bouton(boutons, self._texte("panneau.versions"), self._ouvrir_versions, 3, 0)
        bouton(boutons, self._texte("panneau.archive"), self._ouvrir_archive, 3, 1)
        bouton(boutons, self._texte("panneau.tendances"), self._ouvrir_tendances, 3, 2)

        # Activité : une barre indéterminée et une phrase qui dit combien de temps ça prend.
        # Sans elles, « Lancer maintenant » ne montrait rien pendant quatre minutes.
        self.cadre_activite = ttk.Frame(contenu)
        self.barre_activite = ttk.Progressbar(self.cadre_activite, mode="indeterminate",
                                              length=220)
        self.barre_activite.pack(side="left")
        self.var_activite = tk.StringVar(value="")
        ttk.Label(self.cadre_activite, textvariable=self.var_activite).pack(side="left",
                                                                           padx=(10, 0))

        # Taille de texte : agrandir tout, pas seulement les titres - c'est un réglage
        # d'accessibilité, pas une coquetterie.
        ttk.Label(bas, text=self._texte("panneau.taille")).pack(side="left", padx=(16, 4))
        choix_taille = ttk.Combobox(bas, values=["9", "10", "12", "14"], width=4,
                                    state="readonly")
        choix_taille.set(str(self.taille))
        choix_taille.pack(side="left")
        choix_taille.bind("<<ComboboxSelected>>",
                          lambda _e: self._changer_taille(int(choix_taille.get())))

        self._verifier_mise_a_jour()

    def _afficher_prochaine(self) -> None:
        try:
            prochaine = schedule.prochaine_execution()
        except Exception:                       # noqa: BLE001 - pas de tâche : rien à dire
            prochaine = None
        if prochaine:
            self.var_prochaine.set(f"{self._texte('panneau.prochaine')} : {prochaine[:19]}")

    def _afficher_statut(self, texte: str) -> None:
        self.var_statut.set(texte)

    def _changer_taille(self, taille: int) -> None:
        self.reglages["taille_texte"] = taille
        configuration.enregistrer(self.dossier, self.reglages)
        self._appliquer_taille(taille)
        self.afficher_panneau()

    def _en_arriere_plan(self, travail, suite, delai: int = 250) -> None:
        """Exécute `travail` hors du fil UI, puis `suite(résultat)` dans le fil UI.

        Tk n'accepte pas d'être touché depuis un autre fil : `after()` y lève « main thread is
        not in main loop », et l'exception ne laisse qu'un avertissement pendant que la
        fenêtre reste figée dans son état d'attente. Le fil de travail dépose donc son
        résultat ; le fil principal vient le chercher.
        """
        etat = {"fait": False, "valeur": None, "erreur": None}

        def executant() -> None:
            try:
                etat["valeur"] = travail()
            except Exception as exc:            # noqa: BLE001 - remonte au fil UI, pas de trace
                # Sans ce filet, l'exception disparaissait : la fenetre restait sur « Rapport en
                # cours... » avec tous les boutons desactives, et rien ne disait pourquoi. Le
                # resultat valait None, et `suite(None)` levait a son tour dans le fil UI.
                etat["erreur"] = exc
            finally:
                etat["fait"] = True      # même en cas d'erreur, la fenêtre doit se débloquer

        threading.Thread(target=executant, daemon=True).start()

        def verifier() -> None:
            if not etat["fait"]:
                try:
                    self.racine.after(delai, verifier)
                except tk.TclError:
                    # La fenetre a ete fermee pendant l'execution : le rappel n'a plus de
                    # destinataire, et Tcl le dit dans la console au lieu de se taire.
                    return
                return
            if etat["erreur"] is not None:
                self._signaler_erreur_travail(etat["erreur"])
                return
            suite(etat["valeur"])

        self.racine.after(delai, verifier)

    def _verifier_mise_a_jour(self) -> None:
        """Une seule vérification par session : la fenêtre est reconstruite à chaque page."""
        if self._maj_verifiee:
            return
        self._maj_verifiee = True

        def suite(derniere) -> None:
            if derniere and updates.plus_recente(version_actuelle, derniere):
                self.var_maj.set(self._texte("panneau.maj").format(version=derniere))

        self._en_arriere_plan(updates.derniere_publiee, suite)

    def _signaler_erreur_travail(self, erreur: Exception) -> None:
        """Une erreur survenue hors du fil UI se dit à l'écran, et rend la main.

        Sans cela, la fenêtre restait sur « Rapport en cours… » avec ses boutons désactivés,
        indéfiniment : l'exception du fil de travail n'était écrite nulle part, et `suite(None)`
        levait à son tour dans le fil principal.
        """
        try:
            logging_setup.journaliser(paths.chemin_journal()).exception(
                "Echec dans le fil de travail : %s", erreur)
        except Exception:                       # noqa: BLE001 - journaliser ne doit rien masquer
            pass
        self._en_cours = False
        self._maj_en_cours = False
        try:
            self._afficher_activite(False)
            self._activer_boutons(True)
        except Exception:                       # noqa: BLE001 - page déjà reconstruite
            pass
        messagebox.showerror(self._texte("commun.erreur"), f"{type(erreur).__name__} : {erreur}")

    def _lancer(self, mode: str, preflight: bool = True) -> None:
        if getattr(self, "_en_cours", False):
            return                      # un second clic ne lance pas un second rapport
        # Le mot de passe ne sert qu'à envoyer. « Tester les sources » et « Vérifier les
        # liens » n'envoient rien : exiger un secret pour eux fermait deux boutons sans
        # raison, et affichait un message de courriel en échec.
        if runner.exige_mot_de_passe(mode) and not self.mot_de_passe:
            self._afficher_statut(self._texte("courriel.test.echec"))
            return
        # Le panneau ne validait pas avant d'executer : un `config.json` edite a la main
        # (`"email_user": 5`, `"heure": 600`) donnait une TypeError dans le fil de travail,
        # apres le pre-vol, au lieu du message « reglages.invalide » (« Les reglages
        # enregistres contiennent des erreurs ») qui existe deja et qui est traduit. Les
        # boutons de diagnostic (« Verifier les sources », « Verifier les liens ») restent
        # ouverts : ils servent justement quand quelque chose est douteux.
        if mode in ("run", "alerte", "preview"):
            problemes = configuration.valider(
                self.reglages, exiger_envoi=runner.exige_mot_de_passe(mode))
            if problemes:
                self._reglages_en_attente = problemes
                self._signaler_reglages()
                return

        self._en_cours = True
        self._activer_boutons(False)
        self._afficher_activite(True)

        def travail():
            journal = logging_setup.journaliser(paths.chemin_journal())
            # Jetons transmis : sans eux, `canaux_alerte()` recevait {} et WEBHOOKS n'etait
            # jamais pose. Le jour ou un bouton d'alerte apparait, Slack et Telegram se
            # taisaient sans laisser la moindre trace.
            resultat = runner.executer(self.reglages, self.mot_de_passe, journal,
                                         mode=mode, dossier=self.dossier, preflight=preflight,
                                         jetons=self.jetons, origine="interface")
            return resultat.statut, resultat.duree

        def suite(resultat) -> None:
            statut, duree = resultat
            self._en_cours = False
            self._afficher_activite(False)
            self._activer_boutons(True)
            if mode == "preview" and statut == "ok":
                self._afficher_statut(self._texte("panneau.apercu.pret"))
            else:
                self._afficher_statut(f"{self._texte('panneau.statut')} : "
                                      f"{self._libelle_statut(statut)} ({duree:.0f} s)")

        self._en_arriere_plan(travail, suite, delai=300)

    def _activer_boutons(self, actif: bool) -> None:
        for bouton in getattr(self, "boutons_action", []):
            bouton.configure(state="normal" if actif else "disabled")

    def _afficher_activite(self, actif: bool) -> None:
        if actif:
            self.var_activite.set(self._texte("panneau.en_cours"))
            self.cadre_activite.pack(anchor="w", pady=(6, 0))
            self.barre_activite.start(12)
        else:
            # La barre peut avoir ete detruite par un changement de page pendant le run :
            # `pack_forget` sur un widget detruit levait TclError et le statut final n'etait
            # jamais affiche.
            if (getattr(self, "barre_activite", None) is not None
                    and self.barre_activite.winfo_exists()):
                self.barre_activite.stop()
            if (getattr(self, "cadre_activite", None) is not None
                    and self.cadre_activite.winfo_exists()):
                self.cadre_activite.pack_forget()

    def _ouvrir_rapport(self) -> None:
        """Ouvre le plus récent : l'aperçu du jour ou la copie du dernier envoi.

        L'ordre était figé (`preview.html` d'abord) : après un envoi réel, le bouton ouvrait
        l'aperçu d'un autre jour, ou rien, alors que `rapport.html` était la bonne réponse.
        """
        existants = [self.dossier / nom for nom in ("preview.html", "rapport.html")
                     if (self.dossier / nom).exists()]
        if not existants:
            messagebox.showinfo(self._texte("panneau.rapport"),
                                self._texte("panneau.jamais"))
            return
        webbrowser.open(max(existants, key=_modification).as_uri())

    def _ouvrir_journal(self) -> None:
        fenetre = tk.Toplevel(self.racine)
        fenetre.title(self._texte("panneau.journal"))
        fenetre.geometry("820x480")
        texte = tk.Text(fenetre, wrap="none", font=("Consolas", 9))
        texte.pack(side="left", fill="both", expand=True)
        barre_texte = ttk.Scrollbar(fenetre, orient="vertical", command=texte.yview)
        barre_texte.pack(side="right", fill="y")
        texte.configure(yscrollcommand=barre_texte.set)
        chemin = paths.chemin_journal()
        if chemin.exists():
            lignes = chemin.read_text(encoding="utf-8", errors="replace").splitlines()
            texte.insert("end", "\n".join(lignes[-800:]))

    def _verifier_maj(self) -> None:
        """Interroge GitHub à la demande : le bandeau de démarrage ne suffit pas toujours."""
        if getattr(self, "_maj_en_cours", False):
            return                      # un second clic ne lance pas une seconde requête
        self._maj_en_cours = True
        statut_avant = self.var_statut.get()
        self._afficher_statut("…")

        def suite(release) -> None:
            self._maj_en_cours = False
            self._afficher_statut(statut_avant)
            if release is None:
                messagebox.showerror(self._texte("commun.erreur"), self._texte("maj.echec"))
                return
            publiee = release.get("tag")
            if updates.plus_recente(version_actuelle, publiee):
                self._afficher_maj(publiee, release.get("empreintes") or {})
                return
            messagebox.showinfo(self._texte("commun.information"),
                                self._texte("maj.ok").format(version=version_actuelle))

        # Hors du fil UI : l'appel a un délai de cinq secondes, et une fenêtre figée
        # pendant cinq secondes ressemble à un plantage.
        self._en_arriere_plan(updates.derniere_release, suite)

    def _afficher_maj(self, publiee: str, empreintes: dict) -> None:
        """La version disponible, et l'empreinte de l'archive qui correspond à cette machine.

        Une boîte de dialogue ordinaire ne laisse pas copier son texte : l'empreinte est donc
        dans un champ, sélectionnable, sinon elle ne sert à rien.
        """
        version = publiee.lstrip("vV")
        archive = updates.nom_archive(version, portable=paths.est_portable())
        empreinte = empreintes.get(archive, "")

        fenetre = tk.Toplevel(self.racine)
        fenetre.title(self._texte("commun.information"))
        fenetre.resizable(False, False)
        cadre = ttk.Frame(fenetre, padding=16)
        cadre.pack(fill="both", expand=True)

        ttk.Label(cadre, justify="left", wraplength=460,
                  text=self._texte("maj.dispo").format(version=publiee,
                                                       actuelle=version_actuelle)).pack(anchor="w")
        if empreinte:
            ttk.Label(cadre, justify="left", wraplength=460, text=self._texte(
                "maj.empreinte").format(archive=archive)).pack(anchor="w", pady=(12, 2))
            champ = ttk.Entry(cadre, width=68)
            champ.insert(0, empreinte)
            champ.configure(state="readonly")
            champ.pack(anchor="w")
            champ.focus_set()
            champ.selection_range(0, "end")
        else:
            ttk.Label(cadre, justify="left", wraplength=460,
                      text=self._texte("maj.empreinte.absente")).pack(anchor="w", pady=(12, 0))

        boutons = ttk.Frame(cadre)
        boutons.pack(fill="x", pady=(16, 0))
        ttk.Button(boutons, text=self._texte("maj.ouvrir"),
                   command=lambda: (webbrowser.open(updates.PAGE), fenetre.destroy())
                   ).pack(side="left")
        ttk.Button(boutons, text=self._texte("commun.annuler"),
                   command=fenetre.destroy).pack(side="right")

    def _libelle_statut(self, statut: str) -> str:
        """Les statuts du lanceur, dits dans la langue de l'interface."""
        return self._texte(f"statut.{statut}") if f"statut.{statut}" in self.textes else statut

    def _ouvrir_historique(self) -> None:
        """Les sept derniers jours, en une table - plutôt que de fouiller le journal."""
        fenetre = tk.Toplevel(self.racine)
        fenetre.title(self._texte("histo.titre"))
        fenetre.geometry("580x320")
        cadre = ttk.Frame(fenetre, padding=10)
        cadre.pack(fill="both", expand=True)

        # « Illisible » n'est pas « aucun historique » : une table vide dirait le contraire de
        # ce que le disque contient, et c'est exactement le mensonge que la lecture sous verrou
        # supprime pour le cas courant.
        try:
            entrees = historique.recentes()
        except OSError as exc:
            logging_setup.journaliser(paths.chemin_journal()).warning(
                "Historique illisible : %s", exc)
            ttk.Label(cadre, text=self._texte("histo.illisible")).pack(anchor="w")
            ttk.Button(cadre, text=self._texte("commun.fermer"),
                       command=fenetre.destroy).pack(anchor="e", pady=(8, 0))
            return

        colonnes = ("date", "mode", "statut", "duree", "origine")
        table = ttk.Treeview(cadre, columns=colonnes, show="headings")
        for colonne, cle in zip(colonnes, ("histo.date", "histo.mode", "histo.statut",
                                           "histo.duree", "histo.origine"), strict=True):
            table.heading(colonne, text=self._texte(cle))
        table.column("date", width=180)
        table.column("mode", width=110)
        table.column("statut", width=170)
        table.column("duree", width=80, anchor="e")
        table.column("origine", width=130)

        for entree in entrees:
            try:
                duree = f"{float(entree.get('duree', 0)):.0f} s"
            except (TypeError, ValueError):
                duree = ""
            table.insert("", "end", values=(str(entree.get("date", "")).replace("T", " "),
                                            str(entree.get("mode", "")),
                                            self._libelle_statut(str(entree.get("statut", ""))),
                                            duree,
                                            str(entree.get("origine", "") or "")))
        table.pack(fill="both", expand=True)
        if not entrees:
            ttk.Label(cadre, text=self._texte("histo.vide")).pack(anchor="w", pady=(8, 0))
        ttk.Button(cadre, text=self._texte("commun.fermer"),
                   command=fenetre.destroy).pack(anchor="e", pady=(8, 0))

    def _ouvrir_archive(self) -> None:
        """Reconstruit l'archive locale depuis ses JSON et l'ouvre dans le navigateur."""
        try:
            entrees = archive.reconstruire(self.dossier, langue=self.langue)
        except OSError as exc:
            journaliser_sans_lever("Archive locale illisible : %s", exc)
            messagebox.showerror(self._texte("commun.erreur"),
                                 f"{type(exc).__name__} : {exc}")
            return
        if not entrees:
            messagebox.showinfo(self._texte("panneau.archive"),
                                self._texte("archive.vide"))
            return
        webbrowser.open(
            (archive.dossier_archive(self.dossier) / archive.NOM_ACCUEIL).as_uri())

    def _ouvrir_tendances(self) -> None:
        """La série hebdomadaire du moteur : volume, part critique, sources."""
        donnees = tendances.charger(self.dossier)
        if donnees is None:
            messagebox.showinfo(self._texte("panneau.tendances"),
                                self._texte("tendances.vide"))
            return

        fenetre = tk.Toplevel(self.racine)
        fenetre.title(self._texte("panneau.tendances"))
        fenetre.geometry("900x760")
        cadre = ttk.Frame(fenetre, padding=12)
        cadre.pack(fill="both", expand=True)

        ttk.Label(cadre, text=self._texte("tendances.titre"),
                  font=self._titre(13)).pack(anchor="w")
        ttk.Label(cadre, text=donnees["tendance"], wraplength=860,
                  justify="left").pack(anchor="w", pady=(4, 0))
        ttk.Label(cadre, text=self._texte("tendances.volume"), wraplength=860,
                  justify="left").pack(anchor="w", pady=(12, 2))

        volume = tk.Canvas(cadre, width=860, height=260, background="#ffffff",
                           highlightthickness=1, highlightbackground="#bbbbbb")
        volume.pack(fill="x")
        self._tracer_volume(volume, donnees["serie"])

        stats = donnees["statistiques"]
        actuel = stats.get("current") or {}
        total = int(actuel.get("articles") or 0)
        critiques = int(actuel.get("critical") or 0)
        part = float(stats.get("part_rouges") or 0) * 100
        mediane = stats.get("mediane_recente") or 0
        ttk.Label(cadre, wraplength=860, justify="left",
                  text=self._texte("tendances.part").format(
                      part=f"{part:.1f}", critiques=critiques, articles=total,
                      mediane=f"{mediane:.0f}")).pack(anchor="w", pady=(6, 0))

        ttk.Label(cadre, text=self._texte("tendances.sources_volume"), wraplength=860,
                  justify="left").pack(anchor="w", pady=(12, 2))
        sources = tk.Canvas(cadre, width=860, height=170, background="#ffffff",
                            highlightthickness=1, highlightbackground="#bbbbbb")
        sources.pack(fill="x")
        self._tracer_sources(sources, stats.get("top") or [], stats.get("cruciales") or [])

        ttk.Label(cadre, text=donnees["sources"], wraplength=860,
                  justify="left").pack(anchor="w", pady=(6, 0))
        ttk.Label(cadre, text=self._texte("tendances.note"), wraplength=860,
                  justify="left").pack(anchor="w", pady=(4, 0))
        ttk.Button(cadre, text=self._texte("commun.fermer"),
                   command=fenetre.destroy).pack(anchor="e", pady=(10, 0))

    def _tracer_volume(self, toile: tk.Canvas, serie: list[dict]) -> None:
        """Barres du volume quotidien, la part des critiques en rouge sur la même barre."""
        largeur, hauteur = 860, 260
        gauche, droite, haut, bas = 48, 16, 26, 30
        zone_l = largeur - gauche - droite
        zone_h = hauteur - haut - bas
        maximum = max([int(s.get("articles") or 0) for s in serie] + [1])
        pas = zone_l / max(1, len(serie))
        for indice, entree in enumerate(serie):
            articles = int(entree.get("articles") or 0)
            critiques = int(entree.get("critiques") or 0)
            x0 = gauche + indice * pas + pas * 0.18
            x1 = gauche + (indice + 1) * pas - pas * 0.18
            y0 = haut + zone_h - zone_h * articles / maximum
            toile.create_rectangle(x0, y0, x1, haut + zone_h, fill="#7aa7d9", outline="")
            if critiques:
                hc = zone_h * critiques / maximum
                toile.create_rectangle(x0, haut + zone_h - hc, x1, haut + zone_h,
                                       fill="#c0392b", outline="")
            milieu = (x0 + x1) / 2
            toile.create_text(milieu, max(4, y0 - 10), text=str(articles),
                              font=("Segoe UI", 9))
            toile.create_text(milieu, haut + zone_h + 14,
                              text=str(entree.get("date", ""))[5:], font=("Segoe UI", 9))
        toile.create_line(gauche, haut + zone_h, largeur - droite, haut + zone_h,
                          fill="#888888")

    def _tracer_sources(self, toile: tk.Canvas, top: list,
                        cruciales: list) -> None:
        """Deux groupes de trois barres horizontales : volume, puis alertes critiques."""
        lignes = list(top)[:3]
        autres = list(cruciales)[:3]
        maximum = max([int(ligne[1]) for ligne in lignes + autres] + [1])
        y = 6
        for titre, groupe in ((self._texte("tendances.sources_volume"), lignes),
                              (self._texte("tendances.sources_critiques"), autres)):
            toile.create_text(6, y, text=titre, anchor="nw",
                              font=("Segoe UI", 9, "bold"))
            y += 16
            for nom, nombre in groupe:
                toile.create_text(6, y + 2, text=str(nom)[:28], anchor="nw",
                                  font=("Segoe UI", 9))
                longueur = 520 * int(nombre) / maximum
                toile.create_rectangle(260, y, 260 + longueur, y + 14,
                                       fill="#7aa7d9" if groupe is lignes else "#c0392b",
                                       outline="")
                toile.create_text(266 + longueur, y, text=str(nombre), anchor="nw",
                                  font=("Segoe UI", 9))
                y += 18
            y += 4

    def _ouvrir_versions(self) -> None:
        """Page « Mes versions » : inventaire déclaré et vérification NVD à la demande."""
        from . import exposition

        fenetre = tk.Toplevel(self.racine)
        fenetre.title(self._texte("panneau.versions"))
        fenetre.geometry("980x600")
        cadre = ttk.Frame(fenetre, padding=10)
        cadre.pack(fill="both", expand=True)
        ttk.Label(cadre, text=self._texte("versions.aide"), wraplength=940,
                  justify="left").pack(anchor="w")

        colonnes = ("nom", "editeur", "produit", "version", "cpe")
        table = ttk.Treeview(cadre, columns=colonnes, show="headings", height=7)
        for colonne in colonnes:
            table.heading(colonne, text=self._texte("versions." + colonne))
            table.column(colonne, width=150 if colonne != "cpe" else 300)
        table.pack(fill="x", pady=(8, 6))

        form = ttk.Frame(cadre)
        form.pack(fill="x")
        vars_champs = {}
        for position, colonne in enumerate(colonnes):
            ttk.Label(form, text=self._texte("versions." + colonne)).grid(
                row=0, column=position, sticky="w")
            variable = tk.StringVar()
            entree = ttk.Entry(form, textvariable=variable,
                               width=18 if colonne != "cpe" else 42)
            entree.grid(row=1, column=position, sticky="ew", padx=(0, 6))
            form.columnconfigure(position, weight=1)
            vars_champs[colonne] = variable

        etat = {"actifs": []}

        def recharger(selectionner: int | None = None) -> None:
            try:
                etat["actifs"] = exposition.charger_actifs(self.dossier)
            except exposition.ErreurExposition as exc:
                messagebox.showerror(self._texte("commun.erreur"), str(exc))
                return
            for identifiant in table.get_children():
                table.delete(identifiant)
            for position, actif in enumerate(etat["actifs"]):
                table.insert("", "end", iid=str(position),
                             values=tuple(actif.get(c) or "" for c in colonnes))
            if selectionner is not None and str(selectionner) in table.get_children():
                table.selection_set(str(selectionner))

        def selectionner(_event=None) -> None:
            choix = table.selection()
            if not choix:
                return
            actif = etat["actifs"][int(choix[0])]
            for colonne in colonnes:
                vars_champs[colonne].set(actif.get(colonne) or "")

        def ajouter() -> None:
            nouvel = {c: vars_champs[c].get().strip() for c in colonnes}
            if not nouvel.get("nom"):
                nouvel["nom"] = f"{nouvel.get('produit', '')} {nouvel.get('version', '')}".strip()
            problemes = exposition.valider_actif(nouvel)
            if problemes:
                messagebox.showerror(self._texte("commun.erreur"), " ; ".join(problemes))
                return
            try:
                exposition.enregistrer_actifs(self.dossier, etat["actifs"] + [nouvel])
            except (OSError, ValueError) as exc:
                messagebox.showerror(self._texte("commun.erreur"), str(exc))
                return
            recharger(len(etat["actifs"]))

        def supprimer() -> None:
            choix = table.selection()
            if not choix:
                return
            restants = [a for i, a in enumerate(etat["actifs"]) if str(i) != choix[0]]
            try:
                exposition.enregistrer_actifs(self.dossier, restants)
            except (OSError, ValueError) as exc:
                messagebox.showerror(self._texte("commun.erreur"), str(exc))
                return
            recharger()

        def verifier() -> None:
            if not etat["actifs"]:
                messagebox.showinfo(self._texte("commun.information"),
                                    self._texte("versions.aide"))
                return

            def travail() -> str:
                import requests

                session = requests.Session()
                blocs = []
                for actif in etat["actifs"]:
                    try:
                        blocs.append(exposition.rendre_texte(exposition.analyser(
                            session, actif, cle_api=self.jetons.get("nvd_api_key", ""))))
                    except exposition.ErreurExposition as exc:
                        blocs.append(f"{actif.get('nom') or actif.get('produit')} : {exc}")
                return "\n\n".join(blocs)

            self._en_arriere_plan(
                travail,
                lambda texte: self._montrer_rapport(texte, self._texte("panneau.versions")))

        table.bind("<<TreeviewSelect>>", selectionner)
        boutons = ttk.Frame(cadre)
        boutons.pack(fill="x", pady=(8, 0))
        ttk.Button(boutons, text=self._texte("versions.ajouter"),
                   command=ajouter).pack(side="left")
        ttk.Button(boutons, text=self._texte("versions.supprimer"),
                   command=supprimer).pack(side="left", padx=(6, 0))
        ttk.Button(boutons, text=self._texte("versions.verifier"),
                   command=verifier).pack(side="left", padx=(6, 0))
        ttk.Button(boutons, text=self._texte("commun.fermer"),
                   command=fenetre.destroy).pack(side="right")
        recharger()

    def _ouvrir_diagnostic(self) -> None:
        """Le diagnostic interroge le réseau et le serveur SMTP : il tourne hors du fil UI."""
        self._afficher_statut("…")

        def travail() -> str:
            from . import doctor

            # Les jetons sont relus par `collecter`, depuis le disque et non depuis la mémoire :
            # c'est le seul moyen d'être sûr que ce que le diagnostic affirme est bien enregistré.
            # Il les charge sous son propre filet, pour qu'un fichier abîmé produise une ligne du
            # rapport au lieu de faire tomber le diagnostic.
            return doctor.rapport(doctor.collecter(
                dossier=self.dossier, reglages=self.reglages,
                tester_smtp=mail.verifier_connexion))

        self._en_arriere_plan(travail, self._montrer_rapport)

    def _montrer_rapport(self, texte: str, titre: str | None = None) -> None:
        lignes = [ligne for ligne in texte.splitlines() if ligne.strip()]
        self._afficher_statut(lignes[-1] if lignes else "")

        fenetre = tk.Toplevel(self.racine)
        fenetre.title(titre or self._texte("panneau.diagnostic"))
        fenetre.geometry("760x420")
        cadre = ttk.Frame(fenetre, padding=8)
        cadre.pack(fill="both", expand=True)
        zone = tk.Text(cadre, wrap="none", font=("Consolas", 9))
        zone.pack(side="left", fill="both", expand=True)
        barre_zone = ttk.Scrollbar(cadre, orient="vertical", command=zone.yview)
        barre_zone.pack(side="right", fill="y")
        zone.configure(yscrollcommand=barre_zone.set)
        zone.insert("end", texte)
        zone.configure(state="disabled")
        barre = ttk.Frame(fenetre, padding=(8, 0, 8, 8))
        barre.pack(fill="x")
        ttk.Button(barre, text=self._texte("commun.copier"),
                   command=lambda: self._copier(texte)).pack(side="right")

    def _copier(self, texte: str) -> None:
        self.racine.clipboard_clear()
        self.racine.clipboard_append(texte)
        # Sans ce passage, la selection X11 n'est pas encore publiee quand la fenetre se
        # ferme juste apres : le presse-papier est vide chez certains gestionnaires.
        self.racine.update_idletasks()

    def _ouvrir_don(self) -> None:
        """Ouvre la page de soutien dans le navigateur - rien n'est transmis par l'app."""
        webbrowser.open(URL_SOUTIEN)

    def _lignes_about(self) -> list[str]:
        """Le contenu de la fenêtre « À propos ».

        La version vient du paquet, jamais d'une chaîne écrite à la main : celle-ci est restée
        bloquée sur « 1.0.0 » pendant six versions, et la fenêtre annonçait donc autre chose
        que le numéro affiché par le panneau et par le badge des versions.
        """
        verrou = {}
        try:
            # `engine.verrou()` lit `engine.json` en `utf-8-sig` et valide sa forme : la
            # fenetre « A propos » suivait sa propre lecture, qui perdait le commit sur un
            # fichier porteur d'un BOM.
            verrou = engine.verrou()
        except RuntimeError:                    # noqa: BLE001 - pas de verrou : pas bloquant
            verrou = {}
        # Une ligne qui annonce « inconnu » est un défaut déguisé : sans verrou lisible, la
        # ligne disparaît plutôt que d'avouer son ignorance.
        lignes = [f"SecDailyBrief {version_actuelle}"]
        if verrou.get("commit"):
            lignes.append(f"{self._texte('about.moteur')}: {verrou['commit']}")
        lignes += [f"{self._texte('about.licence')}: Apache-2.0",
                   f"{self._texte('about.depot')}: {URL_DEPOT}",
                   "",
                   self._texte("app.pied")]
        return lignes

    def _ouvrir_about(self) -> None:
        fenetre = tk.Toplevel(self.racine)
        fenetre.title(self._texte("about.titre"))
        fenetre.resizable(False, False)
        lignes = self._lignes_about()
        ttk.Label(fenetre, text="\n".join(lignes), padding=16, justify="left").pack()
        ttk.Button(fenetre, text=self._texte("commun.annuler"),
                   command=fenetre.destroy).pack(pady=(0, 12))

    def _effacer_donnees(self) -> None:
        # Un moteur peut tourner : effacer sous lui réécrirait seen.json, stats.db et le HTML
        # après la remise à zéro, et un courriel pouvait partir d'une configuration qu'on venait
        # de supprimer. On refuse, en le disant, au lieu de détruire sous un processus vivant.
        if (getattr(self, "_en_cours", False) or getattr(self, "_maj_en_cours", False)
                or getattr(self, "_test_en_cours", False)):
            messagebox.showwarning(self._texte("panneau.effacer"),
                                   self._texte("panneau.effacer.occupe"))
            return
        # La garde ci-dessus ne voit que les lancements de cette fenetre. Un run planifie vit
        # dans un autre processus : c'est le verrou d'instance qui le dit, et le tenir pendant
        # l'effacement refuse aussi un run qui voudrait demarrer au milieu.
        try:
            with lock.instance_unique() as seule:
                if not seule:
                    messagebox.showwarning(self._texte("panneau.effacer"),
                                           self._texte("panneau.effacer.occupe"))
                    return
                if not messagebox.askyesno(self._texte("panneau.effacer"),
                                           self._texte("panneau.effacer.confirme")):
                    return
                self._effacer_fichiers()
        except OSError as exc:
            # Le verrou peut echouer avant d'exister (dossier de verrou non privable, disque
            # plein). Sans cette garde, la trace Tk s'affichait et rien n'etait efface.
            journaliser_sans_lever("Verrou d'instance indisponible pour l'effacement : %s", exc)
            messagebox.showerror(self._texte("commun.erreur"),
                                 f"{type(exc).__name__} : {exc}")

    def _effacer_fichiers(self) -> None:
        from . import exposition

        # Une remise a zero qui laisse l historique, les articles deja vus et les statistiques
        # n est pas une remise a zero : le programme repartirait en croyant tout connaitre.
        journal = paths.chemin_journal()
        # Le journal tourne : RotatingFileHandler en garde cinq copies, qui survivaient a
        # l effacement. Une remise a zero qui laisse 10 Mo de traces n en est pas une.
        sauvegardes = [journal.with_name(f"{journal.name}.{n}")
                       for n in range(1, logging_setup.SAUVEGARDES + 1)]
        # Les gestionnaires tiennent le journal ouvert : sous Windows, un fichier encore
        # ouvert ne se supprime pas. Les fermer est ce qui rend la promesse vraie.
        logging_setup.fermer()
        restants: list[str] = []
        for chemin in (paths.chemin_config(), paths.chemin_secret(),
                       configuration.chemin_perimetre(self.dossier),
                       exposition.chemin_actifs(self.dossier), journal,
                       paths.chemin_etat("historique.json"),
                       # Le verrou et le provisoire de l'historique : deux fichiers voisins que
                       # la remise à zéro laissait derrière elle.
                       paths.chemin_etat("historique.verrou"),
                       # Les provisoires d'écriture : `config.json.tmp`, `perimetre.json.tmp`
                       # et surtout `secret.dpapi.tmp`, qui porte le secret complet. Une
                       # énumération manuelle oublie toujours le prochain fichier ajouté.
                       *self.dossier.glob("*.tmp"),
                       # Les verrous d'ecriture de config.json et du secret : vides, mais
                       # ils sont a nous et une remise a zero ne doit rien laisser.
                       *self.dossier.glob("*.lock"),
                       paths.chemin_etat("seen.json"),
                       paths.chemin_etat("stats.db"),
                       # SQLite laisse ses journaux WAL/SHM a cote de la base : les oublier
                       # laissait des pages d'articles apres la remise a zero.
                       *self.dossier.glob("stats.db-*"),
                       paths.chemin_etat("alertes_envoyees.json"),
                       paths.chemin_etat("orca_state.json"),
                       paths.chemin_etat("kev_cache.json"),
                       paths.chemin_etat("ssvc_cache.json"),
                       paths.chemin_etat("metasploit_cache.json"),
                       editions.chemin(self.dossier),
                       *self.dossier.glob("preview-*.html"),
                       *self.dossier.glob("preview-*.txt"),
                       self.dossier / "preview.html", self.dossier / "rapport.html",
                       # H-1 : le texte du dernier rapport envoye, le marqueur anti-doublon du
                       # moteur et son verrou d'état. Le rapport texte est le meme rapport
                       # complet que `preview.txt`, deja efface, et le marqueur empechait un
                       # nouvel envoi le jour meme apres la remise a zero.
                       self.dossier / "rapport.txt",
                       self.dossier / paths.NOM_MARQUEUR_DERNIERE_VEILLE,
                       self.dossier / paths.NOM_VERROU_MOTEUR,
                       # Le texte du même aperçu, et le périmètre mis de côté quand une
                       # restauration a remplacé un fichier fautif : deux fichiers du dossier
                       # de données que la liste ne nommait pas.
                       self.dossier / "preview.txt",
                       *self.dossier.glob("*.invalide"),
                       *sauvegardes):
            try:
                Path(chemin).unlink(missing_ok=True)
            except OSError:
                restants.append(str(chemin))
        etats_editions = editions.dossier_etats(self.dossier)
        if etats_editions.exists():
            try:
                shutil.rmtree(etats_editions)
            except OSError:
                restants.append(str(etats_editions))
        # L'archive locale datée : des copies des rapports envoyés, à côté du reste.
        dossier_archive = archive.dossier_archive(self.dossier)
        if dossier_archive.exists():
            try:
                shutil.rmtree(dossier_archive)
            except OSError:
                restants.append(str(dossier_archive))
        # Les deux taches : la quotidienne et celle des alertes immediates, qui continuait de
        # tourner toutes les trois heures sur une configuration effacee.
        for nom in (schedule.NOM_TACHE, schedule.NOM_TACHE_ALERTE):
            try:
                schedule.supprimer(nom)
            except Exception:              # noqa: BLE001 - on rapporte, on ne masque pas
                restants.append(nom)
        # Le secret peut vivre dans le trousseau du systeme, hors du fichier : sans ce retrait,
        # « supprimer mes donnees » laissait le mot de passe derriere lui.
        try:
            secrets.oublier_trousseau()
        except Exception as exc:           # noqa: BLE001 - on rapporte, on ne masque pas
            restants.append(f"trousseau : {exc}")
        if restants:
            messagebox.showwarning(self._texte("panneau.effacer.reste"),
                                   "\n".join(restants))
        self.racine.destroy()


def lancer() -> int:
    dossier = paths.s_assurer_dossier()
    racine = tk.Tk()
    application = Application(racine, dossier)
    # Hors du fil Tk : `schtasks` prend une seconde, et une tâche ancienne (`python.exe`,
    # `--moteur`) ne se met à jour qu'ici, puisque `_programmer` ne tourne qu'à l'enregistrement.
    threading.Thread(target=application._migrer_taches, daemon=True).start()
    racine.mainloop()
    return 0

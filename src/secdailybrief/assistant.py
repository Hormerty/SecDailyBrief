"""Assistant de premier lancement : langues, consentement, messagerie, stack, planification et enregistrement.

Il ne fait que construire les pages et écrire les réglages : le panneau et les exécutions restent dans `app`."""
from __future__ import annotations

import logging
import webbrowser
import tkinter as tk
import tkinter.messagebox as messagebox
import tkinter.ttk as ttk
from pathlib import Path

from . import config as configuration
from . import engine, i18n, logging_setup, mail, paths, runner, schedule, secrets
from . import suggestions_stack

from .etat import domaines_contactes
from .theme import FUSEAUX_COURANTS, URL_ALERTES, URL_CLE_VULNCHECK, URL_MOT_DE_PASSE


class AssistantMixin:
    def page_langue(self) -> None:
        page = self._vider()
        page.pack(fill="both", expand=True)

        self._entete(page).pack(fill="x")
        ttk.Label(page, text=self._texte("wizard.bienvenue"),
                  font=self._titre(13)).pack(anchor="w", padx=14, pady=(10, 0))
        ttk.Label(page, text=self._texte("wizard.intro"), wraplength=680,
                  justify="left").pack(anchor="w", padx=14, pady=(8, 16))
        ttk.Label(page, text=self._texte("wizard.langue")).pack(anchor="w", padx=14)

        variable = tk.StringVar(value=self.langue)
        libelles = {code: code.upper() for code in i18n.langues_proposees()}
        choix = ttk.Combobox(page, values=list(libelles.values()), state="readonly", width=8)
        choix.set(libelles.get(self.langue, "EN"))
        choix.pack(anchor="w", pady=4)
        choix.bind("<<ComboboxSelected>>", lambda _e: self._choisir_langue(
            choix.get(), libelles, variable))

        barre = ttk.Frame(page)
        barre.pack(side="bottom", fill="x", pady=(16, 0))
        ttk.Button(barre, text=self._texte("wizard.suivant"),
                   command=self.page_consentement).pack(side="right")

    def _choisir_langue(self, valeur: str, libelles: dict[str, str], variable) -> None:
        code = next((c for c, libelle in libelles.items() if libelle == valeur), "en")
        self._basculer_langue(code)
        self.page_langue()

    def page_consentement(self) -> None:
        page = self._vider()
        page.pack(fill="both", expand=True)

        self._entete(page).pack(fill="x")
        ttk.Label(page, text=self._texte("consent.titre"),
                  font=self._titre(13)).pack(anchor="w", padx=14, pady=(10, 0))
        ttk.Label(page, text=self._texte("consent.texte"), wraplength=690,
                  justify="left").pack(anchor="w", padx=14, pady=(8, 8))
        ttk.Label(page, text=self._texte("consent.pause"), wraplength=690,
                  justify="left").pack(anchor="w", padx=14, pady=(0, 12))

        domaines = domaines_contactes()
        cadre = ttk.LabelFrame(page, text=f"{self._texte('consent.domaines')} "
                                          f"({len(domaines)})", padding=8)
        cadre.pack(fill="both", expand=True, padx=14)
        liste = tk.Listbox(cadre, height=8, activestyle="none")
        for domaine in domaines:
            liste.insert("end", domaine)
        liste.pack(side="left", fill="both", expand=True)
        barre_liste = ttk.Scrollbar(cadre, orient="vertical", command=liste.yview)
        barre_liste.pack(side="right", fill="y")
        liste.configure(yscrollcommand=barre_liste.set)

        # La case reprend l'état enregistré : revenir sur cette page pour changer la langue
        # ne doit pas redemander un consentement déjà donné - sinon « Suivant » reste
        # désactivé et l'utilisateur croit être bloqué.
        self.consentement = tk.BooleanVar(value=bool(self.brouillon.get("consentement")))
        ttk.Checkbutton(page, text=self._texte("consent.accepte"),
                        variable=self.consentement,
                        command=self._maj_bouton_consentement).pack(anchor="w", pady=(8, 0))

        barre = ttk.Frame(page)
        barre.pack(side="bottom", fill="x", pady=(16, 0))
        ttk.Button(barre, text=self._texte("wizard.precedent"),
                   command=self.page_langue).pack(side="left")
        # Désactivé tant que la case n'est pas cochée : une case qui ne conditionne rien
        # ne demande rien, et laisserait croire à un consentement qui n'a pas eu lieu.
        self.bouton_consentement = ttk.Button(
            barre, text=self._texte("wizard.suivant"), command=self.page_courriel,
            state="normal" if self.consentement.get() else "disabled")
        self.bouton_consentement.pack(side="right")

    def _maj_bouton_consentement(self) -> None:
        # Le consentement se donne ici, et nulle part ailleurs : la case doit donc l'écrire
        # dans le brouillon. Sans cette ligne, « Terminer » renvoyait indéfiniment à cette
        # page sur une installation neuve (défaut des versions 1.7.8 à 1.7.13).
        self.brouillon["consentement"] = bool(self.consentement.get())
        self.bouton_consentement.configure(
            state="normal" if self.consentement.get() else "disabled")

    def page_courriel(self) -> None:
        page = self._vider()
        page.pack(fill="both", expand=True)

        self._entete(page).pack(fill="x")
        ttk.Label(page, text=self._texte("courriel.titre"),
                  font=self._titre(13)).pack(anchor="w", padx=14, pady=(10, 0))

        cadre = ttk.Frame(page)
        cadre.pack(fill="x", padx=14, pady=(12, 0))
        cadre.columnconfigure(1, weight=1)

        self.var_expediteur = tk.StringVar(value=self.brouillon.get("email_user", ""))
        self.var_destinataire = tk.StringVar(
            value=self.brouillon.get("recipient_email") or self.brouillon.get("email_user", ""))
        # La case ne se coche d'office que si le destinataire est bien l'expediteur. Cocher
        # quand un destinataire distinct est configure faisait ecraser ce destinataire par
        # « Tester l'envoi », sans confirmation.
        self.var_meme = tk.BooleanVar(
            value=self.var_destinataire.get() == self.brouillon.get("email_user", ""))
        self.var_mot_de_passe = tk.StringVar(value="")

        ttk.Label(cadre, text=self._texte("courriel.expediteur")).grid(row=0, column=0,
                                                                      sticky="w", pady=4)
        ttk.Entry(cadre, textvariable=self.var_expediteur).grid(row=0, column=1, sticky="ew")

        ttk.Label(cadre, text=self._texte("courriel.destinataire")).grid(row=1, column=0,
                                                                        sticky="w", pady=4)
        ttk.Entry(cadre, textvariable=self.var_destinataire).grid(row=1, column=1, sticky="ew")
        ttk.Checkbutton(cadre, text=self._texte("courriel.meme"), variable=self.var_meme,
                        command=self._synchroniser_adresses).grid(row=2, column=1, sticky="w")

        ttk.Label(cadre, text=self._texte("courriel.motdepasse")).grid(row=3, column=0,
                                                                      sticky="w", pady=(12, 4))
        ttk.Entry(cadre, textvariable=self.var_mot_de_passe, show="•").grid(
            row=3, column=1, sticky="ew")

        # L'aide et le lien sur deux lignes : côte à côte, ils se disputaient la largeur et
        # la fenêtre s'élargissait à 803 px pour les faire tenir, texte tronqué.
        aide = ttk.Frame(page)
        aide.pack(fill="x", padx=14, pady=(10, 0))
        ttk.Label(aide, text=self._texte("courriel.aide"), wraplength=700,
                  justify="left").pack(anchor="w")
        ttk.Button(aide, text=self._texte("courriel.lien"),
                   command=lambda: webbrowser.open(URL_MOT_DE_PASSE)).pack(anchor="w",
                                                                           pady=(6, 0))

        self.var_test = tk.StringVar(value="")
        ttk.Label(page, textvariable=self.var_test, foreground="#1b5e20").pack(anchor="w",
                                                                               pady=(8, 0))

        barre = ttk.Frame(page)
        barre.pack(side="bottom", fill="x", pady=(16, 0))
        ttk.Button(barre, text=self._texte("wizard.precedent"),
                   command=self._precedent_courriel).pack(side="left")
        ttk.Button(barre, text=self._texte("courriel.tester"),
                   command=self._tester_envoi).pack(side="left", padx=8)
        ttk.Button(barre, text=self._texte("wizard.suivant"),
                   command=self._courriel_suivant).pack(side="right")

    def _precedent_courriel(self) -> None:
        """« Précédent » ramène au panneau quand on vient de « Réglages ».

        Ouvert par le panneau, l'assistant démarrait sur la page courriel et « Précédent »
        remontait vers le consentement puis la langue : impossible de revenir au panneau, et
        les canaux d'alerte, situés en fin de parcours, devenaient inatteignables.
        """
        if self.reglages.get("email_user"):
            self.afficher_panneau()
        else:
            self.page_consentement()

    def _courriel_suivant(self) -> None:
        """« Suivant » enregistre ce qui est saisi avant de changer de page.

        Sans cela, remplir le formulaire sans cliquer « Tester l'envoi » perdait l'adresse
        et le mot de passe : la page suivante était atteinte, mais la configuration ne
        contenait rien. Le test d'envoi reste facultatif - c'est une vérification, pas une
        condition.
        """
        if self._collecter_courriel():
            self.page_stack()

    def _synchroniser_adresses(self) -> None:
        if self.var_meme.get():
            self.var_destinataire.set(self.var_expediteur.get())

    def _collecter_courriel(self) -> bool:
        expediteur = self.var_expediteur.get().strip()
        destinataire = self.var_destinataire.get().strip() or expediteur
        self.brouillon["email_user"] = expediteur
        self.brouillon["recipient_email"] = destinataire
        # Le mot de passe saisi est mémorisé même sans test : exiger un test pour pouvoir
        # terminer transformerait une vérification facultative en obligation déguisée.
        if self.var_mot_de_passe.get():
            self.mot_de_passe = self.var_mot_de_passe.get()
        if expediteur.lower().endswith(("@outlook.com", "@hotmail.com", "@live.com",
                                        "@outlook.fr", "@hotmail.fr")):
            # Une information, pas une erreur : rien n'est cassé, la fonctionnalité manque.
            messagebox.showinfo(self._texte("commun.information"),
                                self._texte("courriel.outlook"))
            return False
        problemes = configuration.valider(self.brouillon)
        if "courriel.expediteur" in problemes or "courriel.destinataire" in problemes:
            messagebox.showerror(self._texte("commun.erreur"),
                                 self._texte("courriel.expediteur"))
            return False
        return True

    def _tester_envoi(self) -> None:
        """Teste le courriel hors du fil de l'interface : vingt secondes sans fenêtre, c'est une
        application qui paraît plantée. Windows la titre « Ne répond pas » au bout de cinq.

        Le résultat revient par `suite`, donc dans le fil UI : rien de Tk n'est touché ailleurs.
        """
        self._synchroniser_adresses()
        if not self._collecter_courriel():
            return
        mot_de_passe = self.var_mot_de_passe.get() or self.mot_de_passe
        if not mot_de_passe:
            self.var_test.set(self._texte("courriel.test.echec"))
            return
        if getattr(self, "_test_en_cours", False):
            return                      # deux clics ne lancent pas deux connexions SMTP
        self._test_en_cours = True
        self.var_test.set(self._texte("courriel.test.encours"))

        def travail():
            try:
                mail.tester_envoi(self.brouillon, mot_de_passe)
                return True
            except Exception as exc:    # noqa: BLE001 - l'échec est un résultat, pas une panne
                # L'utilisateur n'a pas besoin de la trace dans la boîte de dialogue, mais le
                # journal doit la garder : port bloqué, certificat refusé et mot de passe
                # refusé donnaient le même conseil, sans rien pour les distinguer ensuite.
                logging.getLogger(__name__).warning("Test d'envoi : %s", exc)
                return False

        def suite(reussi) -> None:
            self._test_en_cours = False
            if reussi:
                self.mot_de_passe = mot_de_passe
            self.var_test.set(self._texte("courriel.test.ok" if reussi else "courriel.test.echec"))

        self._en_arriere_plan(travail, suite)

    def page_stack(self) -> None:
        attente = getattr(self, "_stack_suggestions_attente", None)
        if attente is not None:
            try:
                self.racine.after_cancel(attente)
            except tk.TclError:  # noqa: BLE001 - minuterie deja expiree ou fenetre detruite
                pass
            self._stack_suggestions_attente = None
        page = self._vider()
        page.pack(fill="both", expand=True)

        # grille plutôt que pack : avec une seule rangée extensible, le tableau prend la
        # place restante et le formulaire garde la sienne. En pack(), le formulaire avait
        # été écrasé à zéro pixel - visible seulement sur une capture.
        page.columnconfigure(0, weight=1)
        page.rowconfigure(3, weight=1)

        self._entete(page).grid(row=0, column=0, sticky="ew")
        ttk.Label(page, text=self._texte("stack.titre"),
                  font=self._titre(13)).grid(row=1, column=0, sticky="w", padx=14,
                                             pady=(10, 0))
        ttk.Label(page, text=self._texte("stack.explication"), wraplength=690,
                  justify="left").grid(row=2, column=0, sticky="w", padx=14, pady=(6, 10))

        cadre = ttk.Frame(page)
        cadre.grid(row=3, column=0, sticky="nsew", padx=14)
        self.arbre = ttk.Treeview(cadre, columns=("mots",), show="tree headings", height=6)
        self.arbre.heading("#0", text=self._texte("stack.nom"))
        self.arbre.heading("mots", text=self._texte("stack.mots"))
        self.arbre.column("#0", width=180)
        self.arbre.pack(side="left", fill="both", expand=True)
        barre_arbre = ttk.Scrollbar(cadre, orient="vertical", command=self.arbre.yview)
        barre_arbre.pack(side="right", fill="y")
        self.arbre.configure(yscrollcommand=barre_arbre.set)
        self.arbre.bind("<<TreeviewSelect>>", self._stack_selection)
        self._charger_stack()

        form = ttk.LabelFrame(page, text=self._texte("stack.ajouter"), padding=8)
        form.grid(row=4, column=0, sticky="ew", padx=14, pady=(10, 0))
        form.columnconfigure(1, weight=1)

        self.var_stack_nom = tk.StringVar()
        self.var_stack_mots = tk.StringVar()

        ttk.Label(form, text=self._texte("stack.nom")).grid(row=0, column=0, sticky="w")
        ttk.Entry(form, textvariable=self.var_stack_nom, width=24).grid(
            row=0, column=1, sticky="ew", padx=(8, 0))
        ttk.Label(form, text=self._texte("stack.mots")).grid(row=1, column=0, sticky="w",
                                                             pady=(6, 0))
        ttk.Entry(form, textvariable=self.var_stack_mots).grid(
            row=1, column=1, sticky="ew", padx=(8, 0), pady=(6, 0))

        self.cadre_suggestions_stack = ttk.Frame(form)
        self.cadre_suggestions_stack.grid(row=2, column=0, columnspan=2, sticky="ew",
                                          pady=(6, 0))
        self.var_stack_nom.trace_add("write", self._stack_programmer_suggestions)
        self.var_stack_mots.trace_add("write", self._stack_programmer_suggestions)
        self._stack_suggestions_attente = None
        self._stack_programmer_suggestions()

        actions = ttk.Frame(form)
        actions.grid(row=3, column=0, columnspan=2, sticky="w", pady=(8, 0))
        ttk.Button(actions, text=self._texte("stack.enregistrer"),
                   command=self._stack_enregistrer).pack(side="left")
        ttk.Button(actions, text=self._texte("stack.supprimer"),
                   command=self._stack_supprimer).pack(side="left", padx=8)
        ttk.Button(actions, text=self._texte("stack.reinitialiser"),
                   command=self._stack_reinitialiser).pack(side="left")
        ttk.Label(form, text=self._texte("stack.aide"), foreground="#555").grid(
            row=4, column=0, columnspan=2, sticky="w", pady=(6, 0))

        barre = ttk.Frame(page)
        barre.grid(row=5, column=0, sticky="ew", padx=14, pady=(10, 0))
        ttk.Button(barre, text=self._texte("wizard.precedent"),
                   command=self.page_courriel).pack(side="left")
        ttk.Button(barre, text=self._texte("wizard.suivant"),
                   command=self.page_planification).pack(side="right")

    def _charger_stack(self) -> None:
        """Charge la stack à éditer : celle enregistrée, sinon celle du moteur.

        Une stack volontairement vide (`"stack": {}`) est respectée : elle ne doit pas etre
        remplacee par les exemples du moteur a chaque réouverture.
        """
        stack = self.perimetre.get("stack")
        if not isinstance(stack, dict):
            try:
                stack = engine.stack_par_defaut(self.dossier)
            except Exception as exc:    # noqa: BLE001 - on l'affiche, on ne l'avale plus
                # Une liste vide sans explication est un bug qu'on a déjà livré une fois :
                # le moteur ne s'importait pas dans l'exe. Maintenant ça se voit.
                message = f"Stack par defaut indisponible : {type(exc).__name__}: {exc}"
                self.stack = {}
                self.arbre.insert("", "end", text="!", values=(message,))
                logging_setup.journaliser(paths.chemin_journal()).error(message)
                return
        # `null` est la suppression explicite d'un produit pour le moteur : le garder tel quel,
        # et ne pas l'afficher, evite que `_rafraichir_stack` ne le retire de `perimetre` et que
        # l'enregistrement le fasse revenir a la valeur par defaut du moteur. Une valeur d'un
        # autre type (faute de saisie) est conservee de meme : `valider_perimetre` la signale,
        # et la remplacer ici la rendrait invisible.
        self.stack = {nom: list(mots) if isinstance(mots, list) else mots
                      for nom, mots in stack.items()}
        self._rafraichir_stack()

    def _rafraichir_stack(self) -> None:
        for item in self.arbre.get_children():
            self.arbre.delete(item)
        for nom, mots in self.stack.items():
            if not isinstance(mots, list):
                continue                     # produit supprime, ou valeur invalide
            self.arbre.insert("", "end", text=nom, values=(", ".join(mots),))
        self.perimetre["stack"] = {nom: list(mots) if isinstance(mots, list) else mots
                                   for nom, mots in self.stack.items()}

    def _stack_selection(self, _event=None) -> None:
        selection = self.arbre.selection()
        if not selection:
            return
        self.var_stack_nom.set(self.arbre.item(selection[0], "text"))
        self.var_stack_mots.set(self.arbre.item(selection[0], "values")[0])

    def _stack_mots_saisis(self) -> list[str]:
        return [mot.strip() for mot in self.var_stack_mots.get().split(",") if mot.strip()]

    def _stack_programmer_suggestions(self, *_args) -> None:
        """Anti-rebond : ne relit le catalogue local que 180 ms après la dernière frappe."""
        attente = getattr(self, "_stack_suggestions_attente", None)
        if attente is not None:
            try:
                self.racine.after_cancel(attente)
            except tk.TclError:  # noqa: BLE001 - minuterie deja expiree ou fenetre detruite
                pass
        self._stack_suggestions_attente = self.racine.after(180, self._stack_maj_suggestions)

    def _stack_maj_suggestions(self) -> None:
        """Affiche les mots-clés locaux sous les champs ; un clic les ajoute, rien de plus."""
        attente = getattr(self, "_stack_suggestions_attente", None)
        if attente is not None:
            try:
                self.racine.after_cancel(attente)
            except tk.TclError:  # noqa: BLE001 - minuterie deja expiree ou fenetre detruite
                pass
        self._stack_suggestions_attente = None
        cadre = getattr(self, "cadre_suggestions_stack", None)
        if cadre is None or not cadre.winfo_exists():
            return
        for enfant in cadre.winfo_children():
            enfant.destroy()
        proposes = suggestions_stack.suggestions_pour(
            self.var_stack_nom.get(), deja=self._stack_mots_saisis())
        if not proposes:
            return
        ttk.Label(cadre, text=self._texte("stack.suggestions"), foreground="#555").grid(
            row=0, column=0, columnspan=4, sticky="w")
        for indice, mot in enumerate(proposes):
            ttk.Button(cadre, text=mot, command=lambda proposition=mot:
                       self._stack_ajouter_suggestion(proposition)).grid(
                           row=1 + indice // 4, column=indice % 4, sticky="w",
                           padx=(0, 6), pady=2)

    def _stack_ajouter_suggestion(self, mot: str) -> None:
        mots = self._stack_mots_saisis()
        if suggestions_stack._identite_mot(mot) not in {
                suggestions_stack._identite_mot(existant) for existant in mots}:
            mots.append(mot)
            self.var_stack_mots.set(", ".join(mots))
        self._stack_maj_suggestions()

    def _stack_enregistrer(self) -> None:
        nom = self.var_stack_nom.get().strip()
        mots = self._stack_mots_saisis()
        if not nom or not mots:
            messagebox.showerror(self._texte("commun.erreur"), self._texte("stack.aide"))
            return
        # Renommer une entrée sélectionnée ne doit pas laisser l'ancienne derrière elle.
        selection = self.arbre.selection()
        if selection:
            ancien = self.arbre.item(selection[0], "text")
            if ancien != nom:
                self.stack.pop(ancien, None)
        self.stack[nom] = mots
        self._rafraichir_stack()

    def _stack_supprimer(self) -> None:
        selection = self.arbre.selection()
        if not selection:
            return
        # `None`, et non la disparition de la cle : le moteur part de sa table par defaut et la
        # fusionne avec le fichier, donc une cle absente laisse le produit actif. `null` est sa
        # suppression explicite - sans quoi « Retirer » ne retirait rien au run suivant.
        self.stack[self.arbre.item(selection[0], "text")] = None
        self.var_stack_nom.set("")
        self.var_stack_mots.set("")
        self._rafraichir_stack()

    def _stack_reinitialiser(self) -> None:
        try:
            reference = engine.stack_par_defaut(self.dossier)
        except Exception:               # noqa: BLE001 - moteur absent : on ne casse rien
            reference = {}
        self.stack = {nom: list(mots) for nom, mots in reference.items()}
        self._rafraichir_stack()

    def page_planification(self) -> None:
        page = self._vider()
        page.pack(fill="both", expand=True)

        self._entete(page).pack(fill="x")
        ttk.Label(page, text=self._texte("planif.titre"),
                  font=self._titre(13)).pack(anchor="w", padx=14, pady=(10, 0))

        cadre = ttk.Frame(page)
        cadre.pack(fill="x", padx=14, pady=(12, 0))
        cadre.columnconfigure(1, weight=1)

        self.var_heure = tk.StringVar(value=self.brouillon.get("heure", "06:00"))
        self.var_fenetre = tk.StringVar(value=str(self.brouillon.get("window_hours", 27)))
        self.var_fuseau = tk.StringVar(value=self.brouillon.get("timezone",
                                                                configuration.FUSEAU_PAR_DEFAUT))

        ttk.Label(cadre, text=self._texte("planif.heure")).grid(row=0, column=0, sticky="w",
                                                                pady=4)
        ttk.Entry(cadre, textvariable=self.var_heure, width=10).grid(row=0, column=1,
                                                                     sticky="w")
        ttk.Label(cadre, text=self._texte("planif.heure.aide"), foreground="#555").grid(
            row=1, column=0, columnspan=2, sticky="w")
        ttk.Label(cadre, text=self._texte("planif.fenetre")).grid(row=2, column=0, sticky="w",
                                                                  pady=4)
        ttk.Entry(cadre, textvariable=self.var_fenetre, width=10).grid(row=2, column=1,
                                                                       sticky="w")
        ttk.Label(cadre, text=self._texte("planif.fuseau")).grid(row=3, column=0, sticky="w",
                                                                 pady=4)
        valeurs = sorted(set(FUSEAUX_COURANTS) | {self.var_fuseau.get() or ""})
        self.fuseaux_proposes = [valeur for valeur in valeurs if valeur]
        self.combo_fuseau = ttk.Combobox(cadre, textvariable=self.var_fuseau,
                                         values=self.fuseaux_proposes, width=30)
        self.combo_fuseau.grid(row=3, column=1, sticky="w")
        ttk.Label(cadre, text=self._texte("planif.fuseau.aide"), foreground="#555").grid(
            row=4, column=0, columnspan=2, sticky="w")

        format_cadre = ttk.Frame(page)
        format_cadre.pack(fill="x", padx=14, pady=(10, 0))
        ttk.Label(format_cadre, text=self._texte("courriel.format"),
                  font=self._titre(10)).grid(row=0, column=0, columnspan=2, sticky="w")
        selection = configuration.formats_effectifs(self.brouillon.get("format_rapport"))
        self.vars_format = {
            cle: tk.BooleanVar(value=cle in selection)
            for cle in configuration.FORMATS_RAPPORT
        }
        for indice, cle in enumerate(configuration.FORMATS_RAPPORT):
            ttk.Checkbutton(format_cadre, text=self._texte(f"courriel.format.{cle}"),
                            variable=self.vars_format[cle]).grid(
                                row=1 + indice // 2, column=indice % 2,
                                sticky="w", padx=(0, 24), pady=2)
        ttk.Label(format_cadre, text=self._texte("courriel.format.aide"),
                  foreground="#555", wraplength=680).grid(
                      row=3, column=0, columnspan=2, sticky="w", pady=(4, 0))

        self.var_alertes = tk.BooleanVar(
            value=bool(self.brouillon.get("alertes_immediates", True)))
        ttk.Checkbutton(cadre, text=self._texte("planif.alertes"),
                        variable=self.var_alertes).grid(row=5, column=0, columnspan=2,
                                                        sticky="w", pady=(10, 0))
        ttk.Label(cadre, text=self._texte("planif.alertes.aide"), foreground="#555").grid(
            row=6, column=0, columnspan=2, sticky="w")

        # Canaux de l'alerte. Un webhook est un secret : il est rangé avec le mot de passe
        # SMTP, chiffré par DPAPI, et non dans config.json.
        canaux = ttk.Frame(page)
        canaux.pack(fill="x", padx=14, pady=(10, 0))
        canaux.columnconfigure(1, weight=1)

        self.var_mail = tk.BooleanVar(value=bool(self.brouillon.get("alerte_mail", True)))
        self.var_slack = tk.StringVar(value=self.jetons_saisis.get("slack_webhook", ""))
        self.var_discord = tk.StringVar(value=self.jetons_saisis.get("discord_webhook", ""))
        self.var_telegram_token = tk.StringVar(value=self.jetons_saisis.get("telegram_token", ""))
        self.var_telegram_chat = tk.StringVar(value=self.jetons_saisis.get("telegram_chat", ""))
        self.var_slack_on = tk.BooleanVar(value=bool(self.brouillon.get("alerte_slack", False)))
        self.var_discord_on = tk.BooleanVar(
            value=bool(self.brouillon.get("alerte_discord", False)))
        self.var_telegram_on = tk.BooleanVar(
            value=bool(self.brouillon.get("alerte_telegram", False)))

        ttk.Label(canaux, text=self._texte("alertes.canaux"),
                  font=self._titre(11)).grid(row=0, column=0, columnspan=2, sticky="w")
        ttk.Checkbutton(canaux, text=self._texte("alertes.mail"),
                        variable=self.var_mail).grid(row=1, column=0, columnspan=2, sticky="w")
        ttk.Checkbutton(canaux, text=self._texte("alertes.slack"),
                        variable=self.var_slack_on).grid(row=2, column=0, sticky="w", pady=(6, 0))
        ttk.Entry(canaux, textvariable=self.var_slack, width=52, show="•").grid(
            row=2, column=1, sticky="we", pady=(6, 0))
        self._aide_canal(canaux, 2, "slack", self.var_slack, self.var_slack_on,
                         self._texte("alertes.aide.slack"))
        ttk.Checkbutton(canaux, text=self._texte("alertes.discord"),
                        variable=self.var_discord_on).grid(row=3, column=0, sticky="w")
        ttk.Entry(canaux, textvariable=self.var_discord, width=52, show="•").grid(
            row=3, column=1, sticky="we")
        self._aide_canal(canaux, 3, "discord", self.var_discord, self.var_discord_on,
                         self._texte("alertes.aide.discord"))
        ttk.Checkbutton(canaux, text=self._texte("alertes.telegram"),
                        variable=self.var_telegram_on).grid(row=4, column=0, sticky="w")
        telegram = ttk.Frame(canaux)
        telegram.grid(row=4, column=1, sticky="we")
        telegram.columnconfigure(0, weight=1)
        ttk.Entry(telegram, textvariable=self.var_telegram_token, width=34, show="•").grid(
            row=0, column=0, sticky="we")
        self._aide_canal(canaux, 4, "telegram", self.var_telegram_token,
                         self.var_telegram_on, self._texte("alertes.aide.telegram"),
                         colonne=2)
        ttk.Entry(telegram, textvariable=self.var_telegram_chat, width=16).grid(
            row=0, column=1, sticky="w", padx=(6, 0))
        ttk.Label(canaux, text=self._texte("alertes.aide"), foreground="#555").grid(
            row=5, column=0, columnspan=2, sticky="w", pady=(6, 0))

        # Les clés d'API du moteur. Elles étaient transmises au moteur depuis toujours, mais
        # aucune page ne permettait de les saisir : seul un config.json édité à la main les
        # activait. Elles vivent ici dans le magasin chiffré, comme les webhooks.
        cles = ttk.Frame(page)
        cles.pack(fill="x", padx=14, pady=(10, 0))
        ttk.Label(cles, text=self._texte("secrets.titre"), font=self._titre(10)).pack(anchor="w")
        self.var_nvd = tk.StringVar(value=self.jetons_saisis.get("nvd_api_key", ""))
        self.var_ransomware = tk.StringVar(value=self.jetons_saisis.get("ransomware_api_key", ""))
        self.var_github = tk.StringVar(value=self.jetons_saisis.get("github_token", ""))
        self.var_vulncheck = tk.StringVar(value=self.jetons_saisis.get("vulncheck_api_key", ""))
        for libelle, variable in (("secrets.nvd", self.var_nvd),
                                  ("secrets.ransomware", self.var_ransomware),
                                  ("secrets.github", self.var_github),
                                  ("secrets.vulncheck", self.var_vulncheck)):
            rangee = ttk.Frame(cles)
            rangee.pack(fill="x", pady=2)
            ttk.Label(rangee, text=self._texte(libelle), width=30).pack(side="left")
            ttk.Entry(rangee, textvariable=variable, show="•").pack(side="left", fill="x",
                                                                     expand=True)
            if libelle == "secrets.vulncheck":
                self._aide_cle(rangee)

        barre = ttk.Frame(page)
        barre.pack(side="bottom", fill="x", pady=(16, 0))
        ttk.Button(barre, text=self._texte("wizard.precedent"),
                   command=self._precedent_planification).pack(side="left")
        ttk.Button(barre, text=self._texte("wizard.terminer"),
                   command=self._terminer).pack(side="right")

    def _aide_cle(self, parent) -> None:
        """Le « ? » de la clé VulnCheck : sa procédure ne va pas de soi.

        Les autres clés d'API se créent chez un fournisseur que tout le monde connaît ;
        celle-ci demande un compte Community gratuit et un jeton à générer. Le « ? » ouvre la
        section du README qui le décrit, comme ceux des webhooks ouvrent `ALERTES.md`.
        """
        aide = ttk.Label(parent, text="?", foreground="#1a73e8", cursor="hand2",
                         font=self._titre(11))
        aide.pack(side="left", padx=(6, 0))
        aide.bind("<Button-1>", lambda _event: webbrowser.open(URL_CLE_VULNCHECK))
        self._info_bulle(aide, f"{self._texte('secrets.aide.vulncheck')}\n"
                               f"{self._texte('alertes.aide.clic')}")
        self.aide_cle_vulncheck = aide

    def _aide_canal(self, parent, ligne: int, ancre: str, variable, active, texte: str,
                    colonne: int = 2) -> None:
        """Un « ? » bleu : infobulle au survol, page d'aide au clic.

        Les champs Discord, Slack et Telegram ne disaient pas ce qu'il fallait y coller. Tk
        n'a pas d'infobulle native : elle est donc construite ici, et déclenchée après un
        demi-seconde de survol pour ne pas surgir au passage de la souris.
        """
        aide = ttk.Label(parent, text="?", foreground="#1a73e8", cursor="hand2",
                         font=self._titre(11))
        aide.grid(row=ligne, column=colonne, sticky="w", padx=(6, 0))
        aide.bind("<Button-1>", lambda _event: webbrowser.open(self._url_aide(ancre)))
        self.aides_canaux[ancre] = aide
        # L'infobulle dit quoi coller ; cette ligne dit qu'on peut cliquer pour la suite.
        self._info_bulle(aide, f"{texte}\n{self._texte('alertes.aide.clic')}")

    def _url_aide(self, ancre: str) -> str:
        """L'adresse de la page d'aide, ancree sur le canal."""
        return f"{URL_ALERTES}#{ancre}"

    def _info_bulle(self, widget, texte: str) -> None:
        etat = {"fenetre": None, "attente": None}

        def montrer():
            etat["attente"] = None
            if etat["fenetre"] or not texte:
                return
            x = widget.winfo_rootx() + widget.winfo_width() + 10
            y = widget.winfo_rooty() - 6
            fenetre = tk.Toplevel(self.racine)
            fenetre.wm_overrideredirect(True)
            fenetre.wm_geometry(f"+{x}+{y}")
            ttk.Label(fenetre, text=texte, padding=(8, 5), background="#ffffe0",
                      relief="solid", borderwidth=1, wraplength=320,
                      justify="left").pack()
            etat["fenetre"] = fenetre

        def cacher(_event=None):
            if etat["attente"]:
                self.racine.after_cancel(etat["attente"])
                etat["attente"] = None
            if etat["fenetre"]:
                etat["fenetre"].destroy()
                etat["fenetre"] = None

        widget.bind("<Enter>", lambda _e: etat.update(attente=self.racine.after(500, montrer)),
                    add="+")
        widget.bind("<Leave>", cacher, add="+")
        widget.bind("<ButtonPress>", cacher, add="+")

    def _collecter_canaux(self) -> None:
        """Mémorise les canaux saisis, sans rien écrire sur disque.

        Sans cela, revenir en arrière puis avancer à nouveau vidait les adresses de webhook :
        la page les relisait depuis le fichier de secrets, qui n'avait pas encore été écrit.
        """
        self.brouillon["alerte_mail"] = bool(self.var_mail.get())
        self.brouillon["alerte_slack"] = bool(self.var_slack_on.get())
        self.brouillon["alerte_discord"] = bool(self.var_discord_on.get())
        self.brouillon["alerte_telegram"] = bool(self.var_telegram_on.get())
        self.brouillon["format_rapport"] = [
            cle for cle in configuration.FORMATS_RAPPORT if self.vars_format[cle].get()
        ]
        self.jetons_saisis["slack_webhook"] = self.var_slack.get().strip()
        self.jetons_saisis["discord_webhook"] = self.var_discord.get().strip()
        self.jetons_saisis["telegram_token"] = self.var_telegram_token.get().strip()
        self.jetons_saisis["telegram_chat"] = self.var_telegram_chat.get().strip()
        self.jetons_saisis["nvd_api_key"] = self.var_nvd.get().strip()
        self.jetons_saisis["ransomware_api_key"] = self.var_ransomware.get().strip()
        self.jetons_saisis["github_token"] = self.var_github.get().strip()
        self.jetons_saisis["vulncheck_api_key"] = self.var_vulncheck.get().strip()

    def _canaux_invalides(self, reglages: dict | None = None) -> str | None:
        """Le message a afficher si un canal ne peut pas fonctionner, sinon None."""
        souci = configuration.canaux_invalides(
            {"slack": self.var_slack_on.get(), "discord": self.var_discord_on.get(),
             "telegram": self.var_telegram_on.get()},
            {"slack": self.var_slack.get(), "discord": self.var_discord.get(),
             "telegram": self.var_telegram_token.get(),
             "telegram_chat": self.var_telegram_chat.get()},
            self.brouillon if reglages is None else reglages,
        )
        if souci is None:
            return None
        # La fonction dit quel canal a échoué : le message le nomme sans le déduire des cases.
        canal, raison = souci
        libelle = {"slack": "Slack", "discord": "Discord", "telegram": "Telegram"}[canal]
        return f"{libelle} : {self._texte(f'canaux.{raison}')}"

    def _cles_invalides(self) -> str | None:
        """La première clé d'API qui ne peut pas en être une, nommée, sinon None.

        Le contrôle est fait ici, au moment de l'enregistrement : une clé tronquée ou collée
        avec ses guillemets ne se verrait qu'au run de 06:00, quand NVD repasse à dix analyses
        et que GitHub répond en anonyme sans que rien ne le dise.
        """
        for libelle, nom, variable in (
                ("NVD", "nvd_api_key", self.var_nvd),
                ("Ransomware.live", "ransomware_api_key", self.var_ransomware),
                ("GitHub", "github_token", self.var_github),
                ("VulnCheck", "vulncheck_api_key", self.var_vulncheck)):
            if configuration.cle_api_invalide(nom, variable.get()):
                return f"{libelle} : {self._texte('canaux.cle')}"
        return None

    def _webhooks_en_clair(self) -> bool:
        """Un webhook actif en http : l'URL porte le secret, le contenu des alertes suit."""
        return configuration.webhooks_en_clair(
            {"slack": bool(self.var_slack_on.get()),
             "discord": bool(self.var_discord_on.get())},
            {"slack": self.var_slack.get(), "discord": self.var_discord.get()},
        )

    def _precedent_planification(self) -> None:
        self._collecter_canaux()
        self.page_stack()

    def _terminer(self) -> None:
        self.brouillon["heure"] = self.var_heure.get().strip()
        self.brouillon["alertes_immediates"] = bool(self.var_alertes.get())
        self._collecter_canaux()
        self.brouillon["window_hours"] = self.var_fenetre.get().strip()
        self.brouillon["timezone"] = self.var_fuseau.get().strip()
        # La langue effective (choisie ou deduite du systeme) suit le brouillon : sans cela,
        # une premiere installation enregistrait `null` et re-detectait a chaque demarrage.
        self.brouillon["langue"] = self.langue
        # Le consentement se donne sur sa page, et nulle part ailleurs. L'écrire ici le rendait
        # vrai pour qui arrivait par « Réglages » depuis le panneau, sans avoir jamais vu la page :
        # le programme gardait la trace d'un accord qui n'avait pas eu lieu. On renvoie donc à la
        # page, qui est elle-même la demande.
        if not self.brouillon.get("consentement"):
            self.page_consentement()
            return

        # Un webhook http actif est un consentement en attente : la validation doit le
        # laisser passer pour que la confirmation explicite soit posee avant l'ecriture.
        # On valide une copie : le brouillon ne change pas si la confirmation est refusee.
        valeurs_validees = dict(self.brouillon)
        stocke = valeurs_validees.get("webhooks_http")
        if self._webhooks_en_clair() and (stocke is False or stocke is None):
            valeurs_validees["webhooks_http"] = True
        problemes = configuration.valider(valeurs_validees)
        if problemes:
            messagebox.showerror(self._texte("commun.erreur"),
                                 ", ".join(self._libelles(problemes)))
            return
        if not self.mot_de_passe:
            messagebox.showerror(self._texte("commun.erreur"),
                                 self._texte("courriel.test.echec"))
            return

        souci_canaux = self._canaux_invalides(valeurs_validees)
        if souci_canaux:
            messagebox.showerror(self._texte("commun.erreur"), souci_canaux)
            return

        if self._cles_invalides():
            messagebox.showerror(self._texte("commun.erreur"), self._cles_invalides())
            return

        # Un webhook http reste permis (Mattermost, proxy interne), mais l'URL *est* le
        # secret : sans confirmation, l'utilisateur ne sait pas qu'il circule en clair.
        if self._webhooks_en_clair() and not messagebox.askyesno(
                self._texte("commun.information"), self._texte("canaux.http")):
            return
        self.brouillon["webhooks_http"] = bool(self._webhooks_en_clair())

        # Un webhook *est* un secret : l'URL suffit à publier. Il part donc dans le même
        # fichier chiffré que le mot de passe SMTP, jamais dans config.json.
        jetons = dict(self.jetons_saisis)
        jetons.update({
            "smtp_password": self.mot_de_passe,
            "slack_webhook": self.var_slack.get().strip(),
            "discord_webhook": self.var_discord.get().strip(),
            "telegram_token": self.var_telegram_token.get().strip(),
            "telegram_chat": self.var_telegram_chat.get().strip(),
            "nvd_api_key": self.var_nvd.get().strip(),
            "ransomware_api_key": self.var_ransomware.get().strip(),
            "github_token": self.var_github.get().strip(),
            "vulncheck_api_key": self.var_vulncheck.get().strip(),
        })
        # L'ordre compte : les secrets d'abord, parce que c'est l'écriture qui échoue pour une
        # raison d'environnement - trousseau verrouillé, disque plein, dossier en lecture seule.
        # Un seul filet autour des trois écritures, et l'état en mémoire n'est remplacé qu'après
        # le dernier succès : sans cela, config.json portait les nouvelles adresses et le fichier
        # secret les anciens webhooks, sans que personne ne le sache.
        anciens_jetons = dict(self.jetons)
        jetons_ecrits = False
        try:
            secrets.enregistrer_jetons(paths.chemin_secret(), jetons)
            jetons_ecrits = True
            configuration.enregistrer(self.dossier, self.brouillon)
            configuration.enregistrer_perimetre(self.dossier, self.perimetre)
        except Exception as exc:            # noqa: BLE001 - on rapporte, on ne masque pas
            if jetons_ecrits:
                try:
                    secrets.enregistrer_jetons(paths.chemin_secret(), anciens_jetons)
                except Exception as retour:     # noqa: BLE001 - le premier echec reste celui qu'on montre
                    logging_setup.journaliser(paths.chemin_journal()).exception(
                        "Restauration des anciens jetons impossible : %s", retour)
            logging_setup.journaliser(paths.chemin_journal()).exception(
                "Enregistrement impossible : %s", exc)
            messagebox.showerror(self._texte("commun.erreur"),
                                 self._texte("reglages.echec").format(raison=exc))
            return
        # Le diagnostic lit l'état en mémoire : sans cette mise à jour, il continue
        # d'annoncer « aucun mot de passe » alors qu'il vient d'être écrit. Un diagnostic
        # doit dire ce qui est, pas ce qui était au démarrage.
        self.jetons = jetons
        self.jetons_saisis = dict(jetons)
        self._programmer()
        self.reglages = dict(self.brouillon)
        self.afficher_panneau()

    def _programmer(self, reglages: dict | None = None, *, signaler: bool = True) -> None:
        """Enregistre les tâches ; un échec ne doit pas empêcher d'utiliser l'application.

        Un échec doit cependant **laisser une trace** : sans elle, l'utilisateur croit sa tâche
        installée, le panneau affiche « aucune exécution », et rien ne dit pourquoi. C'est le
        seul endroit où une panne silencieuse coûte la fonction principale du programme.

        `reglages` vaut le brouillon de l'assistant par défaut ; la migration au démarrage passe
        les réglages enregistrés et `signaler=False`, parce qu'elle tourne hors du fil Tk.
        """
        reglages = self.brouillon if reglages is None else reglages
        try:
            # L'application, pas le moteur : `--run` passe par le pré-vol, le verrou, le
            # journal et le dossier de données. `--moteur` sauterait tout cela. Et
            # `commande_tache` prend `pythonw.exe` : une tâche de fond n'ouvre pas de fenêtre.
            commande = runner.commande_tache("run")
            xml = schedule.construire_xml(Path(commande[0]), heure=reglages["heure"],
                                          arguments=" ".join(commande[1:] + ["--planifie"]))
            schedule.installer(xml)
        except Exception as exc:                # noqa: BLE001 - pas de tâche, pas de drame
            if signaler:
                self._signaler_programmation(exc, quotidienne=True)
            else:
                logging_setup.journaliser(paths.chemin_journal()).warning(
                    "Programmation de la tache quotidienne impossible : %s", exc)
        # La tâche d'alerte suit la case à cocher : installée quand elle est cochée, retirée
        # sinon. C'est ce qui la distingue du rapport quotidien, qui reste la tâche principale.
        try:
            if reglages.get("alertes_immediates"):
                commande = runner.commande_tache("alerte")
                xml = schedule.construire_xml_alerte(Path(commande[0]),
                                                    arguments=" ".join(commande[1:] + ["--planifie"]))
                schedule.installer(xml, nom=schedule.NOM_TACHE_ALERTE)
            elif schedule.existe(schedule.NOM_TACHE_ALERTE):
                schedule.supprimer(schedule.NOM_TACHE_ALERTE)
        except Exception as exc:                # noqa: BLE001
            if signaler:
                self._signaler_programmation(exc, quotidienne=False)
            else:
                logging_setup.journaliser(paths.chemin_journal()).warning(
                    "Programmation de la tache d'alerte impossible : %s", exc)

    def _migrer_taches(self) -> None:
        """Remet une tâche installée sur la commande courante, sans en créer une absente.

        `_programmer` ne s'exécute qu'à l'enregistrement des réglages : une tâche créée avant
        1.7.15 lance encore `python.exe` (console visible), et certaines versions anciennes
        appelaient `--moteur`, donc ni pré-vol ni journal. On compare la commande enregistrée à
        `runner.commande_tache` et on ne réinstalle que si elle diffère ; une tâche supprimée par
        l'utilisateur reste supprimée. Appelée hors du fil Tk : le journal suffit, sans message.
        """
        try:
            for nom, mode in ((schedule.NOM_TACHE, "run"),
                              (schedule.NOM_TACHE_ALERTE, "alerte")):
                installee = schedule.commande_installee(nom)
                if installee is None:
                    continue
                if schedule.meme_commande(installee, runner.commande_tache(mode)):
                    continue
                self._programmer(self.reglages, signaler=False)
                return
        except Exception as exc:                # noqa: BLE001 - la migration ne bloque rien
            logging_setup.journaliser(paths.chemin_journal()).warning(
                "Migration des taches impossible : %s", exc)

    def _signaler_programmation(self, exc: Exception, *, quotidienne: bool) -> None:
        """Journalise l'échec et le dit à l'écran, au lieu de le taire."""
        try:
            journal = logging_setup.journaliser(paths.chemin_journal())
            journal.exception("Programmation de la tache %s : %s",
                              "quotidienne" if quotidienne else "d'alerte", exc)
        except Exception:                       # noqa: BLE001 - journaliser ne doit pas lever
            pass
        self._afficher_statut(self._texte("planif.echec").format(raison=type(exc).__name__))

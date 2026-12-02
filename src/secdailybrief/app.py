"""Interface graphique : assistant de premier lancement et panneau de contrôle.

Choix assumés pour cette version :

* **thème natif ttk uniquement**, clair — un mode sombre serait un thème complet à
  maintenir, et il n'apporte rien à un outil qu'on ouvre une fois par jour ;
* **le pied de fenêtre ne se traduit pas** : « Developed by Hormerty · © 2026 » reste en
  anglais et reste visible en permanence ;
* **aucune action longue sur le fil de l'interface** : le moteur tourne dans un fil, et le
  panneau ne se fige pas pendant une collecte de quatre minutes.
"""
from __future__ import annotations

import binascii

import locale
import os
import re
import threading
import webbrowser
import tkinter as tk
import tkinter.font as tkfont
import tkinter.messagebox as messagebox
import tkinter.ttk as ttk
from pathlib import Path

from . import config as configuration
from . import __version__ as version_actuelle
from . import engine, fuseau, historique, i18n, lock, logging_setup, mail, paths, runner, schedule, secrets, updates

TAILLE_MIN = (760, 540)
URL_MOT_DE_PASSE = "https://myaccount.google.com/apppasswords"
URL_SOUTIEN = "https://www.buymeacoffee.com/bsky.scl"
# Page du depot qui explique, canal par canal, quoi coller dans ces champs.
URL_ALERTES = ("https://github.com/Hormerty/SecDailyBrief/blob/main/docs/ALERTES.md")
# Le depot du programme. Le moteur a le sien, et sa ligne porte deja son commit.
URL_DEPOT = "https://github.com/Hormerty/SecDailyBrief"

# Raccourcis proposés dans la liste des fuseaux. La liste complète fait six cents entrées :
# un menu déroulant de cette taille est inutilisable. Le champ reste éditable, donc toute
# zone IANA valide est acceptée — la liste est un confort, pas une limite.
FUSEAUX_COURANTS = (
    "Europe/Brussels", "Europe/Paris", "Europe/London", "Europe/Berlin", "Europe/Madrid",
    "Europe/Rome", "Europe/Amsterdam", "Europe/Luxembourg", "Europe/Zurich", "Europe/Vienna",
    "Europe/Lisbon", "Europe/Warsaw", "Europe/Prague", "Europe/Stockholm",
    "Europe/Helsinki", "Europe/Athens", "Europe/Dublin", "Europe/Bucharest",
    "America/New_York", "America/Chicago", "America/Denver", "America/Los_Angeles",
    "America/Sao_Paulo", "Africa/Casablanca", "Africa/Johannesburg", "Asia/Dubai",
    "Asia/Kolkata", "Asia/Singapore", "Asia/Tokyo", "Australia/Sydney", "Pacific/Auckland",
    "UTC",
)


def domaines_contactes() -> list[str]:
    """Domaines réellement présents dans le moteur épinglé, lus depuis le fichier.

    Lire le source plutôt qu'importer le module : c'est instantané, et l'écran de
    consentement s'ouvre même si une dépendance du moteur manque.
    """
    source = engine.dossier() / "veille.py"
    if not source.exists():
        return []
    texte = source.read_text(encoding="utf-8", errors="replace")
    trouves = re.findall(r"https?://([^/\"'\s:]+)", texte)
    return sorted({domaine.lower() for domaine in trouves})


def langue_du_systeme() -> str | None:
    try:
        return locale.getlocale()[0]
    except (TypeError, ValueError):     # environnement sans locale configurée
        return None


def _modification(chemin: Path) -> float:
    """Date de modification d'un fichier, 0 s'il a disparu entre l'existence et la lecture."""
    try:
        return chemin.stat().st_mtime
    except OSError:
        return 0.0


def reglages_initiaux(dossier: Path) -> dict:
    """Réglages de départ : ceux du fichier, ou les défauts avec l'heure de cette machine.

    La détection ne s'applique qu'à une première exécution : une fois l'utilisateur passé par
    l'assistant, son choix de fuseau lui appartient et n'est jamais écrasé.
    """
    # Un config.json tronqué levait ValueError ici, donc avant que la fenêtre existe :
    # l'application ne s'ouvrait pas, et l'utilisateur n'avait aucun moyen de corriger depuis
    # l'interface. On repart des défauts, ce qui ramène l'assistant, et on dit pourquoi.
    try:
        reglages = configuration.charger(dossier)
    except ValueError as exc:
        logging_setup.journaliser(paths.chemin_journal()).warning(
            "Réglages illisibles, retour aux défauts : %s", exc)
        reglages = dict(configuration.DEFAUTS)
    if not configuration.chemin_config(dossier).exists():
        reglages["timezone"] = fuseau.zone_iana()
    return reglages


def jetons_surs(chemin: Path) -> dict[str, str]:
    """Les secrets relus, ou {} si le fichier est abime.

    Un fichier tronque, copie d'une autre machine ou ecrit par un autre compte leve dans
    secrets.charger : binascii.Error sur le base64, UnicodeDecodeError sur le clair, OSError
    quand DPAPI refuse. Non rattrape, cela fermait la porte de l'application.
    """
    try:
        return secrets.charger_jetons(chemin)
    except (ValueError, OSError, binascii.Error) as exc:
        logging_setup.journaliser(paths.chemin_journal()).warning(
            "Secret illisible, mot de passe a ressaisir : %s", exc)
        return {}


def perimetre_sur(dossier: Path) -> dict:
    """Le perimetre relu, ou {} s'il est abime : la page qui le controle le signalera."""
    try:
        return configuration.charger_perimetre(dossier)
    except ValueError as exc:
        logging_setup.journaliser(paths.chemin_journal()).warning(
            "Perimetre illisible : %s", exc)
        return {}


def journaliser_sans_lever(message: str, *arguments) -> None:
    """Journalise sans jamais lever.

    Appele depuis un `except` : si le journal lui-meme echoue (disque plein, dossier en lecture
    seule), la panne du journal ne doit pas remplacer l'erreur d'origine par la sienne.
    """
    try:
        logging_setup.journaliser(paths.chemin_journal()).warning(message, *arguments)
    except Exception:            # noqa: BLE001 - journaliser ne doit jamais lever
        pass


class Application:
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
        # sa place. Empilé après, il se retrouve avec zéro pixel quand le centre s'étend —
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
        self.brouillon["perimetre_restaure"] = True

    # --- utilitaires -------------------------------------------------------
    def _titre(self, base: int) -> tuple[str, int, str]:
        """Taille d'un titre, relative à la taille de texte choisie par l'utilisateur."""
        return ("Segoe UI", base + self.taille - 10, "bold")

    def _appliquer_taille(self, taille: int) -> None:
        """Agrandit toute l'interface, pas seulement les titres.

        ttk lit ses polices dans des polices nommées de Tk : les redimensionner est le seul
        moyen d'agir sur chaque widget à la fois, y compris ceux qui n'existent pas encore.
        """
        self.taille = taille
        for nom in ("TkDefaultFont", "TkTextFont", "TkHeadingFont", "TkMenuFont",
                    "TkCaptionFont", "TkSmallCaptionFont", "TkTooltipFont"):
            try:
                tkfont.nametofont(nom).configure(size=taille)
            except tk.TclError:     # police absente de cette installation
                continue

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

    # --- assistant ---------------------------------------------------------
    def _entete(self, parent, hauteur: int = 62) -> ttk.Frame:
        """Bandeau d'identité, commun au panneau et aux pages de l'assistant.

        Encapsulé dans son propre cadre : la page de la stack gère ses enfants en grid,
        et mêler pack et grid dans un même conteneur fait échouer Tk.
        """
        cadre = ttk.Frame(parent)
        self._bandeau(cadre, hauteur=hauteur)
        return cadre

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
        # ne doit pas redemander un consentement déjà donné — sinon « Suivant » reste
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
        contenait rien. Le test d'envoi reste facultatif — c'est une vérification, pas une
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
            except Exception:           # noqa: BLE001 - l'échec est un résultat, pas une panne
                return False

        def suite(reussi) -> None:
            self._test_en_cours = False
            if reussi:
                self.mot_de_passe = mot_de_passe
            self.var_test.set(self._texte("courriel.test.ok" if reussi else "courriel.test.echec"))

        self._en_arriere_plan(travail, suite)

    def page_stack(self) -> None:
        page = self._vider()
        page.pack(fill="both", expand=True)

        # grille plutôt que pack : avec une seule rangée extensible, le tableau prend la
        # place restante et le formulaire garde la sienne. En pack(), le formulaire avait
        # été écrasé à zéro pixel — visible seulement sur une capture.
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

        actions = ttk.Frame(form)
        actions.grid(row=2, column=0, columnspan=2, sticky="w", pady=(8, 0))
        ttk.Button(actions, text=self._texte("stack.enregistrer"),
                   command=self._stack_enregistrer).pack(side="left")
        ttk.Button(actions, text=self._texte("stack.supprimer"),
                   command=self._stack_supprimer).pack(side="left", padx=8)
        ttk.Button(actions, text=self._texte("stack.reinitialiser"),
                   command=self._stack_reinitialiser).pack(side="left")
        ttk.Label(form, text=self._texte("stack.aide"), foreground="#555").grid(
            row=3, column=0, columnspan=2, sticky="w", pady=(6, 0))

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

    def _stack_enregistrer(self) -> None:
        nom = self.var_stack_nom.get().strip()
        mots = [mot.strip() for mot in self.var_stack_mots.get().split(",") if mot.strip()]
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
        # suppression explicite — sans quoi « Retirer » ne retirait rien au run suivant.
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
        for libelle, variable in (("secrets.nvd", self.var_nvd),
                                  ("secrets.ransomware", self.var_ransomware),
                                  ("secrets.github", self.var_github)):
            rangee = ttk.Frame(cles)
            rangee.pack(fill="x", pady=2)
            ttk.Label(rangee, text=self._texte(libelle), width=30).pack(side="left")
            ttk.Entry(rangee, textvariable=variable, show="•").pack(side="left", fill="x",
                                                                     expand=True)

        barre = ttk.Frame(page)
        barre.pack(side="bottom", fill="x", pady=(16, 0))
        ttk.Button(barre, text=self._texte("wizard.precedent"),
                   command=self._precedent_planification).pack(side="left")
        ttk.Button(barre, text=self._texte("wizard.terminer"),
                   command=self._terminer).pack(side="right")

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
        self.jetons_saisis["slack_webhook"] = self.var_slack.get().strip()
        self.jetons_saisis["discord_webhook"] = self.var_discord.get().strip()
        self.jetons_saisis["telegram_token"] = self.var_telegram_token.get().strip()
        self.jetons_saisis["telegram_chat"] = self.var_telegram_chat.get().strip()
        self.jetons_saisis["nvd_api_key"] = self.var_nvd.get().strip()
        self.jetons_saisis["ransomware_api_key"] = self.var_ransomware.get().strip()
        self.jetons_saisis["github_token"] = self.var_github.get().strip()

    def _canaux_invalides(self) -> str | None:
        """Le message a afficher si un canal ne peut pas fonctionner, sinon None."""
        souci = configuration.canaux_invalides(
            {"slack": self.var_slack_on.get(), "discord": self.var_discord_on.get(),
             "telegram": self.var_telegram_on.get()},
            {"slack": self.var_slack.get(), "discord": self.var_discord.get(),
             "telegram": self.var_telegram_token.get(),
             "telegram_chat": self.var_telegram_chat.get()},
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
                ("GitHub", "github_token", self.var_github)):
            if configuration.cle_api_invalide(nom, variable.get()):
                return f"{libelle} : {self._texte('canaux.cle')}"
        return None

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

        problemes = configuration.valider(self.brouillon)
        if problemes:
            messagebox.showerror(self._texte("commun.erreur"),
                                 ", ".join(self._libelles(problemes)))
            return
        if not self.mot_de_passe:
            messagebox.showerror(self._texte("commun.erreur"),
                                 self._texte("courriel.test.echec"))
            return

        if self._canaux_invalides():
            messagebox.showerror(self._texte("commun.erreur"), self._canaux_invalides())
            return

        if self._cles_invalides():
            messagebox.showerror(self._texte("commun.erreur"), self._cles_invalides())
            return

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
        })
        # L'ordre compte : les secrets d'abord, parce que c'est l'écriture qui échoue pour une
        # raison d'environnement — trousseau verrouillé, disque plein, dossier en lecture seule.
        # Un seul filet autour des trois écritures, et l'état en mémoire n'est remplacé qu'après
        # le dernier succès : sans cela, config.json portait les nouvelles adresses et le fichier
        # secret les anciens webhooks, sans que personne ne le sache.
        try:
            secrets.enregistrer_jetons(paths.chemin_secret(), jetons)
            configuration.enregistrer(self.dossier, self.brouillon)
            configuration.enregistrer_perimetre(self.dossier, self.perimetre)
        except Exception as exc:            # noqa: BLE001 - on rapporte, on ne masque pas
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

    # --- panneau -----------------------------------------------------------
    def _bandeau(self, parent, hauteur: int = 72) -> tk.Canvas:
        """Bandeau dégradé, dessiné à la volée.

        Aucune image livrée en dur : un dégradé dessiné suit la largeur de la fenêtre et
        reste net à toutes les échelles, là où un PNG se floute en 125 %.
        """
        canevas = tk.Canvas(parent, height=hauteur, highlightthickness=0, bd=0,
                            bg=self._fond())
        canevas.pack(fill="x")
        self._charger_logo()

        def dessiner(_event=None) -> None:
            # 3 ms mesurés à 1400 px de large, rendu compris, et uniquement pendant un
            # redimensionnement : pas de cache du dégradé, volontairement. Une image serait à
            # reconstruire à chaque nouvelle largeur — aucun gain — et temporiser ajouterait un
            # rappel à annuler à la fermeture, la classe de défaut A22 de l'audit du 28 novembre.
            largeur = max(canevas.winfo_width(), 200)
            canevas.delete("degrade")
            for i in range(hauteur):
                part = i / max(1, hauteur - 1)
                couleur = "#%02x%02x%02x" % (int(240 - 30 * part),
                                              int(242 - 28 * part),
                                              int(245 - 26 * part))
                canevas.create_rectangle(0, i, largeur, i + 1, fill=couleur, outline="",
                                         tags="degrade")
            canevas.create_rectangle(0, hauteur - 1, largeur, hauteur, fill="#b9bfc7",
                                     outline="", tags="degrade")
            canevas.delete("titre")
            # Le logo occupe la place d'un carré : le titre se décale d'autant, seulement
            # si l'image a bien pu être chargée.
            marge = 18
            if self._logo is not None:
                canevas.delete("logo")
                canevas.create_image(marge, hauteur // 2 - 1, anchor="w", image=self._logo,
                                     tags="logo")
                marge += self._logo.width() + 12
            canevas.create_text(marge, hauteur // 2 - 2, anchor="w",
                                text=self._texte("app.titre"), fill="#1b1d21",
                                font=self._titre(15), tags="titre")

        canevas.bind("<Configure>", dessiner)
        return canevas

    def _charger_logo(self, cote: int = 28) -> None:
        """Charge le logo une seule fois, réduit par sous-échantillonnage entier.

        tkinter ne sait pas redimensionner en douceur : on divise par un facteur entier
        (512 -> 28, facteur 18) plutôt que d'obtenir une image floue.
        """
        if getattr(self, "_logo", None) is not None:
            return
        self._logo = None
        try:
            image = tk.PhotoImage(file=str(paths.dossier_ressources() / "SecDailyBrief-512.png"))
            facteur = max(1, round(image.width() / cote))
            self._logo = image.subsample(facteur, facteur)
        except Exception:                   # noqa: BLE001 - pas de logo, pas de drame
            self._logo = None

    def _carte(self, parent):
        """Cadre en léger relief : un filet sombre, le fond du thème.

        C'est la profondeur de Captvty sans sortir du thème natif — un fond blanc
        jurerait avec les contrôles ttk, qui restent gris.
        """
        exterieur = tk.Frame(parent, bg="#c3c8cf", bd=0)
        lisere = tk.Frame(exterieur, bg="#ffffff", bd=0, height=1)
        lisere.pack(fill="x", padx=1, pady=(1, 0))
        interieur = tk.Frame(exterieur, bg=self._fond(), bd=0)
        interieur.pack(fill="both", expand=True, padx=1, pady=(0, 1))
        return exterieur, interieur

    def _fond(self) -> str:
        try:
            return str(self.racine.cget("background"))
        except Exception:                       # noqa: BLE001 - valeur de repli
            return "#f0f0f0"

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
        # était impossible une fois la configuration enregistrée — le panneau n'offrait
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

        # Activité : une barre indéterminée et une phrase qui dit combien de temps ça prend.
        # Sans elles, « Lancer maintenant » ne montrait rien pendant quatre minutes.
        self.cadre_activite = ttk.Frame(contenu)
        self.barre_activite = ttk.Progressbar(self.cadre_activite, mode="indeterminate",
                                              length=220)
        self.barre_activite.pack(side="left")
        self.var_activite = tk.StringVar(value="")
        ttk.Label(self.cadre_activite, textvariable=self.var_activite).pack(side="left",
                                                                           padx=(10, 0))

        # Taille de texte : agrandir tout, pas seulement les titres — c'est un réglage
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
            problemes = configuration.valider(self.reglages)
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
        """Les sept derniers jours, en une table — plutôt que de fouiller le journal."""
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

    def _montrer_rapport(self, texte: str) -> None:
        lignes = [ligne for ligne in texte.splitlines() if ligne.strip()]
        self._afficher_statut(lignes[-1] if lignes else "")

        fenetre = tk.Toplevel(self.racine)
        fenetre.title(self._texte("panneau.diagnostic"))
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
        """Ouvre la page de soutien dans le navigateur — rien n'est transmis par l'app."""
        webbrowser.open(URL_SOUTIEN)

    def _lignes_about(self) -> list[str]:
        """Le contenu de la fenêtre « À propos ».

        La version vient du paquet, jamais d'une chaîne écrite à la main : celle-ci est restée
        bloquée sur « 1.0.0 » pendant six versions, et la fenêtre annonçait donc autre chose
        que le numéro affiché par le panneau et par le badge des versions.
        """
        verrou = {}
        try:
            import json

            # engine.dossier() sait ou PyInstaller a pose les fichiers : dans le binaire
            # fige, vendor/ vit sous _internal/, et non a cote de l'executable. C'est
            # pourquoi cette fenetre affichait « Engine: ? » alors que le diagnostic, lui,
            # lisait l'empreinte sans peine.
            verrou = json.loads((engine.dossier() / "engine.json").read_text(encoding="utf-8"))
        except Exception:                       # noqa: BLE001 - pas de verrou : pas bloquant
            verrou = {}
        # Une ligne qui annonce « inconnu » est un défaut déguisé : sans verrou lisible, la
        # ligne disparaît plutôt que d'avouer son ignorance.
        lignes = [f"SecDailyBrief {version_actuelle}"]
        if verrou.get("commit"):
            lignes.append(f"{self._texte('about.moteur')}: {verrou['commit']}")
        lignes += [f"{self._texte('about.licence')}: MIT",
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
        # Une remise a zero qui laisse l historique, les articles deja vus et les statistiques
        # n est pas une remise a zero : le programme repartirait en croyant tout connaitre.
        journal = paths.chemin_journal()
        # Le journal tourne : RotatingFileHandler en garde cinq copies, qui survivaient a
        # l effacement. Une remise a zero qui laisse 10 Mo de traces n en est pas une.
        sauvegardes = [journal.with_name(f"{journal.name}.{n}") for n in range(1, 6)]
        # Les gestionnaires tiennent le journal ouvert : sous Windows, un fichier encore
        # ouvert ne se supprime pas. Les fermer est ce qui rend la promesse vraie.
        logging_setup.fermer()
        restants: list[str] = []
        for chemin in (paths.chemin_config(), paths.chemin_secret(),
                       configuration.chemin_perimetre(self.dossier), journal,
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
                       paths.chemin_etat("stats.db"), paths.chemin_etat("alertes_envoyees.json"),
                       paths.chemin_etat("kev_cache.json"),
                       paths.chemin_etat("ssvc_cache.json"),
                       paths.chemin_etat("metasploit_cache.json"),
                       self.dossier / "preview.html", self.dossier / "rapport.html",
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

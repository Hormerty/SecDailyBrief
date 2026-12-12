"""Présentation : tailles, couleurs, bandeau, cartes. Rien qui lise un réglage."""
from __future__ import annotations

import tkinter as tk
import tkinter.font as tkfont
import tkinter.ttk as ttk

from . import paths

TAILLE_MIN = (760, 540)
URL_MOT_DE_PASSE = "https://myaccount.google.com/apppasswords"
URL_SOUTIEN = "https://www.buymeacoffee.com/bsky.scl"
# Page du depot qui explique, canal par canal, quoi coller dans ces champs.
URL_ALERTES = ("https://github.com/Hormerty/SecDailyBrief/blob/main/docs/ALERTES.md")
#: Le « ? » de la cle VulnCheck : la seule cle dont la procedure n'est pas evidente.
URL_CLE_VULNCHECK = "https://github.com/Hormerty/SecDailyBrief#api-keys-all-optional"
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


class ThemeMixin:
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

    def _entete(self, parent, hauteur: int = 62) -> ttk.Frame:
        """Bandeau d'identité, commun au panneau et aux pages de l'assistant.

        Encapsulé dans son propre cadre : la page de la stack gère ses enfants en grid,
        et mêler pack et grid dans un même conteneur fait échouer Tk.
        """
        cadre = ttk.Frame(parent)
        self._bandeau(cadre, hauteur=hauteur)
        return cadre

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

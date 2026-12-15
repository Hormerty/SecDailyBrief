"""« Supprimer toutes mes donnees » doit aussi vider le trousseau du systeme.

Sous Linux, le secret peut vivre dans le trousseau et non dans le fichier : effacer le fichier
laisse alors le mot de passe derriere lui. Ce fichier se collecte partout et ne joue ses tests
que sur Linux, car `plateforme.linux` importe fcntl.
"""
from __future__ import annotations

import sys

import pytest

LINUX_SEULEMENT = pytest.mark.skipif(sys.platform == "win32",
                                     reason="trousseau Secret Service : Linux seulement")


@LINUX_SEULEMENT
def test_oublier_secret_demande_le_retrait_au_trousseau(monkeypatch):
    from secdailybrief.plateforme import linux

    appels = []

    class _Resultat:
        returncode = 0
        stdout = b""
        stderr = b""

    monkeypatch.setattr(linux, "TROUSSEAU_DISPONIBLE", True)
    monkeypatch.setattr(linux, "_secret_tool",
                        lambda *arguments, entree=None: appels.append(arguments) or _Resultat())

    linux.oublier_secret()

    assert appels, "le trousseau doit etre interroge"
    assert appels[0][0] == "clear"
    assert "SecDailyBrief" in appels[0]


@LINUX_SEULEMENT
def test_sans_trousseau_rien_n_est_appele(monkeypatch):
    from secdailybrief.plateforme import linux

    appels = []
    monkeypatch.setattr(linux, "TROUSSEAU_DISPONIBLE", False)
    monkeypatch.setattr(linux, "_secret_tool",
                        lambda *arguments, entree=None: appels.append(arguments))

    linux.oublier_secret()

    assert appels == []


@LINUX_SEULEMENT
def test_un_trousseau_qui_ne_repond_pas_rend_une_erreur_lisible(monkeypatch):
    """`_secret_tool` a un delai : `TimeoutExpired` ne doit pas remonter jusqu'au demarrage.

    Ce n'est pas un `OSError` : sans conversion, la fenetre ne s'ouvrait plus, alors que les
    appelants savent rattraper `OSError` pour proposer de ressaisir le secret.
    """
    import subprocess

    from secdailybrief.plateforme import linux

    def bloque(*arguments, entree=None):
        raise subprocess.TimeoutExpired("secret-tool", 5)

    monkeypatch.setattr(linux, "_secret_tool", bloque)

    with pytest.raises(OSError) as leve:
        linux.dechiffrer(b"secret-service")
    assert "verrouillee" in str(leve.value)


class _Reponse:
    def __init__(self, code: int, sortie: bytes = b"", erreur: bytes = b"") -> None:
        self.returncode = code
        self.stdout = sortie
        self.stderr = erreur


@LINUX_SEULEMENT
def test_un_clear_en_echec_qui_laisse_le_secret_est_signale(monkeypatch):
    """Un code non nul peut cacher un refus : un `lookup` doit trancher, et lever si le secret reste."""
    from secdailybrief.plateforme import linux

    def faux(*arguments, entree=None):
        if arguments[0] == "clear":
            return _Reponse(1)
        return _Reponse(0, b"mon-mot-de-passe")

    monkeypatch.setattr(linux, "TROUSSEAU_DISPONIBLE", True)
    monkeypatch.setattr(linux, "_secret_tool", faux)

    with pytest.raises(OSError) as leve:
        linux.oublier_secret()
    assert "pas pu etre retire" in str(leve.value)


@LINUX_SEULEMENT
def test_un_clear_en_echec_sans_entree_restante_ne_leve_pas(monkeypatch):
    """L'absence d'entree rend le meme code qu'un refus : elle ne doit pas alerter l'utilisateur."""
    from secdailybrief.plateforme import linux

    def faux(*arguments, entree=None):
        if arguments[0] == "clear":
            return _Reponse(1)
        return _Reponse(1, b"")

    monkeypatch.setattr(linux, "TROUSSEAU_DISPONIBLE", True)
    monkeypatch.setattr(linux, "_secret_tool", faux)

    linux.oublier_secret()      # ne leve pas


@LINUX_SEULEMENT
def test_un_lookup_qui_echoue_en_s_expliquant_ne_conclut_pas(monkeypatch):
    """Un `lookup` qui rend une erreur (D-Bus absent) ne dit pas « plus d'entree » : on le dit.

    Sans cela, un trousseau qui refuse de repondre passait pour vide, et le mot de passe
    restait en place sans que « supprimer mes donnees » en souffle mot.
    """
    from secdailybrief.plateforme import linux

    def faux(*arguments, entree=None):
        if arguments[0] == "clear":
            return _Reponse(1)
        return _Reponse(1, b"", b"secret-tool: Cannot autolaunch D-Bus without X11 $DISPLAY")

    monkeypatch.setattr(linux, "TROUSSEAU_DISPONIBLE", True)
    monkeypatch.setattr(linux, "_secret_tool", faux)

    with pytest.raises(OSError) as leve:
        linux.oublier_secret()
    assert "etat inconnu" in str(leve.value)


@LINUX_SEULEMENT
def test_un_clear_qui_ne_repond_pas_est_signale(monkeypatch):
    """Un `clear` qui echoue sans reponse est un trousseau injoignable : on le dit."""
    import subprocess

    from secdailybrief.plateforme import linux

    def bloque(*arguments, entree=None):
        if arguments[0] == "clear":
            raise subprocess.TimeoutExpired("secret-tool", 5)
        return _Reponse(1, b"")

    monkeypatch.setattr(linux, "TROUSSEAU_DISPONIBLE", True)
    monkeypatch.setattr(linux, "_secret_tool", bloque)

    with pytest.raises(OSError) as leve:
        linux.oublier_secret()
    assert "injoignable" in str(leve.value)

def test_le_secret_est_chiffre_dans_le_verrou(tmp_path, monkeypatch):
    """`proteger` peut écrire dans le trousseau : il doit être dans le verrou fichier.

    Avant, deux écrivains pouvaient entrelacer le trousseau et le marqueur, et un échec
    après `store` laissait le trousseau changé alors que le fichier ne l'était pas.
    """
    import contextlib

    from secdailybrief import secrets

    ordre = []

    @contextlib.contextmanager
    def verrou(chemin):
        ordre.append("verrou")
        yield
        ordre.append("fin")

    def chiffrer(texte):
        ordre.append("proteger")
        return b"secret-service"

    monkeypatch.setattr(secrets.plateforme, "verrou_fichier", verrou)
    monkeypatch.setattr(secrets.plateforme, "chiffrer", chiffrer)

    secrets.enregistrer(tmp_path / "secret.dpapi", "motdepasse")

    assert ordre == ["verrou", "proteger", "fin"]

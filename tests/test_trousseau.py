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

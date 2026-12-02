"""Tests de l'écriture atomique partagée : provisoire, fsync, remplacement, reprise."""
from __future__ import annotations

import sys
import threading
import time

import pytest

from secdailybrief import stockage

windows_only = pytest.mark.skipif(sys.platform != "win32", reason="API Windows")


def test_ecrire_atomique_remplace_le_contenu(tmp_path):
    destination = tmp_path / "etat.json"
    destination.write_text("ancien", encoding="utf-8")

    stockage.ecrire_atomique(destination, "nouveau")

    assert destination.read_text(encoding="utf-8") == "nouveau"


def test_ecrire_atomique_accepte_des_octets(tmp_path):
    destination = tmp_path / "blob.bin"

    stockage.ecrire_atomique(destination, b"\x00\x01binaire")

    assert destination.read_bytes() == b"\x00\x01binaire"


def test_un_echec_laisse_l_ancien_contenu_et_aucun_temporaire(tmp_path, monkeypatch):
    destination = tmp_path / "etat.json"
    destination.write_text("ancien", encoding="utf-8")

    def refuse(*a, **k):
        raise OSError("disque plein")

    monkeypatch.setattr(stockage.os, "replace", refuse)

    with pytest.raises(OSError):
        stockage.ecrire_atomique(destination, "nouveau")

    assert destination.read_text(encoding="utf-8") == "ancien"
    assert list(tmp_path.glob("*.tmp")) == []


def test_un_echec_d_encodage_ne_laisse_pas_de_temporaire(tmp_path):
    """`UnicodeEncodeError` n'est pas un `OSError` : il laissait pourtant le provisoire."""
    destination = tmp_path / "etat.json"

    with pytest.raises(UnicodeEncodeError):
        stockage.ecrire_atomique(destination, "\ud800")

    assert not destination.exists()
    assert list(tmp_path.glob("*.tmp")) == []


def test_une_destination_ouverte_est_reessayee(tmp_path, monkeypatch):
    """Sous Windows, `os.replace` échoue tant que la destination est tenue ouverte ailleurs."""
    destination = tmp_path / "etat.json"
    destination.write_text("ancien", encoding="utf-8")
    vrai, appels = stockage.os.replace, []

    def deux_fois(source, cible):
        appels.append(cible)
        if len(appels) < 3:
            raise PermissionError("destination ouverte")
        return vrai(source, cible)

    monkeypatch.setattr(stockage.os, "replace", deux_fois)

    stockage.ecrire_atomique(destination, "nouveau")

    assert len(appels) == 3
    assert destination.read_text(encoding="utf-8") == "nouveau"


@windows_only
def test_un_lecteur_qui_tient_le_fichier_fait_attendre_l_ecrivain(tmp_path):
    """Le cas réel : le panneau lit, le planificateur écrit. L'écriture attend, puis passe."""
    destination = tmp_path / "etat.json"
    destination.write_text("ancien", encoding="utf-8")
    fini = threading.Event()

    def ecrire():
        stockage.ecrire_atomique(destination, "nouveau")
        fini.set()

    with open(destination, "rb") as lecteur:
        fil = threading.Thread(target=ecrire)
        fil.start()
        time.sleep(0.12)
        assert not fini.is_set(), "l'écriture doit attendre que le lecteur referme"
        assert lecteur.read() == b"ancien"
    fil.join(timeout=10)

    assert fini.is_set()
    assert destination.read_text(encoding="utf-8") == "nouveau"

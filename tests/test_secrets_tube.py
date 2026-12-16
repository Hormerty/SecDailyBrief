"""Les secrets passent par le tube, pas par l'environnement de l'enfant."""
from __future__ import annotations

import contextlib
import io
import json
import logging
import os
import sys

import pytest

from secdailybrief import __main__ as point_entree
from secdailybrief import logging_setup, runner

CONFIG = {
    "email_user": "bot@example.com",
    "recipient_email": "dest@example.com",
    "timezone": "Europe/Brussels",
    "window_hours": 27,
    "alerte_slack": True,
}


@contextlib.contextmanager
def _libre(nom=None):
    yield True


def test_les_secrets_arrivent_par_le_tube_pas_par_l_environnement(tmp_path, monkeypatch):
    faux = tmp_path / "moteur_tube.py"
    faux.write_text(
        "import json, os, sys\n"
        "donnees = json.loads(sys.stdin.buffer.read().decode('utf-8'))\n"
        "assert donnees['EMAIL_PASSWORD'] == 'SENTINELLE-MOTDEPASSE'\n"
        "assert 'WEBHOOKS' in donnees\n"
        "assert 'EMAIL_PASSWORD' not in os.environ\n"
        "assert 'WEBHOOKS' not in os.environ\n"
        "print('INFO tube ok')\n",
        encoding="utf-8")
    monkeypatch.setattr(runner, "commande_moteur",
                        lambda mode="run": [sys.executable, str(faux)])
    monkeypatch.setattr(runner, "reseau_disponible", lambda *a, **k: True)
    monkeypatch.setattr(runner.lock, "instance_unique", _libre)
    journal = logging_setup.journaliser(tmp_path / "journal.log")

    resultat = runner.executer(
        CONFIG, "SENTINELLE-MOTDEPASSE", journal, dossier=tmp_path,
        jetons={"slack_webhook": "https://hooks.slack.com/services/SENTINELLE-JETON"})

    assert resultat.statut == "ok"
    contenu = (tmp_path / "journal.log").read_text(encoding="utf-8")
    assert "tube ok" in contenu
    assert "SENTINELLE-MOTDEPASSE" not in contenu
    assert "SENTINELLE-JETON" not in contenu


def test_le_moteur_reprend_les_secrets_hors_environnement(monkeypatch):
    """S-05 : apres l'import, les secrets quittent l'environnement pour `SECRETS_RECUS`.

    Les constantes du moteur sont lues a l'import : les secrets doivent y etre poses avant.
    Une fois le module charge, ils sont recopies puis effaces, sinon `/proc/<pid>/environ`
    les montre pendant les minutes du run.
    """
    recus: dict[str, str] = {}
    vus: dict[str, dict] = {}

    class FauxModule:
        SECRETS_RECUS = recus

        def main(self):
            vus["env"] = dict(os.environ)
            return 0

    monkeypatch.setattr(point_entree.engine, "module", lambda: FauxModule())
    # B-1 (audit du 14 decembre) : un jeton deja exporte dans le shell ne doit pas
    # transformer le resultat exact en faux negatif.
    for cle in point_entree._CLES_SECRETES:
        monkeypatch.delenv(cle, raising=False)
    monkeypatch.setenv("EMAIL_PASSWORD", "SENTINELLE-MOTDEPASSE")
    monkeypatch.setenv("WEBHOOKS", "SENTINELLE-WEBHOOK")

    assert point_entree.executer_moteur("rapport") == 0

    assert recus == {"EMAIL_PASSWORD": "SENTINELLE-MOTDEPASSE",
                     "WEBHOOKS": "SENTINELLE-WEBHOOK"}
    assert "EMAIL_PASSWORD" not in vus["env"]
    assert "WEBHOOKS" not in vus["env"]


def test_les_secrets_sont_presents_pendant_l_import_et_absents_apres(monkeypatch):
    """S-05 : l'ordre compte - les constantes du moteur lisent l'environnement a l'import."""
    vu: dict[str, str | None] = {}
    recus: dict[str, str] = {}

    class FauxModule:
        SECRETS_RECUS = recus

        def main(self):
            return 0

    def charger():
        vu["pendant_import"] = os.environ.get("EMAIL_PASSWORD")
        return FauxModule()

    monkeypatch.setattr(point_entree.engine, "module", charger)
    monkeypatch.setenv("EMAIL_PASSWORD", "SENTINELLE-MOTDEPASSE")

    assert point_entree.executer_moteur("rapport") == 0

    # Deplace apres l'import : la valeur etait la quand le moteur a lu ses constantes...
    assert vu["pendant_import"] == "SENTINELLE-MOTDEPASSE"
    # ...et elle n'y est plus une fois le module charge.
    assert "EMAIL_PASSWORD" not in os.environ
    assert recus["EMAIL_PASSWORD"] == "SENTINELLE-MOTDEPASSE"


def test_le_point_d_entree_lit_le_stdin(monkeypatch):
    class Faux:
        def __init__(self, donnees):
            self.buffer = io.BytesIO(donnees)

        def isatty(self):
            return False

    monkeypatch.setattr(sys, "stdin", Faux(b'{"NVD_API_KEY":"cle-tube"}'))
    monkeypatch.delenv("NVD_API_KEY", raising=False)

    point_entree._recevoir_secrets()

    assert os.environ["NVD_API_KEY"] == "cle-tube"
    os.environ.pop("NVD_API_KEY", None)


def test_le_point_d_entree_ignore_un_terminal(monkeypatch):
    class Terminal:
        buffer = io.BytesIO(b'{"NVD_API_KEY":"cle-tube"}')

        def isatty(self):
            return True

    monkeypatch.setattr(sys, "stdin", Terminal())
    monkeypatch.delenv("NVD_API_KEY", raising=False)

    point_entree._recevoir_secrets()

    assert "NVD_API_KEY" not in os.environ


def test_le_point_d_entree_n_accepte_que_les_six_cles(monkeypatch):
    """Un tube non fiable ne doit pas pouvoir deplacer CONFIG_FILE ni l'ancre TLS."""

    class Faux:
        def __init__(self, donnees):
            self.buffer = io.BytesIO(donnees)

        def isatty(self):
            return False

    monkeypatch.setattr(sys, "stdin", Faux(
        b'{"CONFIG_FILE":"/tmp/evil.json","SSL_CERT_FILE":"/tmp/evil.pem",'
        b'"NVD_API_KEY":"cle-tube"}'))
    for nom in ("CONFIG_FILE", "SSL_CERT_FILE", "NVD_API_KEY"):
        monkeypatch.delenv(nom, raising=False)

    point_entree._recevoir_secrets()

    assert os.environ["NVD_API_KEY"] == "cle-tube"
    assert "CONFIG_FILE" not in os.environ
    assert "SSL_CERT_FILE" not in os.environ
    os.environ.pop("NVD_API_KEY", None)


def test_le_point_d_entree_ignore_un_json_invalide(monkeypatch):
    class Faux:
        def __init__(self, donnees):
            self.buffer = io.BytesIO(donnees)

        def isatty(self):
            return False

    monkeypatch.setattr(sys, "stdin", Faux(b"pas du json"))
    monkeypatch.delenv("NVD_API_KEY", raising=False)

    point_entree._recevoir_secrets()

    assert "NVD_API_KEY" not in os.environ


def test_le_binaire_fenetre_lit_le_descripteur_zero_quand_stdin_est_none(monkeypatch):
    """`--windowed` : `sys.stdin` vaut None alors que le descripteur 0 porte le tube.

    La branche existait sans test : la revue de 1.8.28 ne l'avait vue qu'a la main. Un binaire
    fenetre n'a pas de `sys.stdin`, mais le parent a bien ecrit le JSON sur le tube.
    """
    monkeypatch.setattr(sys, "stdin", None)
    monkeypatch.setattr(os, "isatty", lambda fd: False)

    def ouvrir(fd, mode="rb", closefd=True):
        assert (fd, mode, closefd) == (0, "rb", False), "le tube est le descripteur 0, non ferme"
        return io.BytesIO(b'{"NVD_API_KEY":"cle-fd0"}')

    monkeypatch.setattr(os, "fdopen", ouvrir)
    monkeypatch.delenv("NVD_API_KEY", raising=False)

    point_entree._recevoir_secrets()

    assert os.environ["NVD_API_KEY"] == "cle-fd0"
    os.environ.pop("NVD_API_KEY", None)


def test_un_descripteur_zero_terminal_n_est_pas_lu(monkeypatch):
    """Sans tube, lire le descripteur 0 bloquerait : c'est `isatty(0)` qui ferme la porte."""
    monkeypatch.setattr(sys, "stdin", None)
    monkeypatch.setattr(os, "isatty", lambda fd: True)

    def jamais(*arguments, **options):
        raise AssertionError("un descripteur terminal ne doit pas etre ouvert")

    monkeypatch.setattr(os, "fdopen", jamais)

    point_entree._recevoir_secrets()


def test_un_tube_de_plus_de_64_kio_perd_tout_plutot_que_la_moitie(monkeypatch):
    """Le plafond coupe le JSON au-dela de 64 Kio : tronque, il est invalide, rien n'est pose.

    Les six secrets tiennent largement dessous ; le tube n'est pas un canal general. Perdre le
    lot est voulu : appliquer la moitie laisserait `EMAIL_PASSWORD` absent avec un `WEBHOOKS`
    pose, sans que rien ne le signale.
    """
    charge = (b'{"EMAIL_PASSWORD":"mot-de-passe","WEBHOOKS":"'
              + b"x" * (64 * 1024) + b'"}')

    class Faux:
        def __init__(self, donnees):
            self.buffer = io.BytesIO(donnees)

        def isatty(self):
            return False

    monkeypatch.setattr(sys, "stdin", Faux(charge))
    monkeypatch.delenv("EMAIL_PASSWORD", raising=False)

    point_entree._recevoir_secrets()

    assert "EMAIL_PASSWORD" not in os.environ


@pytest.fixture
def environnement_vide(monkeypatch):
    """Retire les six cles avant le test et apres, pour ne pas salir le poste."""
    noms = point_entree._CLES_SECRETES
    for nom in noms:
        monkeypatch.delenv(nom, raising=False)
    yield noms
    for nom in noms:
        os.environ.pop(nom, None)


def _tube(donnees):
    """Faux `sys.stdin` qui porte le tube : pas un terminal, un `buffer` lisible."""
    class Faux:
        def __init__(self):
            self.buffer = io.BytesIO(donnees)

        def isatty(self):
            return False

    return Faux()


def _charge_de_taille(taille, noms):
    """JSON valide de taille exacte, chaque valeur a la borne des valeurs ou en dessous.

    Le remplissage tient dans les valeurs : sans cette contrainte, une charge de 64 Kio
    franchirait aussi la borne des valeurs, et les deux refus se masqueraient l'un l'autre.
    """
    valeurs = {nom: "v" for nom in noms}
    for nom in noms:
        manque = taille - len(json.dumps(valeurs).encode("utf-8"))
        if manque <= 0:
            break
        valeurs[nom] += "x" * min(manque, point_entree.LONGUEUR_MAX_VALEUR - len(valeurs[nom]))
    charge = json.dumps(valeurs).encode("utf-8")
    assert len(charge) == taille, f"{len(charge)} octets, {taille} attendus"
    return charge


def test_une_charge_de_exactement_64_kio_est_acceptee(environnement_vide, monkeypatch):
    """Le plafond est inclusif, et c'est bien 64 Kio : 65 536 octets passent.

    Les deux bornes sont ecrites en clair, volontairement : derivees de `TAILLE_MAX_TUBE`,
    elles suivraient le code et ne prouveraient plus rien. Sans cette borne haute, n'importe
    quel plafond plus petit laissait la suite verte - la revue de 1.8.29 l'a releve.
    """
    charge = _charge_de_taille(64 * 1024, environnement_vide)
    monkeypatch.setattr(sys, "stdin", _tube(charge))

    point_entree._recevoir_secrets()

    attendues = json.loads(charge)
    for nom in environnement_vide:
        assert os.environ[nom] == attendues[nom]


def test_un_octet_de_plus_que_64_kio_perd_le_lot(environnement_vide, monkeypatch):
    """Un octet au-dela du plafond suffit : la charge tronquee est invalide, rien n'est pose.

    La charge est valide entiere et ses valeurs restent a la borne des valeurs ou en dessous :
    le refus ne peut donc venir que du plafond du tube. Sans cette borne basse, un plafond plus
    grand laissait la suite verte.
    """
    charge = _charge_de_taille(64 * 1024 + 1, environnement_vide)
    monkeypatch.setattr(sys, "stdin", _tube(charge))

    point_entree._recevoir_secrets()

    for nom in environnement_vide:
        assert nom not in os.environ


def test_une_valeur_trop_longue_perd_le_lot_entier(environnement_vide, monkeypatch):
    """Une valeur au-dela de la borne ecarte la charge, au lieu d'en poser la moitie.

    La valeur est sur la deuxieme cle, pas sur la premiere : un correctif qui ne verifierait que
    la cle de tete passerait sinon. Trente-deux mille un caracteres depassent notre borne tout
    en restant sous ce que Windows accepterait pour ce nom : c'est la borne du code qui refuse,
    et c'est voulu - elle est sous la plus petite valeur que Windows refuserait, donc l'exception
    du systeme ne peut plus lever au milieu de la boucle.
    """
    trop_longue = "x" * 32_001
    charge = json.dumps({nom: (trop_longue if rang == 1 else "v")
                         for rang, nom in enumerate(environnement_vide)}).encode("utf-8")
    assert len(charge) < point_entree.TAILLE_MAX_TUBE, "le refus doit venir de la valeur"
    monkeypatch.setattr(sys, "stdin", _tube(charge))

    point_entree._recevoir_secrets()

    for nom in environnement_vide:
        assert nom not in os.environ


def test_une_valeur_hors_bmp_compte_double(environnement_vide, monkeypatch):
    """Windows mesure des unites UTF-16 : 16 001 emoji font 32 002 unites, au-dela de la borne.

    Comptee en points de code, la meme valeur passerait la borne du code et serait posee ;
    mesuree comme le systeme la mesure, elle est refusee. Le motif est la borne, pas une
    exception du systeme : trente-deux mille unites plus le nom tiennent sous la limite Windows.
    """
    charge = json.dumps({nom: ("\U0001F600" * 16_001 if rang == 1 else "v")
                         for rang, nom in enumerate(environnement_vide)},
                        ensure_ascii=False).encode("utf-8")
    assert len(charge) < point_entree.TAILLE_MAX_TUBE, "le refus doit venir de la valeur"
    monkeypatch.setattr(sys, "stdin", _tube(charge))

    point_entree._recevoir_secrets()

    for nom in environnement_vide:
        assert nom not in os.environ


def test_une_valeur_avec_octet_nul_perd_le_lot_entier(environnement_vide, monkeypatch):
    """`os.environ[...]` refuse aussi un octet NUL, et levait donc au milieu de la boucle.

    Meme regle que la borne de longueur : le lot est ecarte entierement, jamais laisse a moitie
    pose. Le scenario est celui d'un tube corrompu, pas d'une valeur trop longue.
    """
    charge = json.dumps({nom: ("a\u0000b" if rang == 1 else "v")
                         for rang, nom in enumerate(environnement_vide)}).encode("utf-8")
    monkeypatch.setattr(sys, "stdin", _tube(charge))

    point_entree._recevoir_secrets()

    for nom in environnement_vide:
        assert nom not in os.environ


def test_une_valeur_a_la_borne_est_acceptee(environnement_vide, monkeypatch):
    """La borne est inclusive, et tient compte du nom le plus long : 32 000 unites passent.

    La valeur est posee sur la cle au nom le plus long : Windows compte le nom dans sa limite,
    donc une marge calculee sur `EMAIL_PASSWORD` ne prouverait rien pour `RANSOMWARE_API_KEY`.
    """
    plus_long = max(environnement_vide, key=len)
    valeur = "x" * 32_000
    charge = json.dumps({nom: (valeur if nom == plus_long else "v")
                         for nom in environnement_vide}).encode("utf-8")
    monkeypatch.setattr(sys, "stdin", _tube(charge))

    point_entree._recevoir_secrets()

    assert os.environ[plus_long] == valeur


def test_une_valeur_incodable_perd_le_lot_entier(environnement_vide, monkeypatch):
    """Un surrogate isole n'a pas d'encodage : Windows l'accepte, un environnement POSIX leve.

    La valeur est refusee sur les deux systemes. Acceptee, elle poserait la cle precedente puis
    ferait lever la suivante sous Linux : exactement le lot a moitie pose que la 1.8.30 ferme.
    """
    charge = json.dumps({nom: ("\ud800" if rang == 1 else "v")
                         for rang, nom in enumerate(environnement_vide)}).encode("utf-8")
    monkeypatch.setattr(sys, "stdin", _tube(charge))

    point_entree._recevoir_secrets()

    for nom in environnement_vide:
        assert nom not in os.environ


def test_le_mode_verification_du_tube_rend_un_code(environnement_vide, monkeypatch, capsys):
    """Le binaire fenetre n'a pas d'autre observateur : le code de sortie dit si le tube a ete lu.

    C'est ce que la CI de publication interroge sur l'executable fige, ou `sys.stdin` vaut None.
    Aucune valeur ne sort : la sortie standard et la sortie d'erreur restent vides.
    """
    complete = json.dumps({nom: "v" for nom in environnement_vide}).encode("utf-8")
    partiel = json.dumps({nom: "v" for nom in environnement_vide[1:]}).encode("utf-8")

    monkeypatch.setattr(sys, "stdin", _tube(complete))
    assert point_entree._main(["--verifier-tube"]) == 0

    for nom in environnement_vide:
        os.environ.pop(nom, None)
    monkeypatch.setattr(sys, "stdin", _tube(partiel))
    assert point_entree._main(["--verifier-tube"]) == 3

    sortie = capsys.readouterr()
    assert (sortie.out, sortie.err) == ("", "")


def test_la_charge_reelle_des_six_secrets_tient_sous_le_plafond(monkeypatch):
    """Le parent envoie six cles, quelques centaines d'octets : le cas courant, pas la bombe.

    Les noms viennent de la liste du point d'entree : les recopier figerait aussi leur ordre,
    et le cliquet de `relire_tests.py` compte les valeurs recopiees.
    """
    noms = point_entree._CLES_SECRETES
    charge = json.dumps({nom: f"valeur-{rang}" for rang, nom in enumerate(noms)}).encode("utf-8")
    assert len(noms) == 6 and len(charge) < 4096

    class Faux:
        def __init__(self, donnees):
            self.buffer = io.BytesIO(donnees)

        def isatty(self):
            return False

    monkeypatch.setattr(sys, "stdin", Faux(charge))
    for nom in noms:
        monkeypatch.delenv(nom, raising=False)

    point_entree._recevoir_secrets()

    for rang, nom in enumerate(noms):
        assert os.environ[nom] == f"valeur-{rang}"
    for nom in noms:
        os.environ.pop(nom, None)


def test_une_charge_trop_longue_est_ecartee_et_dite(monkeypatch, caplog):
    """m-3 : une charge au-dela du plafond est ecartee en le journalisant, pas en silence."""
    class Faux:
        def __init__(self, donnees):
            self.buffer = io.BytesIO(donnees)

        def isatty(self):
            return False

    charge = b'{"NVD_API_KEY":"' + b"x" * (point_entree.TAILLE_MAX_TUBE + 10) + b'"}'
    monkeypatch.setattr(sys, "stdin", Faux(charge))

    with caplog.at_level(logging.WARNING):
        assert point_entree._recevoir_secrets() == 0

    assert "plus longue" in caplog.text


def test_un_enfant_qui_ne_lit_pas_ne_bloque_pas_le_parent():
    """A15-L1 : au-dela de la capacite du tube, l'ecriture ne doit pas retarder le delai."""
    import subprocess
    import time

    enfant = subprocess.Popen(
        [sys.executable, "-c", "import time; time.sleep(3)"],
        stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        debut = time.monotonic()
        runner._remettre_secrets(enfant, {"WEBHOOKS": "x" * 200_000})
        assert time.monotonic() - debut < 1.0
    finally:
        enfant.kill()
        enfant.wait()

"""Le verrou moteur s'écrit contre un SHA complet et, si fourni, une empreinte revue."""
from __future__ import annotations

import hashlib
import importlib.util
import io
import json
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parent.parent


def _module():
    spec = importlib.util.spec_from_file_location(
        "fetch_engine", RACINE / "tools" / "fetch_engine.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _isole(monkeypatch, tmp_path, ascendance=True):
    fe = _module()
    monkeypatch.setattr(fe, "RACINE", tmp_path)
    monkeypatch.setattr(fe, "VENDOR", tmp_path)
    monkeypatch.setattr(fe, "FICHIER", tmp_path / "veille.py")
    monkeypatch.setattr(fe, "VERROU", tmp_path / "engine.json")
    if ascendance:
        # Les tests qui ne portent pas sur C-1 restent hors ligne : l'ascendance est acquise.
        monkeypatch.setattr(fe, "sur_main", lambda sha: True)
    return fe


def test_un_sha_abrege_est_refuse(monkeypatch, tmp_path):
    fe = _isole(monkeypatch, tmp_path)

    assert fe.main(["--sha", "abc1234"]) == 2
    assert not (tmp_path / "veille.py").exists()


def test_un_sha_complet_est_ecrit_en_minuscules(monkeypatch, tmp_path):
    fe = _isole(monkeypatch, tmp_path)
    monkeypatch.setattr(fe, "telecharger", lambda sha: b"contenu")

    assert fe.main(["--sha", "A" * 40]) == 0
    verrou = json.loads((tmp_path / "engine.json").read_text(encoding="utf-8"))
    assert verrou["commit"] == "a" * 40


def test_une_empreinte_inattendue_n_ecrit_rien(monkeypatch, tmp_path):
    fe = _isole(monkeypatch, tmp_path)
    monkeypatch.setattr(fe, "telecharger", lambda sha: b"contenu")

    assert fe.main(["--sha", "a" * 40, "--expect", "b" * 64]) == 1
    assert not (tmp_path / "veille.py").exists()
    assert not (tmp_path / "engine.json").exists()


def test_une_empreinte_revue_est_acceptee(monkeypatch, tmp_path):
    fe = _isole(monkeypatch, tmp_path)
    monkeypatch.setattr(fe, "telecharger", lambda sha: b"contenu")
    attendu = hashlib.sha256(b"contenu").hexdigest()

    assert fe.main(["--sha", "a" * 40, "--expect", attendu]) == 0
    assert (tmp_path / "veille.py").read_bytes() == b"contenu"


def test_une_empreinte_vide_est_refusee(monkeypatch, tmp_path):
    """`--expect ""` ne doit pas valoir « pas de controle » : c'est le fail-open du shell."""
    fe = _isole(monkeypatch, tmp_path)
    monkeypatch.setattr(fe, "telecharger", lambda sha: b"contenu")

    assert fe.main(["--sha", "a" * 40, "--expect", ""]) == 2
    assert not (tmp_path / "veille.py").exists()


def test_une_empreinte_malformee_est_refusee(monkeypatch, tmp_path):
    fe = _isole(monkeypatch, tmp_path)
    monkeypatch.setattr(fe, "telecharger", lambda sha: b"contenu")

    assert fe.main(["--sha", "a" * 40, "--expect", "pas-un-sha"]) == 2
    assert not (tmp_path / "veille.py").exists()


def test_verify_refuse_une_empreinte(monkeypatch, tmp_path):
    """`--verify --expect` est une contradiction : la vérification n'écrit rien."""
    fe = _isole(monkeypatch, tmp_path)

    with pytest.raises(SystemExit) as sortie:
        fe.main(["--verify", "--expect", ""])

    assert sortie.value.code == 2


def _faux_urlopen(monkeypatch, fe, octets, statut="behind"):
    """`urlopen` factice : le contenu du commit d'un cote, le statut `compare` de l'autre."""
    appels = []

    class Reponse(io.BytesIO):
        def __enter__(self):
            return self

        def __exit__(self, *arguments):
            return False

    def urlopen(requete, timeout=0):
        appels.append(requete)
        if "/compare/" in requete.full_url:
            return Reponse(json.dumps({"status": statut}).encode("utf-8"))
        return Reponse(octets)

    monkeypatch.setattr(fe.urllib.request, "urlopen", urlopen)
    return appels


def _verrou_moteur(tmp_path, octets, sha="80830d87f26b0332d072fac565c1c4c46ac53b9c"):
    (tmp_path / "veille.py").write_bytes(octets)
    (tmp_path / "engine.json").write_text(json.dumps({
        "commit": sha, "octets": len(octets),
        "sha256": hashlib.sha256(octets).hexdigest()}), encoding="utf-8")


def test_reseau_refuse_un_commit_hors_de_main(monkeypatch, tmp_path):
    """C-1 : une tete de PR ou de fork n'est pas un ancetre de main, meme si raw la sert."""
    fe = _isole(monkeypatch, tmp_path, ascendance=False)
    octets = b"print('moteur')\n"
    _verrou_moteur(tmp_path, octets)
    _faux_urlopen(monkeypatch, fe, octets, statut="diverged")

    assert fe.verifier(avec_reseau=True) == 1


def test_reseau_accepte_un_commit_ancetre_de_main(monkeypatch, tmp_path):
    fe = _isole(monkeypatch, tmp_path, ascendance=False)
    octets = b"print('moteur')\n"
    _verrou_moteur(tmp_path, octets)
    _faux_urlopen(monkeypatch, fe, octets, statut="behind")

    assert fe.verifier(avec_reseau=True) == 0


def test_reseau_accepte_la_tete_de_main(monkeypatch, tmp_path):
    """`identical` : le commit epingle est exactement main, le cas nominal de la release."""
    fe = _isole(monkeypatch, tmp_path, ascendance=False)
    octets = b"print('moteur')\n"
    _verrou_moteur(tmp_path, octets)
    _faux_urlopen(monkeypatch, fe, octets, statut="identical")

    assert fe.verifier(avec_reseau=True) == 0


def test_une_api_muette_fait_echouer_le_controle(monkeypatch, tmp_path):
    """Sans reponse de l'API, l'ascendance n'est pas prouvee : on echoue, on ne suppose pas."""
    fe = _isole(monkeypatch, tmp_path, ascendance=False)
    octets = b"print('moteur')\n"
    _verrou_moteur(tmp_path, octets)

    def urlopen(requete, timeout=0):
        if "/compare/" in requete.full_url:
            raise OSError("API injoignable")
        return io.BytesIO(octets)

    monkeypatch.setattr(fe.urllib.request, "urlopen", urlopen)

    assert fe.verifier(avec_reseau=True) == 1


def test_une_reponse_200_non_json_fait_echouer_le_controle(monkeypatch, tmp_path):
    """Un portail captif ou un proxy repond 200 en HTML : l'ascendance n'est pas prouvee."""
    fe = _isole(monkeypatch, tmp_path, ascendance=False)
    octets = b"print('moteur')\n"
    _verrou_moteur(tmp_path, octets)

    class Reponse(io.BytesIO):
        def __enter__(self):
            return self

        def __exit__(self, *arguments):
            return False

    def urlopen(requete, timeout=0):
        if "/compare/" in requete.full_url:
            return Reponse(b"<html>proxy</html>")
        return Reponse(octets)

    monkeypatch.setattr(fe.urllib.request, "urlopen", urlopen)

    assert fe.verifier(avec_reseau=True) == 1
    assert fe.main(["--sha", "c33e1e58080830b285ed4a9b898ec280113d19f2"]) == 1


def test_reseau_refuse_une_tete_au_dessus_de_main(monkeypatch, tmp_path):
    """`ahead` : une branche au-dessus de main n'est pas un ancetre, meme si elle en descend."""
    fe = _isole(monkeypatch, tmp_path, ascendance=False)
    octets = b"print('moteur')\n"
    _verrou_moteur(tmp_path, octets)
    _faux_urlopen(monkeypatch, fe, octets, statut="ahead")

    assert fe.verifier(avec_reseau=True) == 1


def test_sha_refuse_un_commit_hors_de_main(monkeypatch, tmp_path):
    fe = _isole(monkeypatch, tmp_path, ascendance=False)
    octets = b"print('moteur')\n"
    _faux_urlopen(monkeypatch, fe, octets, statut="diverged")

    assert fe.main(["--sha", "80830d87f26b0332d072fac565c1c4c46ac53b9c"]) == 1
    assert not (tmp_path / "veille.py").exists()


def test_le_jeton_github_est_envoye_quand_il_existe(monkeypatch, tmp_path):
    fe = _isole(monkeypatch, tmp_path, ascendance=False)
    monkeypatch.setenv("GITHUB_TOKEN", "jeton-de-test")
    appels = _faux_urlopen(monkeypatch, fe, b"print('moteur')\n")

    assert fe.sur_main("80830d87f26b0332d072fac565c1c4c46ac53b9c") is True
    entetes = {cle.lower(): valeur for cle, valeur in appels[0].headers.items()}
    assert entetes.get("authorization") == "Bearer jeton-de-test"

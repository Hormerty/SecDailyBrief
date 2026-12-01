"""Tests des corrections d'audit : entrees abimees, messages et validation."""
from __future__ import annotations

from secdailybrief import config, historique, i18n, secrets


def test_un_historique_non_utf8_est_ignore(tmp_path, monkeypatch):
    """Un fichier abime ne doit pas fermer l'application (UnicodeDecodeError non rattrapee)."""
    monkeypatch.setenv("SECDailyBrief_DATA", str(tmp_path))
    chemin = historique.chemin()
    chemin.parent.mkdir(parents=True, exist_ok=True)
    chemin.write_bytes(b"\xff\xfe\x00historique casse")

    assert historique.charger() == []


def test_un_magasin_de_secrets_qui_n_est_pas_un_objet_donne_un_dictionnaire_vide(tmp_path):
    """Un JSON valide mais non-objet levait AttributeError sur `.items()`."""
    chemin = tmp_path / "secret.dpapi"
    secrets.enregistrer(chemin, "[1, 2]")

    assert secrets.charger_jetons(chemin) == {}


def test_une_valeur_non_chaine_est_un_probleme_pas_une_exception():
    """`"heure": 600` faisait lever `.strip()` dans valider, avant la fenetre."""
    problemes = config.valider({"email_user": 5, "heure": 600, "smtp_security": 3,
                                "window_hours": "27", "timezone": "Europe/Brussels"})

    assert "courriel.expediteur" in problemes
    assert "planif.heure" in problemes
    assert "courriel.securite" in problemes


def test_le_message_de_canal_accepte_http_et_https():
    """Le controle accepte http:// : le message ne doit plus exiger https:// seulement."""
    for langue in ("fr", "en", "de", "nl", "es", "it", "pt"):
        message = i18n.textes(langue)["canaux.url"]
        assert "http(s)://" in message, langue

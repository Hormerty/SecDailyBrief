"""Tests de la configuration de l'application et du périmètre du moteur."""
from __future__ import annotations

import base64

import pytest

from secdailybrief import config, secrets, stockage


def test_defauts_appliques_quand_rien_n_est_enregistre(tmp_path):
    lue = config.charger(tmp_path)
    assert lue["smtp_host"] == "smtp.gmail.com"
    assert lue["timezone"] == config.FUSEAU_PAR_DEFAUT
    assert lue["window_hours"] == 27
    assert lue["heure"] == "06:00"


def test_le_format_du_rapport_accepte_les_quatre_formats(tmp_path):
    for valeur in ("texte", "html", "pdf", "jpg"):
        config.enregistrer(tmp_path, {"email_user": "bot@example.com",
                                      "format_rapport": valeur})
        assert config.charger(tmp_path)["format_rapport"] == valeur

    problemes = config.valider(dict(config.DEFAUTS, email_user="bot@example.com",
                                    format_rapport="docx"))

    assert "courriel.format" in problemes


def test_plusieurs_formats_se_cochent_et_les_anciens_reglages_restent_lisibles(tmp_path):
    choix = ["texte", "html", "pdf", "jpg"]
    config.enregistrer(tmp_path, {"email_user": "bot@example.com", "format_rapport": choix})
    assert config.charger(tmp_path)["format_rapport"] == choix

    assert config.formats_effectifs("texte") == ("texte", "html")
    assert config.formats_effectifs("pdf") == ("pdf",)
    assert config.formats_effectifs(["texte"]) == ("texte",)
    assert config.formats_effectifs(["jpg", "pdf"]) == ("pdf", "jpg")
    for invalide in ([], ["pdf", "pdf"], ["docx"], "docx", 42):
        problemes = config.valider(dict(config.DEFAUTS, email_user="bot@example.com",
                                        format_rapport=invalide))
        assert "courriel.format" in problemes, invalide


def test_aller_retour(tmp_path):
    config.enregistrer(tmp_path, {"email_user": "bot@example.com", "heure": "07:30"})
    lue = config.charger(tmp_path)
    assert lue["email_user"] == "bot@example.com"
    assert lue["heure"] == "07:30"
    assert lue["smtp_security"] == "ssl", "les défauts survivent à un enregistrement partiel"


def test_ecriture_atomique_sans_residu(tmp_path):
    config.enregistrer(tmp_path, {"email_user": "a@b.c"})
    assert not list(tmp_path.glob("*.tmp")), "aucun fichier temporaire ne doit rester"


def test_aucun_secret_dans_les_reglages():
    """Le fichier de configuration reste lisible : les secrets vont ailleurs, chiffrés."""
    assert not any("password" in cle or "token" in cle or "api_key" in cle
                   for cle in config.DEFAUTS)


def test_validation_accepte_une_configuration_complete():
    assert config.valider({"email_user": "bot@example.com", "heure": "06:00",
                           "window_hours": 27, "smtp_security": "ssl",
                           "timezone": "Europe/Brussels"}) == []


def test_validation_signale_les_champs_fautifs():
    problemes = config.valider({"email_user": "pas-une-adresse", "heure": "25:00",
                                "window_hours": 0, "smtp_security": "aucune",
                                "timezone": "Mars/Olympus"})
    assert "courriel.expediteur" in problemes
    assert "planif.heure" in problemes
    assert "planif.fenetre" in problemes
    assert "planif.fuseau" in problemes


def test_validation_refuse_une_fenetre_trop_large():
    assert "planif.fenetre" in config.valider({"email_user": "a@b.c", "heure": "06:00",
                                               "window_hours": 500,
                                               "smtp_security": "ssl",
                                               "timezone": "Europe/Brussels"})


def test_une_cle_nvd_qui_n_est_pas_un_uuid_est_refusee():
    """NVD impose un UUID : une clé tronquée ne se voit qu'au run de 06:00, en dix analyses."""
    assert config.cle_api_invalide("nvd_api_key", "pas-un-uuid") == "cle"


def test_un_jeton_github_qui_n_a_pas_la_forme_est_refuse():
    assert config.cle_api_invalide("github_token", "jeton-github") == "cle"


def test_une_cle_ransomware_tronquee_est_refusee():
    assert config.cle_api_invalide("ransomware_api_key", "abc") == "cle"


def test_les_cles_vides_ou_plausibles_sont_acceptees():
    """Les trois clés sont facultatives : vide n'est pas une faute, et trois formes existent."""
    assert config.cle_api_invalide("nvd_api_key", "") is None
    assert config.cle_api_invalide("nvd_api_key",
                                   "3f1c2a9e-1b2c-4d5e-8f90-1234567890ab") is None
    assert config.cle_api_invalide("github_token", "ghp_" + "a" * 36) is None
    assert config.cle_api_invalide("github_token", "github_pat_" + "a" * 40) is None
    assert config.cle_api_invalide("github_token", "a" * 40) is None
    assert config.cle_api_invalide("ransomware_api_key", "AbC-123_xyz.456~789") is None
    assert config.cle_api_invalide("ransomware_api_key", '"guillemet-colle"') == "cle"
    assert config.cle_api_invalide("vulncheck_api_key", "a" * 74) is None
    assert config.cle_api_invalide("vulncheck_api_key", "deux mots") == "cle"


def test_perimetre_absent_rend_un_dictionnaire_vide(tmp_path):
    assert config.charger_perimetre(tmp_path) == {}


def test_perimetre_filtre_les_sections_inconnues(tmp_path):
    """Le moteur refuse toute section inconnue : on ne lui en écrit jamais."""
    config.enregistrer_perimetre(tmp_path, {
        "stack": {"GitLab": ["gitlab"]},
        "email_user": "ne-doit-pas-sortir",
        "countries": {"DE": None},
    })
    relu = config.charger_perimetre(tmp_path)
    assert set(relu) == {"stack", "countries"}
    assert "email_user" not in relu


def test_jetons_chiffres_et_relus(tmp_path):
    chemin = tmp_path / "secret.dpapi"
    secrets.enregistrer_jetons(chemin, {"smtp_password": "abcd efgh ijkl mnop",
                                        "nvd_api_key": "nvd-123"})
    assert secrets.charger_jetons(chemin) == {"smtp_password": "abcd efgh ijkl mnop",
                                              "nvd_api_key": "nvd-123"}
    assert b"nvd-123" not in chemin.read_bytes()


def test_jetons_absents_rendent_un_dictionnaire_vide(tmp_path):
    assert secrets.charger_jetons(tmp_path / "absent.dpapi") == {}


BASE_VALIDE = {
    "email_user": "bot@example.com",
    "recipient_email": "dest@example.com",
    "heure": "06:00",
    "window_hours": 27,
    "smtp_security": "ssl",
    "timezone": "Europe/Brussels",
}


def test_un_port_smtp_non_numerique_est_signale():
    """`mail.port_effectif` fait `int(...)` : une faute ici ne levait qu'au test d'envoi."""
    assert "courriel.port" in config.valider({**BASE_VALIDE, "smtp_port": "smtp"})


def test_un_port_hors_bornes_est_signale():
    assert "courriel.port" in config.valider({**BASE_VALIDE, "smtp_port": 70000})
    assert "courriel.port" in config.valider({**BASE_VALIDE, "smtp_port": 0})


def test_un_port_valide_ou_absent_passe():
    assert "courriel.port" not in config.valider({**BASE_VALIDE, "smtp_port": "587"})
    assert "courriel.port" not in config.valider(BASE_VALIDE)


def test_un_entier_donne_comme_booleen_ou_flottant_est_signale():
    """`int(True)` vaut 1 et `int(27.5)` vaut 27 : le moteur, lui, retombait sur son defaut."""
    assert "planif.fenetre" in config.valider({**BASE_VALIDE, "window_hours": True})
    assert "planif.fenetre" in config.valider({**BASE_VALIDE, "window_hours": 27.5})
    assert "courriel.port" in config.valider({**BASE_VALIDE, "smtp_port": True})
    assert "courriel.port" in config.valider({**BASE_VALIDE, "smtp_port": 587.5})


def test_un_entier_en_chaine_reste_accepte():
    """Le panneau enregistre les champs en chaines : « 27 » doit rester valide."""
    assert "planif.fenetre" not in config.valider({**BASE_VALIDE, "window_hours": "27"})
    assert "courriel.port" not in config.valider({**BASE_VALIDE, "smtp_port": "465"})


# --- Un seul schéma pour les défauts, les règles et leurs messages ----------------------


def test_le_schema_declare_chaque_defaut_une_fois():
    """`DEFAUTS` se dérive de `CHAMPS` : deux listes tenues à la main finissaient par diverger."""
    cles = [champ.cle for champ in config.CHAMPS]

    assert len(cles) == len(set(cles)), "une cle est declaree deux fois"
    assert set(config.DEFAUTS) == set(cles)


def test_chaque_controle_porte_un_message_traduit():
    """Un contrôle sans message afficherait `None` dans la boîte « réglages invalides »."""
    from secdailybrief import i18n

    textes = i18n.textes("fr")
    for champ in config.CHAMPS:
        if champ.controle is None:
            continue
        assert champ.message, f"{champ.cle} : controle sans message"
        assert champ.message in textes, f"{champ.cle} : message inconnu {champ.message!r}"


def test_valider_nomme_les_problemes_dans_l_ordre_de_l_ecran():
    """L'ordre des messages est celui du schéma, donc celui de l'écran."""
    problemes = config.valider({
        "email_user": "pas-une-adresse",
        "recipient_email": "pas-une-adresse",
        "heure": "25:00",
        "window_hours": 0,
        "smtp_security": "aucun",
        "smtp_port": 70000,
        "timezone": "Mars/Olympus",
    })

    assert problemes == ["courriel.expediteur", "courriel.destinataire", "planif.heure",
                         "planif.fenetre", "courriel.securite", "courriel.port",
                         "planif.fuseau"]


def test_un_echec_d_ecriture_laisse_le_secret_precedent(tmp_path, monkeypatch):
    """Le fichier porte tous les secrets : le tronquer en place en perdait plusieurs d'un coup."""
    chemin = tmp_path / "secret.dpapi"
    secrets.enregistrer_jetons(chemin, {"smtp_password": "ancien", "github_token": "ghp_x"})

    def refuse(*a, **k):
        raise OSError("disque plein")

    monkeypatch.setattr(stockage.os, "replace", refuse)

    with pytest.raises(OSError):
        secrets.enregistrer_jetons(chemin, {"smtp_password": "nouveau"})

    assert secrets.charger_jetons(chemin)["smtp_password"] == "ancien"
    assert not list(tmp_path.glob("*.tmp")), "aucun provisoire ne doit rester"


def test_un_echec_d_ecriture_restaure_le_trousseau(tmp_path, monkeypatch):
    """A15-M2 : `proteger` a deja change le coffre ; un os.replace en echec doit le remettre."""
    from secdailybrief import plateforme

    coffre = {}

    def chiffrer(texte):
        coffre["valeur"] = texte
        return b"secret-service"

    def dechiffrer(chiffre):
        if chiffre == b"secret-service":
            return coffre["valeur"]
        return chiffre.decode("utf-8")

    monkeypatch.setattr(plateforme, "chiffrer", chiffrer)
    monkeypatch.setattr(plateforme, "dechiffrer", dechiffrer)
    chemin = tmp_path / "secret.dpapi"
    ancien = {"smtp_password": "ancien", "github_token": "ghp_x"}
    secrets.enregistrer_jetons(chemin, ancien)

    def refuse(*a, **k):
        raise OSError("disque plein")

    monkeypatch.setattr(stockage.os, "replace", refuse)
    with pytest.raises(OSError):
        secrets.enregistrer_jetons(chemin, {"smtp_password": "nouveau"})

    assert base64.b64decode(chemin.read_bytes()) == b"secret-service"
    assert secrets.charger_jetons(chemin) == ancien


def test_un_fichier_json_qui_n_est_pas_un_objet_est_refuse(tmp_path):
    """`[]`, `null`, `"x"` doivent lever ValueError, pas TypeError ou AttributeError.

    L'appelant ne rattrape que ValueError : c'est ce qui permet a `reglages_initiaux` de repartir
    des defauts au lieu de ne pas ouvrir la fenetre.
    """
    import pytest

    for forme in ("[]", "null", '"x"', "[1, 2]"):
        (tmp_path / "config.json").write_text(forme, encoding="utf-8")
        with pytest.raises(ValueError):
            config.charger(tmp_path)
        (tmp_path / "perimetre.json").write_text(forme, encoding="utf-8")
        with pytest.raises(ValueError):
            config.charger_perimetre(tmp_path)


def test_un_fichier_illisible_est_refuse_en_value_error(tmp_path):
    """Un dossier a la place du fichier : OSError converti, donc rattrape par l'appelant."""
    import pytest

    (tmp_path / "config.json").mkdir()
    with pytest.raises(ValueError):
        config.charger(tmp_path)


def test_une_adresse_collee_a_une_autre_est_refusee():
    """`match` n'ancrait qu'au debut : deux adresses separees par une virgule passaient."""
    for valeur in ("a@b.co, other@c.de", "a@b.co bcc:x", "a@b.co\nBcc: x@y.zz"):
        problemes = config.valider({**BASE_VALIDE, "email_user": valeur})
        assert "courriel.expediteur" in problemes, valeur


def test_une_adresse_entouree_d_espaces_reste_acceptee():
    assert "courriel.expediteur" not in config.valider(
        {**BASE_VALIDE, "email_user": "  bot@example.com\n"})


def test_une_adresse_avec_un_octet_nul_est_refusee():
    """S-21 : le NUL traverse le motif, puis fait lever `Popen` hors de tout message."""
    problemes = config.valider({**BASE_VALIDE, "email_user": "bot\x00@example.com"})

    assert "courriel.expediteur" in problemes


def test_un_webhook_http_est_signale_sans_afficher_son_url():
    assert config.webhook_non_chiffre('http://mattermost.interne/hooks/abc')
    assert not config.webhook_non_chiffre('https://hooks.slack.com/services/x')
    assert not config.webhook_non_chiffre('')
    assert not config.webhook_non_chiffre('http://[::1')


def test_un_serveur_smtp_invalide_est_refuse():
    """S-09 : l'hote vers lequel part le mot de passe SMTP est controle, comme un webhook."""
    problemes = config.valider({"smtp_host": "evil example"})

    assert "courriel.serveur" in problemes


def test_un_webhook_http_est_refuse_par_defaut(monkeypatch):
    """Audit externe 2 : l'URL d'un webhook est le secret, le http la transmet en clair."""
    monkeypatch.delenv("WEBHOOKS_HTTP", raising=False)

    assert not config._webhook_utilisable("http://mattermost.interne/hooks/abc")
    assert config._webhook_utilisable("https://hooks.slack.com/services/T000/B000/XXXX")
    assert config.canaux_invalides(
        {"slack": True}, {"slack": "http://mattermost.interne/hooks/abc"}) == ("slack", "non_chiffre")


def test_un_webhook_http_passe_avec_l_exception(monkeypatch):
    monkeypatch.setenv("WEBHOOKS_HTTP", "1")

    assert config._webhook_utilisable("http://mattermost.interne/hooks/abc")
    assert config.canaux_invalides(
        {"slack": True}, {"slack": "http://mattermost.interne/hooks/abc"}) is None

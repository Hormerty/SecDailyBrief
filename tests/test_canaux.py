import pytest

# --- Validation des canaux d'alerte -------------------------------------------------------

@pytest.fixture(autouse=True)
def _webhooks_http(monkeypatch):
    """Ces tests eprouvent la forme de l'hote : le https est teste ailleurs."""
    monkeypatch.setenv("WEBHOOKS_HTTP", "1")


def test_un_canal_actif_sans_adresse_est_refuse():
    from secdailybrief import config

    assert config.canaux_invalides({"slack": True}, {"slack": ""}) == ("slack", "vide")
    assert config.canaux_invalides({"telegram": True}, {"telegram": "  "}) == ("telegram", "vide")


def test_une_adresse_sans_https_est_refusee():
    from secdailybrief import config

    assert config.canaux_invalides({"slack": True},
                                   {"slack": "hooks.slack.com/services/x"}) == ("slack", "url")
    # Une adresse en http reste acceptee : un webhook auto-heberge peut l'exiger.
    assert config.canaux_invalides({"discord": True},
                                   {"discord": "http://discord.com/api/webhooks/1"}) is None


def test_un_jeton_telegram_improbable_est_refuse():
    from secdailybrief import config

    assert config.canaux_invalides({"telegram": True},
                                   {"telegram": "abc"}) == ("telegram", "jeton")
    jeton = "123456789:ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghi"
    assert config.canaux_invalides({"telegram": True},
                                   {"telegram": jeton, "telegram_chat": "-1001234567890"}) is None


def test_un_canal_inactif_n_est_pas_valide():
    """Une adresse vide dans un canal éteint n'est pas une faute."""
    from secdailybrief import config

    assert config.canaux_invalides({"slack": False}, {"slack": ""}) is None
    assert config.canaux_invalides({}, {}) is None


def test_une_adresse_invalide_dans_un_canal_eteint_ne_bloque_pas():
    """Décocher un canal doit suffire à passer : le champ resté dans la case ne compte plus."""
    from secdailybrief import config

    assert config.canaux_invalides(
        {"slack": False, "discord": True},
        {"slack": "pas-une-url", "discord": "https://discord.com/api/webhooks/1/x"}) is None
    assert config.canaux_invalides(
        {"slack": False, "discord": False}, {"slack": "pas-une-url"}) is None


def test_le_canal_fautif_est_nomme_par_la_fonction():
    """Le message affiché ne doit pas deviner le canal à partir des cases à cocher."""
    from secdailybrief import config

    assert config.canaux_invalides(
        {"slack": True, "discord": True},
        {"slack": "pas-une-url", "discord": "https://discord.com/api/webhooks/1/x"}) == \
        ("slack", "url")
    assert config.canaux_invalides(
        {"slack": False, "discord": True},
        {"slack": "https://hooks.slack.com/x", "discord": "pas-une-url"}) == ("discord", "url")


def test_un_identifiant_de_conversation_vide_est_refuse():
    """Le canal etait coche, muet, et rien ne le disait : runner exige les deux valeurs."""
    from secdailybrief import config

    jeton = "123456789:ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghi"
    assert config.canaux_invalides({"telegram": True},
                                   {"telegram": jeton, "telegram_chat": "  "}) == \
        ("telegram", "vide")


def test_un_identifiant_de_conversation_mal_forme_est_refuse():
    from secdailybrief import config

    jeton = "123456789:ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghi"
    assert config.canaux_invalides({"telegram": True},
                                   {"telegram": jeton, "telegram_chat": "mon groupe"}) == \
        ("telegram", "chat")


def test_les_formes_valides_d_identifiant_sont_acceptees():
    from secdailybrief import config

    jeton = "123456789:ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghi"
    for chat in ("-1001234567890", "123456789", "@moncanal"):
        assert config.canaux_invalides({"telegram": True},
                                       {"telegram": jeton, "telegram_chat": chat}) is None


def test_journaliser_deux_fois_le_meme_fichier_ne_ferme_rien(tmp_path):
    """L'appel vient du panneau et des fils de travail : rouvrir fermait leurs gestionnaires."""
    from secdailybrief import logging_setup

    chemin = tmp_path / "journal.log"
    premier = logging_setup.journaliser(chemin)
    premier.info("premiere ligne")
    second = logging_setup.journaliser(chemin)
    second.info("seconde ligne")

    gestionnaires = [g for g in second.handlers
                     if hasattr(g, "baseFilename") and str(chemin) in g.baseFilename]
    assert len(gestionnaires) == 1
    contenu = chemin.read_text(encoding="utf-8")
    assert "premiere ligne" in contenu
    assert "seconde ligne" in contenu


def test_une_adresse_sans_hote_est_refusee():
    """`startswith` acceptait `http://:8080` : un webhook qui ne peut rien livrer."""
    from secdailybrief import config

    assert config.canaux_invalides({"slack": True}, {"slack": "http://:8080"}) == ("slack", "url")
    assert config.canaux_invalides({"discord": True},
                                   {"discord": "http://host:bad"}) == ("discord", "url")
    assert config.canaux_invalides({"slack": True}, {"slack": "http://."}) == ("slack", "url")
    assert config.canaux_invalides({"slack": True},
                                   {"slack": "https://exemple.example/hook"}) is None


def test_un_hote_invalide_est_refuse():
    """Un hote n'est pas une chaine qui contient une lettre : espace, label vide, `%`."""
    from secdailybrief import config

    for adresse in ("http://ho st:8080", "http://-host:8080", "http://host..:8080",
                    "http://host%20:8080", "http://host:", "http://_:8080",
                    "http://host_:8080", "http://[fe80::1%25eth0]:8080"):
        assert config.canaux_invalides({"slack": True}, {"slack": adresse}) == ("slack", "url"), \
            adresse
    assert config.canaux_invalides({"slack": True},
                                   {"slack": "http://[2001:db8::1]:8080/x"}) is None


def test_un_hote_trop_long_est_refuse():
    """Un nom DNS fait au plus 253 octets ; cinq labels de 63 en font 319."""
    from secdailybrief import config

    trop_long = ".".join(["a" * 63] * 5)
    assert config.canaux_invalides({"slack": True},
                                   {"slack": f"http://{trop_long}:8080"}) == ("slack", "url")
    a_la_limite = ".".join(["a" * 63] * 3 + ["a" * 61])
    assert config.canaux_invalides({"slack": True},
                                   {"slack": f"http://{a_la_limite}:8080"}) is None


def test_un_hote_unicode_est_refuse_le_punycode_passe():
    """Un hote IDN en Unicode est refuse ; le punycode est la forme acceptee (docs/TESTS.md)."""
    from secdailybrief import config

    assert config.canaux_invalides({"slack": True},
                                   {"slack": "http://hé.example:8080"}) == ("slack", "url")
    assert config.canaux_invalides({"slack": True},
                                   {"slack": "http://xn--xample-9ua.example:8080"}) is None

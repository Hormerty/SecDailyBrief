"""Tests des textes : aucune langue ne doit être proposée avec des trous."""
from __future__ import annotations

from secdailybrief import i18n


def test_toutes_les_langues_ont_les_memes_cles():
    reference = set(i18n.TEXTES["en"])
    for code, dictionnaire in i18n.TEXTES.items():
        manquantes = reference - set(dictionnaire)
        assert not manquantes, f"{code} : clés manquantes {sorted(manquantes)}"


def test_langues_proposees_triees_et_completes():
    assert i18n.langues_proposees() == sorted(i18n.TEXTES)
    assert "fr" in i18n.langues_proposees() and "en" in i18n.langues_proposees()


def test_langue_inconnue_retombe_sur_l_anglais():
    # Code volontairement impossible : « pt » puis « hi » ont été ajoutés, et ce test a
    # échoué deux fois parce qu'il prenait une vraie langue pour une langue absente.
    assert i18n.apparier_langue_systeme("xx-XX") == "en"
    assert i18n.apparier_langue_systeme("qq-QQ") == "en"
    assert i18n.apparier_langue_systeme(None) == "en"


def test_langue_systeme_appariee():
    assert i18n.apparier_langue_systeme("fr-BE") == "fr"
    assert i18n.apparier_langue_systeme("en-US") == "en"
    assert i18n.apparier_langue_systeme("de-DE") == "de"
    assert i18n.apparier_langue_systeme("es-MX") == "es"
    assert i18n.apparier_langue_systeme("it-CH") == "it"


def test_cle_manquante_completee_par_l_anglais():
    partiel = dict(i18n.TEXTES["fr"])
    textes = i18n.textes("fr")
    assert textes["wizard.suivant"] == partiel["wizard.suivant"]
    assert set(textes) >= set(i18n.TEXTES["en"])


def test_mention_legale_jamais_traduite():
    for code in i18n.langues_proposees():
        assert i18n.textes(code)["app.pied"] == "Developed by Hormerty · © 2026"


def test_le_libelle_des_domaines_dit_qu_ils_sont_cites_par_le_moteur():
    """L'écran liste des domaines dont certains ne sont jamais contactés : « cités » est exact."""
    attendus = {
        "fr": "cités par le moteur",
        "en": "cited by the engine",
        "nl": "door de motor genoemde",
        "de": "vom motor genannte",
        "es": "citados por el motor",
        "it": "citati dal motore",
        "pt": "citados pelo motor",
        "hi": "इंजन द्वारा",
        "zh": "引擎",
    }
    for code, extrait in attendus.items():
        libelle = i18n.textes(code)["consent.domaines"]
        assert extrait in libelle.lower(), (code, libelle)
        assert "contact" not in libelle.lower(), (code, libelle)

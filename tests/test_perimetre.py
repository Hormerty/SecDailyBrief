"""Validation stricte du fichier de périmètre : nommer la faute, pas la subir au run."""
from __future__ import annotations

from secdailybrief import config


def test_un_perimetre_valide_ne_produit_aucun_probleme():
    valide = {
        "countries": {"BE": {"name": "Belgium", "flag": "🇧🇪", "keywords": ["belgium"],
                             "links": [["CERT", "https://www.cert.be/"]]}},
        "stack": {"Box": ["box drive", "box cloud"]},
        "targets": ["microsoft exchange", "apache struts"],
    }

    assert config.valider_perimetre(valide) == []


def test_un_commentaire_est_refuse_comme_par_le_moteur():
    """Le moteur refuse toute section hors countries, stack et targets (A15-M3)."""
    problemes = config.valider_perimetre({"_commentaire": "note", "stack": {}})

    assert any("_commentaire" in probleme for probleme in problemes)


def test_une_fiche_pays_sans_liens_est_signalee():
    """`veille.valider_configuration` exige flag, name, links et keywords."""
    problemes = config.valider_perimetre(
        {"countries": {"BE": {"name": "Belgium", "flag": "BE", "keywords": []}}})

    assert any("countries.BE" in probleme and "links" in probleme for probleme in problemes)


def test_des_mots_cles_de_pays_vides_sont_signales():
    problemes = config.valider_perimetre({"countries": {"BE": {
        "flag": "BE", "name": "Belgium", "keywords": [],
        "links": [["CERT", "https://www.cert.be/"]]}}})

    assert any("countries.BE.keywords" in probleme for probleme in problemes)


def test_un_lien_pays_en_http_est_signale():
    problemes = config.valider_perimetre({"countries": {"FR": {
        "flag": "FR", "name": "France", "keywords": ["france"],
        "links": [["ANSSI", "http://www.cert.ssi.gouv.fr/"]]}}})

    assert any("countries.FR.links[0]" in probleme for probleme in problemes)


def test_une_section_inconnue_est_signalee():
    problemes = config.valider_perimetre({"stack": {}, "produits": ["box"]})

    assert any("produits" in probleme for probleme in problemes)


def test_une_stack_en_liste_est_signalee():
    problemes = config.valider_perimetre({"stack": ["box drive"]})

    assert any("stack" in probleme and "objet attendu" in probleme for probleme in problemes)


def test_une_stack_sans_mots_cles_est_signalee():
    problemes = config.valider_perimetre({"stack": {"Box": []}})

    assert any("stack.Box" in probleme for probleme in problemes)


def test_des_cibles_non_textuelles_sont_signalees():
    problemes = config.valider_perimetre({"targets": ["ok", 42]})

    assert len(problemes) == 1
    assert "targets[1]" in problemes[0]


def test_un_fichier_qui_n_est_pas_un_objet_est_refuse():
    assert config.valider_perimetre(["box"]) == ["le fichier doit contenir un objet JSON"]


def test_le_fichier_de_l_utilisateur_reel_passe_la_validation(tmp_path):
    """Le périmètre écrit par l'application doit évidemment être valide."""
    perimetre = {"countries": {}, "stack": {"Box": ["box drive"]}, "targets": ["struts"]}
    config.enregistrer_perimetre(tmp_path, perimetre)

    assert config.valider_perimetre(config.charger_perimetre(tmp_path)) == []


def test_un_produit_null_est_accepte():
    """Le moteur utilise null pour supprimer un produit : l'application doit le tolerer."""
    assert config.valider_perimetre({"stack": {"Belden": None}}) == []


def test_des_cibles_vides_sont_refusees():
    """Le moteur refuse une liste vide (`_liste_textes`) : l'application doit le dire avant."""
    assert config.valider_perimetre({"targets": []}) == ["targets : liste non vide attendue"]


def test_une_section_presente_et_null_est_refusee():
    """Le moteur refuse `countries: null` a l'import ; l'application doit le dire avant le run.

    `get` ne separait pas « section absente » (le moteur prend son defaut) de « section
    presente et nulle » (il la refuse) : les trois passaient pour saines ici.
    """
    for section in ("countries", "stack", "targets"):
        problemes = config.valider_perimetre({section: None})
        assert problemes, section
        assert any(section in probleme for probleme in problemes), section


def test_une_section_absente_reste_acceptee():
    """Absente, c'est le defaut du moteur ; c'est une valeur nulle qu'il refuse."""
    assert config.valider_perimetre({}) == []

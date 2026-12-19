"""Catalogue local de suggestions de mots-clés pour la stack."""
import pytest

from secdailybrief import engine, suggestions_stack as suggestions


def test_les_produits_livres_par_le_moteur_restent_la_reference():
    defauts = engine.stack_par_defaut()

    for nom, mots in defauts.items():
        assert suggestions.produit_connu(nom) == nom
        assert suggestions.suggestions_pour(nom, limite=100) == tuple(mots)


@pytest.mark.parametrize("saisie,canonique,mot", [
    ("Cisco UCS", "Cisco UCS", "cisco ucs"),
    ("Cisco ASA / FTD", "Cisco ASA / FTD", "cisco asa"),
    ("Cisco ASA/FTD", "Cisco ASA / FTD", "cisco asa"),
    ("Cisco IOS XE", "Cisco IOS XE", "cisco ios xe"),
    ("IBM Power", "IBM Power", "ibm power"),
    ("  MICROSOFT 365  ", "Microsoft 365", "microsoft 365"),
    ("Microsoft365", "Microsoft 365", "microsoft 365"),
    ("Office 365", "Microsoft 365", "office 365"),
    ("IBM QRadar", "QRadar", "qradar"),
    ("VMWARE", "VMware vSphere", "vmware"),
    ("Palo Alto", "Palo Alto GlobalProtect", "palo alto networks"),
    ("SAP S/4HANA", "SAP S/4HANA", "sap s/4hana"),
])
def test_noms_reels_alias_casse_et_accents(saisie, canonique, mot):
    assert suggestions.produit_connu(saisie) == canonique
    assert mot in suggestions.suggestions_pour(saisie, limite=20)


def test_un_prefixe_non_ambigu_propose_deja_la_liste():
    assert suggestions.suggestions_pour("QRad", limite=3) == (
        "qradar", "qradar siem", "qradar soar")
    assert suggestions.suggestions_pour("conf", limite=2) == (
        "atlassian confluence", "confluence")
    assert suggestions.suggestions_pour("Cisco") == ()  # plusieurs produits : on attend un nom précis


def test_la_couche_societes_cotee_est_disponible_pour_la_saisie():
    assert suggestions.societe_cotee_connue("Microsoft") == "Microsoft"
    assert suggestions.produit_connu("MediaTek") is None
    assert suggestions.societe_cotee_connue("Dassault Systèmes") == "Dassault Systemes"
    assert suggestions.societe_cotee_connue("Foxconn") == "Hon Hai / Foxconn"
    assert suggestions.suggestions_pour("Siemens") == (
        "siemens simatic", "simatic", "siemens desigo", "siemens scalance")
    assert suggestions.suggestions_pour("Microsoft") == ("microsoft sharepoint",)
    assert suggestions.suggestions_pour("MediaTek") == ("mediatek",)
    fortinet = suggestions.suggestions_pour("Fortinet", limite=20)
    assert "fortianalyzer" in fortinet and "fortigate" in fortinet
    assert suggestions.suggestions_pour("Me", limite=2) == ()  # préfixe trop court
    assert suggestions.suggestions_pour("Med", limite=2) == ("mediatek",)  # préfixe non ambigu
    assert suggestions.suggestions_pour("Microsoft", deja=["microsoft sharepoint"]) == ()
    assert suggestions.suggestions_pour("Siemens", limite=2) == (
        "siemens simatic", "simatic")


def test_les_mots_deja_saisis_sont_exclus_sans_modifier_la_graphie_proposee():
    assert suggestions.suggestions_pour(
        "QRadar", deja=["QRADAR", "qradar siem"])[:2] == (
            "qradar soar", "qradar edr")
    assert suggestions.suggestions_pour(
        "Slack", deja=["slack", "slack connect", "slackbot", "salesforce slack"]) == ()


def test_les_variantes_avec_et_sans_tiret_restent_distinctes():
    proposes = suggestions.suggestions_pour("Cisco IOS XE", limite=10)
    assert "ios xe" in proposes and "ios-xe" in proposes
    assert "ios-xe" in suggestions.suggestions_pour("Cisco IOS XE", deja=["IOS XE"])


def test_la_limite_borne_le_nombre_sans_tronquer_les_mots():
    resultat = suggestions.suggestions_pour("Box", limite=3)

    assert resultat == ("box drive", "box.com", "box cloud")
    assert suggestions.suggestions_pour("Box", limite=0) == ()


def test_un_nom_inconnu_ne_propose_que_sa_forme_normalisee():
    assert suggestions.suggestions_pour("Acme Sécurité") == ("acme securite",)
    assert suggestions.suggestions_pour("Mon Produit-X") == ("mon produit x",)
    assert suggestions.suggestions_pour("Sécurité") == ()
    assert suggestions.suggestions_pour("Cloud") == ()
    assert suggestions.suggestions_pour("ab") == ()
    assert suggestions.suggestions_pour("   ") == ()


def test_le_catalogue_est_coherent_et_sans_alias_ambigus():
    assert len(suggestions.CATALOGUE) >= 50
    for nom, mots in suggestions.CATALOGUE.items():
        assert mots, nom
        assert len(mots) == len(set(mots)), nom
        assert all(suggestions._cle(mot) for mot in mots), nom
        assert all(mot == mot.casefold() for mot in mots), nom
    assert len(suggestions._INDEX) > len(suggestions.CATALOGUE)


def test_les_listes_de_recherche_retenues_sont_dans_le_catalogue_sans_bruit():
    assert len(suggestions._RECHERCHE_FAILLES_2026) == 54
    assert len(suggestions._RECHERCHE_FAILLES_2026_EXTERNES) == 16
    assert len(suggestions._RECHERCHE_FAILLES_2025) == 29
    assert len(suggestions.CATALOGUE_RECHERCHE) == 99
    mots = [mot for valeurs in suggestions.CATALOGUE_RECHERCHE.values() for mot in valeurs]
    assert len(mots) == len(set(mots)) == 100
    assert all(suggestions._cle(mot) for mot in mots)
    assert all(mot == mot.casefold() for mot in mots)
    assert not ({"opentext", "tsmc", "next", "tar", "kernel", "mcp"} &
                set(suggestions.CATALOGUE_RECHERCHE))
    assert "fortisandbox" in suggestions.CATALOGUE_RECHERCHE["FortiSandbox"]


def test_les_produits_des_recoltes_2025_2026_sont_proposes_avec_leurs_variantes():
    assert suggestions.produit_connu("Chrome") == "Google Chrome"
    assert suggestions.suggestions_pour("Chrome") == ("google chrome", "chrome")
    assert suggestions.suggestions_pour("Visual Studio Code") == ("visual studio code",)
    assert suggestions.suggestions_pour("VS Code") == ("visual studio code",)
    assert suggestions.suggestions_pour("Microsoft Office") == ("microsoft office",)
    assert suggestions.suggestions_pour("Microsoft 365 Copilot") == ("365 copilot",)
    assert suggestions.suggestions_pour("7zip") == ("7-zip",)
    assert suggestions.suggestions_pour("visionOS") == ("visionos",)
    assert suggestions.suggestions_pour("FortiSandbox") == ("fortisandbox",)
    assert suggestions.suggestions_pour("Open WebUI") == ("open-webui",)
    assert suggestions.suggestions_pour("N-able N-central") == ("n-able n-central",)

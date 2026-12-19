"""Catalogue local de mots-clés proposés pour la stack surveillée.

La saisie d'un nom dans l'interface n'appelle ni le réseau ni un modèle de langage : les
propositions viennent d'un catalogue maintenu dans le code. Les sept produits livrés par le
moteur en sont la base ; les autres fiches couvrent des familles courantes et les produits
déjà présents dans les piles réelles. Un nom inconnu ne reçoit que des variantes prudentes
de lui-même, jamais des mots génériques susceptibles de ramener toute l'actualité.

Les mots-clés sont en minuscules, sans accent, dans la graphie où le moteur les cherche dans
les titres et résumés. Une suggestion reste une proposition : l'interface ne doit ni écraser
le champ déjà saisi ni enregistrer sans action de l'utilisateur.
"""
from __future__ import annotations

import re
import unicodedata
from collections.abc import Iterable


# Les valeurs reprennent exactement les listes de STACK_PRODUCTS du moteur pour les sept
# produits livrés, afin que le bouton « Rétablir l'exemple » et les suggestions concordent.
CATALOGUE: dict[str, tuple[str, ...]] = {
    "Box": (
        "box drive", "box.com", "box cloud", "box enterprise", "box shield",
        "box governance", "box platform", "box api", "box ai", "box inc",
    ),
    "Slack": ("slack", "slack connect", "slackbot", "salesforce slack"),
    "Teams": (
        "microsoft teams", "ms teams", "teams app", "teams chat", "teams meeting",
        "teams phone", "teams admin", "teams client",
    ),
    "Outlook": ("outlook", "outlook web app", "outlook.com", "exchange online", "owa"),
    "Microsoft 365": ("microsoft 365", "office 365", "m365", "o365"),
    "QRadar": (
        "qradar", "qradar siem", "qradar soar", "qradar edr",
        "qradar log manager", "qradar on cloud", "ibm qradar",
    ),
    "Avigilon": (
        "avigilon", "avigilon unity", "avigilon video", "avigilon access control",
        "avigilon alta", "motorola avigilon",
    ),
    "Cisco UCS": ("cisco ucs", "ucs manager", "cimc", "intersight"),
    "Cisco ASA / FTD": (
        "cisco asa", "adaptive security appliance", "firepower", "firepower threat defense",
        "cisco firepower", "secure firewall",
    ),
    "Cisco IOS XE": ("cisco ios xe", "ios xe", "ios-xe", "iosxe"),
    "Cisco IOS XR": ("cisco ios xr", "ios xr", "ios-xr", "iosxr"),
    "Cisco NX-OS": ("cisco nx-os", "nx-os", "nxos", "cisco nexus"),
    "IBM Power": ("ibm power", "ibm power systems", "power systems", "powervm", "ibm i"),
    "IBM FlashSystem": (
        "ibm flashsystem", "flashsystem", "ibm storwize", "storwize", "ibm ds8000", "ds8000",
    ),
    "Microsoft Exchange": (
        "microsoft exchange", "exchange server", "exchange online", "exchange",
        "microsoft exchange server",
    ),
    "Microsoft Windows": (
        "microsoft windows", "windows server", "windows 11", "windows 10", "win32",
    ),
    "Active Directory": (
        "active directory", "microsoft active directory", "ad fs", "adfs",
        "windows server active directory",
    ),
    "Microsoft Entra ID": (
        "microsoft entra id", "entra id", "azure ad", "azure active directory",
        "entra id protection",
    ),
    "Microsoft Defender": (
        "microsoft defender", "defender for endpoint", "defender for office 365",
        "defender for identity", "defender for cloud apps",
    ),
    "VMware vSphere": (
        "vmware", "vmware vsphere", "vsphere", "vmware esxi", "esxi", "vmware vcenter",
        "vcenter", "vcenter server",
    ),
    "Citrix NetScaler": (
        "citrix netscaler", "citrix adc", "netscaler", "netscaler adc", "citrix gateway",
    ),
    "Fortinet FortiGate": (
        "fortinet", "fortigate", "fortios", "fortiweb", "fortiproxy", "fortimanager",
    ),
    "Palo Alto GlobalProtect": (
        "palo alto networks", "globalprotect", "pan-os", "prisma access",
    ),
    "Ivanti Connect Secure": (
        "ivanti", "ivanti connect secure", "connect secure", "pulse secure",
        "ivanti policy secure",
    ),
    "Splunk": (
        "splunk", "splunk enterprise", "splunk cloud", "splunk universal forwarder",
    ),
    "Elastic Stack": ("elastic", "elasticsearch", "kibana", "logstash", "elastic stack"),
    "Wazuh": ("wazuh", "wazuh manager", "wazuh agent", "wazuh indexer", "wazuh dashboard"),
    "CrowdStrike Falcon": ("crowdstrike", "crowdstrike falcon", "falcon sensor", "falcon platform"),
    "SentinelOne Singularity": ("sentinelone", "sentinelone singularity", "singularity xdr"),
    "Okta": ("okta", "okta workforce identity", "okta customer identity", "auth0"),
    "Atlassian Confluence": (
        "atlassian confluence", "confluence", "confluence data center", "confluence cloud",
    ),
    "Atlassian Jira": (
        "atlassian jira", "jira", "jira software", "jira service management", "jira cloud",
    ),
    "GitLab": ("gitlab", "gitlab ee", "gitlab runner", "gitlab self-managed"),
    "GitHub": ("github", "github actions", "github enterprise", "github.com"),
    "Jenkins": ("jenkins", "jenkins ci", "jenkins controller", "jenkins agent"),
    "WordPress": ("wordpress", "wordpress core", "woocommerce", "elementor"),
    "Drupal": ("drupal", "drupal core"),
    "Apache Tomcat": ("apache tomcat", "tomcat", "tomcat catalina"),
    "Apache HTTP Server": ("apache http server", "apache httpd", "httpd"),
    "nginx": ("nginx", "nginx plus", "nginx ingress controller", "ingress-nginx"),
    "Kubernetes": ("kubernetes", "k8s", "kubelet", "kube-apiserver", "kube-proxy"),
    "Docker": ("docker", "docker engine", "docker desktop", "moby"),
    "PostgreSQL": ("postgresql", "postgres", "postgresql server"),
    "MySQL": ("mysql", "mysql server", "mariadb"),
    "Microsoft SQL Server": ("microsoft sql server", "sql server", "mssql"),
    "Oracle Database": ("oracle database", "oracle db", "oracle grid infrastructure"),
    "SAP NetWeaver": (
        "sap netweaver", "netweaver", "sap netweaver application server",
        "sap web dispatcher",
    ),
    "SAP S/4HANA": ("sap s/4hana", "s/4hana", "sap s4hana"),
    "Zimbra": ("zimbra", "zimbra collaboration", "zimbra mail", "zimbra collaboration suite"),
    "MOVEit": ("moveit", "moveit transfer", "moveit automation", "progress moveit"),
    "PaperCut": ("papercut", "papercut ng", "papercut mf", "papercut mobility print"),
    "Google Workspace": (
        "google workspace", "gmail", "google drive", "google docs", "google calendar",
    ),
    "Zoom": ("zoom", "zoom workplace", "zoom rooms", "zoom web client"),
    "Cisco Webex": ("cisco webex", "webex", "webex meetings", "webex rooms"),
    "Dropbox": ("dropbox", "dropbox business", "dropbox paper", "dropbox sign"),
    "Salesforce": ("salesforce", "salesforce crm", "sales cloud", "service cloud"),
    "ServiceNow": ("servicenow", "service now", "servicenow platform", "now platform"),
}

# Récoltes locales des 18 décembre 2026 (voir docs/FAILLES-2026.md et FAILLES-2025.md).
# Premier bloc : 54 termes 2026 ayant une preuve de vulnérabilité ET au moins un titre local.
_RECHERCHE_FAILLES_2026 = (
    "Google Chrome", "Linux kernel", "macOS", "iPadOS", "Android", "Firefox", "OpenClaw",
    "Adobe Experience Manager", "OpenEMR", "ImageMagick", "Red Hat Enterprise Linux",
    "FreeRDP", "FFmpeg", "Langflow", "n8n", "TeamCity", "AVideo", "Mattermost Server",
    "vLLM", "MongoDB", "Adobe ColdFusion", "Apache Camel", "Apache OFBiz", "Netty",
    "WebSphere Application Server", "Adobe Acrobat", "Traefik", "pypdf", "Apache Airflow",
    "F5 BIG-IP", "MikroTik RouterOS", "Visual Studio Code", "Keycloak", "Axios", "Vite",
    "MLflow", "mcp-atlassian", "LiteLLM", "Flowise", "vm2", "Next.js", "Django", "Grafana",
    "Portainer", "ZITADEL", "Istio", "node-tar", "GeoServer", "Mitel MiCollab",
    "SonicWall SMA", "N-able N-central", "PingIDM", "Veeam Service Provider Console",
    "Acronis Backup",
)

# Deuxième bloc : 16 preuves externes fortes sans titre dans notre fenêtre locale courte.
_RECHERCHE_FAILLES_2026_EXTERNES = (
    "Catalyst SD-WAN Manager", "Ruggedcom APE1808", "Arista VeloCloud Orchestrator",
    "JFrog Artifactory", "Plex Media Server", "Cisco Secure Firewall Management Center",
    "Check Point Gaia OS", "SimpleHelp", "SmarterTools SmarterMail", "Ubiquiti UniFi OS",
    "ConnectWise ScreenConnect", "AhsayCBS", "FortiSandbox", "FortiClient EMS",
    "TrueConf Server", "Open WebUI",
)

# Troisième bloc : les 29 candidats 2025 retenus après comparaison aux listes 2026 et au bruit.
_RECHERCHE_FAILLES_2025 = (
    "visionOS", "tvOS", "watchOS", "Liferay Portal", "WEGIA", "Microsoft Office", "Safari",
    "OpenWrt", "GNU Binutils", "IBM Concert", "IBM Db2", "XWiki", "HDF5", "PyTorch",
    "Tenda AC6", "Tenda AC18", "365 Copilot", "WatchGuard Fireware",
    "VMware Cloud Foundation", "Craft CMS", "Xcode", "FreePBX", "7-Zip", "Wing FTP Server",
    "FortiMail", "WinRAR", "WebKitGTK", "VMware Workstation", "FortiNDR",
)

# Le mot-clé proposé est la graphie normalisée du produit ; deux exceptions gardent la
# graphie réellement observée dans les titres de vulnérabilité.
CATALOGUE_RECHERCHE: dict[str, tuple[str, ...]] = {
    **{nom: (nom.casefold(),) for nom in
       (_RECHERCHE_FAILLES_2026 + _RECHERCHE_FAILLES_2026_EXTERNES + _RECHERCHE_FAILLES_2025)},
    "Google Chrome": ("google chrome", "chrome"),
    "Open WebUI": ("open-webui",),
}
TOUS_PRODUITS = {**CATALOGUE, **CATALOGUE_RECHERCHE}


# Noms que l'utilisateur peut raisonnablement saisir à la place de la clé du catalogue.
# Ils sont indexés par le même normalisateur que la saisie et les mots-clés existants.
ALIAS: dict[str, tuple[str, ...]] = {
    "Teams": ("Microsoft Teams", "MS Teams"),
    "Outlook": ("Microsoft Outlook",),
    "Microsoft 365": ("Microsoft365", "Office 365", "M365", "O365"),
    "QRadar": ("IBM QRadar", "QRadar SIEM"),
    "Avigilon": ("Motorola Avigilon", "Avigilon Unity"),
    "Cisco ASA / FTD": ("Cisco ASA", "Cisco FTD", "Cisco Firepower", "Firepower Threat Defense"),
    "Cisco IOS XE": ("IOS XE", "Cisco IOS-XE"),
    "Cisco IOS XR": ("IOS XR", "Cisco IOS-XR"),
    "Cisco NX-OS": ("Cisco Nexus", "NX-OS", "Nexus"),
    "IBM Power": ("IBM Power Systems", "PowerVM"),
    "IBM FlashSystem": ("IBM Storwize", "Storwize", "IBM DS8000"),
    "Microsoft Exchange": ("Exchange Server", "Exchange Online", "Exchange"),
    "Microsoft Windows": ("Windows", "Windows Server", "Windows 11", "Windows 10"),
    "Active Directory": ("Microsoft Active Directory", "AD FS", "ADFS"),
    "Microsoft Entra ID": ("Entra ID", "Azure AD", "Azure Active Directory", "Entra"),
    "Microsoft Defender": ("Defender for Endpoint", "Defender for Office 365", "Defender"),
    "VMware vSphere": ("VMware", "ESXi", "vCenter Server", "vCenter"),
    "Citrix NetScaler": ("NetScaler", "Citrix ADC", "Citrix Gateway"),
    "Fortinet FortiGate": ("Fortinet", "FortiGate", "FortiOS", "FortiWeb"),
    "Palo Alto GlobalProtect": ("Palo Alto Networks", "Palo Alto", "GlobalProtect", "PAN-OS"),
    "Ivanti Connect Secure": ("Ivanti", "Pulse Secure", "Ivanti Policy Secure"),
    "Elastic Stack": ("Elastic", "Elasticsearch", "Kibana", "Logstash"),
    "CrowdStrike Falcon": ("CrowdStrike", "Falcon"),
    "SentinelOne Singularity": ("SentinelOne", "Singularity XDR"),
    "Atlassian Confluence": ("Confluence",),
    "Atlassian Jira": ("Jira", "Atlassian Jira Software"),
    "Apache Tomcat": ("Tomcat",),
    "Apache HTTP Server": ("httpd", "Apache HTTPD"),
    "nginx": ("NGINX", "NGINX Plus"),
    "PostgreSQL": ("Postgres", "PostgreSQL Server"),
    "MySQL": ("MariaDB", "MySQL Server"),
    "Microsoft SQL Server": ("SQL Server", "MSSQL"),
    "Oracle Database": ("Oracle DB", "Oracle"),
    "SAP NetWeaver": ("NetWeaver", "SAP NetWeaver Application Server", "SAP Web Dispatcher"),
    "SAP S/4HANA": ("S/4HANA", "SAP S4HANA"),
    "Zimbra": ("Zimbra Collaboration", "Zimbra Mail"),
    "MOVEit": ("MOVEit Transfer", "MOVEit Automation", "Progress MOVEit"),
    "PaperCut": ("PaperCut NG", "PaperCut MF"),
}

ALIAS.update({
    "Google Chrome": ("Chrome", "Google Chrome Browser"),
    "macOS": ("Mac OS", "Mac OS X"),
    "Mattermost Server": ("Mattermost",),
    "Visual Studio Code": ("VS Code", "VSCode"),
    "F5 BIG-IP": ("BIG-IP", "BIGIP"),
    "Next.js": ("NextJS",),
    "7-Zip": ("7zip",),
    "365 Copilot": ("Microsoft 365 Copilot", "M365 Copilot"),
    "Microsoft Office": ("MS Office",),
    "Arista VeloCloud Orchestrator": ("VeloCloud Orchestrator",),
    "Cisco Secure Firewall Management Center": ("Cisco Secure FMC", "Firepower Management Center"),
})

# Couche « sociétés cotées » issue du pilote du 18 décembre 2026 : seuls les mots-clés ayant
# touché un titre de sécurité pertinent sont promus ici. Le détail des 50 sociétés testées et
# des 243 candidats (dont 222 restent expérimentaux) vit dans docs/pilote-societes-cotees.json.
SOCIETES_COTEES_VALIDEES: dict[str, tuple[str, ...]] = {
    "Microsoft": ("microsoft sharepoint",),
    "Fortinet": ("fortianalyzer",),
    "SolarWinds": ("serv-u", "solarwinds web help desk"),
    "Progress Software": ("whatsup gold",),
    "Siemens": ("siemens simatic", "simatic", "siemens desigo", "siemens scalance"),
    "Ericsson": ("ericsson",),
    "Dassault Systemes": ("solidworks",),
    "Schneider Electric": (
        "schneider electric", "ecostruxure", "ecostruxure power", "modicon",
    ),
    "Hitachi": ("hitachi energy",),
    "Trend Micro": ("trend micro",),
    "MediaTek": ("mediatek",),
    "Hon Hai / Foxconn": ("foxconn",),
    "Tencent": ("wechat",),
    "Lenovo": ("lenovo",),
}
ALIAS_SOCIETES: dict[str, tuple[str, ...]] = {
    "Microsoft": ("Microsoft Corporation",),
    "Fortinet": ("Fortinet Inc",),
    "Siemens": ("Siemens AG",),
    "Dassault Systemes": ("Dassault Systèmes", "3DS"),
    "Schneider Electric": ("Schneider",),
    "Hon Hai / Foxconn": ("Foxconn", "Hon Hai", "Hon Hai Precision Industry"),
    "MediaTek": ("MediaTek Inc",),
    "Tencent": ("Tencent Holdings",),
    "Lenovo": ("Lenovo Group",),
}

# Mots vagues : seuls, ils ramèneraient presque toute l'actualité. Un nom inconnu réduit à
# l'un d'eux ne reçoit pas de suggestion « nom normalisé ».
_GENERIQUES = {
    "security", "securite", "security cloud", "cloud", "server", "serveur", "suite",
    "office", "app", "application", "platform", "plateforme", "logiciel", "software",
    "system", "systeme", "systems", "network", "reseau", "service", "services",
}
_SEPARATEURS = re.compile(r"[^a-z0-9]+")


def _cle(texte: object) -> str:
    """Forme de comparaison : sans accent, minuscules, ponctuation réduite à des espaces."""
    decompose = unicodedata.normalize("NFKD", str(texte or "").casefold())
    ascii_seulement = decompose.encode("ascii", "ignore").decode("ascii")
    return _SEPARATEURS.sub(" ", ascii_seulement).strip()


def _identite_mot(mot: object) -> str:
    """Comparaison des mots déjà saisis : la graphie avec tiret reste un mot distinct."""
    return " ".join(str(mot or "").casefold().split())


_INDEX: dict[str, str] = {}
for _produit in TOUS_PRODUITS:
    for _nom in (_produit, *ALIAS.get(_produit, ())):
        _cle_nom = _cle(_nom)
        if not _cle_nom:
            raise ValueError(f"nom de produit vide pour {_produit!r}")
        if _cle_nom in _INDEX and _INDEX[_cle_nom] != _produit:
            raise ValueError(f"alias ambigu {_nom!r} : {_produit} et {_INDEX[_cle_nom]}")
        _INDEX[_cle_nom] = _produit

_INDEX_SOCIETES: dict[str, str] = {}
for _societe in SOCIETES_COTEES_VALIDEES:
    for _nom in (_societe, *ALIAS_SOCIETES.get(_societe, ())):
        _cle_nom = _cle(_nom)
        if _cle_nom in _INDEX_SOCIETES and _INDEX_SOCIETES[_cle_nom] != _societe:
            raise ValueError(f"alias société ambigu {_nom!r}")
        _INDEX_SOCIETES[_cle_nom] = _societe


def produit_connu(nom: object) -> str | None:
    """Le nom canonique du catalogue correspondant exactement au nom saisi, sinon None."""
    return _INDEX.get(_cle(nom))


def societe_cotee_connue(nom: object) -> str | None:
    """Le nom canonique d'une société validée par le pilote, sinon None."""
    return _INDEX_SOCIETES.get(_cle(nom))


def suggestions_pour(nom: object, deja: Iterable[str] = (), *, limite: int = 8) -> tuple[str, ...]:
    """Mots-clés à proposer pour `nom`, en excluant ceux déjà saisis.

    Un produit du catalogue reçoit sa liste ordonnée. Un préfixe non ambigu d'au moins trois
    caractères reçoit la même liste pendant la frappe. Un nom inconnu reçoit seulement sa
    forme normalisée si elle est assez distinctive ; aucun mot n'est inventé par voisinage.
    Le résultat est toujours une proposition locale et déterministe.
    """
    if limite <= 0:
        return ()
    cle = _cle(nom)
    if not cle:
        return ()
    produit = _INDEX.get(cle)
    societe = _INDEX_SOCIETES.get(cle)
    prefixe_ambigu = False
    if produit is None and societe is None and len(cle) >= 3:
        candidats = {("produit", _INDEX[valeur]) for valeur in _INDEX if valeur.startswith(cle)}
        candidats |= {("societe", _INDEX_SOCIETES[valeur])
                      for valeur in _INDEX_SOCIETES if valeur.startswith(cle)}
        if len(candidats) == 1:
            genre, nom_canonique = next(iter(candidats))
            if genre == "produit":
                produit = nom_canonique
            else:
                societe = nom_canonique
        elif candidats:
            prefixe_ambigu = True
    if produit is not None or societe is not None:
        # Fortinet est à la fois un produit du catalogue (FortiGate) et une société validée
        # (FortiAnalyzer) : les deux listes se complètent, sans écraser la première.
        proposes = ((TOUS_PRODUITS.get(produit, ()) if produit else ())
                    + (SOCIETES_COTEES_VALIDEES.get(societe, ()) if societe else ()))
    elif prefixe_ambigu:
        proposes = ()
    elif len(cle) >= 3 and cle not in _GENERIQUES:
        proposes = (cle,)
    else:
        proposes = ()
    vus = {_identite_mot(mot) for mot in deja if str(mot).strip()}
    resultat: list[str] = []
    for mot in proposes:
        if _identite_mot(mot) in vus:
            continue
        vus.add(_identite_mot(mot))
        resultat.append(mot)
        if len(resultat) == limite:
            break
    return tuple(resultat)

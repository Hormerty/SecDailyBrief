# Récolte 2026 des failles : premier référentiel produits

Date de référence : **18 décembre 2026**. Manifeste et empreintes :
[`failles-2026-manifeste.json`](failles-2026-manifeste.json). Cette étude est locale et
hors application à sa date. **Intégration du 19 décembre 2026 (1.8.55)** : la première liste
ci-dessous (54 termes, hors le nom de fichier cité dans la phrase) et les 16 preuves externes
sont promues dans `CATALOGUE_RECHERCHE` de `suggestions_stack.py`; les autres candidats
restent expérimentaux.

## 1. La récolte

Quatre sources publiques ont été réunies sous `D:\SecDailyBrief-recherche\failles-2026\` :
archives brutes dans `raw\`, agrégats normalisés dans `processed\`. **Le clone brut GitHub
Advisory a depuis été supprimé** après une alerte antivirus sur un exemple de code malveillant
contenu dans un avis (voir le rapport 2025) ; seuls les agrégats sans description restent.

| Source | Périmètre récolté | Volume | Observation |
|---|---|---:|---|
| NVD CVE 2.0 | feed annuel 2026 | **114 955 CVE** | instantané interne du 18 décembre 03:00 UTC ; 56 711 717 octets compressés, SHA-256 `ed15fb48…981712f` |
| CISA KEV | **ajoutées en 2026** | **369 entrées** | catalogue 2026.12.17 ; 262 concernent des CVE-2026 ; SHA-256 `22aede28…e3e46c` |
| GitHub Advisory Database | dossiers 2026 reviewed + unreviewed | **119 970 avis** | commit `d79810c3…c6b0bb` ; 13 381 relus par GitHub, 106 589 non relus ; 225 Mo de JSON |
| Metasploit | cache local du moteur, récupéré le 18 décembre | **3 297 CVE**, dont 128 CVE-2026 | seul l'existence d'un module est disponible ; pas de type d'exploit dans ce cache |

NVD : 113 387 CVE non rejetées, dont **44 121 avec au moins un CPE vulnérable** (61 %
des non rejetées n'en ont pas). Les 6 876 couples vendeur/produit normalisés proviennent des
CPE vulnérables, après passage en minuscules, séparation des `_` et retrait de l'échappement.
904 couples sont touchés par au moins une CVE ajoutée au KEV en 2026, 272 par une CVE ayant
un module Metasploit, 5 361 par au moins une CVE à vecteur réseau.

GitHub : les 4 845 paquets distincts des avis **relus** couvrent npm, NuGet, Go, PyPI,
Maven, Packagist, crates.io, RubyGems, Hex, SwiftURL, GitHub Actions et Pub. Les non relus
sont conservés pour une analyse ultérieure mais exclus du classement initial : ils n'ont pas
de validation éditoriale.

## 2. Produit, preuve et mode d'attaque séparés

Les agrégats sont `processed\nvd_products.json` (6 876 couples vendeur/produit) et
`processed\ghsa_reviewed_packages.json` (4 845 paquets). Pour chaque produit potentiel on
conserve séparément :

- le **nom du produit** et son vendeur ;
- les **preuves** : nombre de CVE, KEV, rançongiciel KEV, module Metasploit, dernière date,
  nombre d'avis GitHub relus et CVE associées ;
- le **contexte d'attaque** : CWE et vecteur CVSS, gardés pour le classement et l'explication,
  jamais transformés en mots-clés de stack.

Les modes dominants dans le feed NVD 2026, par nombre de CVE distinctes associées, sont
CWE-79 (XSS, 9 674), CWE-862 (autorisation manquante, 6 522), CWE-284 (contrôle d'accès
inadéquat, 5 187), CWE-416 (use-after-free, 4 643), CWE-89 (injection SQL, 4 152),
CWE-22 (traversée de chemin, 3 564), CWE-918 (SSRF, 2 695) et CWE-78 (injection de commande
OS, 2 552). Sur le vecteur principal déclaré (CWE non confondus avec le vecteur), le réseau
domine très largement : 83 726 CVE, contre 20 632 en local.

## 3. Classement et confrontation à notre historique

Première passe : ne garder que les noms discernables dans des titres. Les termes génériques
ou mots courants sont refusés comme mot-clé autonome (`next`, `tar`, `payload`, `mcp`,
`kernel`, `api`, `crypto`, `cryptography`). Les variantes sont conservées quand elles
correspondent à une graphie réelle (`big-ip`, `node-tar`, `next.js`).

Deuxième contrôle : chercher les candidats avec la frontière de mot du moteur sur nos
**6 899 titres d'articles** locaux (6 786 distincts, du 23 novembre au 18 décembre). Un mot
retenu doit apparaître dans au moins un titre **et** porter une preuve de vulnérabilité 2026.
Les faits marquants :

- `google chrome` : 4 562 CVE NVD, 8 KEV, 81 titres ; `chrome` touche 96 titres.
- `linux kernel` : 3 435 CVE NVD, 5 KEV, 6 modules Metasploit, 28 titres.
- `langflow` : 237 CVE NVD, 4 KEV, 12 modules, 8 titres, plus 38 avis GitHub relus.
- `openclaw` : 575 CVE NVD et **758 avis GitHub relus** (452 CVE associées), 3 titres.
- `n8n` : 160 CVE NVD, 157 avis relus, 4 titres.
- `vllm` : 96 CVE NVD et 66 avis relus, 2 modules, 11 titres.
- `mcp-atlassian` : 30 avis relus (28 CVE), 16 titres.
- `mlflow` : 33 avis relus, 12 titres ; `vite` : 15 avis relus, 11 titres.
- Côté matériel/industriel, `simatic ipc` regroupe de nombreux modèles mais `simatic`
  couvre déjà la famille ; il ne faut pas ajouter chaque numéro de modèle.

### Première liste courte retenue pour le catalogue

Ces termes sont nouveaux par rapport aux 57 produits et aux 21 ajouts sociétés déjà
présents. Ils ont tous une preuve 2026 et au moins une occurrence dans nos titres ;
ils sont intégrés dans `CATALOGUE_RECHERCHE` de `suggestions_stack.py` depuis 1.8.55
(le nom de fichier cité en phrase d'introduction n'est pas un terme).

`google chrome`, `linux kernel`, `macos`, `ipados`, `android`, `firefox`, `openclaw`,
`adobe experience manager`, `openemr`, `imagemagick`, `red hat enterprise linux`, `freerdp`,
`ffmpeg`, `langflow`, `n8n`, `teamcity`, `avideo`, `mattermost server`, `vllm`, `mongodb`,
`adobe coldfusion`, `apache camel`, `apache ofbiz`, `netty`, `websphere application server`,
`adobe acrobat`, `traefik`, `pypdf`, `apache airflow`, `f5 big-ip`, `mikrotik routeros`,
`visual studio code`, `keycloak`, `axios`, `vite`, `mlflow`, `mcp-atlassian`, `litellm`,
`flowise`, `vm2`, `next.js`, `django`, `grafana`, `portainer`, `zitadel`, `istio`, `node-tar`,
`geoserver`, `mitel micollab`, `sonicwall sma`, `n-able n-central`, `pingidm`,
`veeam service provider console`, `acronis backup`.

### Preuves externes fortes, mais aucun titre local dans la fenêtre

La fenêtre de 26 jours ne contient pas encore ces produits ; ils ont cependant assez de
signaux KEV/GitHub pour être proposés sans attendre qu'une attaque les fasse apparaître.
La liste est intégrée depuis 1.8.55, moins le doublon `n-able n-central` déjà compté plus haut :

`catalyst sd-wan manager`, `ruggedcom ape1808`, `arista velocloud orchestrator`, `jfrog artifactory`,
`plex media server`, `cisco secure firewall management center`, `check point gaia os`,
`n-able n-central`, `simplehelp`, `smartertools smartermail`, `ubiquiti unifi os`,
`connectwise screenconnect`, `ahsaycbs`, `fortisandbox`, `forticlient ems`, `trueconf server`,
`open-webui`.

## 4. Bruit écarté et limites

- **Ne pas transformer un mot courant en mot-clé** : `next` ramène le mot anglais (« next
  era »), `tar` et `payload` des paramètres ou techniques, `mcp` un sigle générique. On
  garde `next.js`, `node-tar` et `mcp-atlassian` quand le nom est discriminants.
- **Ne pas éclater les variantes matérielles** : les dizaines de modèles Siemens SIMATIC
  IPC, Windows 10/11/Server ou SonicWall SMA partagent leurs CVE. Un mot-clé famille
  (`simatic`, `windows`, `sonicwall sma`) évite des dizaines de doublons.
- **Ne pas confondre prévalence et gravité** : Chrome et Linux ont beaucoup de CVE ; les
  modules Metasploit et le KEV servent à prioriser l'affichage, pas à recalculer une note
  de sécurité.
- **Limites de source** : 69 266 CVE non rejetées n'ont pas de CPE vulnérable dans le
  snapshot NVD ; 42 809 sont au statut Deferred et 16 722 attendent une analyse. Le flux
  NVD du 18 décembre contient aussi des entrées 2026 ultérieures au 18 décembre par leur
  numéro, et l'instantané est arrêté au 18 décembre. GitHub unreviewed reste non classé.
- **Pas encore d'intégration** : cette récolte ne modifie ni le score, ni les alertes,
  ni le formulaire de stack. Les fichiers bruts de 281 Mo restent dans le dossier de
  recherche local, pas dans Git.

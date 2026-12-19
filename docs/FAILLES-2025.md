# Récolte 2025 : quels nouveaux candidats pour la stack ?

Date de référence : **18 décembre 2026**. Manifeste :
[`failles-2025-manifeste.json`](failles-2025-manifeste.json). Liste structurée :
[`failles-2025-candidats.json`](failles-2025-candidats.json). Les instantanés bruts sont
sous `D:\SecDailyBrief-recherche\failles-2025\raw\` et les agrégats sous `processed\`.

**Intégration du 19 décembre 2026 (1.8.55)** : les 29 nouveaux candidats retenus ci-dessous
sont promus dans `CATALOGUE_RECHERCHE` de `suggestions_stack.py`; les mots génériques et le
bruit restent exclus.

## Récolte

| Source | Volume 2025 |
|---|---:|
| NVD, feed annuel 2025 | **45 774 CVE**, dont 43 804 non rejetées |
| CISA KEV | **245 entrées ajoutées en 2025**, dont 197 CVE-2025 |
| GitHub Advisory API, publication 2025 | **48 508 avis**, 2 318 paquets distincts, 122 retirés |
| Metasploit, cache du 18 décembre | **169 CVE-2025** |

NVD 2025 : timestamp interne du 18 décembre 03:02 UTC, 25 992 685 octets, SHA-256
`70458aac…169fdb`. Sur les 43 804 CVE non rejetées, **26 090 avec CPE vulnérable**, soit
9 555 couples vendeur/produit normalisés : 281 touchés par une CVE ajoutée au KEV en 2025,
121 avec un module Metasploit, 7 847 avec vecteur réseau.

Modes dominants NVD 2025 par CVE distinctes : XSS CWE-79 (7 719), injection SQL CWE-89
(3 875), CWE-74 (2 571), autorisation manquante CWE-862 (2 379), CSRF CWE-352 (1 743),
injection de code CWE-94 (1 317), traversée de chemin CWE-22 (1 092), écriture hors bornes
CWE-787 (1 069). Vecteur principal : réseau 33 644, local 8 172, adjacent 793.

## Incident de sécurité de la récolte

Le clone brut de `github/advisory-database`, utilisé pour lire les dossiers 2026 puis étendu
à 2025, contenait des preuves de code d'exploitation. Avast a bloqué
`GHSA-v22v-xwh7-2vrm.json` (UnoPim, upload de fichier, CVE-2025-55743) comme
`PHP:BackDoor.Y`. L'utilisateur a mis le fichier en quarantaine. Le clone brut a ensuite été
**entièrement supprimé** ; seuls les agrégats sans description ni code (noms de paquets,
comptes, CWE, dates) ont été gardés.

Pour 2025, GitHub Advisory n'a donc **pas** été relu depuis un clone : les métadonnées ont
été récupérées via l'API publique `/advisories` sur la période publiée 2025 (486 pages),
sans écrire les descriptions sur disque. Les titres, sévérités, CWE et paquets ont seuls été
extraits. Les avis « unreviewed » ne sont pas inclus dans cette passe API.

## Comparaison avec la liste 2026

En reprenant les mêmes frontières de mots sur nos 6 786 titres locaux, la récolte 2025
produit **111 mots-clés candidats avec occurrence** (96 côté NVD, 15 côté GitHub).
**50 recoupent déjà la liste 2026** (40 + 10) et la confirment : Chrome, Linux kernel,
Android, macOS, iPadOS, Adobe Experience Manager, ImageMagick, FreeRDP, FFmpeg,
Langflow, n8n, TeamCity, vLLM, Flowise, MongoDB, Adobe ColdFusion, Apache Camel/OFBiz,
Netty, WebSphere, Airflow, GeoServer, Keycloak, Next.js, Vite, MLflow, Grafana, etc.

Après écart des synonymes/redondances et des faux positifs, **29 nouvelles propositions**
sont retenues. Le tableau donne les associations NVD 2025, les KEV ajoutées en 2025, les
modules Metasploit présents, les associations NVD 2026 et le nombre de titres locaux. Une
CVE peut toucher plusieurs variantes d'un produit : les colonnes NVD sont donc un volume
de preuves par fiche, pas un score de risque.

| Candidat | CVE NVD 2025 | KEV 2025 | MSF | CVE NVD 2026 | Titres locaux |
|---|---:|---:|---:|---:|---:|
| `visionos` | 202 | 8 | 0 | 428 | 1 |
| `tvos` | 165 | 5 | 0 | 315 | 2 |
| `watchos` | 136 | 7 | 0 | 313 | 2 |
| `liferay portal` | 139 | 0 | 0 | 0 | 3 |
| `wegia` | 139 | 0 | 0 | 30 | 1 |
| `microsoft office` | 138 | 0 | 0 | 47 | 19 |
| `safari` | 90 | 4 | 0 | 113 | 5 |
| `openwrt` | 55 | 0 | 0 | 12 | 1 |
| `gnu binutils` | 46 | 0 | 0 | 18 | 1 |
| `ibm concert` | 46 | 0 | 0 | 30 | 2 |
| `ibm db2` | 46 | 0 | 0 | 21 | 1 |
| `xwiki` | 40 | 1 | 1 | 5 | 6 |
| `hdf5` | 27 | 0 | 0 | 13 | 1 |
| `pytorch` | 24 | 0 | 0 | 2 | 10 |
| `tenda ac6` | 46 | 0 | 0 | 5 | 1 |
| `tenda ac18` | 24 | 0 | 0 | 1 | 1 |
| `365 copilot` | 21 | 0 | 0 | 44 | 1 |
| `watchguard fireware` | 16 | 2 | 0 | 37 | 1 |
| `vmware cloud foundation` | 14 | 4 | 0 | 8 | 1 |
| `craft cms` | 11 | 2 | 1 | 35 | 1 |
| `xcode` | 10 | 1 | 0 | 10 | 1 |
| `freepbx` | 8 | 1 | 2 | 18 | 1 |
| `7-zip` | 6 | 1 | 0 | 10 | 3 |
| `wing ftp server` | 5 | 1 | 1 | 1 | 1 |
| `fortimail` | 4 | 1 | 0 | 1 | 3 |
| `winrar` | 4 | 2 | 0 | 0 | 2 |
| `webkitgtk` | 4 | 1 | 0 | 0 | 2 |
| `vmware workstation` | 2 | 2 | 0 | 0 | 8 |
| `fortindr` | 1 | 1 | 0 | 1 | 1 |

Parmi les plus solides : `visionos`, `tvos`, `watchos` (KEV et volume NVD sur les deux
années), `safari`, `vmware cloud foundation`, `watchguard fireware`, `craft cms`, `freepbx`,
`winrar`, `vmware workstation` et `xwiki`. Les nouveaux venus 2025 confirment des familles
qui n'étaient pas ressorties assez fort en 2026 : `liferay portal`, `wegia`, `ibm concert`,
`ibm db2`, `xwiki`, `hdf5`, `pytorch`, `openwrt`, `gnu binutils`, `xcode`, `7-zip`,
`wing ftp server`, `fortimail`, `fortindr`, `watchguard fireware`, `tenda ac6/ac18`.

## Bruit 2025 rejeté

- `harmonyos` n'a qu'un titre, d'actualité marché, sans KEV ; `wegia`, lui, a un titre sur
  une CVE réelle et reste retenu.
- `react` attrape la locution anglaise « react to » et des CVE de React Router, pas assez
  précis seul ; `cobalt` attrape Cobalt Strike ; `frappe` attrape la conjugaison française.
- `vault`, `salt`, `aim`, `notes`, `endpoint manager`, `managed cloud`, `traffic manager`,
  `workstation`, `fusion`, `tools`, `git` sont ambigus ou trop larges comme mots-clés seuls ;
  on préfère les formes qualifiées retenues (`vmware workstation`, `vmware cloud
  foundation`, `watchguard fireware`, etc.).
- `deno` et `astro` côté GitHub : le titre associé à `deno` parlait d'un malware utilisant
  Deno, pas d'une faille du runtime ; le titre `astro` était une actualité spatiale. Écartés
  malgré des avis GitHub.
- Les catégories génériques (`ftp server`, `email security gateway`) ne sont pas retenues
  seules.

## Portée et suite

Cette seconde année **ne remplace pas** la liste 2026 : elle l'étoffe de 29 candidats et en
confirme 50. Aucun de ces 29 termes n'est encore intégré dans `suggestions_stack.py` ni dans
l'interface. La prochaine étape naturelle est une relecture de la liste combinée (2025+2026)
puis son ajout au catalogue, en gardant la même validation par tests et une séparation entre
noms de produits, preuves et modes d'attaque.

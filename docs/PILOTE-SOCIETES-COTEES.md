# Pilote de 50 sociétés cotées pour les suggestions de stack

Date de référence : **18 décembre 2026**. Données structurées :
[`pilote-societes-cotees.json`](pilote-societes-cotees.json). Résultats mesurés :
[`pilote-societes-cotees-resultats.json`](pilote-societes-cotees-resultats.json), produits par
`tools/evaluer_pilote_societes.py`.

**Implémentation du 19 décembre 2026 (1.8.55)** : la couche validée de 14 sociétés et
21 mots-clés est branchée dans l'interface de suggestions, avec le catalogue de récoltes
décrit dans [SUGGESTIONS-STACK.md](SUGGESTIONS-STACK.md). Les 222 autres candidats restent
expérimentaux et ne sont pas proposés.

## Ce qui a été testé

Échantillon **raisonné, pas aléatoire et pas une liste officielle d'indice** : 50 sociétés
cotées choisies pour couvrir les logiciels, la cybersécurité, le matériel, l'industrie, la
santé et les télécoms dans six zones :

| Zone | Sociétés |
|---|---:|
| États-Unis | 10 |
| Canada | 3 |
| Europe et Israël | 17 |
| Japon | 5 |
| Taïwan | 4 |
| Chine et Hong Kong | 5 |
| Corée du Sud | 6 |

Chaque fiche porte le nom affiché, le pays, la place, le code de cotation, le site officiel
et **2 à 6 mots-clés candidats** : marques, gammes ou noms de produits assez précis pour être
cherchés dans les titres. Les codes de cotation sont ceux de l'échantillon à cette date ; ce
n'est pas un contrôle de marché en temps réel. Aucun ticker n'est proposé comme mot-clé.

**50 sociétés, 246 mots-clés candidats tous distincts.** Trois existent déjà dans le
catalogue produits de 57 entrées (`cisco webex`, `webex`, `palo alto networks`) : il reste
**243 candidats nouveaux**.

## Le test sur notre historique

Source : `stats.db` local, lu en lecture seule. **6 899 titres d'articles** (6 786 titres
distincts), du **23 novembre au 18 décembre 2026**. Pour chaque mot-clé, recherche avec la
même frontière de mot que `RE_STACK` (`\b…\b`, insensible à la casse). Un titre compte une fois
par mot-clé. C'est un test de **rappel brut sur titres**, avant le filtre sécurité
`_stack_watch_item` du moteur : un titre d'actualité générale compte ici mais ne serait pas
forcément affiché comme incident de stack.

Résultat brut : **86 associations titre × mot-clé** au total, dont 17 pour le terme déjà
connu `palo alto networks`. Pour les **243 nouveaux candidats** : **69 occurrences sur titres
distincts**, **23 mots-clés** concernés, répartis sur **16 des 50 sociétés**. 220 candidats
n'ont aucune occurrence dans cette fenêtre ; cela ne prouve pas qu'ils sont mauvais — un
produit rare ou un éditeur non touché ce mois-ci reste pertinent — mais il n'y a aucune
preuve d'utilité ici.

### Occurrences des nouveaux mots-clés

| Société | Nouveaux mots-clés avec occurrence (nombre de titres) | Total |
|---|---|---:|
| Microsoft | `microsoft sharepoint` (2) | 2 |
| Fortinet | `fortianalyzer` (4) | 4 |
| SolarWinds | `serv-u` (2), `solarwinds web help desk` (2) | 4 |
| Progress Software | `whatsup gold` (1) | 1 |
| Open Text | `opentext` (1) | 1 |
| Siemens | `siemens simatic` (4), `simatic` (4), `siemens desigo` (1), `siemens scalance` (2) | 11 |
| Ericsson | `ericsson` (3) | 3 |
| Dassault Systemes | `solidworks` (1) | 1 |
| Schneider Electric | `schneider electric` (5), `ecostruxure` (2), `ecostruxure power` (1), `modicon` (1) | 9 |
| Hitachi | `hitachi energy` (1) | 1 |
| Trend Micro | `trend micro` (6) | 6 |
| TSMC | `tsmc` (2) | 2 |
| MediaTek | `mediatek` (16) | 16 |
| Hon Hai / Foxconn | `foxconn` (2) | 2 |
| Tencent | `wechat` (5) | 5 |
| Lenovo | `lenovo` (1) | 1 |

Les titres correspondants sont majoritairement pertinents : CVE MediaTek dans des pilotes
du noyau Linux, avis Siemens SIMATIC/SCALANCE/Desigo, vulnérabilités Schneider Modicon et
EcoStruxure, SolarWinds Serv-U et Web Help Desk, FortiAnalyzer, SharePoint, WhatsUp Gold,
SolidWorks, etc. Deux candidats ne sont toutefois que du bruit pour une stack produit :
`opentext` (cession d'activités, pas une vulnérabilité) et `tsmc` (actualité
d'investissement/capacité, pas de sécurité). Le titre non sécurité trouvé pour `ericsson`
sera écarté par le filtre du moteur ; deux des trois occurrences sont des CVE sur Ericsson
RAN Compute.

## Mots-clés à retenir en priorité

Après ce contrôle manuel, **21 nouveaux mots-clés sur 14 sociétés** montrent une occurrence
pertinente pour la sécurité. Ils sont désormais promus dans la couche « sociétés cotées »
du catalogue de suggestions (`SOCIETES_COTEES_VALIDEES` dans `suggestions_stack.py`) :

- **Microsoft** : `microsoft sharepoint`
- **Fortinet** : `fortianalyzer`
- **SolarWinds** : `serv-u`, `solarwinds web help desk`
- **Progress Software** : `whatsup gold`
- **Siemens** : `siemens simatic`, `simatic`, `siemens desigo`, `siemens scalance`
- **Ericsson** : `ericsson`
- **Dassault Systemes** : `solidworks`
- **Schneider Electric** : `schneider electric`, `ecostruxure`, `ecostruxure power`, `modicon`
- **Hitachi** : `hitachi energy`
- **Trend Micro** : `trend micro`
- **MediaTek** : `mediatek`
- **Hon Hai / Foxconn** : `foxconn`
- **Tencent** : `wechat`
- **Lenovo** : `lenovo`

Les **222 autres candidats nouveaux** restent dans le JSON à titre expérimental ; ils ne
doivent pas être injectés d'office comme « validés ». Certains sont des gammes très
spécifiques et simplement absentes de nos 26 jours d'historique ; d'autres (noms de sociétés
très larges ou noms de produits peu employés dans les titres) produiraient surtout du bruit.

## Ce que le test dit pour la suite

1. L'idée apporte des mots-clés utiles : 21 ajouts proprement ciblés en une passe, sur des
   produits que le catalogue de 57 entrées ne proposait pas.
2. Elle ne dispense pas du **travail éditorial** : un indice boursier aurait donné
   « MediaTek », pas `mediatek` + les gammes, et n'aurait pas permis de rejeter `opentext`
   ou `tsmc` comme mots-clés de vulnérabilité.
3. Il faut garder un **catalogue de sociétés séparé** du catalogue produits, avec une liste
   blanche courte de mots-clés validés, et non avaler un indice entier.
4. Fenêtre d'observation trop courte pour conclure sur les 220 autres : à revoir après
   plusieurs mois, ou sur des avis éditeurs ciblés.

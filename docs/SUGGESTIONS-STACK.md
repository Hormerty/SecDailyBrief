# Suggestions de mots-clés pour la stack

**Idée retenue par l'utilisateur le 18 décembre 2026, branchée dans l'interface en 1.8.55.**
La saisie d'un nom affiche des propositions locales et cliquables sous les champs de la
stack. Cliquer sur une proposition l'ajoute aux mots-clés ; aucun choix n'est enregistré,
remplacé ou imposé sans l'action de l'utilisateur.

## Source locale, sans réseau ni modèle

`src/secdailybrief/suggestions_stack.py` contient **156 produits** et **357 mots-clés
proposés** : 57 produits historiques (257 mots-clés) et 99 produits issus des récoltes de
vulnérabilités (100 mots-clés). S'y ajoutent 14 sociétés cotées validées et leurs
21 mots-clés. Les clés d'accès (noms canoniques et alias) sont normalisées sans accent, en
minuscules, espaces ou ponctuation ramenés à un espace. La liste n'appelle aucun service et
n'utilise aucun modèle de langage. Elle est dans le dépôt pour être relue et testée.

Les sept produits livrés par le moteur (`Box`, `Slack`, `Teams`, `Outlook`, `Microsoft 365`,
`QRadar`, `Avigilon`) reprennent exactement leurs mots-clés par défaut ; un test compare les
deux sources pour empêcher une dérive. Les autres fiches couvrent notamment les produits
déjà présents dans la pile locale (`Cisco UCS`, `Cisco ASA / FTD`, `Cisco IOS XE`,
`IBM Power`), les familles Microsoft, Cisco, IBM, Atlassian, VMware, Citrix, Fortinet, Palo
Alto, Ivanti, Splunk, Elastic, Wazuh, CrowdStrike, SentinelOne, SAP, ainsi que des briques
web et infrastructures courantes (WordPress, Drupal, Tomcat, Apache, nginx, Kubernetes,
Docker, PostgreSQL, MySQL, SQL Server, Oracle, Jenkins, GitLab, GitHub).

Ces libellés sont une base maintenue à la main à partir des noms de produits et de leurs
variantes d'usage courant ; ils ne prétendent pas remplacer les noms de produits des éditeurs.
Les graphies qui comptent pour la recherche, notamment les variantes avec tiret (`ios xe` et
`ios-xe`), restent des propositions distinctes.

## Couche sociétés cotées validée

Le pilote du 18 décembre 2026 a testé 50 sociétés cotées (voir
`docs/PILOTE-SOCIETES-COTEES.md`). Seuls les mots-clés ayant touché un titre de sécurité
pertinent dans notre historique sont promus dans `SOCIETES_COTEES_VALIDEES` :
**14 sociétés, 21 mots-clés**. Saisir `Microsoft` propose `microsoft sharepoint` ; `Siemens`
propose `siemens simatic`, `simatic`, `siemens desigo`, `siemens scalance` ; `MediaTek`
propose `mediatek` ; `Schneider Electric` propose quatre termes ; etc. Les alias
`Dassault Systèmes`, `Foxconn`, `Hon Hai`, `Microsoft Corporation` ou `MediaTek Inc` sont
reconnus. `societe_cotee_connue()` donne le nom canonique. Les 222 autres candidats du
pilote restent dans le JSON expérimental et ne sont pas injectés dans les suggestions.

## Couche des récoltes de vulnérabilités

`CATALOGUE_RECHERCHE` expose les résultats des deux récoltes locales du 18 décembre
([FAILLES-2026.md](FAILLES-2026.md), [FAILLES-2025.md](FAILLES-2025.md)), séparés du
catalogue historique pour garder leur provenance :

- **54 termes 2026** ayant une preuve de vulnérabilité et au moins un titre local :
  Chrome, Linux kernel, macOS, Android, Firefox, Langflow, n8n, vLLM, Grafana, Keycloak,
  Visual Studio Code, FortiMail, Acronis Backup, etc. ;
- **16 preuves externes fortes 2026** sans titre local dans la courte fenêtre observée mais
  avec assez de signaux KEV/GitHub : Catalyst SD-WAN Manager, JFrog Artifactory, Plex Media
  Server, FortiSandbox, Open WebUI, etc. ;
- **29 candidats 2025** retenus après recoupement 2026 et contrôle manuel : visionOS, tvOS,
  watchOS, Microsoft Office, Safari, VMware Workstation, 7-Zip, WinRAR, FortiNDR, etc.

Le terme `n-able n-central`, présent dans les deux listes 2026, n'est compté qu'une fois.
`Google Chrome` propose les deux mots-clés réellement observés `google chrome` et `chrome`.
`opentext` et `tsmc` sont restés exclus (actualité marché, pas vulnérabilité de stack) ainsi
que les mots génériques `next`, `tar`, `payload`, `mcp`, `kernel`, `api`, `crypto`,
`cryptography`. Les 220 candidats sans titre local hors la liste des preuves externes
restent expérimentaux dans `pilote-societes-cotees-resultats.json` et ne sont pas proposés.

## Règles de proposition

- nom exact ou alias connu (casse, accents, espaces et ponctuation souples) → liste ordonnée
  du produit ou de la société validée, à concurrence de la limite demandée par l'interface ;
- préfixe d'au moins trois caractères qui ne désigne qu'un seul produit → même liste pendant
  la frappe ; un préfixe ambigu comme `Cisco` ne choisit rien à la place de l'utilisateur ;
- les mots déjà saisis sont exclus (comparaison sans casse autour de la ponctuation ; deux
  variantes avec et sans tiret restent distinctes) ;
- nom inconnu assez long et distinctif → seule sa forme normalisée est proposée (par exemple
  `Acme Sécurité` → `acme securite`) ;
- mot manifestement trop général (`security`, `cloud`, `server`, `suite`, etc.), nom vide ou
  préfixe trop court → aucune suggestion.

La fonction `suggestions_pour(nom, deja=(), limite=8)` retourne un tuple de chaînes déjà
prêtes à proposer. `produit_connu(nom)` donne le nom canonique ou `None`.

## Interface et garde-fous

- Le libellé localisé `stack.suggestions` et jusqu'à huit boutons apparaissent sur deux
  rangées sous les champs « Nom affiché » et « Mots-clés » ; les neuf langues sont fournies.
- La recherche est locale, déterministe et limitée à 180 ms après la dernière frappe
  (`_stack_programmer_suggestions`). Les boutons sont reconstruits à chaque mise à jour.
- Cliquer ajoute le mot au champ des mots-clés, sans doublon de casse ni écrasement de la
  saisie existante. Il faut ensuite « Ajouter / mettre à jour » : un clic ne modifie ni la
  stack en mémoire, ni `perimetre.json`, ni le disque.
- Choisir une autre page annule la temporisation en attente ; un rappel tardif sur un
  cadre détruit ne fait rien.

## Limites et suite

- Le catalogue ne remplace pas les mots-clés spécifiques de l'organisation : il n'ajoute
  jamais ceux de l'utilisateur et ne les modifie pas.
- Pas d'apprentissage ni de tendance par produit à ce stade. Un enrichissement futur devra
  rester local et déterministe, ou faire l'objet d'un accord explicite s'il implique un
  service externe.
- Les preuves des récoltes sont datées du 18 décembre 2026 ; leur relecture devra être
  refaite quand l'historique local sera plus long. Les 220 candidats expérimentaux ne sont
  pas proposés tant qu'ils n'ont pas passé ce contrôle.

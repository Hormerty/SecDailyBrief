# Handover, 18 December 2026 (1.8.58 merged to main; 1.8.54 published, public history started 15 December 2026)

## Numéro publié 1.8.55 (19 décembre 2026)

L'utilisateur a rappelé que la dernière **release GitHub** est `v1.8.54` : le prochain
numéro publié doit être **1.8.55**, pas un numéro local intermédiaire. Les étapes locales
1.8.56 à 1.8.75 n'ayant jamais eu de release, elles sont repliées dans une seule entrée
`CHANGELOG` **1.8.55** cumulative, entre la section publique 1.8.54 et `Unreleased`. Les
numéros d'étape restent dans l'historique interne de ce handover et dans les archives
locales, mais ne seront pas publiés comme versions séparées. Les cinq déclarations de
version de l'app disent **1.8.55** (`bump_version.py --check` vert). La branche locale
`archive-avant-fusion-1.8.75` garde les commits antérieurs à l'aplatissement ; la version
finale est le seul commit au-dessus de `origin/main`.

Contrôles du commit final : **app Windows 723 passés /24 sautés (747)**, Linux **739 /8
(747)** ; `ruff`, `relire_tests` (58 acceptés), `bump_version --check` verts. Reconstruit
en local : archive standard 25 420 373 octets, SHA-256
`f2d8afe080daa648dab716e3b4fe77d76b3af881e16851b3b18afae6d432a75c` ; portable
25 420 475 octets, SHA-256 `1a8bb34c6319c2e9af963746b814f42160539b08de95aaf3de7a542256f40f4b`.
Installée dans `D:\SecDailyBrief\SecDailyBrief-1.8.55-win64` : exécutable 7 227 455 octets,
SHA-256 `54c829e59bca4ba28223f2f298bccf78acbbb86e98053bc5a6c00f59c54edbce`, FileVersion
1.8.55.0. L'ancienne installation locale 1.8.55 est archivée sous
`D:\SecDailyBrief-archive\ancien-local-1.8.55-win64` ; les deux tâches planifiées pointent
vers la nouvelle. **Publication effectuée** : revue indépendante `revue-1855` (agent
DeepSeek Harness) — verdict **aller** le 2026-12-19T13:58:36Z sur le commit de branche
`96bc66206192568897d70d781273067391fbe653`, arbre
`43cb024b815149e773d9076ff21ad1757e843faf`. PR #35 fusionnée par merge commit
`9686b76142002f0b63e71ed7038e55a8aec723b6`. Tag annoté `v1.8.55`
`cf0b21c3103fd2616cebf401a289fa3f753193ae` posé par `tools/etiqueter.py`, poussé ; le
workflow release `50496016340` a passé `revue`, `windows`, `linux` et `publier`. Release
GitHub **SecDailyBrief 1.8.55** (id 489135719) publiée le 2026-12-19T14:02:49Z, non
brouillon, non prérelease. Les quatre actifs publiés et `SHA256SUMS` concordent :
`SecDailyBrief-1.8.55-win64.zip` 26 061 740 octets / SHA-256
`8c39c4c40a9ceddfb04547d0005bee59f1a64dd15d0f9f694a66d3452faee07b` ; portable Windows
26 061 842 / `6469f44638bcca585938fb63c50a1b3fb9e7a888766e46fc064e7c6dcbc56c61` ; Linux
26 046 785 / `107c1cbb3655a1e6a94af4faa9cb4f7b43f2c81eaeafd8089997f97af832dcf3` ; Linux
portable 26 046 715 / `58a7761062e53fe369d6225aefbabec1d2a8096a478d824b4f0f743a6294c648`.
Tests et CodeQL post-fusion verts, 0 alerte Code Scanning ouverte sur les deux dépôts.
Le moteur a été fusionné par PR #64 en `3c3b9ca75c141d24aabf04d54e58c03a755e9e63` ; ses
contrôles post-fusion sont verts. Aucun autre numéro ne doit être publié.

## Version unique 1.8.75 après fusion de l'historique local (19 décembre 2026)

L'utilisateur a demandé de fusionner toutes les versions locales en une seule avant
publication. Les commits locaux jamais poussés (14 dans l'app, 2 dans le moteur) ont été
écrasés en **un seul commit par dépôt** au-dessus de leur `origin/main` respectif. Le
contenu est exactement l'état livré en 1.8.75 ; les anciens commits restent accessibles
localement via la branche `archive-avant-fusion-1.8.75` dans chaque dépôt. Aucun historique
déjà public n'a été réécrit. `CHANGELOG.md` ne présente plus qu'une entrée publiée cumulée
1.8.75 (les étapes 1.8.72 à 1.8.74 n'ont jamais été publiées séparément) ; les détails par
étape restent dans ce handover. L'état final a été reconstruit : archive standard 25 423 874
octets, SHA-256 `98b522a92a36c80843fe70cb531e30fb414876618ac03bcb68e396e2092b775b` ;
portable 25 423 976 octets, SHA-256
`a6ce12b136980683f4f0980e23db7bc370130126f1515a197354efbb5efaa59d`. Exécutable installé
dans `D:\SecDailyBrief\SecDailyBrief-1.8.75-win64`, 7 227 455 octets, SHA-256
`a6c6c0b618a9767d7559db3fe9eff581a2cb80fccd7dd6434a9ef3325335884d`, FileVersion 1.8.75.0.
L'installation précédente est archivée sous `D:\SecDailyBrief-archive\avant-fusion-1.8.75`.
Les versions 1.8.72 à 1.8.74 ne sont pas publiées. **Aucun push GitHub effectué** : la
publication reste à demander explicitement. `main` local = un commit d'avance sur `origin`
pour chaque dépôt.

## Suggestions de stack branchées et récoltes versées au catalogue (1.8.75, 19 décembre 2026)

L'utilisateur a demandé de traiter le chantier antérieur `suggestions-stack-2026-12-18`
avant toute publication. La branche locale `suggestions-stack-ui-2026-12-19`, créée depuis
le `main` 1.8.74, reprend les fichiers du chantier puis les branche :

- `suggestions_stack.py` : catalogue historique de 57 produits /257 mots-clés inchangé pour
  ses tests et sa provenance. Nouveau `CATALOGUE_RECHERCHE` de 99 produits /100 mots-clés,
  séparé : 54 termes 2026 avec preuve + titre local, 16 preuves externes fortes 2026
  (n-able n-central dédoublonné), 29 candidats 2025 retenus. `Google Chrome` propose
  `google chrome` et `chrome` ; `Open WebUI` propose `open-webui`. Les 220 candidats sans
  titre local hors preuves externes restent expérimentaux. `opentext`, `tsmc` et les mots
  génériques restent refusés. `TOUS_PRODUITS` = 156 produits, 357 mots-clés produits +21
  sociétés cotées validées (14 sociétés) = 378 mots-clés proposables. Les alias communs
  (Chrome, VS Code, Microsoft 365 Copilot, Mac OS, BIG-IP, NextJS, 7zip, etc.) sont ajoutés.
- Interface `assistant.page_stack` : après 180 ms d'anti-rebond, `_stack_maj_suggestions`
  affiche le libellé localisé `stack.suggestions` et jusqu'à huit boutons (grille 4
  colonnes). Un clic appelle `_stack_ajouter_suggestion`, ajoute au champ des mots-clés sans
  doublon ni écrasement, ne modifie pas `stack`, `perimetre` ou le disque. La trace est
  posée sur les deux champs ; les temporisations antérieures sont annulées et un rappel sur
  cadre détruit ne fait rien. Géométrie Tk mesurée : 760×552, formulaire 453×240, les jeux
  QRadar (6), Fortinet (7), Box (8), Siemens et Palo Alto (4) tiennent dans 680 px.
- Textes `stack.suggestions` ajoutés aux neuf langues. Docs `SUGGESTIONS-STACK`, `FAILLES-2025/2026`
  et `PILOTE-SOCIETES-COTEES` mises à jour pour dire ce qui est livré et ce qui reste
  expérimental ; README et `docs/TESTS.md` complétés.
- Garde-fous : `ruff` vert, `relire_tests` 58 littéraux acceptés (8 noms de catalogue du
  chantier + anciens), `bump_version --check` vert. Suite Windows **723 passés /24 sautés
  (747)**, Linux **739 /8 (747)**. Moteur non touché (dernier relevé 321 /2).
  Version **1.8.75**. Les commits d'étape avant fusion (`578b704c…` pour l'app,
  `eb946aad…` pour son commit de fusion, `2f274c0…`/`9abc3ba…` pour le moteur) restent
  accessibles via `archive-avant-fusion-1.8.75`. Après fusion et reconstruction : archive
  standard 25 423 874 octets, SHA-256
  `98b522a92a36c80843fe70cb531e30fb414876618ac03bcb68e396e2092b775b` ; portable
  25 423 976 octets, SHA-256 `a6ce12b136980683f4f0980e23db7bc370130126f1515a197354efbb5efaa59d`.
  Installée dans `D:\SecDailyBrief\SecDailyBrief-1.8.75-win64` (exécutable 7 227 455 octets,
  SHA-256 `a6c6c0b618a9767d7559db3fe9eff581a2cb80fccd7dd6434a9ef3325335884d`, FileVersion
  1.8.75.0). L'archive PyInstaller contient `secdailybrief.suggestions_stack` ; l'ancienne
  installation est archivée sous `D:\SecDailyBrief-archive\avant-fusion-1.8.75`. Les deux
  tâches planifiées pointent vers ce dossier et 1.8.74 reste à côté. Aucun push GitHub.
  La branche historique `suggestions-stack-2026-12-18` reste sur disque, dont le contenu est
  désormais repris et intégré ici.

## Cadre supérieur et filets du JPG (1.8.74, 19 décembre 2026)

L'utilisateur a relu l'aperçu JPG page 1 : le cadre supérieur `AT A GLANCE` manquait par
rapport au PDF, et deux petites barres rouge/orange apparaissaient sous le filet bleu du
titre. `jpg_rapport._Pages.cadre_synthese` dessine maintenant un cadre `#fbfcfe` bordé
`#b8c6d8` avec cinq cartes (Items 412, Distinct CVEs 205, Critical 92, Important 151,
Sources 67/199 dans le rapport du jour), la ligne Window et les diagnostics d'en-tête
(totaux, TTP/acteurs, sources en erreur/silencieuses). `rendre` retire ces diagnostics des
blocs du corps pour ne pas les répéter. Les deux traits `_ROUGE` et orange sous la ligne
bleue ont été supprimés ; seul le filet bleu reste. Le libellé `AT A GLANCE` reste à
gauche au-dessus du cadre, comme dans le PDF.
Rendu complet du 19 décembre : 22 pages,
8 022 693 octets (contre 7 968 821 avant le cadre), revue visuelle pages 1, 2 et dernière.
Tests ciblés JPG : 3 passent, dont le nouvel espion de `cadre_synthese` et le contrôle
pixel qu'aucune barre rouge ne subsiste sous le titre. Version **1.8.74**. Suite complète
app Windows **694 passés / 24 sautés**, Linux **710 / 8** (718) ; moteur inchangé 321 / 2.
`ruff`, `relire_tests` (50 acceptés) et `bump_version --check` verts. Commit
`a551b1d6f979c47d391b267721a631b3e5492a50`, fusionné dans le `main` local en
`617a538e6ab66621669ab83be31ef82afa24a5e5` (branche
`jpg-cadre-superieur-2026-12-19`). Archive standard : 25 410 889 octets, SHA-256
`89cb85f961044d716ba6c429fb5c25eaa8ff1a3cad463fdedc39d65723535b05` ; portable 25 410 991
octets, SHA-256
`9073c22aec9b17d58faeebb3b2e47489963009ea3fe23b57b85a05891dac4a8e2`. Installée dans
`D:\SecDailyBrief\SecDailyBrief-1.8.74-win64` (exécutable 7 215 776 octets, SHA-256
`2830e20581d1ccdda0009c212c532909134c9b6ae434e2bcf5f93643e62a8c01`, FileVersion
1.8.74.0). Les deux tâches pointent vers ce dossier ; 1.8.73 reste à côté. Aucun push
GitHub effectué (`main` local en avance de 10 commits sur `origin`). Aucun e-mail de test.

## Formats de rapport multiples : texte, HTML, PDF et JPG (1.8.73, 19 décembre 2026)

Demande utilisateur : l'écran de planification ne proposait que deux boutons radio Texte ou
PDF ; il veut HTML et JPG en plus, avec des liens cliquables, et pouvoir cocher plusieurs
formats. La branche locale `formats-rapport-multiples-2026-12-19` (basée sur le `main` local
encore non poussé de 1.8.72) ajoute :

- `config.FORMATS_RAPPORT = ("texte", "html", "pdf", "jpg")` et
  `FORMATS_RAPPORT_DEFAUT = ("texte", "html")`. `format_rapport` accepte une liste non vide
  sans doublon ; les anciens scalaires `"texte"` (texte + HTML) et `"pdf"` (PDF seul) restent
  lisibles. `formats_effectifs`, `formats_vers_env` (une liste porte une virgule finale pour
  distinguer `["texte"]` de l'ancien `"texte"`) et `formats_depuis_env` sont les helpers
  uniques. `runner` envoie REPORT_FORMAT, `__main__` installe la greffe pour le mode rapport.
- `assistant.page_planification` affiche quatre `Checkbutton` dans `self.vars_format` et
  `_collecter_canaux` écrit la liste dans l'ordre canonique ; textes dans les neuf langues
  (`courriel.format.{texte,html,pdf,jpg}`, `.aide`). Un JPG est une image sans liens : il
  ajoute automatiquement le corps HTML cliquable, et l'aide UI le dit.
- `formats_rapport.installer(module, formats)` remplace l'ancien greffon PDF côté application.
  `composer_message` : Texte et HTML sont des corps `multipart/alternative` (ou un seul
  `text/plain`/`text/html`), PDF et JPG des pièces jointes `multipart/mixed`. Un échec PDF ou
  JPG omet seulement cette pièce ; si aucun corps n'était choisi, le message texte+HTML
  d'origine reste le repli. `pdf_rapport.installer` reste l'ancien helper testé, inchangé.
- `jpg_rapport.construire_jpg(texte, titre)` : pages RGB 1240×1754, JPEG qualité 75
  sous-échantillonnage 4:2:0, titres/sections bleus encadrés, origines bleu foncé, critiques
  rouge bordeaux, importantes ambre, liens source en bleu ; pied « SecDailyBrief · JPEG » et
  numéro de page. Noms `SecDailyBrief-YYYY-MM-DD-01.jpg`, `-02.jpg`… ; 22 pages et
  7 968 821 octets mesurés sur le rapport du 19 décembre, en 3,2 s environ. Garde-fous :
  `MAX_PAGES = 60`, `MAX_OCTETS = 12_000_000` ; au-delà ValueError -> pièce omise, HTML
  cliquable automatique toujours envoyé. Pillow 13.0.0 passe de dev à runtime
  (`requirements.txt`, `pyproject.toml`), `requirements-ci.lock` inchangé car il le contenait
  déjà. Revue visuelle des JPG pages 1, 9 et 22 : lisible, couleurs et bandeaux présents.
- Assemblage mesuré sur le vrai rapport avec les quatre formats : 25 parties, texte 100 266
  octets, HTML 173 414 octets et 579 ancres, PDF 293 489 octets, 22 JPG (7,97 Mo bruts),
  message encodé 11 686 305 octets (11,14 MiB), 5,4 s.

Tests du lot : **app Windows 693 passés / 24 sautés (717), Linux 709 / 8 (717)** ; moteur
inchangé 321 / 2. `ruff` app vert, `relire_tests` 50 littéraux acceptés (2 messages de
journal JPG/PDF ajoutés aux exceptions), `bump_version --check` vert. Docs README,
EDITIONS, TESTS, RELEASE et CHANGELOG mises à jour. Commit
`78899a5d98dc85fac06a30c81f8d4c8edb29b006`, fusionné dans le `main` local en
`82d9331550506820560b73706620644fce10e994` (branche
`formats-rapport-multiples-2026-12-19`). Version **1.8.73** construite :
archive standard 25 408 690 octets, SHA-256
`e06f25c2d43447391505befb48bc4e6773e5d2754d3ada5f11ebb72448d575c4` ; portable
25 408 792 octets, SHA-256 `5745fb35d75623e9c771d9e83173c3c8dbe61ed49966499324519ac912788310`.
Installée dans `D:\SecDailyBrief\SecDailyBrief-1.8.73-win64` (exécutable 7 213 645 octets,
SHA-256 `472109a480e5ded1f86f0a0718f2ee8325261e6e6a7f72ee91f9053b19873680`, FileVersion
1.8.73.0). Les deux archives portent `LICENSE` et `NOTICE` ; PyInstaller a traité les hooks
Pillow et l'archive contient `secdailybrief.formats_rapport`, `jpg_rapport`, `PIL.ImageDraw`
et `PIL.ImageFont`, avec `_internal\PIL\_imaging.cp312-win_amd64.pyd` et
`_imagingft.cp312-win_amd64.pyd`. Les deux tâches planifiées pointent vers ce dossier ;
1.8.72 reste à côté. Aucun e-mail de test envoyé. **Aucun push GitHub effectué** : `main`
local est en avance sur `origin` (7 commits app, 2 moteur).

## Licence Apache 2.0 des deux dépôts (1.8.72, 19 décembre 2026)

L'utilisateur a choisi **Apache License 2.0** après avoir comparé MIT, AGPL et PolyForm
Noncommercial. Le `LICENSE` des deux dépôts a été remplacé par le texte officiel
`https://www.apache.org/licenses/LICENSE-2.0.txt` (11 358 octets, SHA-256
`cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30`). Le changement vaut
pour les nouvelles versions (app **1.8.72**) ; les commits déjà publiés sous MIT restent MIT
pour qui les a reçus.

Ajouté dans chaque dépôt : `NOTICE` (origine GitHub et crédit mutuel app/moteur),
`CONTRIBUTING.md` (contribution entrante sous Apache 2.0 sans CLA ni cession de droits ;
sign-off DCO demandé ; conservation de LICENSE/NOTICE et marquage des modifications).
Registre des auteurs vérifié : seuls Hormerty et des bots (dependabot, noursecbot) dans
l'historique ; aucune contribution humaine tierce à faire autoriser. App : `About` et
`pyproject.toml` disent Apache-2.0 ; archives Windows/Linux copient maintenant `NOTICE` ;
READMEs, brouillons de lancement et feuille de coûts mis à jour. `AUDIT.md` et les anciens
CHANGELOG restent historiques et parlent de MIT.

Contrôles : app Windows **680 passés / 24 sautés** (704), Linux **696 / 8** (704), moteur
**321 passés / 2 sautés** (323). `ruff` app vert, `tools/relire_tests.py` vert
(48 littéraux acceptés), `bump_version.py --check` vert ; le nouveau test moteur passe
`ruff`, le dépôt moteur garde ses 186 constats `ruff` antérieurs hors porte CI. Commit app
local `d89f72a295e7e09fdf1dedfdefa99268613851a3`, fusionné dans le `main` local en
`99b77753f330f948097a0814a5cbea13bb1db065` ; commit moteur
`2f274c0e288c1d23743f88a09969067f6edaedb1`, fusionné en
`9abc3baed19888b820cba24a8dd63edd1deca734`. Branches locales
`licence-apache-2-0-2026-12-19` conservées. **Aucun push GitHub effectué** (règle
workspace) : `main` local est en avance de 3 commits sur `origin` pour l'app, de 2 pour le
moteur.

Version **1.8.72** construite localement : les deux archives contiennent `LICENSE`
(SHA-256 Apache canonique `cfc7749…523d30`) et `NOTICE`. Archivée standard :
24 299 832 octets, SHA-256 `a94684fde30f65d25ee7a966a099c0184949fbf5f122edd958c450cf63134f57` ;
portable SHA-256 `b2b7732bdb7bbc56676e99edefc9bdf2f22d272571b9a59472b0b9447cc3c541`.
Installée dans `D:\SecDailyBrief\SecDailyBrief-1.8.72-win64` (exécutable 7 137 132 octets,
SHA-256 `fe04c23d19131034959239be983c50bc944f4dc0f50fb188e3ac049aba0d5396`, FileVersion
1.8.72.0). Les deux tâches pointent vers ce dossier ; 1.8.71 reste à côté. Aucun e-mail de
test envoyé. Prochaine étape : proposer la publication GitHub des commits locaux.

## Couleurs, titres centrés et badges critique/actif du PDF (1.8.71, 19 décembre 2026)

L'utilisateur veut le titre centré, un PDF plus coloré et les alertes critiques ET actives
mises en évidence par un logo ou un équivalent. Dans `pdf_rapport.py`, `entete` (15 pt) et
`titre_section` (12,5 pt) sont centrés ; le titre principal est bleu foncé, les grands
titres sont dans un bandeau bleu clair plus soutenu `#d8ecfa` bordé `#4b8fbd`.
`_colorer_alertes` ne s'applique qu'aux lignes de corps commençant par `- ` : pastille
rouge + badge rouge `#b42318` blanc pour `[CRITICAL]`, badge orange `#c2410c` blanc pour
`[ACTIVE]`, badge ambre `#ffe2a8` pour `[IMPORTANT]`. Les tags texte et les URL restent
échappés par `_ligne_en_xml` ; le rapport texte brut ne change pas. Un test couvre les
badges, l'échappement et le fait qu'un paragraphe libre n'est jamais décoré. Revue visuelle
page 1 : le rouge/orange/ambre ressort nettement, les badges sont bien espacés. Version
**1.8.71**, PR #34 fusionnée en `7cc3d507d735afa6c900d6343e5a3e8f4e321d90`, reconstruite
et installée dans `D:\SecDailyBrief\SecDailyBrief-1.8.71-win64` (exécutable 7 137 128 octets,
SHA-256 `0158f7dc97ecc63e5cccb9f24a554293e50cb632c78e9bd6eccf428565a01064`, FileVersion
1.8.71.0). Les deux tâches pointent vers ce dossier ; 1.8.70 reste à côté. PDF de contrôle :
`D:\SecDailyBrief-2026-12-19-couleurs.pdf`. Aucun nouvel e-mail de test envoyé.

## Cadres des grands titres de section PDF (1.8.70, 19 décembre 2026)

L'utilisateur a envoyé une capture de `YOUR STACK (BOX · SLACK · …)` et demandé que ce titre
soit lui aussi dans un cadre. Le style `titre_section` reçoit désormais fond bleu clair
`#eaf1f8`, bord `#86a0b8`, padding, coins légèrement arrondis et plus d'espace avant/après.
Le changement s'applique à tous les grands titres (TOP PRIORITIES, ALERTS, STACK, EUROPEAN
FOCUS, etc.), pas seulement à YOUR STACK. Les en-têtes d'origine foncés restent le niveau
du dessous ; le titre de section du pied encadré (`style_pied_titre`) a été reparenté au
corps pour ne pas hériter d'un deuxième cadre. Un test vérifie le fond, la bordure et l'air
du titre YOUR STACK. Revue visuelle sur le PDF du 19 décembre (pages 1, 25, 28), toujours
28 pages. Version **1.8.70**, PR #33 fusionnée en
`841051523ab3cf7b922c7e83e23d1ef2b40afd58`, reconstruite et installée dans
`D:\SecDailyBrief\SecDailyBrief-1.8.70-win64` (exécutable 7 136 452 octets, SHA-256
`f5a169dd753cc8419c37eb00037d777b54e8d0021ca6d4d2983392ec001af900`, FileVersion
1.8.70.0). Les deux tâches pointent vers ce dossier ; 1.8.69 reste à côté. PDF de contrôle :
`D:\SecDailyBrief-2026-12-19-titres.pdf`. Aucun nouvel e-mail de test envoyé.

## Pied de rapport PDF : statistiques, signature et annuaire (1.8.69, 19 décembre 2026)

Trois retours de l'utilisateur sur le PDF : le bloc `EXPLOITED BY VENDOR` / `TREND` doit
être dans un cadre, la dernière ligne `Generated automatically by SecDailyBrief` doit
être centrée et mise en évidence, et la liste des pays du `NATIONAL CERT & TRUSTED
SOURCES` doit être plus petite mais visible.

Dans `pdf_rapport.py`, les deux sections de statistiques finales forment maintenant un
tableau encadré (fond `#f8fafc`, bord `#b8c6d8`, marges internes) conservé ensemble par
`KeepTogether`. La signature a son propre style : 10,5 pt contre 8,7 pt pour le corps,
centrée, bleu foncé `#17365d`, après un filet. L'annuaire des pays utilise 7,2 pt / 9,2 pt
d'interlignage et un gris bleuté plus discret. Un test de régression vérifie le cadre, le
centrage et les tailles. Revue visuelle du PDF du 19 décembre : page 27 pour l'annuaire
compact, page 28 pour le cadre et la signature. Version **1.8.69**, PR #32 fusionnée en
`48add4479757b9b5bf0971dba620514c37f1b05e`, reconstruite et installée dans
`D:\SecDailyBrief\SecDailyBrief-1.8.69-win64` (exécutable 7 136 371 octets, SHA-256
`24c52f65415ba72954e4a22a918e899fe099771509a9de56d558351268b4a70a`, FileVersion
1.8.69.0). Les deux tâches pointent vers ce dossier ; 1.8.68 reste à côté. PDF de contrôle :
`D:\SecDailyBrief-2026-12-19-pied.pdf`. Aucun nouvel e-mail de test envoyé.

## Hiérarchie des origines de sources dans le PDF (1.8.68, 19 décembre 2026)

L'utilisateur a signalé que les en-têtes d'origine (`DNSC (Roumanie) (1)`, etc.) se
confondaient avec la longue liste d'alertes. Dans `pdf_rapport.py`, `sous_section` utilise
désormais une bande pleine largeur bleu foncé `#24557a`, texte blanc, 9.6/12.4 pt, 11 pt
d'avant et 6 pt d'après, bordure et marge internes. Les grands titres de catégorie et
les rubriques pays gardent leur hiérarchie propre. Un test vérifie fond, contraste,
espacement et bordure. Revue visuelle sur le PDF du 19 décembre (pages 2 et 10) : origine
et alertes nettement séparées ; 28 pages au lieu de 27 grâce à l'espace ajouté.
Contrôle : 42 tests PDF/synthèse passent. Version **1.8.68**. Pas encore fusionnée,
PR #31 fusionnée en `d5cc6441cfefed5918d802d2293faba5549b0c04`, puis version reconstruite
et installée dans `D:\SecDailyBrief\SecDailyBrief-1.8.68-win64` (exécutable 7 134 529 octets,
SHA-256 `554e85776c1cff3c5603e63640bd1ee049b93556de8561a4e4ee456cad6490c1`, FileVersion
1.8.68.0 ; archive 24 296 392 octets). Les deux tâches planifiées pointent vers ce dossier ;
1.8.67 reste à côté. Aucun nouvel e-mail de test envoyé. PDF de contrôle :
`D:\SecDailyBrief-2026-12-19-sources.pdf` (28 pages).

## Cadre du bandeau PDF (1.8.67, 19 décembre 2026)

L'utilisateur a relu le PDF reçu le matin et demandé que la partie sous les compteurs
(`Window: …`, totaux du moteur, TTP/acteurs, `Sources in error`, `Silent sources`) soit
elle aussi dans un cadre. Dans `pdf_rapport._bloc_synthese`, le tableau des cinq compteurs,
la ligne Window et toutes les lignes de diagnostic sont maintenant dans un même cadre
bordé. `fabriquer_histoire` retire ces lignes du corps pour ne pas les afficher deux fois.
Un test de régression vérifie la présence du cadre et des diagnostics ; le PDF du
19 décembre a été régénéré et relu visuellement (page 1, 27 pages) :
`D:\SecDailyBrief-2026-12-19-cadre.pdf`. PR #30 fusionnée en
`06cfbc5f350019e4abaf75c5a4edc82439e5c1dc`, version reconstruite et installée dans
`D:\SecDailyBrief\SecDailyBrief-1.8.67-win64` (exécutable 7 134 414 octets, SHA-256
`7d5ab804df49c6ff931ba82ea3bdae0ec7906de01972cd2ee6d6208420058857`, FileVersion
1.8.67.0). Les deux tâches pointent vers ce dossier ; 1.8.66 reste à côté. Aucun nouvel
e-mail de test n'a été envoyé : le prochain rapport quotidien utilisera 1.8.67.

## Refus d'écrasement du preview et statut CERT Santé (1.8.66, 18 décembre 2026)

L'utilisateur a signalé le dernier échec du journal : à 17:33:56, le preview installé 1.8.65
a écrit `preview.html` puis `os.replace(preview.txt…)` a levé `PermissionError [WinError 5]`.
À la vérification, aucun processus ne verrouillait plus `preview.txt` ni `preview.html`
(ouverture exclusive réussie), aucun attribut ReadOnly, aucun temporaire restant. Le HTML
était à jour à 17:33:56, le TXT restait à 17:24:15 : échec d'un remplacement sous verrou
transitoire (lecteur, indexeur ou antivirus), pas disque plein ni droits permanents.

Deux corrections moteur dans la PR #63, fusionnée en
`90bd07b0e3277db2dd03a143f30a9736e32d767f` :

- `_write_text_atomic` refait `os.replace` jusqu'à 5 fois avec 50 ms de pause sur
  `PermissionError` ; si le verrou persiste, l'ancien fichier reste intact et le temporaire
  est supprimé. Tests : reprise après deux refus, échec durable sans perte d'ancien fichier.
- `source_statuses` filtre les sources `disabled` : l'ancienne ligne d'état de CERT Santé
  reste en base pour une future réactivation mais ne s'affiche plus dans le journal ni dans
  le bandeau « Broken sources ». Le rapport contredisait donc notre conclusion antérieure :
  il montrait encore CERT Santé comme cassée. Correction testée par source temporaire
  désactivée + source saine.

Moteur : 320 passés, 2 sautés ; `_check_veille.py` vert. Application ré-épinglée
`vendor/veille.py` 354 820 octets, version **1.8.66**, branche `reprise-preview-2026-12-18`.
PR #29 fusionnée en `915dce5a592fa59d5bfea9618b76c638e2462472` ; version reconstruite et
installée dans `D:\SecDailyBrief\SecDailyBrief-1.8.66-win64` (exécutable 7 133 742 octets,
SHA-256 `0e5c73d51a18f6c082d015ffb12b70d07606e3da3b797c74b3ace7abed18fc6f`, FileVersion
1.8.66.0 ; archive 24 295 268 octets). Les deux tâches pointent vers ce dossier ; 1.8.65
reste à côté. Preview réellement relancé depuis l'exécutable installé à 20:35:46 : code 0
en 115,6 s, HTML et TXT écrits à 20:37:41–42, aucun temporaire restant, journal sans
« Sources en panne » et rapport sans CERT Santé ni bandeau « Broken sources ».

## Finitions PDF Orca (1.8.65, 18 décembre 2026)

Revue du PDF réellement reçu (`D:\SecDailyBrief-2026-12-18.pdf`, 36 pages) : le bloc
AT A GLANCE ne répète plus les priorités (une seule occurrence dans le corps), les fiches
Orca sont en pages 18-19, sans Markdown brut ni erreur CERT Santé. Deux défauts de mise en
page corrigés : les titres de section/source restaient seuls en bas de page 18, ReportLab
n'implémentant pas `ParagraphStyle.keepWithNext` ; `fabriquer_histoire` garde désormais la
chaîne des titres avec le premier élément suivant, pour toutes les rubriques. Le moteur PR
#62 (`664c4021cdc0770a87cd36251ebd81f61974a4e4`) tronque les libellés Orca à une frontière
de mot, sans deux-points après l'ellipse, et place chaque URL source sur la ligne suivante.
Application version **1.8.65**, branche `pdf-finitions-orca-2026-12-18`. Suite complète
rejouée : Windows 674 passés, 24 sautés ; Linux 690 passés, 8 sautés. Fusionnée par la PR #28
en `780c762dd6f9027dfdb04324da304264aa7188f9`, puis reconstruite et installée localement :
`D:\SecDailyBrief\SecDailyBrief-1.8.65-win64` (exécutable 7 133 462 octets, SHA-256
`c9bf4f5b89acb32cc8463b1ea5112e22e2caf322c5bffb4828ae1c9eab1e79b5`, FileVersion 1.8.65.0 ;
archive `D:\SecDailyBrief-build\dist\SecDailyBrief-1.8.65-win64.zip`, 24 294 300 octets,
SHA-256 `df49c66c7c4cc83f62c7be83d8629bb28805eb5d28f150097f54a52dc2867a5d`). Les deux
tâches planifiées pointent vers ce dossier. 1.8.64 reste à côté, pour revenir en arrière.
La vérification a été régénérée depuis un aperçu 1.8.65 et contrôlée aux pages 18-19 : les
titres sont avec la première fiche, les libellés sont coupés au mot et chaque URL est sur sa
ligne. Le PDF de contrôle est `D:\SecDailyBrief-2026-12-18-verification-1.8.65.pdf` ; aucun
nouvel e-mail n'a été envoyé pour cette correction.

## Construction locale, installation 1.8.64 et premier envoi réel (18 décembre 2026)

Sur demande explicite de l'utilisateur, l'application **1.8.64** a été construite depuis `main`
(`6a02f81a0cc73969c87d64ac09a80c1871885cef`) avec `build\build.ps1`, sans tag ni release.
Archive `D:\SecDailyBrief-build\dist\SecDailyBrief-1.8.64-win64.zip`, 24 292 999 octets,
SHA-256 `4bb625e678a971c2df3ef4170637a9f163789f4c480a40c774df0486b347de00` ; exécutable
7 133 233 octets, SHA-256 `75d52f5a59e86a1453e79e20a4f779fd710a94b5c537926d10fc30ced5ba6559`,
FileVersion 1.8.64.0. Copié dans `D:\SecDailyBrief\SecDailyBrief-1.8.64-win64` ; les deux tâches
planifiées pointent vers ce nouvel exécutable (arguments inchangés `--run --planifie` et
`--alerte --planifie`). 1.8.57 reste à côté, pour revenir en arrière.

Le 18 décembre le rapport quotidien principal était déjà parti à 07:02 avec 1.8.57 : un
`--run --planifie` sur 1.8.64 a donc correctement répondu « already sent » sans nouvelle
livraison. Pour un vrai test de bout en bout sans modifier ce garde, un profil d'édition
ponctuel `orca-observation` (titre « Observation Orca ») a été créé dans `editions.json`.
L'exécutable installé a lancé `--run --edition orca-observation --planifie` à 17:00: collecte
de 126,1 s, journal `E-mail sent successfully.` à 17:02:38, code 0. Son rapport réel
`etats-editions\orca-observation\rapport.txt` contient la section AI INCIDENTS & AGENTS et
deux fiches Orca (ARTEX et Vite), la version 2026-12-16 et le commit
`ccbf1c4d3d44` ; le HTML n'a pas de Markdown Orca brut, ni d'erreur CERT Santé.
`etats-editions\orca-observation\orca_state.json` contient **274** empreintes : l'amorçage
réel est vérifié. Le `orca_state.json` du rapport principal reste absent tant qu'un run
quotidien principal n'a pas eu lieu ; le prochain déclenchement normal doit l'amorcer et
afficher les deux fiches récentes. Le profil et son état d'édition sont conservés pour
inspection ; aucun autre profil ne figurait dans `editions.json` auparavant.

## CERT Santé suspendu (1.8.64, 18 décembre 2026)

Le portail CERT Santé a migré vers `esante.gouv.fr` le 17 décembre 2026. Son nouveau flux
officiel `https://esante.gouv.fr/rss-alertes-vulnerabilites.xml` répond 200 avec une page
anti-robot Incapsula en HTML (212 octets, aucune entrée feedparser), y compris avec un
User-Agent de navigateur. La source est **temporairement désactivée** (`disabled: true`) et
ignorée par la collecte quotidienne, le mode alerte, `check_feeds` et `silent_sources` ;
sa fiche catalogue et son poids historique restent. Sources actives : 198 sur 199
(187 RSS + 11 API). Moteur PR #61 fusionnée en
`2801f443f5823232b4d3107500576ab5f722b794`, vendor ré-épinglé (353 624 octets), application
en **1.8.64**, branche `cert-sante-desactive-2026-12-18`. Pour réactiver : retirer `disabled`
de CERT Santé puis ré-épingler. Aucun tag, release, rebuild ni installation.

## Effacement de l'etat Orca (1.8.63, 18 décembre 2026)

La revue de la nouvelle surface persistante a trouve un oubli : `orca_state.json`, ecrit par
le collecteur Orca, n'etait pas dans la liste d'effacement local. Il y est ajoute, avec un
test de fumee qui cree le fichier puis verifie son absence apres « Supprimer toutes mes
donnees ». Branche `effacement-orca-2026-12-18`.

## Rendu Orca (1.8.61, 18 décembre 2026)

Le premier aperçu réel a révélé deux défauts de présentation : les résumés Orca contiennent
du Markdown (`**…**`, 405 fiches sur 497) et nos libellés de sources étaient coupés au
caractère 80. Le moteur retire désormais ces marqueurs et coupe proprement avec une
ellipse. PR moteur #60 fusionnée en `af14a00246eb1c69343a5e95aa1b8a7c412d39df`, ré-épinglée
dans l'application (vendor 353 059 octets), version **1.8.61**, branche
`finition-orca-2026-12-18`. Tests moteur : 316 passés, 2 sautés.

## Durcissement Orca (1.8.60, 18 décembre 2026)

Après la fusion et une revue du code, les fiches Orca mal formées sont ignorées proprement
(types `type`/`sources` non-listes, titre/résumé non textuel) et une erreur imprévue du
collecteur devient une erreur de source au lieu d'arrêter le rapport. Moteur PR #59 fusionnée
en `e3fe3c6b7b167591b79bc64d81bc87c2afad205c`, ré-épinglée dans l'application (vendor
352 848 octets), version **1.8.60**, branche `durcissement-orca-2026-12-18`. Tests moteur :
315 passés, 2 sautés. Pas de tag, release, rebuild ni installation.

## Orca — incidents IA, rapport seulement (1.8.59, 18 décembre 2026)

La source Orca AI Incident Archive est intégrée au moteur par la PR #58, fusionnée en
`502c0b480e564138d0d2fabfb0335e324cae2321` (branche `orca-incidents-ia-2026-12-18`). Le
collecteur résout le SHA de `main`, lit `dist/incidents.json` à ce SHA, filtre incident ou
vulnérabilité, confiance A/B, non contesté, IA confirmée, et rend les nouveaux id ou les
empreintes modifiées. Il n'écrit son état `orca_state.json` qu'après une livraison réussie ;
le premier passage amorce l'état sans inonder. Orca est une catégorie du rapport seulement :
jamais le mode alerte, jamais converti en score de notre moteur, pas compté dans les 199
sources. Chaque fiche affiche résumé, sources, confiance, type, licence CC BY 4.0, version
et commit ; le lien principal est la fiche Orca épinglée. L'application est ré-épinglée sur
ce moteur (vendor 352 375 octets), via la PR #22 de la branche `orca-incidents-ia-2026-12-18`,
et passe en **1.8.59**. Aucun tag, release, rebuild ni installation n'ont été faits.

The public repository was recreated from the clean tree for 1.8.52. Its Git history starts
here; the previous repository, with its history, tags and releases through `v1.8.51`, is kept
in the private archive `Hormerty/SecDailyBrief-archive`. References below to older commits,
tags and releases point to that archive. The engine repository is unchanged; 1.8.52 pinned
`d36e4b4`; 1.8.53 and 1.8.54 pin `2b49056`. After the pass 3 audit merged on 16 December 2026,
main pinned `1980c338`; after the security audit merged on 17 December 2026, main pinned
`fdd0f84`. After the 18 December audit, engine PR #57 merged in
`ce1aab75402fc59a70c16473ef140dd86debc87f`; the application is re-pinned on that merge commit
and its vendor is 343 578 bytes (see below).

## Archive locale datée et vue tendances (18 décembre 2026, 1.8.58)

Deux évolutions demandées le 18 décembre après l'examen de dépôts GitHub sont publiées par
la PR de la branche `archive-tendances-2026-12-18`, qui contient aussi le tri de l'audit
sécurité du jour et le registre `docs/EXAMENS-GITHUB.md`. `docs/ARCHIVE.md` décrit le format
et les limites.

- **Archive locale datée (7 dates)** : un JSON par jour (`archive/AAAA-MM-JJ.json`) est la
  source de vérité (HTML + texte du rapport envoyé) ; les pages datées et `index.html` sont
  reconstruites depuis ce JSON au clic sur **Archive**, sans relancer le moteur. Le sélecteur
  de date est vérifié contre la liste des dates et la liste par mois marche sans JavaScript ;
  bannière d'archive, liens précédent/suivant et `../rapport.html`. La rétention garde sept
  dates et supprime les fichiers sortants. Un jour n'entre qu'après un run réussi
  (`derniere_veille.json`) ; les éditions nommées et les aperçus ne sont pas archivés.
  `archive/` est retiré par « Effacer toutes les données locales ».
- **Vue tendances** : le bouton **Tendances** dessine (trame Tk) le volume des sept jours
  complets avant aujourd'hui avec la part critique en rouge, la part critique et la médiane,
  puis les trois sources les plus prolifiques et les trois sources des alertes critiques. Les
  chiffres viennent de `weekly_stats`, `trend_line`, `sources_line` du moteur épinglé ; la
  série quotidienne lit `stats.db` sur la même fenêtre [J-7, J) et le même
  `CRITICAL_THRESHOLD`.
- Contrôles : Windows **671 passés, 24 sautés** ; Linux **687 passés, 8 sautés**
  (695 tests collectés). `ruff check .` OK ; `relire_tests.py --exceptions` 44/44 ;
  `bump_version.py --check` 1.8.58 ; `tests/test_docs.py` OK. Nouveaux tests :
  `tests/test_archive_tendances.py` (13) et quatre tests de fumée du panneau (boutons,
  ouverture sans données, archive existante, dessin des barres).
- Version : **1.8.58** dans les cinq emplacements et dans le CHANGELOG. La branche, les
  correctifs d'audit et le registre sont poussés et fusionnés dans `main` ; pas de tag, de
  release, de reconstruction ni d'installation. L'installation locale reste 1.8.57.

## Publication 1.8.58 du 18 décembre 2026

La PR #20 a été fusionnée dans `main` par merge commit
`3f555e94173f6f97301d5b4b77595aade1aac885` ; `main` local et `origin/main` sont à ce
commit. Le moteur est à `ce1aab75402fc59a70c16473ef140dd86debc87f` (PR #57) et le vendor
ré-épinglé à 343 578 octets, SHA-256
`37a6618adf8a5917a9c542fc326d42d5c463026badaca699fad53da69376d2f2`. Le test de
compatibilité applicatif était rouge sur `fdd0f84`, puis vert après le ré-épinglage.

Rejeu final : Windows **671 passés, 24 sautés** ; Linux **687 passés, 8 sautés**
(695 tests). Après fusion, les workflows `tests` et `CodeQL` de `main` sont `success` ;
les alertes Code Scanning ouvertes sont 0 sur les deux dépôts. Aucun tag, release, rebuild
ni installation n'ont été faits pour 1.8.58 : l'installation locale reste 1.8.57 et la
procédure de tag attend une relecture indépendante.

## Sécurité : mémoire des audits de décembre et dette restante

Une session ne se souvient pas d'une autre. Au début de chaque session, lire, dans cet ordre :
`AGENTS.md` (racine du workspace), les sections « A new surface is reviewed before the commit »
et « What the December 2026 audits taught » de `docs/RELEASE.md`, ce handover, puis l'audit en
cours. Le moteur courant est fusionné en `ce1aab75402fc59a70c16473ef140dd86debc87f` (PR #57,
audit du 18 décembre) et l'application y est ré-épinglée ; `1.8.54` reste la version publiée.
`1.8.57` est la version locale fusionnée par la PR #18 en `63f51e5`, reconstruite depuis ce
`main` et installée dans
`D:\SecDailyBrief\SecDailyBrief-1.8.57-win64` ; les deux tâches planifiées pointent vers elle.
Ni 1.8.55, ni 1.8.56, ni 1.8.57 n'ont de tag ou de release ; 1.8.56 locale est remplacée par
1.8.57. La branche `synthese-editions-2026-12-17` a été poussée et fusionnée par la PR #18 le
18 décembre 2026 en `63f51e5` ; la PR #19 a ensuite fusionné la clôture documentaire en
`9977e0c5d1bdf4f3ddc15e3bbc0f6d24afd93e2c`. La PR #20 fusionne ensuite dans `main` la branche
`archive-tendances-2026-12-18` : archive, tendances, correctifs de l'audit du jour, mise à
jour du moteur et registre des examens GitHub.

Les seize motifs récurrents tirés des constats acceptés ou acceptés autrement de tous les
audits de décembre sont dans `docs/RELEASE.md` : filtre testé sur le cas facile, secret confié
au comportement par défaut d'une bibliothèque, borne non mesurée (temps et octets
décompressés), chemins d'échec et restaurations, liste manuelle des fichiers persistés,
validateur dupliqué, porte de contrôle incapable d'échouer, attente bloquante avant le délai,
test hors du chemin réel, affirmation absolue sans portée ni exception, et document épinglé,
référence ou plan pris pour une preuve d'implémentation, livrable testé tel que le
destinataire le reçoit, plafond de sûreté désactivé par défaut, et constat non reproduit sur
le chemin vivant. Les cinq derniers viennent des quatre audits du 17 décembre : complément
(affirmation, document), PDF quotidien (livrable), audit sécurité (plafond désactivé), audit
brief (reproduction et portée du correctif). Ils viennent de la relecture de
`AUDIT-COMPLET-2026-12-01.md`,
`AUDIT-2026-12-15.md`, `AUDIT-2026-12-16.md` et ses annexes `-A`, `-B`, `-C` (sans point
accepté), et `AUDIT-2026-12-16-passe3.md`, ainsi que des rapports racine hors dépôt
AUDIT-REPRISE-2026-12-03.md, AUDIT-SECURITE-2026-12-12.md et du brief BRIEF-Mode-A-2026-12-15.md
(brief, sans constat), `docs/AUDIT-2026-12-17-securite.md` et
`docs/AUDIT-2026-12-17-brief.md`. Les deux derniers motifs, ajoutés par l'audit sécurité du
18 décembre, disent qu'un diagnostic est lui-même un chemin d'échec dont la sortie est un
contrat, et qu'un état dérivé de la configuration se matérialise sous verrou puis disparaît
avec sa source.

L'audit sécurité reçu le 18 décembre 2026 est trié dans
`docs/AUDIT-2026-12-18-securite.md`. Il vise l'application `9977e0c` et le moteur `fdd0f84`.
Six défauts sont confirmés (MAJ-1, MAJ-2, MIN-1, MIN-2, MIN-3, MIN-5), MIN-4 est refusé avec
la sonde qui montre que les onze collecteurs API sont bien appelés et comptés dans l'alerte,
OBS-1 est une correction documentaire et OBS-2 un non-défaut. Les correctifs applicatifs
sont dans la PR #20, branche `archive-tendances-2026-12-18`, commit `2616c1b` ; ils
comprennent `--doctor` résilient et isolé par dossier, `--exposition` sans dialogue et erreurs
CLI sur stderr, l'état d'édition écrit seulement sous verrou, l'aperçu dans une copie
temporaire, la suppression du périmètre orphelin, le repli `nvd_api_key` pour `--exposition`,
la normalisation des URL de synthèse et l'avertissement du repli Helvetica. Le correctif
moteur MIN-1 (`655da94`) a été poussé et fusionné par la PR #57 en
`ce1aab75402fc59a70c16473ef140dd86debc87f` ; l'application a été ré-épinglée sur ce commit.
Le test de compatibilité applicatif était rouge sur `fdd0f84` et est vert sur le nouveau
vendor (343 578 octets). Aucun tag, release, rebuild ni installation n'a été fait pour
1.8.58. Le rapport complet et les preuves rouges/vertes sont dans le document de tri.

L'archive privée `Hormerty/SecDailyBrief-archive` reste accessible et contient l'historique
antérieur à la recréation du dépôt public : remises 1.8.32 à 1.8.51 et leçons acceptées plus
anciennes (contrat `check_links` en 1.8.33, trois tours de validation des hôtes en 1.8.35,
ascendance de l'épingle, masquage des petits secrets et plancher EPSS en 1.8.47). La consulter
en lecture seule pour les notes qui précèdent 1.8.52 ; ne jamais la rendre publique ni y pousser
de travail courant.

Dette de sécurité acceptée autrement, à reprendre par petits lots avec test rouge puis vert :

- **M-2** : 18 appels directs `session.get` restent hors de la politique HTTP commune ; ils
  visent des constantes HTTPS fixes. Les migrer vers un client unique, avec règles d'en-têtes
  et de redirections par API.
- **o-2** : la requête CPE utilise encore `keywordSearch` ; `cpeMatchString` n'a pas été mesuré
  sur l'API réelle. Le repli `approximatif=True` reste conservateur.
- **o-5** : 11 clés `panneau.versions` / `versions.*` n'existent qu'en français et en anglais ;
  les sept autres langues retombent sur l'anglais, ce qui est documenté.
- **Audit sécurité 17/12, C-3** : `contents: write` reste porté par le seul job qui pousse
  l'état sur `main.yml` et `alerte.yml`, jamais par le workflow ; séparer ce push dans un job
  à artefacts est un refactor hors de ce lot. Le test
  `test_les_workflows_ne_donnent_pas_ecriture_par_defaut` fige la portée actuelle.
- **Contrôles externes non rejoués** : audit OSV/PyPI, `bandit` (absent du venv), graphe
  PyInstaller complet, règles GitHub et actifs distants de la release. À refaire lors d'une
  publication.

Audit sécurité du 17 décembre 2026 reçu le même jour : le tri complet est dans
`docs/AUDIT-2026-12-17-securite.md`. **C-2** est accepté et corrigé : moteur branche
`audit-2026-12-17-securite`, commit `42b9e30`, poussé et fusionné par PR #56 en `fdd0f84` ;
plafond `MAX_EMAIL_BYTES` fini par défaut (8 000 000), workflow aligné, réduction puis refus
d'envoi au-delà du plafond. L'application a été ré-épinglée sur `fdd0f84` par la branche
`audit-2026-12-17-securite`, commit `075d627` (vendor 343 018 octets), fusionnée par PR #15 en
`9d42b3d` ; test de compatibilité rouge sur l'ancien pin puis vert. La version locale 1.8.56 a
été construite et installée, et les deux tâches planifiées pointent vers elle. Après fusion,
les workflows des deux dépôts sont verts et les deux Code Scanning sont à 0 alerte ouverte.
Le relevé de clôture a lui-même été fusionné par la PR #16 en `7c2105e` ; après cette fusion,
les workflows `tests` et `CodeQL` de `main` sont `success`, l'analyse CodeQL de `main`
retourne 0 résultat, et les deux dépôts restent à 0 alerte, 0 PR et 0 issue ouverte. Il n'y a
plus de travail en attente pour cet audit hors publication volontairement non demandée.
**C-1** et **C-3** sont accepted otherwise ; M-1, M-2, M-3, o-1, o-2 et o-3 sont refusés avec
leurs preuves.

Le brief d'audit reçu le 17 décembre 2026 à 19:44 est trié dans
`docs/AUDIT-2026-12-17-brief.md`. Aucun point n'est accepté et aucun code ni test n'est
modifié : les seules modifications sont documentaires. C-1 est refusé (lancement direct déjà
documenté hors du contrôle, correctif proposé inatteignable) ; C-2 est déjà corrigé et les
quatre tests moteur passent ; M-1 ne reproduit aucun chemin d'exposition, les redirections
avec en-tête secret étant refusées et les tests dédiés verts ; m-1 est déjà corrigé et son
test vert ; C-3, M-2, o-2 et o-5 sont des dettes déjà documentées sans preuve nouvelle ; m-2
et m-4 ne sont pas des défauts (handlers qui relancent, historique corrompu volontairement
toléré et testé) ; o-1 et o-3 restent retirés. P1-P24 sont confirmées avec la nuance
d'identité d'arbre, P25 est faux, P26 et P27 sont exacts mais ne sont pas des défauts. La
quatorzième leçon est consignée dans `docs/RELEASE.md`. Les deux commits locaux de notes de
connecteurs restent sur leur branche ; ce tri est sur `audit-brief-2026-12-17`, non poussé.

## Évolutions 1.8.57 : synthèse compacte, aperçu sans configuration, éditions

Les quatre orientations retenues après l'examen de Daily Brief sont implémentées dans les
commits `551082c` et `de46d11` de la branche `synthese-editions-2026-12-17` (qui contient aussi
le tri du brief d'audit `f0558ae`). La branche a été poussée et fusionnée par la PR #18 en
`63f51e5` ; aucun tag ni release.

- `src/secdailybrief/synthese.py` lit les compteurs de l'en-tête du moteur. Le PDF commence
  par l'encadré « AT A GLANCE » (5 compteurs et détail). La liste « Top priorities » de
  l'encadré HTML/PDF a été retirée en 1.8.62 : les priorités restent dans le corps du
  rapport, sans second affichage. Un en-tête absent ou tronqué ne produit rien et ne casse
  pas le PDF.
- L'aperçu HTML local est décoré après écriture par le moteur, jamais avant l'envoi : bandeau
  explicite « LOCAL PREVIEW — NOTHING SENT », libellé d'édition et format prévu, vue
  compacte des seuls compteurs. Le HTML du courriel reste celui du moteur.
  `data-secdailybrief-preview="1"` rend le décor idempotent.
- `configuration.valider(..., exiger_envoi=False)` ignore les champs de remise pour
  `--preview` et le bouton « Voir un aperçu » : un dossier neuf sans adresse, sans mot de
  passe et sans SMTP produit un aperçu ; fuseau, fenêtre et format restent validés. Le
  panneau affiche « Aperçu écrit — aucun courriel envoyé » (`panneau.apercu.pret`, 9 langues).
- `src/secdailybrief/editions.py` charge `editions.json` (nom, `titre`, `destinataire`,
  `fenetre_heures`, `format`, `perimetre`). Validation stricte, aucun secret. CLI
  `--run --edition NOM` ou `--preview --edition NOM` seulement. Le titre préfixe le sujet et
  le PDF ; l'aperçu nommé s'écrit `preview-NOM.html/.txt`. Un envoi nommé travaille dans
  `etats-editions/NOM/` (état, caches, marqueur du jour et copies du rapport) pour ne pas
  être bloqué par le rapport par défaut du jour. Un périmètre propre remplace le global pour
  cette édition. « Effacer toutes les données locales » retire profils, états et aperçus
  nommés.
- `docs/EDITIONS.md` documente le schéma, les exemples et les limites (le moteur épinglé ne
  sait pas retirer une rubrique ni traduire le rapport). `docs/COUTS-EXPLOITATION.md` mesure
  installations, dossier de données, durée, réseau et comptes facultatifs ; le README renvoie
  aux deux.

Contrôles du lot : Windows **634 passés, 24 sautés** ; Linux **650 passés, 8 sautés**
(658 tests). Moteur inchangé : Windows 309/2, Linux 311. `ruff check .` OK ;
`relire_tests.py` 44/44 aucun nouveau ; `bump_version.py --check` 1.8.57 aux cinq
emplacements ; `tests/test_docs.py` OK. Un vrai aperçu source avec dossier vide a réussi
(preview.html/txt décorés), puis l'exécutable figé 1.8.57 en aperçu d'édition sans aucune
configuration d'envoi : 311,4 s, entrée d'historique `ok`, aucun `config.json` ni secret créé,
`preview-direction.html/.txt` écrits avec bandeau, libellé « Direction — gel local » et format
PDF ; seul `etats-editions/direction/perimetre.json` existe dans l'état nommé. Après fusion,
la reconstruction depuis `main` `63f51e5` donne une archive normale de 24 259 248 octets
(SHA-256 `f86fb8110419fec04a75d523a3c55cf8ea010dcd689494062d683ec5d815b8e3`), une archive
portable de 24 259 350 octets (SHA-256
`dbbb278702878321b3f30194a695207aa86ca97202186c1c10aedd888b01c88e`). L'exécutable installé
pèse 7 105 081 octets, FileVersion 1.8.57.0, SHA-256
`ca4c86512d87247d91d9fcff9b0f1b234ef673da463d09b652af55d25cde4742`. `--doctor --json`
sur dossier vide voit le moteur `fdd0f84` vérifié, 12 contrôles Windows, 2 échecs et
2 avertissements attendus de configuration. Après fusion, les workflows `tests` et `CodeQL`
de l'application sont `success`, l'analyse CodeQL de `main` retourne 0 résultat, et les deux
dépôts sont à 0 alerte, 0 PR et 0 issue ouverte. Scan avant le push : gitleaks 8.30.1,
0 fuite ; 130 fichiers suivis et 77 commits, aucun chemin utilisateur ni secret ; seuls les
exemples publics `cve@infosec.exchange` et `mywatch@gmail.com` ressortent. Le contrôle local
`fetch_engine.py --verify` passe ; le dernier `--verify --reseau` du 18 décembre a reçu un
HTTP 403 de limite de débit GitHub, le pin `fdd0f84` restant inchangé et déjà vérifié en
ligne le 17 décembre.

Toute nouvelle leçon d'audit se consigne dans `docs/RELEASE.md` (règle), dans ce handover
(reprise) et, si elle est mécanisable, dans un test. Ne pas compter sur la mémoire de
conversation.

## Audit brief du 17 décembre 2026 : triage

Source : `D:\Security Code GitHub\.tmp\AUDIT-BRIEF-2026-12-17.md`, lu en entier (295 lignes).
Cible : application `origin/main` `6c11b5b25b7147d2eb358d9198a9bfdf32913c91`, moteur
`main` `fdd0f84152dc2e29d330bbb6b15484108dd7a716`, pin vendor `fdd0f84`.

Au début du tri, l'arbre de travail était sur la branche locale
`veille-connecteur-defender-2026-12-17` (`fa7d93b`), deux commits **documentaires** au-dessus
de `origin/main` : `git diff --stat 6c11b5b..fa7d93b` ne montre que `docs/HANDOVER.md`
(22 ajouts). Le tri a été fait sur une branche `audit-brief-2026-12-17` créée depuis
`origin/main` ; les deux commits locaux de notes de connecteurs restent sur leur branche.

**Conclusion : aucun point accepté.** Aucun code ni test n'est modifié par ce tri. Les seules
modifications sont documentaires. Les dettes déjà `accepted otherwise` restent inchangées.

### Verdicts

| ID | Verdict | Preuve sur l'arbre vivant |
|---|---|---|
| C-1 | **refused — limitation déjà documentée, pas une barrière de sécurité contournée** | `docs/launch.md:79-83` dit que les chemins normaux vérifient avant d'exécuter et que lancer `vendor/veille.py` directement est hors du contrôle. Le contrôle SHA-256 de `engine.module()` s'exécute toujours (pas seulement en mode figé) aux lignes 87-93 ; la garde `sys.frozen` lignes 79-83 ne concerne que le refus d'un module préimporté dans le binaire. Un script exécuté directement n'importe jamais `engine.py` : dupliquer le contrôle dans `module()` ne changerait rien. Un attaquant qui peut réécrire le dossier local peut aussi réécrire l'exécutable ou le verrou ; le hash détecte une divergence, ce n'est pas une signature d'origine. `test_un_moteur_modifie_est_refuse` et `test_un_moteur_sans_verrou_est_refuse` verts. |
| C-2 | **refused as a new finding — déjà corrigé, fusionné et installé** | Le rapport décrit l'ancien défaut et le déclare lui-même corrigé. `Sec_Daily_report-/veille.py:124` et `vendor/veille.py:124` : défaut `8_000_000` ; `main.yml:81` : `"8000000"` ; `0` est le désactivateur explicite. Les 4 tests `tests/test_audit_2026_12_17.py` du moteur passent. Le correctif est le moteur PR #56 (`fdd0f84`) et l'application PR #15 (`9d42b3d`), déjà dans le handover. Aucune seconde correction. |
| M-1 | **refused — aucun chemin d'exposition reproduit** | Le rapport dit lui-même que la redirection a été corrigée. `exposition._get_json` (lignes 133-176) pose `allow_redirects=False` dès qu'un en-tête `apiKey` est présent ; `doctor.py:287` refuse les redirections pour le jeton VulnCheck. Les tests de redirection de `tests/test_audit_2026_12_16_passe3.py` passent. Les secrets du moteur passent par stdin et le parent masque les valeurs connues (`runner.py:333-374, 467-475` ; `test_secrets_tube.py` vert). « Un futur bloc pourrait journaliser un secret » n'est pas un défaut actuel. Le repli base64 non chiffré est déjà documenté (`SECURITY.md:20-27`, `docs/PROTECTION.md`) et le rapport le reconnaît. |
| m-1 | **refused — déjà corrigé (passe 3)** | Le code cité (`stockage.py`) n'est pas celui de l'effacement. `app.py:871-887`, `_effacer_fichiers`, inclut `exposition.chemin_actifs(self.dossier)`. `test_effacer_donnees_retire_l_inventaire_actifs` (test_app_smoke.py:1614-1628) passe : `actifs.json` est supprimé. Le handover le consigne déjà (`docs/AUDIT-2026-12-16-passe3.md:36`). |
| C-3 | **already covered — accepted otherwise** | Inchangé : `main.yml:24` et `alerte.yml:17` ont `contents: read` au workflow ; l'écriture est sur le seul job qui pousse l'état (`main.yml:36`, `alerte.yml:29`). `release.yml:303-307` limite l'écriture au job `publier` (qui a aussi `actions: read`, omis dans le rapport). Aucun changement. |
| M-2 | **accepted otherwise déjà documenté — aucune preuve nouvelle** | Le handover (`docs/HANDOVER.md:226-228`) liste déjà les 18 appels HTTP directs des collecteurs comme dette `accepted otherwise`, vers des constantes HTTPS fixes. Dans l'application, `git grep 'session.get' src/secdailybrief` n'en trouve qu'un (`exposition.py:148`), dans `_get_json`, avec refus des redirections dès qu'un en-tête secret est présent. Les appels directs pertinents sont dans le moteur vendorisé. Le rapport ne reproduit aucun chemin d'exposition et attribue `exposition.py` aux 18 appels. Pas de nouvelle correction. |
| o-2 | **accepted otherwise déjà documenté** | `keywordSearch` reste le repli de recherche CPE dans le moteur vendorisé (`veille.py:3978`) ; `exposition.py:198,219` utilise aussi `keywordSearch` puis `cpeMatchString` avec confiance. Le basculement de la requête CPE vers `cpeMatchString` n'est pas rouvert par ce rapport, qui ne fournit aucune mesure nouvelle. Dette déjà en tête du handover (`docs/HANDOVER.md:50-51`). |
| o-5 | **already covered** | Les 11 clés de versions absentes de sept langues retombent volontairement sur l'anglais, documenté dans `i18n.py` et le handover. Aucun nouveau défaut démontré. |
| m-2 | **refused — pas un défaut** | Les trois `except BaseException` (`engine.py:107`, `secrets.py:53`, `stockage.py:71`) nettoient puis **relancent** ; une sonde AST montre `has_raise=True` pour les trois, aucun corps vide. La convention de `docs/RELEASE.md:257-259` vise les `except Exception` de frontière qui justifient leur existence ; `ruff` sélectionne F/E9/B, pas BLE001, et `test_relecture.py:69-92` ne contrôle que les `except ...: pass` muets. Ajouter un `noqa` à des handlers qui relancent serait cosmétique. |
| m-4 | **refused — comportement voulu et testé** | `historique._lire` retourne `[]` pour un JSON invalide ou un encodage invalide, mais laisse remonter `OSError` pour un fichier inaccessible ou un dossier. La docstring de `charger` vise explicitement ce dernier cas. `test_un_fichier_abime_ne_leve_pas` et `test_un_fichier_illisible_leve_au_lieu_de_rendre_vide` (tests/test_historique.py) passent ; le panneau distingue le fichier OSError illisible avec son message. Ce n'est pas une contradiction. |
| o-1 | **withdrawn — confirmé** | Les drapeaux sont des constantes internes de `COUNTRIES`, aucun texte externe n'y arrive. Aucun changement. |
| o-3 | **withdrawn — confirmé** | L'absence d'outils réseau dans le sandbox de l'auditeur est une limite d'environnement. Notre environnement a Python et le réseau de vérification : `fetch_engine.py --verify --reseau` passe. Aucun changement. |

### Prémisses P1–P27

| # | Vérification sur l'arbre vivant | Verdict |
|---|---|---|
| P1 | `origin/main` = `6c11b5b25b7147d2eb358d9198a9bfdf32913c91` ; l'arbre de travail initial était `fa7d93b`, docs seulement au-dessus. Le tri est refait depuis `origin/main`. | confirmé pour la cible ; nuance d'arbre |
| P2 | `git show -s --format=%cI 6c11b5b` = `2026-12-17T16:18:46+01:00` | confirmé pour la cible |
| P3 | `Sec_Daily_report-` `HEAD` = `fdd0f84152dc2e29d330bbb6b15484108dd7a716` | confirmé |
| P4 | `git show -s --format=%cI HEAD` moteur = `2026-12-17T15:57:07+01:00` | confirmé |
| P5 | `vendor/engine.json:3` = `fdd0f84152dc2e29d330bbb6b15484108dd7a716` | confirmé |
| P6 | `vendor/engine.json:4` = `96f2d84fa6061de4836eaa91a6effbbaa2f93ea3e8ccbd5c738d297724d8ee12` | confirmé |
| P7 | `vendor/engine.json:5` = `343018` | confirmé |
| P8 | `vendor/veille.py` = 343 018 octets ; SHA-256 du fichier = valeur du verrou | confirmé |
| P9 | `tools/fetch_engine.py --verify` : correspondance au commit `fdd0f84`, 343 018 octets | confirmé |
| P10 | `tools/fetch_engine.py --verify --reseau` : correspondance au contenu GitHub | confirmé |
| P11 | suite app complète Windows : 606 passés, 24 sautés ; Linux : 622 passés, 8 sautés | confirmé |
| P12 | suite moteur complète Windows : 309 passés, 2 sautés ; Linux : 311 passés | confirmé |
| P13 | `ruff check .` application : All checks passed ; `pyproject.toml` sélectionne F, E9, B | confirmé |
| P14 | `tools/bump_version.py --check` : 1.8.56 aux cinq emplacements | confirmé |
| P15 | `relire_tests.py` : 44 littéraux, 44 acceptés, 0 nouveau, 0 périmé | confirmé |
| P16 | `veille.py:124` moteur et vendor : `MAX_EMAIL_BYTES = _env_int("MAX_EMAIL_BYTES", 8_000_000, 0)` | confirmé |
| P17 | moteur `.github/workflows/main.yml:81` : `MAX_EMAIL_BYTES: "8000000"` | confirmé |
| P18 | `main.yml:24` `contents: read`, `:36` `contents: write` au seul job qui pousse `data` | confirmé |
| P19 | `codeql.yml:18`, `tests.yml:14`, `release.yml:16` : `contents: read` au workflow | confirmé |
| P20 | `release.yml:303-307` : `publier` a `contents: write`, `actions: read`, `id-token: write`, `attestations: write` | confirmé, `actions: read` omis |
| P21 | `runner.py:472-475` passe `stdin=subprocess.PIPE` ; `test_secrets_tube.py` prouve que les secrets n'entrent ni dans l'environnement ni dans la ligne de commande | confirmé |
| P22 | `runner.py:455-465` : `engine.verifier()` avant le lancement ; s'il y a un souci, retour `Resultat("moteur")` sans Popen | confirmé |
| P23 | `engine.py:87-93` compare SHA-256 aux octets lus, `exec(compile(...))` seulement après, ligne 106 | confirmé |
| P24 | `exposition.py:142` : `allow_redirects` faux dès qu'un en-tête est présent ; `doctor.py:287` : `allow_redirects=False` pour VulnCheck | confirmé |
| P25 | « `historique.charger()` défini mais jamais appelé, code mort » | **faux** : `historique.recentes()` l'appelle ligne 99, et `app.py:603` appelle `recentes()` ; les tests l'appellent aussi |
| P26 | `historique._lire()` retourne `[]` sur `UnicodeDecodeError`/`JSONDecodeError` ; mais la docstring ne promet de lever que pour un `OSError` et deux tests fixent ce comportement | fait exact, conclusion refusée |
| P27 | Les trois handlers `except BaseException` n'ont pas de `noqa` ; ils relancent tous et la convention citée ne s'applique pas | fait exact, défaut refusé |

### Ce qui est vérifié sans changement

- `fetch_engine.py --verify` et `--verify --reseau` : OK pour `fdd0f84`, 343 018 octets, contenu GitHub identique.
- Le défaut et le workflow du plafond e-mail sont à 8 000 000 ; les 4 tests moteur dédiés passent.
- `test_m1_la_cle_nvd_ne_suit_pas_une_redirection`, `test_m2_doctor_vulncheck_ne_suit_pas_une_redirection`, `test_m1_une_reponse_json_est_lue_en_flux_et_bornee`, la suite `test_historique.py`, `test_effacer_donnees_retire_l_inventaire_actifs`, `test_un_moteur_modifie_est_refuse` et `test_secrets_tube.py` passent (44 tests ciblés).
- `bump_version.py --check` : 1.8.56 ; `relire_tests.py` : 44/44, aucun nouveau ou périmé ; `ruff` application : OK.
- Aucun historique de fuite de secrets n'est affirmé par ce rapport pour l'application ; le scan moteur avant le push du matin reste la preuve précédente, non rejouée ici.

### Ce qui reste en attente

- Aucun nouveau correctif de ce brief : aucun point accepté ou accepted otherwise nouveau.
- Dettes déjà connues et non rouvertes : M-2 (appels HTTP directs du moteur, 18), o-2 (mesure réelle de `cpeMatchString`), o-5 (clés de versions non traduites), C-1 publication/tag non demandée.
- Ce tri est documentaire et local sur `audit-brief-2026-12-17` ; aucun push GitHub n'a été demandé.

## Audit sécurité du 17 décembre 2026 (version précédente) : triage

Rapport examiné : `D:\IPTV projet GitHub\RAPPORT_AUDIT_SECURITE.md`, reçu le 17 décembre 2026
à 15:29. Il vise `SecDailyBrief@114eaac` (1.8.54) et `Sec_Daily_report-@1980c338`. Le tri a
été refait sur l'arbre vivant : application `main` `2da7a08` (1.8.55 locale installée) et
moteur `main` `1980c338`. Après les corrections et fusions du même jour, l'état final est
application `main` `9d42b3d` (1.8.56 locale installée) et moteur `main` `fdd0f84`. Le rapport
est antérieur aux lots PDF et 1.8.55 ; ses numéros de ligne et son hypothèse d'un
environnement sans Python ne sont pas ceux de la campagne de vérification.

### Verdicts

| ID | Verdict | Preuve sur l'arbre courant et suite |
|---|---|---|
| C-1 | **accepted otherwise** | Le constat était vrai : `v1.8.54^{commit}` = `e21f53b`, `HEAD` était `114eaac`. Depuis, `main` est à `9d42b3d`, porte `1.8.56` et cette version locale est construite et installée ; `git describe --tags --exact-match` échoue toujours et aucun tag ni release 1.8.55/1.8.56 n'existe. La publication reste une porte du propriétaire (revue indépendante + tag) et n'est pas décidée par cet audit ; `HANDOVER.md` dit explicitement « sans tag ni release ». |
| C-2 | **accepté ; corrigé, fusionné moteur (PR #56) et ré-épinglé, fusionné application (PR #15), installé** | Le fait est vrai : `MAX_EMAIL_BYTES` valait 0 par défaut et le workflow le forçait à 0. Mesure du 17 : rapport brut HTML+texte 468 700 octets, courriel encodé 641 986 octets (texte/HTML) ou 611 096 octets (PDF seul), au-dessus desquels un plafond de 8 000 000 laisse plus de dix-sept fois la marge. Correctif branche moteur `audit-2026-12-17-securite`, commit `42b9e30`, poussé et fusionné par PR #56 en `fdd0f84152dc2e29d330bbb6b15484108dd7a716` : défaut 8 000 000, workflow `main.yml` à 8 000 000, `0` reste le désactivateur explicite, `_rendre_rapport_borne` réduit par paliers sous le plafond, `_rapport_email_trop_lourd` et `_main_sous_verrou` refusent l'envoi et laissent la journée ouverte si le plancher de 40 articles dépasse encore. Quatre tests moteur dans `tests/test_audit_2026_12_17.py`. L'application a été ré-épinglée sur fdd0f84 par la branche `audit-2026-12-17-securite`, commit `075d627`, fusionnée par PR #15 en `9d42b3ddcee7bcf7250ff08781c6e806827275e2` : vendor 343 018 octets, test de compatibilité rouge sur l'ancien pin (0 au lieu de 8 000 000) puis vert, version locale 1.8.56 construite et installée. |
| C-3 | **accepted otherwise** | La proposition « réduire `contents` à `read` au niveau workflow » est déjà en place : `main.yml:23-24` et `alerte.yml:16-17` sont `contents: read`. L'écriture est déjà limitée au seul job qui exécute le rapport et pousse la branche `data` (`main.yml:35-36`, `alerte.yml:28-29`). La séparer dans un autre job exigerait un transfert d'artefact d'état et ajouterait une surface d'actions ; les actions sont épinglées par SHA, `persist-credentials: false`, et les workflows ne se déclenchent ni sur PR ni sur fork. Test de non-régression `test_les_workflows_ne_donnent_pas_ecriture_par_defaut` ajouté ; risque résiduel MINEUR conservé et documenté. |
| M-1 | **refused, limitation documentée et assumée** | Le fallback base64 non chiffré (Linux sans trousseau, portable FAT/exFAT) est exact mais déjà explicite dans `SECURITY.md:20-27`, `docs/PROTECTION.md:115-119,158-163`, `config.py:12-17`, signalé par `--doctor` et figé par `test_secret_sans_trousseau_est_annonce_non_chiffre` ; l'issue #92 a refusé la boîte de consentement bloquante. Remplacer le stockage par un mot de passe maître serait un nouveau produit, pas un correctif d'audit. Aucun changement. |
| M-2 | **refused, déjà corrigé par la passe 3** | `_adresses_publiques` résout une fois et valide toutes les adresses ; `_get_publique` passe ces adresses à `_epingle_dns` et `_installer_epingle_dns` remplace `urllib3.util.connection.create_connection` pour la durée de la requête, qui reçoit une IP littérale et ne relance pas de DNS. `test_c1_le_dns_est_epingle_pendant_la_requete` (moteur, rejoué vert) fait répondre le rebinding `93.184.216.34` puis `127.0.0.1` : le serveur local ne reçoit rien et `appels["n"] == 1`. La note historique citée par le rapport ne décrit pas le code du pin `1980c338`. |
| M-3 | **refused, déjà documenté comme choix d'architecture** | Le moteur n'a pas de limite globale de collecte, mais `runner.py:44` fixe `DELAI_MAX = 20 * 60` et `runner.py:495-523` tue le moteur puis rend `delai`. La limite est portée par l'application, conteneur du moteur ; le lancement direct est sous la responsabilité de l'opérateur. HANDOVER.md:625-626 dit « Observation, not a finding ... No change in this lot ». Aucun changement. |
| o-1 | **refused, choix délibéré et documenté** | `main.yml:54-58` commente que `_check_veille.py` est non bloquant pour ne jamais empêcher l'envoi d'un rapport ; les contrôles bloquants sont dans `verifier.yml`. Le contrôle hors ligne rejoué ici sort 0 (`OK: all offline checks pass`). Ajouter un avertissement de visibilité n'apporte pas de garantie nouvelle et n'est pas retenu. |
| o-2 | **refused, documenté et couvert par le garde-fou du chargeur** | `docs/PROTECTION.md:146-155` dit déjà que la copie compilée PYZ n'est pas couverte par l'empreinte et reste inerte ; `engine.module()` refuse un `sys.modules["veille"]` préexistant dans un binaire figé (`engine.py:79-83`). `test_un_veille_deja_importe_est_refuse_en_fige` reste vert. Aucun changement. |
| o-3 | **refused, limite de l'environnement d'audit, pas du dépôt** | L'environnement de cette session a Python 3.12 et le venv de l'application. `fetch_engine.py --verify --reseau` : OK pour `1980c338`, `engine.json` et le contenu GitHub ; suites complètes, `_check_veille.py` et l'API rulesets rejoués (voir ci-dessous). |

### Vérifications rejouées

- Application ré-épinglée : Windows **606 passés, 24 sautés** ; Linux/WSL **622 passés,
  8 sautés** (630). Moteur : Windows **309 passés, 2 sautés** ; Linux/WSL **311 passés**.
  Les quatre tests moteur du présent audit sont dans `tests/test_audit_2026_12_17.py` ; les
  trois tests de taille ont d'abord échoué sur `1980c338` (`MAX_EMAIL_BYTES == 0`, helpers
  absents). Le test de compatibilité applicatif a échoué sur l'ancien pin avant
  `fetch_engine.py --sha`, puis passé sur fdd0f84.
- `tools/fetch_engine.py --verify --reseau` : OK pour `fdd0f84` (343 018 octets, contenu
  GitHub identique au pin). `tools/bump_version.py --check` : 1.8.56 aux cinq emplacements.
- `_check_veille.py` : `OK: all offline checks pass`, code 0.
- `ruff check .` sur l'application : OK. Le moteur n'a pas de porte ruff locale (le lancer
  avec le venv de l'application donne 180 remarques de style préexistantes, même compte
  qu'avant le correctif ; les fichiers modifiés passent et le nouveau test passe).
- Rulesets GitHub lus avec le jeton : branche `main` protégée sur les deux dépôts
  (deletion, non-fast-forward, pull_request, required_status_checks).
- Rejeu passe 3 ciblé : `test_c1_le_dns_est_epingle_pendant_la_requete` vert.

### Fermeture

- C-2 : moteur fusionné par PR #56 (`fdd0f84`), application fusionnée par PR #15
  (`9d42b3d`). Après fusion, les workflows tests/CodeQL des deux dépôts sont `success`, les
  analyses CodeQL des deux `main` retournent 0 résultat et les deux dépôts ont 0 alerte
  ouverte. Aucune PR ni issue ouverte sur les deux dépôts.
- Version locale 1.8.56 construite depuis `main` `9d42b3d` : archive normale
  `D:\SecDailyBrief-build\release-1856\dist\SecDailyBrief-1.8.56-win64.zip` (24 240 047 octets,
  SHA-256 `525ef3ff08f5e441cfd615f26f03cd83ab85668df3b31ceb30c4a6e730442d82`) et portable
  (24 244 149 octets, SHA-256
  `998c1b9c8b3ede6920d7c59627d22c1bd31cb57f3bacb5ba33709326a00ee611`). L'exécutable installé
  `D:\SecDailyBrief\SecDailyBrief-1.8.56-win64\SecDailyBrief.exe` fait 7 089 308 octets,
  FileVersion 1.8.56.0, SHA-256
  `14909e6dfb557887c18fa9b9523a65a1b7ffb4760b642807ff7079b050d69761` (1 575 fichiers).
  `--doctor --json` sur un dossier vide voit le moteur `fdd0f84`, 343 018 octets, empreinte
  vérifiée, 12 contrôles et les deux échecs attendus Configuration et Mot de passe. Les tâches
  `SecDailyBrief` (`--run --planifie`) et `SecDailyBrief-Alerte` (`--alerte --planifie`) sont
  `Ready` et pointent vers cet exécutable ; 1.8.55 reste sur disque comme secours.
- C-1 : tag et release 1.8.55/1.8.56 non créés ; publication et revue indépendante non
  demandées ici.
- M-1, M-3, o-1, o-2 restent des limitations/choix documentés, sans correction.

Scan de données privées du relevé : gitleaks 8.30.1, 0 fuite ; revue des fichiers suivis et de
l'historique de HEAD, aucune adresse personnelle inconnue, aucun chemin utilisateur, aucun
jeton, aucune clé privée. Le scan sera rejoué avant tout push.

Scan du moteur avant son push : gitleaks 8.30.1 sur 7,72 Mo d'historique, 0 fuite ; les
35 fichiers suivis et 457 commits ne contiennent ni jeton, ni clé privée, ni chemin
utilisateur ; seuls des exemples publics de documentation et les adresses de test déjà
connues (`mywatch@gmail.com`, `cve@infosec.exchange`, IP privées 10.0.0.5/7) ressortent.

## Complément d'audit du 17 décembre 2026 : réponse de triage

Le complément a été trié sur l'arbre courant : application `main` `114eaac` (après la passe 3),
moteur épinglé `1980c33838c6a4b468a2986746f11669abae7d1f`. Il cite le moteur au commit
`40dde560` (9 décembre, avant la passe 3) et des numéros de ligne d'un état antérieur : les
points déjà corrigés sont refusés comme périmés, les autres sont corrigés ou clarifiés dans
une branche locale.

### Verdicts

| Point | Verdict | Preuve sur l'arbre courant et correction |
|---|---|---|
| README annoncerait onze contrôles sans dire le douzième Linux | **refusé, déjà corrigé** | `README.md:147` dit « 12 checks on Windows, 13 on Linux ». `python -m secdailybrief --doctor --json` en donne 12 sous Windows et 13 sous Linux (WSL) ; `doctor.py:92-93,461` le confirme. |
| `docs/launch.md` promettrait la vérification avant chaque run alors que des chemins directs y échappent | **accepted otherwise** : la vérification des chemins normaux est réelle, la phrase est trop large | `engine.module()` lit les octets une fois, compare leur SHA-256 au verrou puis exécute ces mêmes octets ; `runner.executer` appelle `engine.verifier()` avant le fils, et le fils `--moteur` repasse par `engine.module()` (y compris `--preview`, `--check-feeds`, `--check-links`, `--alerte`, le diagnostic et les boutons de l'interface). Exécuter `vendor/veille.py` directement hors du lanceur n'est pas couvert : `docs/launch.md:79-83` le dit maintenant et précise que le contrôle est une comparaison locale, pas une signature d'origine. |
| `SECURITY.md` dirait d'abord que le secret reste dans le dossier de données, alors qu'avec Secret Service il est dans le trousseau | **accepté** | Le texte est reformulé : DPAPI sous Windows ; sous Linux, Secret Service quand la session en a un, avec seulement un marqueur dans le fichier ; sans trousseau, base64 non chiffré protégé par les droits du compte (0600). `SECURITY.md:20-27`. |
| `docs/ALERTES.md` dirait que l'adresse webhook « ne quitte jamais la machine » | **refusé, déjà corrigé** | Le texte courant dit déjà qu'elle est envoyée, en clair si l'URL est `http://`, au service destinataire à chaque alerte (`docs/ALERTES.md:10-13`). La phrase citée est absente. |
| Le docstring de `config.py` ne parlerait que de DPAPI | **refusé, faux sur l'arbre courant** | `config.py:16-17` dit « DPAPI sous Windows, trousseau du bureau sous Linux, et à défaut un fichier 0600 en base64 non chiffré ». Aucun changement. |
| `README.md` présenterait `audit_sortie.py` comme une porte de sortie alors qu'aucun workflow ne l'appelle | **accepté** | Vérifié : aucun fichier de `.github/workflows` ne contient `audit_sortie`. `README.md:239-243` parle maintenant d'un contrôle manuel de la checklist à lancer à la main avant publication ; `docs/RELEASE.md:350-360` précise aussi que cette étape n'est appelée par aucun workflow. Le script et les workflows sont inchangés. |
| `SOURCES.md` du commit `40dde560` qualifierait cvelistV5 de « no licence » après avoir cité CVE Program Terms of Use | **refusé, déjà corrigé sur l'épinglé courant** | Le texte du commit ancien cité était contradictoire. Sur `1980c338`, `SOURCES.md:238` dit bien « CVE Program Terms of Use » et « accepted as reference data, collector not written yet » ; le collecteur n'est pas écrit et la source reste des données de référence, pas un flux compté. Aucun changement moteur. |
| Le lien `SOURCES.md` du README pointerait vers `main` au lieu du moteur épinglé | **accepté autrement** : le lien ne visait pas `main`, mais l'ancien verrou `2b490568`, devenu faux après le ré-épinglage | `README.md:54` pointe maintenant vers le commit `1980c33838c6a4b468a2986746f11669abae7d1f` du dépôt moteur. Nouveau test `tests/test_docs.py::test_le_lien_sources_suit_le_moteur_epingle` : rouge sur `main` avant le changement (l'ancien lien était `2b490568`), vert après. |

### Plan d'action joint

Les cinq axes reprennent les constats de l'audit du 1er décembre et des lots déjà acceptés ou
traités avant la passe 3. Ce ne sont pas de nouveaux constats ; chaque axe est vérifié sur
l'arbre courant :

1. **Garanties d'exécution et de livraison.** `engine.module()` lit `veille.py` une fois,
   compare son SHA-256 au verrou puis exécute ces mêmes octets ; `runner.executer` vérifie
   avant le fils et le fils `--moteur` repasse par `engine.module()`. L'aperçu pose
   `FORCE_VEILLE=1` pour le seul mode `preview` (`runner.py:191-195`, tests `test_runner.py`).
   Les liens appellent `check_country_links()`, pas un `check_links` inexistant
   (`__main__.py:193`, `test_runner.py:516-548`, `test_engine_compat.py`). Une alerte sans
   livraison réussie n'est pas mémorisée (`test_veille.py::test_l_alerte_n_est_pas_memorisee_si_aucun_canal_n_a_livre`,
   `test_engine_compat.py::test_l_alerte_vendorisee_n_est_pas_memorisee_sans_livraison`). Seule
   limite : lancer `vendor/veille.py` directement hors du lanceur, précisé dans `docs/launch.md`.
2. **Données de veille.** La corroboration ne cumule plus les sources de deux CVE et la fusion
   annote toutes les CVE conservées (`test_veille.py::test_la_corroboration_ne_cumule_pas_les_sources_de_deux_cve`,
   `test_la_fusion_rattache_l_article_a_toutes_les_cve_concernees`) ; les liens affichés
   suivent les articles réellement rendus (A15-M4, `test_engine_compat.py::test_le_moteur_epingle_ne_compte_plus_comme_affiche_un_article_coupe`).
3. **Exposition des secrets et des entrées.** Les redirections portant une clé API sont
   refusées côté application (`exposition._get_json`, passe 3 M-1) et dans les collecteurs du
   moteur qui portent un en-tête (tests `test_veille.py::test_la_cle_nvd_ne_suit_pas_une_redirection`,
   `test_la_cle_ransomware_ne_suit_pas_une_redirection`). Les lectures RSS/JSON sont bornées
   (`lire_borne`, `_lire_borne_ferme`, plafond JSON mesuré de la passe 3) ; les écritures du
   magasin de secrets tiennent le verrou fichier et restaurent l'ancien secret si la
   substitution échoue (`test_config.py::test_un_echec_d_ecriture_restaure_le_trousseau`) ;
   le webhook `http://` exige un consentement booléen persisté (`WEBHOOKS_HTTP`,
   `webhooks_http`, tests `test_app_smoke.py`, `test_audit_2026_12_15.py`) et le repli sans
   trousseau est signalé par le diagnostic (`test_doctor.py`). Restent ouverts, comme
   « accepted otherwise » de la passe 3 : les 18 appels HTTP directs des collecteurs et la
   requête CPE `cpeMatchString`.
4. **Durcir la release.** `release.yml` vérifie `verifier_revue.py --tag`, l'égalité tag /
   `HEAD` / `GITHUB_SHA` (lignes 66, 76-78, 321), installe les verrous hachés, fixe
   `SDB_GLIBC_MAX=2.35`, appelle `verifier_archive.py`, produit `SHA256SUMS` et
   `attest-build-provenance` ; `bump_version.py --check` couvre les cinq lieux de version.
5. **Valider et documenter.** `tests.yml` et `release.yml` utilisent Python 3.12, installent
   `python3-tk` et `xvfb` sous Linux et lancent la suite Windows et Linux ; le workflow de
   release teste les quatre archives avant publication. La suite complète a aussi été rejouée
   sous Windows PowerShell 5.1.26100 (597 passés, 24 sautés). `doctor` donne 12 contrôles
   Windows et 13 Linux ; `audit_sortie.py` est désormais présenté comme contrôle manuel, et le
   lien `SOURCES.md` suit le commit épinglé. Les tests de documentation couvrent ce lien.

### Contrôles

- Avant correction : `tests/test_docs.py::test_le_lien_sources_suit_le_moteur_epingle` est
  rouge sur `main` (le README pointe encore `2b490568` alors que `vendor/engine.json` est à
  `1980c338`).
- Après correction : `pytest -q` donne **597 passés, 24 sautés** sous Windows et **613 passés,
  8 sautés** sous Linux (WSL), soit 621 tests. `ruff check .` : OK.
  `tools/relire_tests.py --exceptions ...` : 44 acceptés, 0 nouveau, 0 périmé.
  `tools/bump_version.py --check` : 1.8.54 aux cinq emplacements. `fetch_engine.py --verify` :
  OK pour `1980c338`.
- Les tests `test_audit_2026_12_15.py` et `test_stockage.py` restent verts. Aucun changement de
  code moteur, de vendor ou de workflow.

## PDF du rapport quotidien du 17 décembre 2026 : constats et correction

La pièce jointe du courriel quotidien a été téléchargée depuis Gmail et examinée sur le
fichier réel, pas seulement sur le code qui le fabrique. Original :
`SecDailyBrief-2026-12-17.pdf`, 132 112 octets, 42 pages, SHA-256
`dc1b4ec89f36cd677a8243d9cfca527845362fe882bdc6140b3ad2313caea15c`. Le corps texte
correspondant est `D:\SecDailyBrief-data\rapport.txt` du 17 décembre 2026 à 08:03.

### Constats sur l'original

| Point | Mesure sur l'original | Correction |
|---|---|---|
| Glyphes absents | 1 716 occurrences de 34 emojis ou indicateurs régionaux (dont `🆕` 766 fois, `🟠` 196, `🔴` 137), rendus en carrés vides ; 1 714 NUL dans la couche texte extraite | `_texte_affichable` remplace les badges connus par des libellés (`[CRITICAL]`, `[NEW]`, `[STACK]`…), les drapeaux par `[FR]` etc., retire sélecteurs, joineurs et emojis décoratifs inconnus. |
| Balisage brut | 11 lignes `##### … #####` et 80 lignes `== … ==` visibles telles quelles, plus les rubriques `-- … --` | `_classer_ligne` retire les marqueurs et choisit un style ; `HRFlowable` rend la ligne de tirets. |
| Liens | 1 030 occurrences d'URL, aucune annotation lien ; URL longues coupées au milieu d'un mot, parfois une seule lettre sur la ligne suivante | `_ligne_en_xml` échappe le texte et crée des liens `<a href>` ; `_morceaux_url` ne découpe que les URL plus larges que 500 pt, aux séparateurs, en morceaux cliquables qui tiennent dans la largeur. |
| Navigation | 42 pages sans numéro visible, sans titre courant ni signet ; plusieurs éléments coupés entre pages | Pied `page X / Y`, titre courant sur les pages suivantes, 12 signets pour les grandes sections, `KeepTogether` par élément (y compris quand une description de CVE contient une ligne vide). |

Le rendu de contrôle a été régénéré depuis le même `rapport.txt` et le même sujet. Résultat :
45 pages, 449 607 octets, SHA-256
`81e919c54c9e1967de129cdbcf124af87085e61c0f913b3c4a9e305525101d00` ; 0 NUL, 0 caractère de
remplacement, 0 carré vide dans le texte extrait ; 0 ligne de titre balisée ; 1 148 annotations
de lien pour les 944 URL distinctes (1 031 occurrences) ; 12 signets ; 905 identifiants CVE
comme dans la source. Le texte reste sélectionnable et aucun mot n'est coupé par `splitLongWords`
sur les morceaux mesurés. Les pages commencent par une nouvelle puce ou un titre, plus par une
URL orpheline.

### Tests

Huit tests ajoutés dans `tests/test_pdf_rapport.py`, rouges avant le correctif :
`test_le_texte_du_pdf_remplace_les_emojis_et_drapeaux`,
`test_les_marqueurs_de_titres_deviennent_des_styles`,
`test_les_url_deviennent_des_liens_sans_avaler_la_ponctuation`,
`test_une_url_trop_longue_est_coupee_en_ancres_qui_tiennent`,
`test_les_lignes_d_un_element_restent_dans_le_meme_bloc`,
`test_une_ligne_vide_dans_une_cve_ne_coupe_pas_son_element`,
`test_le_pdf_produit_des_liens_et_des_signets`,
`test_le_pdf_numerote_ses_pages`.

Après correction : **605 passés, 24 sautés** sous Windows ; **621 passés, 8 sautés** sous
Linux (WSL), soit **629 tests**. `ruff`, `relire_tests.py --exceptions`, `bump_version.py
--check` et `fetch_engine.py --verify` passent. Le PDF corrigé est une sortie de contrôle :
aucun courriel n'a été renvoyé et l'original téléchargé reste intact.

Scan de données privées du 17 décembre 2026 avant le push : gitleaks 8.30.1 sur
l'historique, 43 commits analysés, 0 fuite ; revue des 122 fichiers suivis et des 56 commits
de HEAD pour adresses e-mail, adresses IP, chemins utilisateur et secrets : aucun jeton,
aucune clé privée, aucun chemin utilisateur ; uniquement les valeurs de test et de
documentation déjà connues (example.com/example.invalid, 127.0.0.1, 169.254.169.254,
93.184.216.34, versions 1.8.x, auteurs GitHub noreply).

La branche a été poussée et PR [#13](https://github.com/Hormerty/SecDailyBrief/pull/13) a été
fusionnée vers `main` par le merge commit
`a84515cbbd9a2ea5bce3a70d0a9379bca56989e3` le 17 décembre 2026, après un dernier commit
`cbbd719`. Contrôles de la PR : tests Linux et Windows `success`, CodeQL et job `analyser`
`success`, analyse CodeQL de `refs/pull/13/merge` : 0 résultat. Après fusion, sur `main` :
workflows `tests` et `CodeQL` `success`, analyse CodeQL du merge : 0 résultat, 0 alerte
ouverte sur l'application et 0 sur le moteur.

### Suivi : le choix PDF envoyait aussi le texte et le HTML

Le 17 décembre 2026, l'utilisateur signale qu'avec `format_rapport = pdf` dans
`D:\SecDailyBrief-data\config.json`, le courriel du matin contenait à la fois le rapport en
texte et le PDF. Le message MIME le reproduit : `multipart/mixed` contient un
`multipart/alternative` avec `text/plain` et `text/html`, puis `application/pdf`. Le test
`test_le_pdf_est_une_piece_jointe_en_plus_du_texte_et_du_html` verrouillait même ce doublon.

Correction dans `pdf_rapport.installer` : lorsque le PDF est fabriqué, l'enveloppe
`multipart/mixed` ne porte que `application/pdf`, avec Subject, From, To, Date et Message-ID
repris du message d'origine ; aucun `text/plain` ni `text/html` n'est joint. Si la fabrication
du PDF échoue, le message d'origine `multipart/alternative` (texte + HTML) reste le repli
sans pièce jointe et le journal l'explique. Le test est devenu
`test_en_mode_pdf_le_rapport_n_est_pas_aussi_dans_le_texte_du_courriel` : il est rouge avant
le correctif, vert après. La sonde avec le moteur vendu et le rapport du 17 décembre produit
`['multipart/mixed', 'application/pdf']` et conserve le sujet. README, docstring, commentaire
de configuration, TESTS, CHANGELOG et RELEASE sont alignés. Le compteur reste à 629 tests.
Correctif : branche `pdf-quotidien-rendu-2026-12-17`, commits `ac51b19` et `b1d7402`, poussés
dans la PR #13.

Scan de données privées avant ce second push : gitleaks 8.30.1, 0 fuite ; revue des 122
fichiers suivis et des 60 commits de HEAD : aucune adresse personnelle inconnue, aucun
chemin utilisateur, aucun jeton, aucune clé privée ; toujours seulement les valeurs de test
et de documentation déjà classées.

Version locale 1.8.55, sans tag ni publication : construite depuis `main` `a84515c`, archive
`D:\SecDailyBrief-build\release-1855\dist\SecDailyBrief-1.8.55-win64.zip` (24 242 271 octets,
SHA-256 `ff2db6cc9e52dc00abf97a6e725e3cafd0fa3438a5fc5e7ecee283d0b04f3bc6`) et archive
portable (24 242 373 octets, SHA-256
`3f833301b20e71a4af8547079324a5e6cd0eddf159aaca40a9af29d081fdb988`). Le binaire installé
`D:\SecDailyBrief\SecDailyBrief-1.8.55-win64\SecDailyBrief.exe` fait 7 088 343 octets,
FileVersion 1.8.55.0, SHA-256
`ebcd104084569fc959ddbfad905e4af74f0f209ccbf3278c72f9b5a4e49ecc65` (1 575 fichiers). Son
`--doctor --json` sur un dossier vide voit le moteur `1980c338` et les 12 contrôles ; les deux
échecs Configuration et Mot de passe sont ceux attendus d'un dossier vide. Les tâches
`SecDailyBrief` (`--run --planifie`) et `SecDailyBrief-Alerte` (`--alerte --planifie`) sont
`Ready` et pointent désormais vers ce nouvel exécutable ; l'installation 1.8.54 reste sur
disque comme secours.

Scan de données privées avant le push de ce relevé : gitleaks 8.30.1, 0 fuite ; revue des 122
fichiers suivis et des 63 commits de HEAD : aucune adresse personnelle inconnue, aucun chemin
utilisateur, aucun jeton, aucune clé privée.

## Audit externe « passe 3 » du 16 décembre 2026 : réponse de triage

Le rapport a été reçu et trié le 16 décembre 2026. Il cible `SecDailyBrief@main` `7a7c1db4`
(1.8.54) et `Sec_Daily_report-@main` `2b490568`. Le tri est fait sur l'arbre vivant : pour
l'application, `7a7c1db4` plus le commit documentaire local `e63c1a1` (règles unifiées) ; pour
le moteur, `2b490568`.

Le moteur a été corrigé dans la branche `audit-passe3-2026-12-16` (PR #55) et fusionné dans
`main` par le merge commit `1980c33838c6a4b468a2986746f11669abae7d1f`. L'application a été
corrigée dans la branche du même nom (PR #11 ; correctifs `04f876b`, `55dfeae`, `de556a0`,
ré-épinglage `9e21c99`) et fusionnée dans `main` par le merge commit
`1cd4f421ae3f6ee274ad59d6871a7f7a1896886f`. `vendor/veille.py` est maintenant les 341 750 octets du commit moteur
`1980c338`, SHA-256 `b00aee631c904e5cf58993c826e80d3a6493a8aed992001efbd9b483c842f71b` :
`fetch_engine.py --sha 1980c338…`, `--verify` et `--verify --reseau` passent, et les octets
sont identiques a `git show 1980c338:veille.py`. Aucun tag ni release n'a été créé ; la
version reste 1.8.54.

Chaque constat a été reproduit avant correction par une sonde ou un test. Les nouvelles
sondes sont dans `tests/test_audit_2026_12_16_passe3.py` des deux dépôts ; les tests de
compatibilité de l'application sont dans `tests/test_engine_compat.py` et étaient rouges sur
l'ancienne copie `2b49056` (4 failed, 1 skipped sous Windows) avant de devenir verts sur le
ré-épinglage. Les règles suivies sont les neuf règles unifiées de `docs/RELEASE.md`
(« An external pull request arrives »).

### Verdicts

| ID | Verdict | Fait sur l'arbre courant, correction et preuve |
|---|---|---|
| C-1 | **accepté** ; corrigé (moteur PR #55 fusionnée en `1980c338`), ré-épinglé dans l'application (`9e21c99`) | Sonde `test_c1_url_publique_refuse_les_adresses_ipv6_de_transition` rouge sur `64:ff9b::a9fe:a9fe`, `::169.254.169.254`, `::127.0.0.1` ; `test_c1_le_dns_est_epingle_pendant_la_requete` rouge (la requête atteignait le serveur local après rebinding). `_ip_publique` déplie les préfixes de transition et `_get_publique` épingle les adresses validées dans `urllib3.util.connection.create_connection` par `threading.local`. Tests moteur verts et test de compatibilité vendu vert après ré-épinglage. |
| C-2 | **accepté** ; corrigé (moteur PR #55 fusionnée en `1980c338`) | Avant : `test_les_workflows_installent_par_empreintes` échouait sur `codeql.yml : python -m pip install --upgrade pip`. Retrait de cette ligne, ajout de `actions/setup-python@6d4fd22b20465ccc0f7354476588e8df7c9ca0e0` (le pin déjà utilisé par les trois autres workflows), et le test exige désormais `--require-hashes` sur chaque ligne `pip install`. Le SHA proposé par le rapport (`6d4fd22b20462...`) n'est pas le pin du dépôt : le pin existant a été repris. Les valeurs `run:` contenant `--only-binary :all:` sont citées pour rester un YAML valide. |
| M-1 | **accepté** et corrigé dans l'application ; plafond JSON mesuré sur la charge réelle | Trois rouges avant : `test_m1_la_cle_nvd_ne_suit_pas_une_redirection` (la redirection 302 vers `http://127.0.0.1` recevait `apiKey`), `test_m1_une_reponse_json_est_lue_en_flux_et_bornee`, `test_m1_un_slug_eol_hostile_est_refuse_avant_toute_requete`. Correctifs : `allow_redirects=False` dès qu'un en-tête `apiKey` est présent, lecture `stream=True` plafonnée à `TAILLE_MAX_JSON = 64 MiB`, slug `^[a-z0-9][a-z0-9._-]*$` et sous-chaîne interdite sous deux caractères. Mesure en ligne du 16 décembre 2026 avec la clé NVD locale : page CVE `resultsPerPage=2000` = 4 260 284 octets (4,06 MiB), page CPE 100 = 29 073 octets, `endoflife.date/api/all.json` = 6 204 octets. Le plafond de 64 MiB laisse une marge d'environ 15,7 fois sur la plus grande mesure ; test plancher synthétique à 1 Kio. |
| M-2 | **accepté** pour la rétrogradation VulnCheck (PR #55 fusionnée en `1980c338`, ré-épinglé) ; **accepted otherwise** pour les appels directs des collecteurs | `test_m2_collect_vulncheck_refuse_une_redirection_https_vers_http` rouge avant (l'URL `http://` était suivie), vert après `https_seulement=True` sur les deux appels `_get_publique` de `collect_vulncheck_kev`. Le constat « appels directs hors `_get_publique` » est vrai : il en reste 18 (hors l'appel interne du helper) ; ils visent des constantes HTTPS fixes et non des URL fournies par un tiers. Leur migration générale n'est pas faite dans ce lot (elle changerait la gestion des en-têtes `X-Api-Key`/`apiKey` de plusieurs API) ; seule la baisse HTTPS vers HTTP de VulnCheck est fermée. |
| M-3 | **accepté** ; corrigé (PR #55 fusionnée en `1980c338`, ré-épinglé) | `test_m3_proxy_entreprise_sans_dns_externe_local` rouge avant (`AdresseRefusee` sur `https://www.cert.ssi.gouv.fr/feed/` avec `HTTPS_PROXY` et `_resoudre_adresses` vide) ; vert après `_proxy_actif` et `_adresses_publiques(..., proxy_autorise=True)`. Une IP littérale interne, `localhost` et `.local`/`.internal` restent refusés derrière un proxy. Tests verts sous Windows et Linux, et test de compatibilité vendu vert. |
| M-4 | **accepté** ; corrigé dans l'application et dans le moteur (PR #55 fusionnée en `1980c338`, ré-épinglé) | `test_m4_fsync_dossier_einval_ne_casse_pas_ecriture_deja_remplacee` rouge dans chaque dépôt (EINVAL après `os.replace` faisait échouer/renvoyer False). `stockage.ecrire_atomique` et `veille._write_json_atomic` suppriment l'`OSError` du `fsync` de dossier après remplacement ; le second vide aussi `provisoire` après `os.replace`. Tests verts Windows et Linux, et test de compatibilité vendu vert. |
| M-5 | **accepté** ; corrigé dans l'application | `test_m5_les_versions_a_suffixe_et_les_prereleases_sont_ordonnees`, `test_m5_versions_corrigees_avec_suffixe_et_prerelease` et `test_m5_valider_actif_refuse_les_jokers_et_separateurs_cpe` rouges avant. `_version_cle` découpe les nombres et lettres, classe les pré-versions avant la version finale ; `valider_actif` refuse `*`, `-` et `:*?`/contrôles sur éditeur, produit et version, et `analyser` appelle ce validateur. Tests verts. |
| m-1 | **accepté** ; corrigé dans l'application | `test_app_smoke.py::test_effacer_donnees_retire_l_inventaire_actifs` rouge avant (`actifs.json` restait après effacement), vert après ajout de `exposition.chemin_actifs(self.dossier)` à `_effacer_fichiers`. |
| m-2 | **accepté** ; corrigé dans l'application et dans le moteur (PR #55 fusionnée en `1980c338`, ré-épinglé) | `test_m2_doctor_vulncheck_ne_suit_pas_une_redirection` rouge avant (le jeton suivait la redirection), vert après `allow_redirects=False`. `test_m2_verrou_etat_ne_suit_pas_un_lien_symbolique` rouge sous Linux sur `2b49056` (la cible du lien recevait `\0`), vert après l'`opener` avec `O_NOFOLLOW` ; ce test est sauté sous Windows faute d'`os.O_NOFOLLOW`. Le test de compatibilité vendu est vert sous Linux. |
| m-3 | **accepté** pour les volets reproduits ; **refusé** pour le volet MIME/Python 3.11 | Acceptés et corrigés : `test_m3_une_adresse_courriel_non_ascii_est_refusee` (rouge avant, `texte.isascii()`), `test_m3_police_pdf_essaie_la_suivante_apres_une_illisible` (rouge avant le retrait du `break` à `pdf_rapport.py:47`), `test_un_echec_apres_ecriture_des_secrets_restaure_les_anciens_jetons` (rouge avant, `assistant._terminer` restaure `anciens_jetons` si `configuration.enregistrer` échoue après les secrets). Refusé : le volet `MIMEMultipart` sans `policy=SMTP` sous Python 3.11 ne se reproduit ni sous Python 3.12.14 ni sous 3.14.4 (`build_message(...).as_bytes(policy=email_policy.SMTP)` avec un sujet emoji passe ; `_check_veille.py` sort 0). L'application exige `requires-python >= 3.12` et la CI utilise 3.12 ; le rapport était sur Python 3.11.2. Aucun `policy=SMTP` n'a été ajouté à ce titre. |
| m-4 | **accepté** ; corrigé (PR #55 fusionnée en `1980c338`) | Avant : `test_le_job_de_production_n_installe_pas_les_dependances_de_developpement` rouge (`main.yml` contenait encore `requirements-dev.lock`). L'étape de tests non bloquants qui installait les dépendances de développement est retirée du job de production ; `--only-binary :all:` est ajouté aux quatre workflows. Le test vérifie aussi l'absence de `requirements-dev.lock` dans `main.yml`. |
| m-5 | **accepté** ; corrigé dans l'application | `test_m5_la_logique_webhook_http_est_pure_et_sans_tkinter` rouge avant (`config.webhooks_en_clair` absent). La logique est extraite dans `config.webhooks_en_clair` ; `assistant._webhooks_en_clair` l'appelle et `tests/test_webhook_http.py` n'importe plus `assistant`. `test_app_smoke.py` fait `pytest.importorskip("tkinter")` hors CI. |
| o-1 | **refusé** : pas une injection exploitable | Les seuls drapeaux sont les littéraux de `COUNTRIES` dans `veille.py` (ex. `"flag": "🇫🇷"`), et `country_sections` n'accepte que `code in COUNTRIES` avant que `render_html` n'affiche `COUNTRIES[code]['flag']`. Aucune donnée de flux n'atteint ce champ. Le code n'a pas été changé. |
| o-2 | **accepté** pour la course de compteur NVD, corrigé ; **accepted otherwise** pour la requête CPE | `test_o2_deux_appels_nvd_concurrents_ne_contournent_pas_la_pause` rouge sur l'ancien code (deux attentes de 4,98 s simultanées), vert après le verrou `_VERROU_NVD` autour de `_attendre_nvd`. Le changement de `keywordSearch` vers `cpeMatchString` n'est pas fait : la réponse réelle pour ce paramètre n'a pas été mesurée dans ce tri, et le repli actuel `approximatif=True` reste conservateur (aucun verdict d'exposition n'en sort). |
| o-3 | **refusé**, déjà documenté | `docs/PROTECTION.md` décrit le bypass Repository admin des rulesets, les deux rulesets et le fait que l'automation ne peut pas les modifier. La valeur des identifiants (29617050, 28406821) et l'état GitHub n'ont pas été revérifiés dans ce tri ; aucun changement de code. |
| o-4 | **refusé** comme défaut | La différence est réelle localement : `idna==3.21` dans l'application, `idna==3.22` dans le moteur, avec des hachages cohérents dans chaque verrou. Deux environnements verrouillés indépendamment n'ont aucune obligation d'avoir la même version ; aucune exploitation ni CVE n'est démontrée ici. L'absence de CVE n'a pas été revérifiée en ligne. Aucun verrou modifié. |
| o-5 | **accepted otherwise** : le fait est exact, pas de traduction dans ce lot | Les 11 clés `panneau.versions`/`versions.*` existent en français et en anglais, et les sept autres langues retombent sur l'anglais par `i18n.textes()`. Ce repli est documenté dans la docstring de `i18n.py` et un identifiant technique n'est jamais affiché. Aucune traduction ajoutée ici ; c'est un lot d'interface séparé. |

### Ce qui est corrigé, refusé, vérifié

- **Corrigé dans l'application (`04f876b`, docs `55dfeae`, correctif de sonde `de556a0`,
  ré-épinglage `9e21c99`)** : M-1, M-4 (volet application), M-5, m-1, m-2 (volet docteur),
  m-3 (courriel ASCII, police PDF, restauration des jetons), m-5, une partie de o-2. Tests :
  `tests/test_audit_2026_12_16_passe3.py`, `tests/test_app_smoke.py` (deux nouveaux tests),
  `tests/test_webhook_http.py` (sans tkinter), et `tests/test_engine_compat.py` pour les
  invariants vendus.
- **Corrigé dans le moteur (`ae5d3f3`, `deb34e6`, `6250dac`, fusionnés par la PR #55 en
  `1980c338`)** : C-1, C-2, M-2 (VulnCheck), M-3, M-4 (volet moteur), m-2 (verrou), m-4.
  Tests : `tests/test_audit_2026_12_16_passe3.py`, `tests/test_dependances.py`.
- **Ré-épinglage** : `vendor/veille.py` et `vendor/engine.json` mis à jour par
  `tools/fetch_engine.py --sha 1980c338…` depuis le commit fusionné ; `--verify` et
  `--verify --reseau` OK ; comparaison octet pour octet avec `git show 1980c338:veille.py`
  vraie. Cinq tests de compatibilité ajoutés, rouges sur l'ancienne copie `2b49056` et verts
  après le ré-épinglage (sous Linux pour celui qui utilise `O_NOFOLLOW`).
- **Refusés** : o-1 (drapeaux statiques), o-3 (documenté), o-4 (pas un défaut), volet
  MIME/Python 3.11 de m-3 (non reproduit sur les versions supportées).
- **Accepted otherwise** : appels directs des collecteurs en M-2, requête CPE en o-2,
  traductions en o-5.
- **Mesure M-1 faite** : voir la ligne M-1. Aucun plafond non mesuré ne reste.
- **Contrôles avant fusion** : PR moteur #55, `controles`, `analyser` et CodeQL verts ; PR
  application #11, `pytest (ubuntu-22.04)`, `pytest (windows-latest)`, `analyser` et CodeQL
  verts (la première analyse d'application avait signalé une sonde de test en
  `py/incomplete-url-substring-sanitization`, corrigée par `de556a0`).
- **Contrôles après fusion** : sur `1980c338` et sur `1cd4f421`, les workflows `CodeQL`,
  `tests`/`Vérifier` sont en succès ; l'analyse CodeQL de chaque commit rapporte 0 résultat,
  172 règles, aucune erreur, et l'API Code Scanning donne 0 alerte ouverte sur chacun des
  deux dépôts. Aucun tag ni release n'a été créé.

### Prémisses et contrôles vérifiés

- `git diff --shortstat 2e5c66b3 7a7c1db` : 25 fichiers, 1 812 insertions, 23 suppressions.
  `2e5c66b3` est le merge de la PR #8 (`handover-1.8.53`). Confirmé.
- Arbre moteur de départ `2b4905683ef002f0c70748f56f35a8e6598523e7` ; l'ancien
  `vendor/veille.py` était les 336 770 octets de `2b49056` (SHA-256 `bb6c81c3...`). Après
  ré-épinglage : 341 750 octets, SHA-256 `b00aee63...`, commit `1980c338...`.
- Tag annoté `v1.8.54` : objet pointant `e21f53bbcc02157bdf856b378b0a0b4912decd50`, arbre
  `df45b543adb6aba553d26a8816dda0f65ca08463`, `revue: aller`, `relu_sur` `878f4fa4...`,
  `relu_par` `revue-1, revue-2`. `tools/verifier_revue.py --tag v1.8.54` : conforme. La
  publication et les actifs distants n'ont pas été relus dans ce tri.
- `reportlab==5.1.3` est bien dans `pyproject.toml`, `requirements.txt` et
  `requirements-ci.lock` ; le verrou porte deux lignes `--hash=sha256`. Les statuts
  « 0 vulnérabilité / non yanked » relèvent d'une vérification OSV/PyPI en ligne non rejouée.
- Le rapport dit « les 10 constats de la passe 2 » ; sa propre énumération
  `C-1, C-2, M-2..M-4, m-2..m-5` ne contient que **neuf** identifiants. Le rapport de la
  passe 2 n'est pas joint au workspace : l'allégation « 10/10 » n'est donc pas vérifiable
  comme telle. Les neuf identifiants nommés sont bien présents sur `2b49056`.
- Python 3.12.14 classe `64:ff9b::a9fe:a9fe` et `::169.254.169.254` globales (le constat
  tient), mais `64:ff9b:1::a00:1` est déjà `is_global == False` sur cet interpréteur : la
  prémisse « accepté par `is_global` » n'est pas reproduite pour ce préfixe. Le correctif
  refuse explicitement `64:ff9b:1::/48` malgré tout.
- Les comptes de tests du rapport sont propres à son environnement sans `python3-tk` (502
  passés, 8 sautés). Ici, avant correctifs : 578 passés, 23 sautés sous Windows et 593 passés,
  8 sautés sous Linux pour l'application ; le rapport annonce par ailleurs 298 tests moteur.
  Après correctifs et ré-épinglage : **596 passés, 24 sautés** (Windows) et **612 passés,
  8 sautés** (Linux) pour l'application ; **305 passés, 2 sautés** (Windows) et **307 passés**
  (Linux) pour le moteur. Le lanceur WSL a émis son avertissement de session systemd sans
  rapport avec pytest.
- `ruff check .` sur l'application : OK. `tools/relire_tests.py --exceptions ...` : 44
  littéraux, 44 acceptés, 0 nouveau, 0 périmé. `tools/bump_version.py --check` : 1.8.54 aux cinq
  emplacements. `python _check_veille.py` : `OK: all offline checks pass` (sortie 0, Python
  3.12.14). `py_compile` de `veille.py` : OK. La sonde de concurrence NVD et le verrou
  `O_NOFOLLOW` ont aussi été vus rouges sur une copie de travail du commit de base.
- **Non rejoués dans ce tri** : `bandit` (absent du venv), l'audit OSV/PyPI, le graphe
  PyInstaller complet, les règles GitHub et les actifs distants de la release. Les sondes de
  l'auditeur sur ces points ne sont ni acceptées ni refusées comme défauts de code ; elles
  restent des contrôles externes à refaire lors de la publication.
- Le volet `MIMEMultipart`/Python 3.11 de m-3, déjà refusé ci-dessus, n'a pas été corrigé :
  les essais sous 3.12.14 et 3.14.4 n'échouent pas. Le rapport de l'auditeur sous 3.11.2 n'a
  pas pu être reproduit faute d'interpréteur 3.11 local.

## 1.8.54 published on 16 December 2026

Release v1.8.54 was published from merge commit
`e21f53bbcc02157bdf856b378b0a0b4912decd50` (tree
`df45b543adb6aba553d26a8816dda0f65ca08463`), PR #9. The annotated tag `v1.8.54` records
`revue: aller`, `arbre: df45b543adb6aba553d26a8816dda0f65ca08463`,
`relu_le: 2026-12-16T16:06:31Z`, `relu_sur: 878f4fa4a306ce4ffcad7e942d605ddf154d1761` and
`relu_par: revue-1, revue-2`. Release run `49841564267` finished with the four jobs `revue`,
`windows`, `linux` and `publier` in `success`:
`https://github.com/Hormerty/SecDailyBrief/releases/tag/v1.8.54`.
Five assets are published: the four archives and `SHA256SUMS`. Code Scanning on the merge
commit `e21f53b` reported 0 results and 0 open alert. The release is not installed locally.
It adds the per-version exposure check (NVD CPE, KEV, SSVC, fixed version, endoflife.date,
vendor advisories, keyword fallback), the text/PDF report setting and its PDF attachment.

## 1.8.53 published on 16 December 2026

Release v1.8.53 was published from merge commit `b8c280a07f7a5c4ae5c7f9f9cc836f3bcde0ac07`
(tree `5da9b8c52d61b5f7f9aa9a1a4839b36d2d1ae89b`), PR #7. The annotated tag `v1.8.53` records
`revue: aller`, `arbre: 5da9b8c52`, `relu_le: 2026-12-16T08:57:14Z`,
`relu_sur: 0d6c1e33d689b34a5a75fa8263f1e1caf5f87bb7` and `relu_par: relecteur-1, relecteur-2`.
Release run `49758537705` finished with the four jobs `revue`, `windows`, `linux` and
`publier` in `success`: `https://github.com/Hormerty/SecDailyBrief/releases/tag/v1.8.53`.
Five assets are published: the four archives and `SHA256SUMS`. Code Scanning on the merge
commit `b8c280a` reported 0 results and 0 open alert on both repositories. The release is
not installed locally.

## Triage briefs of 16 December 2026 (A, B, C)

Three briefs were triaged against `main` `6100a78` and 1.8.52 (engine `2b49056`). No finding
was accepted: A and B repeat six false or unfounded findings, B cites a commit that does not
exist (`a1b2c3d4...`), and C relies on erroneous fetch paths and a date before the
repository's creation. See `docs/AUDIT-2026-12-16-A.md`, `-B.md`, `-C.md`. Private-data scan
of tracked files and history, before this push: no personal address, token or user path;
only test placeholders (including `quelquun@outlook.com` and `93.184.216.34`) and GitHub
noreply authors.

## Third-party audit of 14 December 2026 - triaged on 15 December, local only

The report targeted `3c5d854` (branch `arena/...`, engine `1f85d335`, 1.8.49). It was triaged
against `main` at `229b52c` with engine `d36e4b4`.

- *Refused, already corrected*: H-1 (erase leaves `rapport.txt`, `derniere_veille.json`,
  `.moteur.verrou`: listed in `_effacer_fichiers`, tests in `test_app_smoke.py` and
  `test_engine_compat.py`); M-1 (alert failure guard: `degradation_reason` now applied in
  `_main_alert_sous_verrou`); B-1, B-2, B-3, B-4, B-5, B-6, B-8, B-9, B-10, B-11 and the dead
  code list (each absent from the current tree).
- *Accepted*: B-7 (`AUDIT.md` row 12 now resolved) and a stale count in a `doctor.py`
  comment (now twelve on Windows, thirteen on Linux). Documentary only: no automated check
  covers either; `git branch -a` shows only `main`.
- *Not verifiable by the reporter*: `--verify --reseau`. Replayed here: OK for `d36e4b4`.
- Checks: full suite 535 passed, 23 skipped before the two edits; `test_docs.py` and
  `test_doctor.py` rerun after them (46 passed). Code Scanning on both repositories: no open
  alert, as reported by the owner (not read through the API, which answers 401 without a token).
- The two edits are local commit `826e952`, **not pushed**: `origin/main` does not carry it
  and no tag is implied.

## Third-party audit of 15 December 2026 - triaged 16 December, local branch `audit-2026-12-16`

The report audited a local 1.8.49 snapshot (`3c5d854`, engine `1f85d335`) against public
`v1.8.52`; it was triaged on `main` at `229b52c` plus the two local documentation commits.
The verdicts and probes are in `docs/AUDIT-2026-12-16.md`.

- *Refused, already corrected in 1.8.52*: A15-H1, A15-M1, A15-L3, A15-L4, A15-L5, A15-L6,
  A15-L7, A15-L9.
- *Accepted and fixed*: A15-M2 (the keyring is restored after a failed `ecrire_atomique`),
  A15-M3 (`valider_perimetre` applies the engine rules), A15-L1 (`_remettre_secrets` writes in
  a daemon thread), A15-L2 (directory fsync in `ecrire_atomique`), A15-L8 (`test_docs` catches
  `198 security sources`). Each new test fails on the pre-fix sources and passes after.
- *A15-M4, engine*: `liens_affiches` counted `top_priorities(groups)`. Engine PR #54 merged as
  `2b49056` (297 passed, 1 skipped). `vendor/veille.py` re-pinned to `2b49056` (336 770
  bytes, `sha256 bb6c81c3...`); `--verify` and `--verify --reseau` pass; the compatibility
  test fails on the old `d36e4b4` copy and passes now; the README `SOURCES.md` link is updated.
- The report's premise that no length ceiling exists (A15-L1) is false: `__main__.py` sets
  `LONGUEUR_MAX_VALEUR = 32_000`. Its attribution of the missing directory fsync to S-14
  (A15-L2) is also wrong: S-14 was the engine `_write_json_atomic`.
- Checks: 543 passed, 23 skipped (Windows) and 558 passed, 8 skipped (Linux) after the fixes;
  `ruff`, `relire_tests.py` and `bump_version.py --check` pass. Code Scanning, read through
  the authenticated API before and after the merges: 0 open alert on both repositories;
  analyses of `1cb53da` and `2b49056` reported 0 results.

## 1.8.52 published on the new public history

Release v1.8.52 was published on 15 December 2026 from the root commit
`cca67d75658037d70b3b0cc06d9e5b57d52b071f` (tree
`d01be8afe7f434534d107c6281aa04b2d8028b58`). The annotated tag `v1.8.52` records
`revue: aller`, `relu_sur` equal to that root commit, `relu_par: relecteur-1, relecteur-2`
and `relu_le: 2026-12-15T19:26:46Z`. Release run `49627311863` finished with the four jobs
`revue`, `windows`, `linux` and `publier` in `success`:
`https://github.com/Hormerty/SecDailyBrief/releases/tag/v1.8.52`.

The assets were downloaded and checked against the API digests and `SHA256SUMS`:

| Asset | Bytes | SHA-256 |
|---|---:|---|
| `SecDailyBrief-1.8.52-linux-x86_64.tar.gz` | 17 151 288 | `949a5d3924b0281c125d097e756d26d08869281d69a811a08473b0026617874f` |
| `SecDailyBrief-1.8.52-linux-x86_64-portable.tar.gz` | 17 151 679 | `8e616b5addb7835d943af7a7a1a9fc2fad3d909abe812983562d71c99fa147a2` |
| `SecDailyBrief-1.8.52-win64.zip` | 16 898 612 | `ef6ae527922a9be78c80406818ef54ac254ee878f3666e93f815f3d409d127bb` |
| `SecDailyBrief-1.8.52-win64-portable.zip` | 16 898 714 | `5aa5f0086d3ef42c04e11fb6a4e13ed76213bc42af4aa9c07328abe5c711980c` |
| `SHA256SUMS` | 426 | `73f943460a56b08a7f056b1f0680bde2e69e249a286ab8ca7b5847c4104ff18a` |

Each archive has one attestation. The new public repository has one branch (`main`), one
commit, one tag and one release. The old 87 branches, 61 tags and 60 releases remain only in
the private archive; do not make it public.

The local installation `D:\SecDailyBrief\SecDailyBrief-1.8.52-win64` was extracted from the
published Windows archive (1 616 files, FileVersion 1.8.52.0); `--doctor --json` on an empty
data directory reports engine `ok` at pin `d36e4b4` and the expected missing-configuration
failures. Both scheduled tasks point to that executable. The local clone contains only the
root commit and the tag `v1.8.52`; no real run was launched from this session.

State of the two repositories after 1.8.50 went out and was deployed on 14 December: the
24-finding external audit of 12 December is closed where it could be, the VulnCheck catalogue is
read again, an HTTP webhook can no longer send its secret in clear, and the state files are
written under one cross-platform lock. **1.8.39** anchored the engine pin outside the repository,
**1.8.40** added VulnCheck KEV, **1.8.41** the CIRCL enrichment, and **1.8.42** carries the audit
corrections. Engine `f1924f1`, 231 tests at that publication. **1.8.43** - the audit's residue,
engine `87cd33b`, 251 tests - closes S-05, S-07/S-08, S-12, S-15, S-18 and S-21; two readers
returned `BLOQUANT` on two successive trees, each defect was reproduced and fixed, and the
correction was re-read before the tag. **1.8.44** - S-17's collector table and S-19's example
perimeter, engine `73beee0`, 253 tests - was published on 13 December. **1.8.45** - S-17's second half, engine `86d06a6`, 259 tests - was published on 13 December.
**1.8.46** - the build's `.spec` and the engine's marker docstring, engine `6332d38`, 261 tests
- was published on 13 December.
Read this with `docs/RELEASE.md` (the review gate), `docs/PROTECTION.md` (what the pin, the rulesets
and the password storage do and do not prove) and `docs/AUDIT-COMPLET-2026-12-01.md`. The replayable
check is `.tmp\suivre_release_param.py <sha>` (it reads the token from the Windows credential
store) - session scripts, not versioned. The release archives downloaded
to verify a publication are deleted once the numbers are written down, so the figures below are what
was measured at publication, not a cache that can be re-read.

## Audit of 15 December 2026 - triaged, engine re-pinned, 1.8.51 prepared locally

The external report on `8631091792a377b4d7983e9ef680f907dafb29fd` and the vendored engine at
`dbb94aa6c1b6ca70ac1a5563ac1c485dd2edd3b7` was taken by the seven rules. Every active finding
was reproduced on those bytes before correction; the full answer, with its accepted, accepted
otherwise and refused lists, is `docs/AUDIT-2026-12-15.md`. The accepted points, in its words:

- **C-1**: `plateforme/linux.py`: `lstat` and `S_ISDIR` before any `chmod`; a `mkdir`/`lstat`
  error falls back to the XDG directory.
- **C-2**: engine `collect_vulncheck_kev`: only STORED and DEFLATED; bounded
  `read(TAILLE_MAX_CATALOGUE + 1)`.
- **M-1**: `config.py`, `assistant.py`, `runner.py`: `webhooks_http` consent in `config.json`,
  strictly boolean; the first interactive save reaches the confirmation and persists it; the
  runner reads it as well as the environment.
- **M-2**: engine: resolved public hosts, every redirect revalidated, credentials stripped on an
  origin change or downgrade, 8 candidates from the home page, HTTPS public backup URL.
- **M-3**: `updates.py`: 2 MiB + 1 ceiling.
- **M-4**: engine `collect_rss`: a date synthesized on arrival is still checked against `seen`.
- **M-5**: `schedule.py`: 15 s; `linux.py`: 5 s, `--`, and a `pwd` fallback, both measured.
- **m-1**: `doctor.py`: accumulate `iter_content` up to 64 KiB (real response 9 072 bytes).
- **m-2**: `plateforme/linux.py`: `O_NOFOLLOW` when the platform has it.
- **m-3**: engine `_write_text_atomic`: `mkstemp` in the target directory, `fsync`, `os.replace`.
- **m-4**: `app.py`: `stats.db-*` in the erasure list.
- **m-5**: accepted otherwise: `codeql.yml` uses the already reviewed `requirements-pip.lock`
  with `--require-hashes`; no new lock is needed.
- **o-1**: refused (already documented): the live-environment exposure is removed after import
  by the 1.8.43 pipe; the import window and in-memory residue are in `docs/PROTECTION.md`.
- **o-2**: `AUDIT.md` aligned with its own status table; `tests/test_core.py` imports `etat`.

The report's premises were checked as well: audited commit, engine pin, 188 feeds and 11 API
collectors, 9 languages and 532 tests at the audited tree. Its corrections to its own brief
(`SECURITY.md`, `config.example.json`, `AUDIT.md` location and its premise drift) are correct
and are not findings against the code.

State: engine PR #49 was merged as `93cedc5`, the resolution/redirect follow-up PR #50 as
`4fb3d5`, and the credential-stripping follow-up PR #51 as
`d36e4b47257361ad5cf111b64a1090ab575bd5aa`; `main` later took the CodeQL Action 4.39.6 and
Dependabot grouping change as `2f33454`, 297 tests (296 passed, 1 skipped under Windows; 297
passed under Ubuntu). Application PR #132 was merged as
`2c9cfedd42011749bf06d9747810c20f826c8abe` (tree `68bae2ae6`), re-pinned to `d36e4b4`, version
`1.8.51`; 558 tests (Windows `535 passed, 23 skipped`; Ubuntu `550 passed, 8 skipped`); `ruff`,
`tools/relire_tests.py --exceptions` and `tools/bump_version.py --check` pass. The nine new
compatibility tests fail on the old pins and pass on `d36e4b4`; the POSIX symlink test is
skipped on Windows. Review history: the first head received two BLOQUANT verdicts (M-1
first-save consent, strict boolean, SSRF by resolution and redirect, rule 6 measurements); the
second head received one BLOQUANT (the manual redirect loop forwarded the bearer token across
origins). All blockers were reproduced and corrected; `relecteur-1` and `relecteur-2` returned
**ALLER** on `83640c0`, and the tag records `relu_sur: 83640c0`, `relu_le:
2026-12-15T17:21:18Z`, `relu_par: relecteur-1, relecteur-2`, `arbre: 68bae2ae6`.

Measured bounds: VulnCheck doctor 9 072 decoded bytes in two gzip chunks (2.106 s; cap 64 KiB);
`schtasks /Query /TN` 32-40 ms and full `/Query` 523-534 ms (bound 15 s); `loginctl show-user -p
Linger` 4.0-4.6 ms over five calls (bound 5 s); GitHub `releases/latest` about 12 Ko (cap 2 MiB);
redirects keep `requests`' default of 30 hops, with a three-hop public chain test.

Known non-blocking residuals from the review: the pre-check resolution can still be followed by
a DNS-rebinding answer at connect time; `_get_publique` strips explicit headers but not
`session.auth` or a default `Authorization` on the session (the production `create_session`
carries neither); `_doit_retirer_auth` does not strip on an `http` to `https` same-host port
change where `requests` would (no authenticated caller starts on `http`); and a chain beyond 30
hops is reported to the user as "adresse non publique" while the log keeps the precise reason.

The local 1.8.51 was rebuilt from final pin `d36e4b4` with PyInstaller 6.22.3:
`D:\SecDailyBrief-build\dist\SecDailyBrief-1.8.51-win64.zip` (16 259 215 bytes, `sha256
487b00e4...`) and `SecDailyBrief-1.8.51-win64-portable.zip` (16 259 317 bytes, `sha256
2beb2996...`); the folder was reinstalled at `D:\SecDailyBrief\SecDailyBrief-1.8.51-win64`
(1 568 files, `FileVersion 1.8.51.0`). `--doctor --json` on an empty data directory reports the
engine `ok` at pin `d36e4b4` and the expected missing-configuration failure. The live
`D:\SecDailyBrief-data` was not touched. The two scheduled tasks now point to the 1.8.51
executable (migrated headlessly; the previous task XML is saved in `.tmp\taches-avant-1851`).
No real run was launched from this session; the next scheduled trigger will be the first one.

The tag `v1.8.51` was pushed and release run `49601271986` finished with `revue`, `windows`,
`linux` and `publier` all successful. The four assets and `SHA256SUMS` were downloaded and
matched against both the release digests and each other: Linux `17 149 392` bytes
(`bd2247c3...`), Linux portable `17 152 170` (`2797cd1d...`), Windows `16 897 961`
(`54693888...`), Windows portable `16 898 063` (`e1b4c0cd...`). The release appears at
`https://github.com/Hormerty/SecDailyBrief/releases/tag/v1.8.51`.

After the tag, the two Dependabot PRs on the application were merged: #130 (codeql-action
`4.39.6`, SHA checked against the release tag `819595899d1cfe1cc8699600736abce75d59edb3`) as
`d139b50`, and #131 (attest-build-provenance `4.2.2`, SHA checked against
`4d101475d8b20a2381f78447822ac1eab6504dd8`, `subject-path` still supported by `action.yml`)
as `78062c7`. The release tag stays on `2c9cfed`.

The engine Dependabot PRs #47 and #48 were replaced by grouped PR #52, merged as `2f33454`:
`github/codeql-action/init` and `analyze` both move to `4.39.6`, and
`.github/dependabot.yml` now groups minor and patch GitHub-actions updates. #47 and #48 are
closed. Engine `main` is at `2f33454`.

The CodeQL code-scanning page was then cleaned. PR #133 removed the high-severity
false-positive assertion in `tests/test_audit_2026_12_11.py` (the masked detail is now
compared exactly) and replaced eight unnecessary lambdas in `tests/test_schedule.py` with
direct function references. PR #134 declared `__all__ = ["app", "main"]` in `main.py`, so
the deliberate PyInstaller import is counted as used. The main scan reports **0 open and 0
dismissed alerts**. Application `main` is at `3b937c6`.

## What is published

| | Version | Note |
|---|---|---|
| `SecDailyBrief` | 1.8.51 | tagged `v1.8.51` on `2c9cfed` (tree `68bae2ae`), `revue: aller` by relecteur-1 and relecteur-2, four archives, `SHA256SUMS`, one attestation per asset |
| engine `Sec_Daily_report-` | main `2f33454`; 1.8.50 pin `dbb94aa`, 1.8.51 pin `d36e4b4` | 336 606 octets, `sha256 9f50abed...`, 199 sources (188 feeds and 11 API collectors), 297 tests |

## 1.8.50, 14 December 2026 - published

The audit of 14 December 2026 (state 1.8.49; one high, one medium, eleven low findings) was
taken by the written rule: each claim was reproduced on the current tree before correction.
Every finding was accepted and fixed in 1.8.50:

- **H-1 (high)**: "Delete all my data" now removes `derniere_veille.json`, `rapport.txt` and
  `.moteur.verrou`; the marker and lock names are pinned to the engine's own by a
  compatibility test. The new test fails without the fix.
- **M-1 (medium)**: the alert failure guard counted 188 feeds + 1 while the alert only reads
  32 feeds and 11 collectors. The first attempt (8b6fc93) compared `len(errors)` with
  `len(sources_alerte()) + EXTRA_SOURCES`; relecteur-2 reproduced that it stayed green for the
  default desktop without a VulnCheck token, where VulnCheck skips without an error (32 + 10
  possible errors against 43). **dbb94aa** replaces that threshold with the daily report's
  degradation criterion applied to the alert's own total (no reachable source, more than 30%
  in error, or CISA KEV unavailable returns 1). Engine test and app compatibility test now
  simulate that default and fail on 8b6fc93. Engine `dbb94aa` was pushed and re-pinned on
  14 December: 330 217 bytes, `sha256 9814db66...`, 280 tests.
- **B-1**: the secret-pipe test clears the six `_CLES_SECRETES` variables before setting its
  own, so an exported token cannot turn it red.
- **B-2**: task-name validation (`noms.py`) is called by every function of `schedule` and
  `planificateur_linux`; tests cover the five entry points and the Linux planner.
- **B-3 to B-8**: diagnostic counts are 12 Windows / 13 Linux with VulnCheck named; RELEASE.md
  names both hashed locks; TESTS.md now counts 532 tests (515 passed, 17 skipped); launch.md
  says 199 sources and its table row is repaired; AUDIT.md statuses 9-12 are updated;
  PROTECTION.md describes the short-secret masking.
- **B-9**: the rule "No em dash in prose" is applied by sweeping every app-owned text file
  outside `vendor/` (365 occurrences, including 67 in CHANGELOG, 7 in build scripts and 5 in
  workflows that the audit's count omitted). The test-mail subject uses a middle dot; the
  vendored engine bytes are untouched.
- **B-10 (engine)**: the HTML silent-source line says `d` (the text already did); the
  report and alert signatures, and the feed user-agent, say SecDailyBrief. Test added.
- **B-11**: `FUSEAU_PAR_DEFAUT` lives once in `fuseau.py`; the runner reads
  `configuration.FUSEAU_PAR_DEFAUT`; erasure uses `logging_setup.SAUVEGARDES`.
- **Dead code**: `secrets.effacer`, `logging_setup.ligne_horodatee` (and its two tests),
  `brouillon["perimetre_restaure"]`, `lock.NOM_PAR_DEFAUT` (tests use `None`) and the engine's
  `WEBHOOKS_BRUT` are removed; the guard is fixed by M-1.
- **SOURCES.md link** now points at the pinned engine commit.
- **Observation, not a finding**: the collection has no global deadline in the engine; the
  application's 20-minute kill remains the bound. No change in this lot.

Refused: none. Two premises were corrected while verifying: the em-dash count omitted
CHANGELOG, tests, tools, build scripts and workflows; the text version of the silent-source
banner already used `d`.

Two readers returned `BLOQUANT` on the first head (relecteur-1: the em-dash count; relecteur-2:
the default VulnCheck case of M-1); both defects were reproduced, fixed, and the final tree
`5f1f5a6b` was re-read `ALLER` by both.

State: engine `dbb94aa`, 330 217 octets, `sha256 9814db66...`, 280 tests, pushed and verified;
the application 532 tests (515 passed, 17 skipped). **Published as `v1.8.50`**: annotated tag on
the merge commit `2c79a88` (tree `5f1f5a6b`), `relu_sur: 09ede42`, `relu_le:
2026-12-14T15:50:00Z`, `revue: aller` by relecteur-1 and relecteur-2, release run 49326970899
(revue, windows, linux, publier all successful), four archives and `SHA256SUMS`, one attestation
per asset; the Windows archive is `sha256
c1d4a20f7e242b58052f5535298a4f96d17cda929da6b8eaf4507c214cd743bb`, 16 889 165 bytes. The
installed build is that CI archive (1 616 files, `FileVersion 1.8.50.0`, embedded pin `dbb94aa`):
`--doctor` answers 12 checks, 0 failure, 0 warning, with `VulnCheck jeton accepte, catalogue
annonce`, and a preview run finished `code=0` in 138.9 s. `audit_sortie.py` reports four
historical points (network retries before the token, and eight dormant sources); documentation
and code do not contradict each other.

## 1.8.43, 13 December 2026 - published

The audit's residue, taken finding by finding with the same rule: reproduce, then fix with a test
that fails without the correction. **S-07/S-08**: a webhook is posted with three attempts and a
bounded `Retry-After` (10 s), a `429`/`5xx` is retried, and the POST no longer follows a redirect
(a revoked Slack webhook answered `302`: the request went to the host the responder chose - the
`302` turned the POST into a GET, so neither the body nor the webhook URL was sent there, but the
redirect still took the request and the client's address somewhere the operator never configured).
**S-12**: the anti-duplicate guard no longer fails open - a `derniere_veille.json` marker is
written on every send, and the guard blocks if the database *or* the marker says the day. That
covers the base that is absent, read-only (it accepts a connection, refuses the write and still
returns yesterday's date) or back with its history after a send made without it; the marker is in
both CI state lists. **S-15**: `ipv4_only()` takes a non-blocking lock and refuses a nested or
concurrent entry. **S-18**: the bounded body is returned as bytes (`CorpsLu`) instead of being
written into `requests`' `_content`/`_content_consumed`, and a home page without a declared charset
is decoded declared → UTF-8 → cp1252. **S-05**: the secrets leave the child's live environment once
the engine module is loaded (`SECRETS_RECUS`, `_secret()`); `/proc/<pid>/environ` is the exec-time
block and never showed them, but the live block carried them for any child process or in-process
reader, and a dump sees them either way. **S-21**: the lock - whose body runs at `__enter__` - and
the `Popen` have separate `try` blocks, and a NUL byte in an e-mail address is refused. Two findings
are set aside with their reason: **S-17** (a collector registry and a side-effect-free import would
refactor `main()`, too large to mix into this lot) and **S-23** (a hashed lock for the engine's CI
needs the network to be generated; the engine pins its direct dependencies but not the transitive
ones with hashes). S-16 stays refused (GIL builds only).

Both independent readers returned **BLOQUANT**, twice, and were right both times. First tree: the
lock's `try` did not cover `__enter__` (a raising mutex escaped `executer()`), and the marker was
written only when `open_db()` returned `None`. Second tree: the guard read the marker only when the
database returned nothing, so a read-only base holding yesterday's date - or a base back with its
history - reopened it. Each defect was reproduced, fixed, and its test shown red first; the counts
and four statements of the notes were corrected the same way, and the tree was re-reviewed after
each correction.

Published on 13 December: merge commit `a92edac` (tree `c9c1411`, the reviewed tree), tag `v1.8.43`
annotated `revue: aller` by relecteur-1 and relecteur-2 at `2026-12-13T11:15:07Z`, `relu_sur:
fdaa402`. Release run `49102708274`: `revue`, `windows`, `linux` and `publier` in `success`; four
archives and `SHA256SUMS`, one attestation per asset. The Windows archive
(`sha256 3eb0459a…ad30`, 16 878 856 bytes) was checked against `SHA256SUMS` and installed in
`D:\SecDailyBrief\SecDailyBrief-1.8.43-win64` (1 616 files, `FileVersion 1.8.43.0`); `--doctor`
answers **11 checks, 0 failure, 0 warning** with the engine `87cd33b` verified (the embedded lock is
the published one), and a preview run of the installed binary finished `code=0` in 124.1 s with its
VulnCheck collector reading the token through `SECRETS_RECUS` ("9 new") - the end-to-end proof that
the secret pipe works in the shipped bytes.

State: engine pin `87cd33b`, 326 273 octets, `sha256 29e3196c…d58`, 250 tests at that commit (the
engine's `main` is `27cfb06`, 251 tests - one test added after the pin, `veille.py` unchanged);
pushed and verified against GitHub (`--verify --reseau`). The application: 499 tests (482 passed,
17 skipped).

## 1.8.44, 13 December 2026 - published

The two points 1.8.43 left aside, taken while they were fresh. **S-17, first half**: the eleven API
collectors were copied as eleven `try/except` blocks in `main()` and again in `main_alert()`;
`COLLECTEURS` now holds the order and the normalised signature, `collecter_apis()` is the single
reliability boundary, and a test checks the table against `EXTRA_SOURCE_NAMES`, that each entry
calls exactly one collector, and that both paths go through it. The engine loses 3 871 bytes in all (326 273 → 322 402): 3 782 of copied collector blocks and 89
of keyword lists. **S-19, the residue**: six site cities were removed from
`config.example.json` **and** from the engine's default `COUNTRIES` - the vendored copy carried them
too, which the first fix missed and the second reader caught; the language lists keep their
capitals, the product keywords stay (a template has to show keywords that match product names),
and the names are not repeated in these notes. The sample also carried a `_commentaire` key that
the validator refused: copying it, as the README says, did not load; the key is gone and a test
now loads and validates the shipped file. The untracked `SecDailyBrief.spec` (absolute venv
path, `hiddenimports=['veille']`) was removed from the desktop; `build.ps1` regenerates it on every
local build, which is exactly why it must stay ignored and be removed after one.

What is **not** done, and why: the second half of S-17 (an import without side effects) means
moving the compilation of ~30 regexes off the module import - a design change that touches every
test helper which chdirs before importing, not a cleanup; S-23 still needs the network to generate a
hashed lock. Both stay in "What remains".

Published on 13 December: merge commit `d14b62f` (tree `2da5c73`, the reviewed tree), tag `v1.8.44`
annotated `revue: aller` by relecteur-1 and relecteur-2 at `2026-12-13T12:16:36Z`, `relu_sur:
45665e0`. Release run `49108439035`: `revue`, `windows`, `linux` and `publier` in `success`; four
archives and `SHA256SUMS`, one attestation per asset. The Windows archive (`sha256 589990d8…7fa6`,
16 877 999 bytes) was checked against `SHA256SUMS` and installed in
`D:\SecDailyBrief\SecDailyBrief-1.8.44-win64` (1 616 files, `FileVersion 1.8.44.0`, embedded pin
`73beee0`). State: engine `73beee0`, 322 402 octets, `sha256 40eb2aac…a9e`, 253 tests, pushed and
verified against GitHub (`--verify --reseau`); the application 499 tests (482 passed, 17 skipped);
`--doctor` answers 11 checks, 0 failure, 0 warning, and a preview run of the published binary
finished `code=0` in 147.7 s with every collector of the table in the journal.

## 1.8.49, 14 December 2026 - published

CVE-2026-93680 a été publiée le 29 octobre (NVD, GitHub), le moteur a tourné le 30 et ne l'a pas
vue : une seule page de 100 avis, sur une journée à plus de 500. **La collecte s'élargit** - GitHub
paginé par jour (1 000 collectés, 200 conservés, critiques d'abord), NVD à 10 CVE par éditeur et 100
au total - et **NVD lit son CVSS** (9,8 → +3), au lieu de ne peser que 2 points. **Deux sources
fortes suffisent** : seules les sources de poids ≥ 3 comptent (NVD passe à 3), deux donnent +2,
trois ou plus +3 ; le nombre affiché reste le total des sources.

Le lot clos aussi les petites dettes : le docteur journalise un périmètre qui ne charge pas, les `.toml`
sont en LF, un build local réussi sort 0, et la date d'ajout au KEV figure dans le détail.

Le magasin de secrets de ce poste n'a pas de jeton GitHub (github_token vide) : la source GitHub reste donc limitee a la voie anonyme. En ajouter un (lecture seule) rend la pagination fiable.

Sans jeton GitHub, le collecteur lit une page par jour plus une requête dédiée aux critiques (limite anonyme de 60/h) ; avec un jeton, dix pages par jour. Une page en échec n'abandonne plus le reste du jour, et un 403/429 arrête proprement.

State: engine `1f85d33`, 329 472 octets, `sha256 c22f98d3…`, 278 tests, pushed and verified;
the application 521 tests (504 passed, 17 skipped). **Published as `v1.8.49`**: annotated tag on the
merge commit `e1f3eae` (tree `384e1b857`), `revue: aller` by relecteur-1 and relecteur-2, release
run 49257382484 (revue, windows, linux, publier all successful), four archives and `SHA256SUMS`,
one build-provenance attestation per asset; the Windows archive is `sha256
1e29b5fb64a7467c28996708270e7893b1c47ae1195ae85fec0f73160ee44a27`, 16 888 031 bytes. The installed
build is that CI archive (1 616 files, `FileVersion 1.8.49.0`, embedded pin `1f85d33`): `--doctor`
answers **12 checks, 0 failure, 0 warning**, with `VulnCheck  jeton accepte, catalogue annonce`,
and a preview run finished `code=0` in 130.1 s.

**1.8.48** - the VulnCheck probe in the doctor (local).

## 1.8.48, 14 December 2026 - local, never published (superseded by 1.8.49)

The first question the daily mail raised - "how do I know VulnCheck is actually collected?" - now has
an answer inside the diagnostic. **The doctor asks VulnCheck whether the key is accepted**: a bounded
authenticated GET on the catalogue announcement (the small JSON with the pre-signed URL and its
SHA-256), never the ~24 MB archive. 200 with an announced catalogue is `ok`, a 401/403 is a failure, a
missing key or network trouble is a warning. It is the twelfth check, and it costs one request:
measured with the key of this desktop, `VulnCheck  jeton accepte, catalogue annonce`, 12 checks,
0 failure.

The same lot carries the test that pins the journal masking of webhook URLs (the seventh audit's
finding, refuted by the code, now frozen by a test) and the paragraph in `docs/PROTECTION.md` that
states what the masking covers and its limit.

State: engine `c33e1e5` (unchanged), 268 tests; the application 520 tests (503 passed, 17 skipped).
The build is installed in `D:\SecDailyBrief\SecDailyBrief-1.8.48-win64` (1 568 files,
`FileVersion 1.8.48.0`, embedded pin `c33e1e5`): `--doctor` answers **12 checks, 0 failure, 0
warning**, with `VulnCheck  jeton accepte, catalogue annonce`, and a preview run finished `code=0` in
127.2 s.

**1.8.47** - published on 13 December.

## 1.8.47, 13 December 2026 - published

The residue of six audits in one lot. **The engine pin now checks ancestry**: a pull-request head or
a fork commit served by `raw.githubusercontent.com` is refused (`sur_main`, `compare` API), in
`--sha` as well, and the three CI steps carry `GITHUB_TOKEN` for the rate limit - the bypass is
pinned by a test built on the real PR head `80830d8…` (`diverged`). **Secrets under eight characters
are masked** (a short SMTP password could reach the journal), and **`pip` itself is installed from
`requirements-pip.lock`** with `--require-hashes`. On the engine side: the webhook response is no
longer read (`stream=True`), the VulnCheck cap is 64 000 000 with the measured 24.16 MB in the
comment and a floor test, truncation says "K kept of N", the state lock closes its file on the error
path, an invalid webhook channel is logged by position rather than by its raw `type`, the
`poster_alertes` docstring states the asymmetric fallback, the state token leaves `git push`
arguments, and the EPSS floor is calibrated on the real 12 994 125-byte file.

Published on 13 December: merge commit `d6d2aa0` (tree `df8ba65`, the reviewed tree), tag `v1.8.47`
annotated `revue: aller` by relecteur-1 and relecteur-2 at `2026-12-13T21:26:40Z`, `relu_sur:
736d583`. Release run `49166068104`: `revue`, `windows`, `linux` and `publier` in `success`; four
archives and `SHA256SUMS`, one attestation per asset. The Windows archive (`sha256 826aef59…89dc`,
16 883 054 bytes) was checked against `SHA256SUMS` and installed in
`D:\SecDailyBrief\SecDailyBrief-1.8.47-win64` (1 616 files, `FileVersion 1.8.47.0`, embedded pin
`c33e1e5`). State: engine `c33e1e5`, 325 325 octets, `sha256 157baaab…`, 268 tests, pushed and
verified; the application 515 tests (498 passed, 17 skipped); `--doctor` answers 11 checks, 0
failure, 0 warning with **11 products**, and a preview run of the published binary finished `code=0`
in 128.6 s.

## 1.8.46, 13 December 2026 - published

The last two debts 1.8.43 left in writing. **The build no longer leaves its `.spec` in the
repository:** `build.ps1` passes `--specpath` under the output folder, and the paths that PyInstaller
resolved from the spec's own directory (`--add-data`, `--icon`, `--version-file`) are absolute now -
the first two attempts failed exactly there, which is why the build was re-run until the archives
came out.
**The engine's marker docstring says what the code does:** a read-only database returns the stored
date, not `None` (the second reviewer of 1.8.43 reproduced it), and the warning no longer claims the
guard "holds by the database" when both writes may have failed. No behaviour changed.

Published on 13 December: merge commit `b3a7356` (tree `f3db477`, the reviewed tree), tag `v1.8.46`
annotated `revue: aller` by relecteur-1 and relecteur-2 at `2026-12-13T15:17:14Z`, `relu_sur:
49fef51`. Release run `49126746653`: `revue`, `windows`, `linux` and `publier` in `success`; four
archives and `SHA256SUMS`, one attestation per asset. The Windows archive (`sha256 f578f909…92ee`,
16 879 340 bytes) was checked against `SHA256SUMS` and installed in
`D:\SecDailyBrief\SecDailyBrief-1.8.46-win64` (1 616 files, `FileVersion 1.8.46.0`, embedded pin
`6332d38`). State: engine `6332d38`, 323 359 octets, `sha256 9ced0a06…c58a`, 261 tests, pushed and
verified against GitHub (`--verify --reseau`); the application 501 tests (484 passed, 17 skipped);
`--doctor` answers 11 checks, 0 failure, 0 warning with **11 products**, and a preview run of the
published binary finished `code=0` in 125.7 s.

**1.8.42** carries the 12 December audit corrections. The VulnCheck decompressed ceiling is 256 MB
(the 48 MB bound of 1.8.41 refused the real 101 461 412-byte catalogue and silenced the source for
a day); webhooks require HTTPS, with `WEBHOOKS_HTTP=1` as the explicit exception; a feed title can
no longer trigger Slack or Discord mentions; `main()` and `main_alert()` take a cross-platform file
lock around `seen.json` and `alertes_envoyees.json`; a delivery that may have happened is
distinguished from one that certainly failed (`LivraisonIncertaine`, exit 1, the day stays marked);
`lire_borne` has a total deadline (`DELAI_TOTAL_REPONSE`, 90 s); `--check-links` streams and
closes; `smtp_host` is validated and `PYTHONSAFEPATH` reaches the child; an unreadable secret store
returns 2; quotes and backslashes are refused in `ExecStart`; every workflow sets
`persist-credentials: false`. Tag `v1.8.42` on `c286cea`, annotated `revue: aller` by relecteur-m
and relecteur-n at `2026-12-13T08:46:07Z` with `relu_sur: c286cea`; four archives and
`SHA256SUMS`, one attestation per asset. The Windows archive (`sha256 c2dbaa3e…58d7`, 16.1 MB) was
checked against `SHA256SUMS` and installed in `D:\SecDailyBrief\SecDailyBrief-1.8.42-win64`
(1 616 files, `FileVersion 1.8.42.0`); `--doctor` answers **11 checks, 0 failure, 0 warning** with
the engine `f1924f1` verified. Tests: 492 collected, 475 passed, 17 skipped; engine 231.

The audit of 12 December (24 findings, none critical) was triaged by the written rule: reproduce,
then sort into accepted / accepted otherwise / refused. Accepted and fixed, each with a test that
fails without the fix: S-01 (total response deadline), S-02 (masked errors, pre-signed URL out of
the log), S-03 (non-text `DataClasses`), S-04 (`--check-links` streams), S-06 (SMTP required only
when used), S-09 (`smtp_host` validated), S-10 (`PYTHONSAFEPATH`), S-11 (corrupt alert state is not
a first run), S-14 (`mkstemp` + directory fsync), S-19 (the six session scripts are untracked and
`ssvc_cache.json` is in both state lists - engine `a33eb92`), S-20 (unreadable secret store returns
2), S-22 (quote and backslash refused in `ExecStart`), S-24 (`persist-credentials: false`).
Accepted otherwise or deferred, with the reason recorded in the answer: S-05, S-07/S-08,
S-12/S-13, S-15, S-17, S-18, S-21, S-23. Refused for now: S-16 (GIL builds only).

Two later remarks were accepted and fixed the same way: a feed title could trigger Slack/Discord
mentions (`_sans_mentions_slack`, Discord `allowed_mentions: {parse: []}`), and `http://` webhooks
sent their secret and content in clear (`https` is now required; `WEBHOOKS_HTTP=1` is the explicit
exception, propagated to the child). Both tests were shown red with the fix removed. The engine also
carries the rule in its `SECURITY.md`.

State before the tag: engine `f1924f1` (231 tests), application `59119b0` (492 collected, 475
passed, 17 skipped), then `c286cea` for the handover and the notes, which is the commit the review
names; both pushed and reviewed (ALLER from relecteur-m and relecteur-n); the installed 1.8.41 still
carried the 48 MB VulnCheck bound, so 1.8.42 was needed.

**1.8.41** adds the CIRCL enrichment: Vulnerability-Lookup's exploitation and public
proof-of-concept sightings (no key, up to six calls per run) annotate an article's detail line by
distinct channel - host and first segment on a platform, host alone elsewhere - with the CVE named
and the last observation date. The "?" beside the VulnCheck key opens the README section that
explains the free token, now pointing at `console.vulncheck.com/settings/tokens`. The engine is
re-pinned to `a51765c` (310 837 bytes, `sha256 c5f6b002…883d`), which bounds the decompressed size
of the VulnCheck catalogue with a test that fails without the guard, and whose `SOURCES.md` records
`nomi-sec/PoC-in-GitHub` and `@cve` as refused. Tag `v1.8.41` on `17945bf` (tree `232d6504`),
annotated `revue: aller` by relecteur-k and relecteur-l; four archives and `SHA256SUMS`, the Windows
one (`sha256 cff60c7b…b3e5`, 16.1 MB) verified and installed in
`D:\SecDailyBrief\SecDailyBrief-1.8.41-win64`. `--doctor` answers 11 checks, 0 failure. Tests: 489
collected, 472 passed, 17 skipped; engine 212.

**1.8.40** adds VulnCheck KEV: the engine (re-pinned to `83500ea`) gains an eleventh collector, 199
sources, and the application a sixth optional key. Tag `v1.8.40` on `1f290d0`, annotated
`revue: aller` by relecteur-i and relecteur-j; the release workflow built four archives and
`SHA256SUMS`, and the Windows archive (`sha256 29971671…34f0`, 16.1 MB) was checked against it and
installed in `D:\SecDailyBrief\SecDailyBrief-1.8.40-win64`. `--doctor` answers 11 checks, 0
failure; both scheduled tasks pointed at it. The VulnCheck token is in the encrypted store and its
plaintext file was removed. Tests: 487 collected, 470 passed, 17 skipped; engine 207.

**1.8.39** applies the 11 December audit lot (see `CHANGELOG.md`; the note is dated 11 December, the
day the lot was cut, while the tag and the release run are 12 December). The pin is anchored
outside the repository (`--verify --reseau` compares the vendored bytes with the pinned commit), a
scheduled run no longer blocks on a modal dialog, `--doctor` redirected to a file stays complete,
and a POSIX data directory owned by another account or reached through a symlink is refused. Tag
`v1.8.39` on `3d3523e` (tree `efecd6e4`), annotated `revue: aller` by relecteur-g and relecteur-h;
four archives and `SHA256SUMS`, the Windows archive (`sha256 8ee46e0f…2e315`, 16.1 MB) verified
against it and installed in `D:\SecDailyBrief\SecDailyBrief-1.8.39-win64`; `--doctor` answers 11
checks, 0 failure. Tests: 485 collected, 468 passed, 17 skipped. 1.8.38, 1.8.39 and 1.8.40 were
later removed from the desktop; 1.8.41 and 1.8.23 remain.

## 1.8.45, 13 December 2026 - published

S-17's second half, the one 1.8.44 left aside. **Importing the engine no longer reads the
configuration:** the `config.json` read - and its failure modes - moved to
`charger_perimetre()`, called at the start of `main()`, `main_alert()`, `check_feeds()` and
`check_country_links()`. An invalid perimeter now fails where the run can report it, not at
import - three tests pin it, on the engine and on the application side (an import with a broken
file succeeds; the explicit load raises `ConfigurationError`), and a fourth checks that each of
the four entry points really calls it. What stays at import is the compilation of the **default**
perimeter - a pure computation that reads nothing and cannot fail; its lazy version is a possible
refinement, not a defect, and stays named in "What remains". The move also repaired a latent
defect: `appliquer_configuration()` updated `STACK_PRODUCTS` without recompiling `RE_STACK`, so a
stack added after import never reached `detect_stack()`; the three perimeter regexes are
recompiled now, with a test that applies a perimeter and reads it back. The doctor counts the
**configured** stack (11 products on this desktop) instead of the default seven.

Published on 13 December: merge commit `1ba0c64` (tree `7ae5239`, the reviewed tree), tag `v1.8.45`
annotated `revue: aller` by relecteur-1 and relecteur-2 at `2026-12-13T14:12:55Z`, `relu_sur:
2deb8fd`. Release run `49120016284`: `revue`, `windows`, `linux` and `publier` in `success`; four
archives and `SHA256SUMS`, one attestation per asset. The Windows archive (`sha256 84ad6e40…50b2`,
16 879 160 bytes) was checked against `SHA256SUMS` and installed in
`D:\SecDailyBrief\SecDailyBrief-1.8.45-win64` (1 616 files, `FileVersion 1.8.45.0`, embedded pin
`86d06a6`). State: engine `86d06a6`, 323 329 octets, `sha256 c473e978…8413`, 259 tests, pushed and
verified against GitHub (`--verify --reseau`); the application 501 tests (484 passed, 17 skipped);
`--doctor` answers 11 checks, 0 failure, 0 warning with **11 products** (the configured stack), and
a preview run of the published binary finished `code=0` in 124.6 s.

## Earlier lots, 1.8.29 to 1.8.38

**1.8.38** quietens The DFIR Report (last post 24 August) and Embrace The Red (13 October): both
stay in the code for their archives, with a one-year cadence, so they no longer sit in the silent
banner. Their feeds still answer, and --check-feeds keeps showing them as quiet - only the mail
is silent. They will surface again by themselves a year after their last post.

**1.8.37** fixes the "moved feeds" banner. `_redirect_target` compared the netloc, so a redirect
that merely added `:443` (AttackIQ) was reported as a move on every run; it compares the hostname
now. Nine feeds also carry their final address - 0patch, Canadian Centre for Cyber Security,
Detectify Labs, Lenny Zeltser, RIA (Estonia), Shielder, Splunk, Trail of Bits and TrustedSec -
each checked (200, valid feed) before being written down. Known limit, accepted: a genuine move to
another port on the same path would no longer be flagged, and no source uses an explicit port.

**1.8.36** is the source lot. 2 871 feeds were probed across eight curated lists and **67 kept**,
which takes the brief from 131 to **198 sources** (188 feeds and 10 API collectors). Each candidate
was checked for life, language, publisher and duplication; the rest was dead, frozen, blocked,
written in a script the engine cannot translate, or duplicating a source already followed.
**Siemens ProductCERT** joins as the tenth collector: its RSS answers 403, its CSAF feed answers
200, so `collect_siemens` reads the JSON, keeps the most recent of `published`/`updated`, scores it
and links the advisory page. **`CADENCE_SOURCES`** gives 39 sources a cadence at or above their
category, computed as 1.5× the median interval of their last twenty posts - the banner now reads
"Objective-See (54 j, cadence 60)" instead of a flat fourteen-day alarm. Three source corrections:
Citizen Lab moved to its living `/feed/` (the old category feed answered 200 but was frozen since
September 2025), WeLiveSecurity was removed (its site moved and publishes no RSS), Red Canary became
"Zscaler ThreatLabz (Red Canary)". **Elastic is read again**: its feed weighs 8.9 MB, above the
8 MB global cap, so the cap became per source (Elastic 12 MB, every other feed 8).
Two independent readers returned **ALLER AVEC RÉSERVES**; their reserves - Siemens was collected but
never scored, `check_feeds` ignored the per-source cap, and the docs over-claimed - were fixed in
engine PR #44 and both re-read the delta as **ALLER**.

**Deployment** (11 December): 1.8.38 was installed in
`D:\SecDailyBrief\SecDailyBrief-1.8.38-win64` (1 683 files, `FileVersion 1.8.38.0`), extracted from
the archive whose sha256 is `3b421b38…d59a` after checking it against `SHA256SUMS`. It was launched
once so the startup migration rewrote both scheduled tasks (they then pointed at the new
directory), then closed; `--doctor` answered **11 checks, 0 failure, 0 warning** with engine
`7731d0b`. 1.8.23 was kept as the previous known-good; 1.8.35, 1.8.36 and 1.8.37 had been removed.
The first release run failed on GitHub's own attestation service (`500 unexpected result from
transparency log`); re-running the failed job produced one attestation per asset, and the four
digests in `SHA256SUMS` each resolve to one attestation.

**1.8.35** closes the audit residue. The diagnostic validates `perimetre.json` (warning when it is
absent, failure naming the faulty section, `utf-8-sig` for a Notepad BOM) and its network check
says "sonde temoin" instead of "source joignable"; `ALERTES.md`, the `config.py` docstring and the
README's `SOURCES.md` link say what is true. The engine requires a real webhook host - DNS labels
of at most 253 bytes, no `_`, or an IPv6 literal without a zone ID - and a valid port; Unicode IDN
hosts are refused, punycode is accepted (recorded in `docs/TESTS.md`). That validation took three
review rounds: `netloc`, then `hostname`, then labels and length; each round found a malformed
channel that would have skipped the e-mail fallback and lost the alert.

**1.8.34** makes the two alert channels independent where it matters: a failing e-mail no longer
stops the webhook from delivering, and a configured but unusable webhook no longer cancels the
e-mail fallback. Two compatibility tests read `vendor/veille.py` and are red on the previous pin.
The fallback stays **structural**: it applies when no webhook can be *tried*, not when every tried
webhook fails, and the `poster_alertes` docstring still calls the webhook "a duplicate, never a
replacement", which the new code contradicts - a debt for the next engine change.

**1.8.33** is the audit lot. The engine carries three corrections: an alert is no longer remembered
when no channel delivered it (code 1, state untouched), corroboration takes the best-covered CVE's
source count instead of adding up the sources of different CVEs, and the multi-CVE merge annotates
every kept article it duplicates. In the application, "Check the links" called
`module.check_links()`, which the engine never had; it calls `check_country_links()` now, and the
real contract is pinned in `tests/test_engine_compat.py`. Three compatibility tests read
`vendor/veille.py` and are red on the previous pin: that is what proves the bytes shipped in the
archives carry the fixes, not just the engine repository's copy of them.

**1.8.32** logs the preflight's verdict and duration per run
(`Prevol reseau : joignable|injoignable en 0.0 s`), records the decision to keep the fixed probe
rather than a strict mode, names the three password-storage cases in `docs/PROTECTION.md`, and
writes the review rule - a reviewer's finding is a claim to reproduce - into `docs/RELEASE.md`.

**1.8.31** opens **all four** archives before publishing: both Windows zips and both Linux
tarballs are extracted, their binary is fed a known payload on the pipe (`--verifier-tube`: 0 for
the full one, 3 for a partial one), then their own `--doctor --json` runs on an empty data
directory and `tools/verifier_archive.py` requires the embedded engine to verify **and import**, and
a portable archive to report a portable data directory.

**1.8.30** pinned the pipe's cap at both ends (65 536 bytes accepted whole, 65 537 dropped whole),
made an oversized or unencodable secret value drop the whole batch instead of half applying it, and
added `--verifier-tube` plus the release-workflow step that reads its exit code through `.NET`.

**1.8.29** made Safeonweb publish again (`/fr/rss` instead of the frozen `/fr/rss.xml`) and
re-pinned the engine. **1.8.28** moved the secrets out of the child's environment onto its standard
input. **1.8.27** asked before saving an http webhook and installed CI from
`requirements-ci.lock`. **1.8.26** stopped sending API keys to redirect targets, bounded the last
two collection reads, and attested every published file.

The tags are annotated by `tools/etiqueter.py`:

- `v1.8.42` - `arbre: 56312962`, `relu_sur: c286cea`, `relu_le: 2026-12-13T08:46:07Z`,
  `revue: aller`, relecteur-m and relecteur-n;
- `v1.8.41` - `arbre: 232d6504`, `relu_sur: 17945bf`, `relu_le: 2026-12-12T15:24:19Z`,
  `revue: aller`, relecteur-k and relecteur-l;
- `v1.8.40` - `arbre: 42c3be74`, `relu_sur: 1f290d0`, `relu_le: 2026-12-12T11:39:23Z`,
  `revue: aller`, relecteur-i and relecteur-j;
- `v1.8.39` - `arbre: efecd6e4`, `relu_sur: 3d3523e`, `relu_le: 2026-12-12T09:47:30Z`,
  `revue: aller`, relecteur-g and relecteur-h; for these four the reviewed commit is the release
  commit itself, which is what `relu_sur` names;
- `v1.8.38` - `arbre: 460cc892`, `relu_sur: ca12a3f`, `relu_le: 2026-12-11T15:10:00Z`;
- `v1.8.37` - `arbre: f42c7db3`, `relu_sur: 2c06e30`, `relu_le: 2026-12-11T14:25:00Z`;
- `v1.8.36` - `arbre: 61f43569`, `relu_sur: 04c8ec8`, `relu_le: 2026-12-11T13:45:00Z`;
- `v1.8.35` - `arbre: 5ee20d53`, `relu_sur: 55ddf42`, `relu_le: 2026-12-10T20:00:00Z`,
  `revue: aller`, two independent readers; three rounds on the host validation (netloc, hostname,
  labels and length), and the IDN reserve written into `docs/TESTS.md` after one reader refused to
  let it stay in a commit message only;
- `v1.8.34` - `arbre: b08b60e9`, `relu_sur: 0bf614f`, `relu_le: 2026-12-10T18:40:00Z`,
  `revue: aller`, two independent readers; the second added seven non-blocking remarks (docstring
  of `poster_alertes`, fallback decided on shape rather than delivery, a test that does not count
  the e-mail attempt, `http://` accepted without a host) - the first three fixed in 1.8.35;
- `v1.8.33` - `arbre: 890680ce`, `relu_sur: 5b55fc6`, `relu_le: 2026-12-10T17:02:00Z`,
  `revue: aller`, two independent readers; the first reading was `BLOQUANT` (the note named
  `dff4a03`, the branch head, while the lock held `ff14acf`, and the "replayed on the vendored
  bytes" claim had no test behind it), both points reproduced and corrected before the tag;
- `v1.8.32` - `arbre: 8845eff2`, `relu_sur: d7ece7f`, `relu_le: 2026-12-10T14:45:00Z`,
  `revue: aller`, two independent readers;
- `v1.8.31` - `arbre: 61d70808`, `relu_sur: c78cbc7`, `relu_le: 2026-12-10T12:20:00Z`;
- `v1.8.30` - `arbre: f3d3f5cb`, `relu_sur: d353a1d`;
- `v1.8.29` - `arbre: e32e864b`, `relu_sur: c96dcbb`; `v1.8.28` - `arbre: f259a148`,
  `relu_sur: 59c2329`.

`main` advanced by documentation merges after the `v1.8.42` tag (`d686862`, commit `c286cea`) -
this consolidation is one of them - the same shape as 1.8.29: the tag does not move, and the tag's
tree is the tree that was read.

After publication, for each version:

- the four hashes match `SHA256SUMS`, recomputed on the downloaded files; every archive carries its
  README at the right version, the `CHANGELOG` with its section, `LICENSE`, and either the `.exe`
  plus `uninstall.ps1` or the binary plus `uninstall.sh`;
- the release verification reports **0 écart** and the API reports one build-provenance
  attestation per asset (five). 1.8.33 carries **two per asset**: the `publier` job ran a second
  time after GitHub answered `HTTP 500` at release creation, and each run attests; both sets bind
  the same bytes to the same commit, and attestations cannot be deleted. 1.8.34 is back to one, and
  so are 1.8.35 to 1.8.42;
- `release.yml` finished its four jobs (`revue`, `windows`, `linux`, `publier`) in `success`;
- CI on the tagged commit: `tests` (Windows and Linux) and `CodeQL` green; on the engine,
  `contrôles` and `CodeQL` green on the pinned commit.

## The 1.8.32 day

| PR | What it delivered |
|---|---|
| app #99 | the review rule: a reviewer's finding is a claim, reproduce it, then decide |
| app #100 | 1.8.32: the preflight logs its verdict and duration (issue #93) |
| app #101 | the three password-storage cases in `docs/PROTECTION.md`, no consent dialog (issue #92) |
| app #102 | the notes corrected against the real preflight measurements |
| app #103 | issue #95 (tag signing) closed as cosmetic, with its reopening condition |

## The 1.8.33 day

| PR | What it delivered |
|---|---|
| app #107 | the four fixes: `check_country_links`, engine re-pin `dff4a03`, three compatibility tests written red first |
| engine #36 | an undelivered alert is not remembered, corroboration per CVE, multi-CVE merge annotates every target |
| app #108 | 1.8.33: version, note, re-pin to the merge commit `ff14acf`, and the two review corrections |

## The 1.8.34 day

| PR | What it delivered |
|---|---|
| engine #37 | a failing e-mail no longer stops the webhook; an unusable webhook no longer cancels the e-mail fallback; shared `_cible_utilisable` |
| app #111 | 1.8.34: version, note, re-pin to `5c76198`, two compatibility tests red on the previous pin |

## The 1.8.35 day

| PR | What it delivered |
|---|---|
| engine #38 | a real `hostname`, the `poster_alertes` docstring, a bounded e-mail exception, the `SOURCES.md` licence |
| engine #39 | a `netloc` is not a hostname: `http://:8080` is not a channel |
| engine #40 | a host is DNS labels or an IPv6 literal, not any string with a letter in it |
| engine #41 | DNS length (253 bytes), no `_`, no IPv6 zone ID |
| app #113 | 1.8.35: A5, T2, D1, D2, the engine pin and the review corrections |

The audit document (PR #106) was **closed, not merged**, and its branch deleted: everything it
described that could be fixed is in 1.8.24–1.8.35, and what remains is the list under "What
remains". The PR stays readable as the record of the audit and its triage.

`docs/TESTS.md` gained the adversarial inventory (issue #94, closed with 1.8.31): each case the
suite defends against, the test that fixes it, the deliberate exceptions - the engine API keys in
clear in `config.json` - and what is not covered.

Tests at that point: **458 collected**; Windows **441 passed, 17 skipped**; Linux (WSL) through CI;
`ruff --select F,E9,B` clean; the literal ratchet **26/26, 0 new**; the engine **197**. The 1.8.42
figures are under *What is published*.

## Repository state

```
SecDailyBrief      main: the v1.8.50 tag on 2c79a88 (tree 5f1f5a6b), the merge of PR #129;
                   tags v1.8.29 (5c6fd82) to v1.8.50 (annotated, commit 2c79a88); 532 tests,
                   515 passed and 17 skipped on Windows; no issue open, as recorded on
                   13 December
Sec_Daily_report-  main at dbb94aa, pin dbb94aa; 280 tests and _check_veille.py
                   OK; no pull request open - PR #20 (Heise Alerts) was closed on 11 December, its
                   measurement kept in the closed PR's history
```

The tag `v1.8.50` is annotated and the release run built from it; `main` is the merge commit it
points at, which is the usual shape: the tag does not move, and its tree is the tree that was read.
Re-checking "no issue, no pull request" needs the network.

## Desktop state

**1.8.50 is installed** in `D:\SecDailyBrief\SecDailyBrief-1.8.50-win64` (1 616 files,
`FileVersion 1.8.50.0`) - the CI archive from the release, `sha256 c1d4a20f…cd743bb`, carrying
the pin `dbb94aa`. `--doctor` answers **12 checks, 0 failure, 0 warning**, with `VulnCheck  jeton
accepte, catalogue annonce`, and a preview run finished `code=0` in 138.9 s. The two tasks point
at it:

- `SecDailyBrief` - `--run --planifie`, next run **15 December 07:00** (last run 14 December 08:00,
  result 0);
- `SecDailyBrief-Alerte` - `--alerte --planifie`, every three hours: the **12:17** and **15:17**
  passes ran on 1.8.49 (both result **0**, e-mail and Discord sent; 73.7 s and 83.1 s; GitHub
  Advisory 71 new at 12:17 with the token of the desktop, no 403); the task was moved to 1.8.50
  at installation and **17:17 ran on 1.8.50** (result **0**, `Moteur termine ... mode=alerte`,
  81.2 s, 6 majors, e-mail and Discord sent); **20:17 is the next**. The task then recorded a
  refused attempt at 18:35:17 (`0x800710E0`, no engine line in the journal) outside its
  three-hour slots.

`D:\SecDailyBrief-data` is shared, so a rollback loses no history. Three installs remain:
`SecDailyBrief-1.8.50-win64` (current), `SecDailyBrief-1.8.49-win64` (the previous published
version, known-good) and `SecDailyBrief-1.8.23-win64` (the owner's long-standing fallback);
1.8.47 was removed after this deployment, and 1.8.38 to 1.8.48 were removed after the previous
deployments. The 1.8.42 instance that was open was closed before the 1.8.43 one was launched once
for the task migration, then closed; 1.8.44 was launched once for the same migration, then closed
too; 1.8.50 was launched once for its task migration, then closed: no lock is held while the
application idles, but a run in the panel does hold it, which is what the trap below is about.

One record from the 1.8.29 deployment (10 December). **1.8.29 was installed at 07:23** and its
first real run was the 08:17 alert: `code=0` in 334.4 s, and `stats.db` then held Safeonweb at
`dernier_article = 2026-12-08`, where the frozen feed had kept the source at 470 days. The journal
line still said `0 new`, and that was correct - the alert window is 8 hours and the newest article
was two days old. **The freshness line, not the article count, is the signal that a repointed
source is alive.** That morning's daily report had left at 07:15, before the deployment, so it was
produced by 1.8.28.

The task `Veille cyber - declenchement quotidien` was deleted: its script
`D:\DeepSeek\veille-trigger\declencher-veille.ps1` no longer existed and it failed every morning at
06:00. Its XML is saved outside the repositories, in
`D:\Security Code GitHub\.tmp\tache-veille-cyber.xml`.

## What remains

1. **The audit's residue.** S-05, S-07/S-08, S-12, S-15, S-18 and S-21 are fixed in 1.8.43, each
   with a test shown red first; **S-17** is closed by 1.8.44 (the collector table) and 1.8.45 (an
   import that reads nothing, and the perimeter regexes recompiled after a configuration); **S-23**
   is closed on the engine side (13 December, engine `6f3cdde`): `requirements-ci.lock` and
   `requirements-dev.lock` pin every transitive package with SHA-256, the four workflows install
   them with `--require-hashes` - the two that hold `EMAIL_PASSWORD` and a write-scoped
   `GITHUB_TOKEN` first - and `tests/test_dependances.py` fails if a workflow goes back to
   `-r requirements.txt` or a lock entry loses its hashes. One refinement is left, named rather
   than hidden: the **default** perimeter is still compiled at import; moving that compilation
   behind a first use would remove the last import-time work but changes every `RE_*` consumer, for
   no behavioural gain. **S-13** keeps its own limit: a CI job killed between the send and the
   state push cannot publish a marker, so the duplicate is bounded by the 20-minute timeout, not
   eliminated. S-16 stays refused (GIL builds only).
2. **S-19 is closed, with one decision written down.** The six session scripts are untracked,
   `ssvc_cache.json` is in both state lists (engine `a33eb92`), the six site cities left
   `config.example.json` and the engine's default `COUNTRIES` in 1.8.44, the example loads as the
   README says it should, and the `.spec` no longer lands in the repository: 1.8.46 passes
   `--specpath` under the output folder, so `build.ps1` never writes it there again (the
   absolute paths of `--add-data`, `--icon` and `--version-file` follow from that move).
   The example keeps its product keywords (Box, QRadar, Avigilon…) on purpose: a template must show
   keywords that match product names, and a generic list would teach nothing. That is the decision;
   it is not a promise that the keywords are harmless, only that they are the template's content.
3. **The alert fallback is structural, not delivery-based** (known limit, 1.8.34): a webhook that
   can be tried but fails does not trigger the e-mail fallback; the alert stays unremembered and is
   retried at the next three-hour slot. Changing that is a product decision. 1.8.42 adds the other
   half: a delivery that may have happened is uncertain now, not retried; 1.8.43 makes each webhook
   retry a 429 or a 5xx three times before giving up.
4. **What the host validation deliberately refuses**, recorded so it is not rediscovered: an IDN
   host in Unicode (its punycode form works), an IPv6 zone ID (`fe80::1%eth0`), `_` in a label, a
   DNS name longer than 253 bytes, and IPvFuture literals. Each is a fail-closed choice: an
   unusable channel would skip the e-mail fallback, which is the defect the 1.8.34/1.8.35 rounds
   kept finding.
5. **The small debts named in earlier passes are closed by 1.8.49**: the doctor journals a
   perimeter that does not load, the `.toml` files stay LF, a local build exits 0, and the KEV
   date is in the detail. Nothing blocking remains here.
6. **Watch the first runs on the 1.8.50 line**: the **17:17 alert ran on 1.8.50** (result 0,
   81.2 s, 6 majors, e-mail and Discord sent); **20:17 is the next**, after the refused attempt
   recorded at 18:35 (result `0x800710E0`, with no engine line). The report of 15 December
   07:00 is the first daily one. The journal must still carry
   `Prevol reseau : joignable|injoignable en N s` and the collectors' lines (VulnCheck among them
   - it proves the secrets still reach the engine), and a fresh **date** in `stats.db` - not a
   count - is the signal a repointed source is alive.
7. **The Heise record is closed.** PR #20 was closed on 11 December at the owner's request and its
   branch deleted; the 2 December measurement stays readable in the closed PR, which is the only
   written record of that refusal. The decision itself is unchanged: it takes a new measurement or
   a real translation to reopen it.
8. **The 1.8.23 fallback** is kept on the owner's instruction; nothing says when it should go.
9. **Nothing is open in the application repository** - no issue, no pull request, as recorded on
   13 December. The four review tickets of 10 December are closed with their decisions written
   down: #92 (Linux plaintext fallback - documented, no consent dialog), #93 (preflight - fixed
   probe, measured false negative), #94 (archive smoke tests - in the release workflow), #95 (tag
   signing - cosmetic, to be reopened only with a hardware or off-machine key). The audit document
   (PR #106) is closed with its triage, and its branch deleted.

## Traps the 1.8.31 to 1.8.35 lots added

- **A source can be blocked on one network and fine on another.** Substack answers **403** to the
  GitHub runners for `it4sec.substack.com/feed`, and **200** from the owner's machine (verified with
  both user agents, and the 14:59 preview pulled "1 new"). The CI report therefore lists it as
  `blocked`, with its own failure counter, while the desktop report carries it. Kept anyway, on the
  owner's decision: the desktop is the product, the CI mail is a mirror. Do not "fix" it by removing
  the source unless the desktop stops reading it too.
- **A host is not a string that contains a letter.** Four rounds: `netloc` (accepts `:8080`),
  `hostname` (accepts `ho st`), labels (accept `_` and 319 bytes), length and zone IDs. Each
  accepted a channel that could not deliver, and each time the e-mail fallback was skipped. When a
  reviewer finds one, fix the **family**, not the example.
- **A docstring can lag the behaviour.** `poster_alertes` still says the webhook is "a duplicate,
  never a replacement"; `main_alert` now uses it as the fallback when the e-mail fails. The code is
  right, the sentence is not, and it will be the next engine change.
- **A fallback decided on shape is not decided on delivery.** `_cible_utilisable` answers "can this
  channel be tried", not "will it deliver". The two questions give different code paths and
  different limits; say which one the code uses.
- **A compatibility test written after the re-pin proves nothing.** The suite was still green on the
  old pin: the changelog's "replayed on the vendored bytes" had no test behind it until three
  compatibility tests were added **and watched red on `8e3ab36`**. `docs/RELEASE.md` says to write
  them before the re-pin; the readers caught that it had not been done.
- **The note names the lock, not the branch head.** `dff4a03` and `ff14acf` carry the same bytes,
  but the lock held `ff14acf` and the note said `dff4a03`: false even when the code is identical.
- **GitHub can answer `HTTP 500` on a merge or a release creation** while the PR is
  `mergeable_state: clean` and every check is green. The merge was pushed as a local merge commit
  whose tree is identical to the reviewed one (verified), and the `publier` job was re-run.
- **Re-running `publier` attests again.** 1.8.33 carries two attestations per asset, both binding
  the same bytes and commit; they cannot be deleted. Say so rather than claim "one per asset".

- **GitHub runs bash steps with `-e`.** A step that expects a non-zero exit code must capture it
  with `|| code=$?`; otherwise the shell leaves on that code before the test. The first 1.8.31
  release failed exactly there: `--verifier-tube` answers 3 on the partial payload, and the Linux
  job stopped with `exit code 3` before comparing anything. `set -uo pipefail` inside the script
  does not undo the runner's `-e`.
- **`$LASTEXITCODE` says nothing about a graphical binary.** A `--windowed` executable at the end
  of a PowerShell pipeline is started in the background and leaves the variable unset - `$null -ne
  0` is true, so the guard always throws. Read `ExitCode` through `System.Diagnostics.Process`.
- **`2>&1` into a JSON file is a trap.** A single urllib3 warning on stderr corrupts the report and
  the verifier fails for a reason that is not the archive. `2>$null` on Windows, `2>/dev/null` on
  Linux.
- **A measurement must exercise the real call path.** The documented preflight false negative came
  from a probe with *one* dead witness, while `reseau_disponible()` asks two and accepts one answer
  - one dead witness costs nothing. The real measurement needs both, and `runner._sonde` (headers
  only), not a full GET: the 0.4 s first quoted was a body download the preflight never does.
- **A test derived from the constant it is meant to pin proves nothing.** The value-bound tests
  took 32 000 from `LONGUEUR_MAX_VALEUR` and stayed green at 32 749, where `RANSOMWARE_API_KEY`
  raises on Windows and leaves `WEBHOOKS` set. Write the boundary values as literals.
- **Two refusals can hide each other.** A 64 KiB payload whose values exceed the value bound is
  refused for the wrong reason; keep every value at or below the other bound, or the cap is never
  tested.
- **`surrogatepass` moves a failure, it does not remove it.** Measuring with it let the assignment
  loop raise on Linux after the first key was set - the very half-batch 1.8.30 closes. Validate
  before assigning.
- **Windows counts UTF-16 units, not code points.** 16 001 emoji are 32 002 units; a bound counted
  in characters passes a value the system then refuses.
- **A number in a changelog is recomputed from the payload**, and a measurement that depends on a
  resolver cache is given as a range, not as a tenth.
- **After a merge through the API, sync before naming a commit.** Two reviewers were handed a SHA
  the local clone did not have, because `main` had not been fetched; they reviewed the branch head
  instead, and both said so.

## Traps from earlier sessions, still true

- **A silent witness set is not a dead network.** The preflight asks two fixed URLs
  (`cert.cyber.gouv.fr/feed/` and the CISA KEV JSON) - both sources of the report, but always the
  same two, never the user's perimeter - and one answer is enough. Measured on 10 December 2026
  (`runner._sonde`, headers only): the CERT-FR probe answers `True` in 0.109 s, the CISA one in
  0.281 s, and `reseau_disponible()` returns in 0.094 s because the first witness replies. One dead
  witness does not postpone the run - the other answers; a witness that **hangs** costs up to one
  5 s timeout first. **Both** must fail for the preflight to say no: two hosts that do not resolve
  answer `False` at once (0.0–0.1 s depending on the resolver's cache), and two that swallow every
  attempt cost up to 20 s. The run is then postponed - the process exits 1, and both platforms
  retry every 15 minutes for two hours (the daily task's repetition on Windows,
  `Restart=on-failure` on Linux), which leaves the block two hours to lift without covering a
  permanent one. A strict mode was refused (issue #93).
- **A 200 is not proof of life.** `/fr/rss.xml` answered 200 with six entries frozen at
  26 August 2025; the staleness signal came from `stats.db`, not from the network probe.
- **The statistic that `audit_sortie` reads is written by the collection only.** Repointing a URL
  does not clear the "days without a new article" line; only a real run does.
- **A changelog bullet is verified against the diff, word by word.** Several were false across
  1.8.29 to 1.8.32 - a fallback dated a version early, a test count one short, a cap range
  recomputed wrongly, a probe described as "not the sources" - and the readers caught each one.
- **The literal ratchet's regex matches `GITHUB_TOKEN`** (`GIT` + `H`). Derive the names from
  `point_entree._CLES_SECRETES`, or add the exception with its reason.
- **`gh.py merge` does not append `/merge`.** The endpoint is
  `PUT /repos/<depot>/pulls/<n>/merge`; `/pulls/<n>` answers 404 and merges nothing.
- **`ref: ${{ github.sha }}` removes the tags from the checkout.** `build.ps1` reads
  `git describe --tags --exact-match`; the build checkouts keep `fetch-depth: 0`.
- **A failed tag run can be re-tagged only before publication.** Once a release exists, a moved
  tag becomes a draft, not a new version. 1.8.31 was re-tagged exactly that way, after the `linux`
  job failed and `publier` never ran.
- **The audit requires `### Changed` and `### Fixed`** and counts the bullets. Moving one bullet
  changes the tree: re-confirm the review, and `relu_sur` follows the commit.
- **The pipe bounds the read, not the payload.** A longer stream whose first 64 KiB form a
  complete document is read whole; the parent writes one document and closes, so this is harmless
  - but the cap does not prove a payload was small.
- **Do not rewrite UTF-8 files with `Set-Content`** in Windows PowerShell 5.1: accents become
  mojibake. Check the bytes, not the console.
- **`fetch_engine --expect` wants the blob hash**, not the CRLF working file's.
- **WSL without systemd** has no `/run/user/1000`; run the Linux suite with
  `XDG_RUNTIME_DIR=/tmp/xdg-1000`.
- **The child's `putenv` is not the inherited environment.** `os.environ[...]` after exec is
  invisible in `/proc/<pid>/environ`; the secrets still live in memory.
- **The audit blocks the tag, not a finished release.**
- **A tag sits mid-history**; the notes must cover everything since the previous tag - including a
  documentation pull request that merged after the cut of the previous number.
- **A suite green on Windows says nothing about the release job**, which runs the same suite on
  Linux.
- **A freshly extracted install can fail `--doctor` twice and pass on the next run.** Seen on
  1.8.44, 1.8.45 and 1.8.46: the first run right after `Expand-Archive` reported two failures and
  one warning, a second run answered 11/0/0 with nothing changed - the antivirus was still scanning
  the new files. On 1.8.46 the first run also counted 7 products instead of 11: the perimeter load
  hit the same window and its `except` fell back to the defaults. Read the detail before believing
  a failure, and run the doctor twice after an install.
- **A test that takes the machine's real instance lock fails when a scheduled run is live**;
  neutralise the lock in the fixture. Seen again on 13 December: `tests/test_audit_2026_12_11.py`
  had forgotten it, and the suite went red once while the application was open - reproduced by
  holding the mutex, then fixed with the same `_verrou_libre` stub `test_engine_compat.py` uses.
  The count to quote is the one from a run where the lock was free.
- **A test that forces a platform branch must patch `sys.platform`.**
- **The console lies about UTF-8**; read files with a UTF-8 decoder.
- **`git push` prints `Bypassed rule violations`** on this machine - the admin bypass is expected,
  which is why the local suite and the local Linux run are the real gate before a tag.
- **`gh` is not installed.** The token lives in the Windows credential store, read by `.tmp\gh.py`.
- **`_check_veille.py` is not run by pytest**; it is a separate check.
- **`head_sha` filters need the full SHA.**
- **D: is synchronised with pCloud.** Everything written there leaves the machine; tokens never go
  into a file.
- **`git reset --hard` discards uncommitted edits.** It was used once after editing a document and
  the edit was lost; fetch and reset *before* opening the editor, not after.
- **pytest's `tmp_path` lands in `%TEMP%`.** On this machine the owner's antivirus reacts to files
  created under `C:\…\Temp`: keep `TEMP`/`TMP`/`TMPDIR` and `--basetemp` on **D:**, and take a
  fresh basetemp per run - a reused one can stay locked by the scanner.

## How we got here

The 1.8.0 lot merged as thirteen pull requests on 2 December. Then 1.8.1 and 1.8.2 fixed the
released-tree audit and a duplicate feed; 1.8.21 the startup migration that an update in a new
folder exposed; 1.8.22 removed Horizon3.ai and fixed the frozen `dernier_article` column; 1.8.23
added IBM Security and ASEC/AhnLab (131 = 122 + 9); 1.8.24 was the security lot of the 9 December
review; 1.8.25 the documentation and output-audit lot. 1.8.26 → 1.8.29 continued that review and
four external passes: redirects and API keys, the pipe and provenance, the dependency lock, and the
feed that had moved. 1.8.30 is the pipe lot - what a test could not prove, proven on the artifact.
1.8.31 opens every archive before publishing it, and 1.8.32 closes the last four review tickets of
the external audit, two of them by correcting their premise rather than their content.

## The review gate, now in force

- Work on a branch and open a pull request; `main` only moves by merge. The version bump and the
  changelog cut belong to the same PR, so the merge commit is the release commit.
- A reviewer reads the PR head and gives `ALLER` / `BLOQUANT`. The record lives in the tag
  annotation: `revue`, `arbre`, `relu_le`, `relu_sur`, `relu_par`.
- `tools/verifier_revue.py` checks the five fields, the verdict, the declared tree against the
  tag's tree, the review after the reviewed commit, that commit's tree against the declared tree,
  the reviewed commit as an ancestor of the tag, the tag on `main`, and no future date.
  `tools/etiqueter.py` checks the tree, the branch, the version and the tag's absence, then
  self-verifies and removes the tag if the check fails.
- `--relu-le` records the real review time; it must follow the reviewed commit's committer date.
- `release.yml` runs the verifier, the test suite and the literal ratchet in a `revue` job;
  `windows`, `linux` and `publier` depend on it. A tag without a valid annotation builds and
  publishes nothing.
- **A reviewer's finding is a claim, not an instruction.** Reproduce it before correcting
  anything - a measurement, a failing test, a command that shows the defect - and write the refusal
  down when it does not reproduce. A claim that reproduces but costs more than it is worth becomes
  a documented exception, not another round. The verdict in the tag is the owner's decision,
  informed by readers: their reports have been wrong - a replay run without the runner's `-e`, a
  failure predicted on a job that passed - and a `BLOQUANT` is not a veto.
- **Nothing changes after the review.** The annotation certifies a tree, not a SHA: one added line
  invalidates it, and the readers must re-confirm the new tree.
- **If the review is not back, the release waits.**

## Where the work lives

Everything this project writes lives on **D:**:

- repositories and virtualenvs: `D:\Security Code GitHub\…` (both virtualenvs live inside
  `SecDailyBrief`);
- release archives downloaded for verification: `.tmp\release-180` held every version from 1.8.0
  to 1.8.32 (about 950 MB) and was deleted once the numbers were written down; a new verification
  downloads into `.tmp` again - never extract into `%TEMP%`;
- replayable checks and session scripts: `.tmp\suivre_release.py` (a tag, then its run and its
  assets), `.tmp\tache-veille-cyber.xml` (not versioned). `.tmp\verifier_release_180.py` and
  `.tmp\attestations_1830.py` went with the archives they checked;
- application data: `D:\SecDailyBrief-data`, selected by `SECDailyBrief_DATA`;
- WSL distribution and its disk: `D:\WSL\Ubuntu`;
- temporary files: `.tmp\temp` and `.tmp\pip` - `TEMP`, `TMP` and `TMPDIR` must point at
  `.tmp\temp` for the test suite, and `pytest --basetemp` takes a fresh directory under `.tmp` on
  every run, because the owner's antivirus reacts to files created under `C:\…\Temp`. The
  `env.ps1` that used to export that is gone: set the three variables by hand before running the
  suite.

What must stay on **C:**: only the harness.

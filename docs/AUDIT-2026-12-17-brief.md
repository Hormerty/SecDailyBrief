# Audit brief du 17 décembre 2026 : triage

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

## Verdicts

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

## Prémisses P1–P27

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

## Ce qui est vérifié sans changement

- `fetch_engine.py --verify` et `--verify --reseau` : OK pour `fdd0f84`, 343 018 octets, contenu GitHub identique.
- Le défaut et le workflow du plafond e-mail sont à 8 000 000 ; les 4 tests moteur dédiés passent.
- `test_m1_la_cle_nvd_ne_suit_pas_une_redirection`, `test_m2_doctor_vulncheck_ne_suit_pas_une_redirection`, `test_m1_une_reponse_json_est_lue_en_flux_et_bornee`, la suite `test_historique.py`, `test_effacer_donnees_retire_l_inventaire_actifs`, `test_un_moteur_modifie_est_refuse` et `test_secrets_tube.py` passent (44 tests ciblés).
- `bump_version.py --check` : 1.8.56 ; `relire_tests.py` : 44/44, aucun nouveau ou périmé ; `ruff` application : OK.
- Aucun historique de fuite de secrets n'est affirmé par ce rapport pour l'application ; le scan moteur avant le push du matin reste la preuve précédente, non rejouée ici.

## Ce qui reste en attente

- Aucun nouveau correctif de ce brief : aucun point accepté ou accepted otherwise nouveau.
- Dettes déjà connues et non rouvertes : M-2 (appels HTTP directs du moteur, 18), o-2 (mesure réelle de `cpeMatchString`), o-5 (clés de versions non traduites), C-1 publication/tag non demandée.
- Ce tri est documentaire et local sur `audit-brief-2026-12-17` ; aucun push GitHub n'a été demandé.

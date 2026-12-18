# Audit sécurité du 18 décembre 2026 : triage

Rapport reçu le 18 décembre 2026, produit en lecture seule sur
`SecDailyBrief@9977e0c5d1bdf4f3ddc15e3bbc0f6d24afd93e2c` et
`Sec_Daily_report-@fdd0f84152dc2e29d330bbb6b15484108dd7a716`. Les deux commits et l'épingle
`vendor/veille.py` étaient bien ceux de l'arbre vivant. Le rapport annonce sept défauts :
**six sont confirmés et corrigés dans les branches locales, un est refusé** ; les deux
observations sont une correction documentaire et un non-défaut. Aucune faille critique n'a été
reproduite.

Après l'accord de l'utilisateur donné le 18 décembre après-midi, le correctif moteur a été
poussé et fusionné par la PR #57 en `ce1aab75402fc59a70c16473ef140dd86debc87f`. L'application
est ré-épinglée sur ce commit (vendor 343 578 octets) et le lot, avec l'archive, les
tendances et le registre, est fusionné par la PR #20 en
`3f555e94173f6f97301d5b4b77595aade1aac885`. Le binaire installé reste 1.8.57 ; aucun
tag ni release 1.8.58 n'a été créé.

## Verdicts

| ID | Verdict | Preuve sur l'arbre vivant et correctif |
|---|---|---|
| MAJ-1 | **accepté, corrigé application `2616c1b`** | Le défaut se reproduit : avec `SECDailyBrief_DATA` sur un `config.json` tronqué, `--doctor --json` rendait `rc=1`, `stdout=""`. `doctor.collecter()` laissait charger la configuration hors filet et appelait le dossier global pour le périmètre et le secret. `configuration.charger` est désormais encadré : la configuration illisible devient un `Verification("Configuration", ECHEC, ...)` et les autres sondes, dont le JSON, continuent. `verifier_import_moteur(dossier)` et `verifier_secret(..., dossier=dossier)` lisent le dossier demandé ; charger le périmètre n'appelle plus `paths.s_assurer_dossier()` sans argument. Le premier passage des tests ajoutés donnait 17 échecs sur 18 ; après correctif, 19/19 (dont le cas d'aperçu ci-dessous) sont verts. Reproduction manuelle après correctif : `rc=1`, JSON de 12 vérifications, `Configuration = echec`, `stderr` vide. |
| MAJ-2 | **accepté, corrigé application `2616c1b`** | `MODES_SANS_INTERFACE` ne contenait pas `--exposition` et `_sans_personne_devant_l_ecran(["--exposition"])` valait `False`. Les cinq retours 2 de `_executer` n'écrivaient que dans le journal. Le drapeau est ajouté ; un échec de validation en ligne de commande est reproduit sur `stderr` sans changer le code 2 ni le comportement d'une tâche planifiée. Cinq tests couvrent configuration illisible, profil inconnu, configuration incomplète, magasin illisible et mot de passe absent. |
| MIN-1 | **accepté ; moteur corrigé et fusionné PR #57 en `ce1aab7`, application ré-épinglée, PR #20** | Le titre RSS replié était conservé par `collect_source` ; `Article` le portait dans `render_text`. La reproduction produisait une priorité et une URL supplémentaires (`https://looks-like-source.example/lure`) dans `synthese`, et les lignes `#####` / `==` peuvent changer le classement PDF. Le point unique est désormais `Article.__post_init__` : `_normaliser_titre` remplace toute suite d'espaces par une espace et retire les extrémités. Il couvre tous les collecteurs RSS et API sans modifier la provenance. Test moteur rouge avant le correctif, vert après : un titre contenant un saut de ligne, un faux tiret de priorité et une URL ne crée qu'une priorité et le lien de l'article reste le lien principal. Le test de compatibilité applicatif était également rouge sur `fdd0f84` et vert après ré-épinglage. Côté application, `synthese._lien_sur()` retire aussi la ponctuation finale et les parenthèses non équilibrées des URL prioritaires, comme le rendu PDF. Aucune injection HTML n'a été observée : `decorer_apercu_html` échappe et ne garde que http(s). |
| MIN-2 | **accepté, corrigé application `2616c1b`** | `editions.preparer()` créait `etats-editions/<nom>` et écrivait `perimetre.json` avant tout verrou, y compris en aperçu ; retirer `perimetre` laissait le fichier. Désormais `preparer()` ne fait que calculer le chemin et transporter `perimetre_donnees`. Sous `lock.instance_unique`, `runner.executer()` matérialise le fichier pour un run, supprime l'ancien quand le profil n'a plus de périmètre, et fait travailler l'aperçu dans un dossier temporaire contenant une copie de l'état existant. Quatre régressions couvrent l'absence d'écriture avant verrou, le run qui lit son périmètre, le retrait de l'orphelin, et l'aperçu avec ou sans dossier durable : aucun dossier n'est créé, l'ancien fichier et `seen.json` restent intacts. L'historique global des aperçus suit le comportement préexistant. |
| MIN-3 | **accepté, corrigé application `2616c1b`** | `exposition.executer_cli()` ne consultait que le magasin de secrets, alors que `runner.secrets_enfant()` lit encore une ancienne clé `nvd_api_key` de `config.json` avec avertissement. Le repli est identique pour `--exposition` ; la clé n'est pas journalisée. Test rouge `cle_api == ""`, vert avec la clé de configuration de test, avertissement présent et valeur absente du journal. |
| MIN-4 | **refusé — prémisse fausse sur l'arbre vivant** | Le rapport dit qu'aucun des onze collecteurs API n'est appelé par l'alerte. Or `_main_alert_sous_verrou()` exécute `results = collecter_apis(session, since, set())` après `sources_alerte()`, et `collecter_apis` parcourt les onze entrées de `COLLECTEURS`. `EXTRA_SOURCES == len(COLLECTEURS) == 11`, `len(sources_alerte()) == 32`, et `degradation_reason(errors, total_sources=len(sources)+EXTRA_SOURCES)` reçoit donc bien 43 sources réellement interrogées. Sonde dynamique : `alert_sources 32 EXTRA_SOURCES 11 COLLECTEURS 11 sum 43 collecter_apis_called True`. Le test moteur existant `test_une_alerte_dont_toutes_les_sources_echouent_rend_1` et le contrôle des deux chemins `collecter_apis()` restent verts. Aucun changement ; surtout ne pas retirer ces onze du dénominateur. |
| MIN-5 | **accepté, corrigé application `2616c1b`** | Sur une installation source sans DejaVu, `_police()` retombait sans message sur Helvetica. Le repli émet maintenant un avertissement nommant la perte des caractères hors Windows-1252 ; trois chemins LiberationSans courants sont essayés avant. Le test force `_POLICES=()` et vérifie le warning. Les archives figées embarquent déjà DejaVu. |
| OBS-1 | **accepté ; documentation corrigée application `2616c1b`, moteur `655da94`** | Le tableau `SOURCES.md` compte bien 23 lignes de flux CERT/autorités publiques ; « 21 national CERTs » mélangeait organismes, flux, secteurs et CERT-EU. Les cinq occurrences de l'application disent maintenant « 23 CERT and public-authority advisory feeds » (le compte de 21 organismes/juridictions avancé par le rapport n'a pas été repris sans calcul distinct). La phrase historique du moteur est datée : 131 → 198 à l'époque, 199 aujourd'hui. Les 199 sources, 188 RSS, 11 API, 29 entrées pays et 81 cibles n'ont pas changé. |
| OBS-2 | **non-défaut, aucun changement** | Le plafond `MAX_EMAIL_BYTES` mesure volontairement le texte et le HTML avant la greffe PDF ; la mesure du rapport montre que le message finalement encodé est plus petit, et le repli texte+HTML reste le comportement sûr. Il n'y a pas de dépassement reproduit. |

## Prémisses et chiffres

- Le commit applicatif, le commit moteur, la taille et l'empreinte du vendor correspondent au pin
  vérifié avant le lot. Le rapport analyse donc bien la version locale 1.8.57, pas un
  intermédiaire.
- Leur ventilation Linux `558 passed, 9 skipped` additionne 567 tests, pas les 566 annoncés
  dans la parenthèse ; leur total de 658 correspond en revanche au total des suites standard
  avec Tk (650 + 8) avant ce lot. Leur environnement sans Tk n'est pas comparable ligne à
  ligne aux nôtres, mais l'écart ne change aucun défaut.
- Les versions de Python/packages, OSV, bandit, rulesets GitHub et les sondes réseau décrites
  par le rapport n'ont pas été rejouées ici : aucun constat accepté ne repose sur elles.
  Nos preuves sont les tests et reproductions du tableau.
- Les numéros de ligne du rapport décrivent `9977e0c` / `fdd0f84`. Après le correctif,
  `doctor.py`, `__main__.py`, `runner.py` et `veille.py` ont changé de numérotation ; le
  tableau cite les symboles et le comportement, pas une ligne déplacée.

## Contrôles rejoués

- Avant correctif, `tests/test_audit_2026_12_18.py` de l'application : **17 échecs, 1 succès**
  (l'unique succès était le cas normal des parenthèses équilibrées). Côté moteur, le nouveau
  test `test_un_titre_multiligne_reste_sur_une_seule_ligne_dans_le_rapport_texte` échouait sur
  `"\n" not in article.title`.
- Après correctif et ajout du cas d'aperçu sans état : application **653 passés, 24 sautés**
  sous Windows ; **669 passés, 8 sautés** sous Linux/WSL (677 collectés) ; moteur
  **310 passés, 2 sautés** sous Windows et **312 passés** sous Linux/WSL.
- Après fusion du registre et de l'archive, ré-épinglage et ajout du test de compatibilité :
  application **671 passés, 24 sautés** sous Windows ; **687 passés, 8 sautés** sous
  Linux/WSL (695 tests collectés) ; moteur **310 passés, 2 sautés** et **312 passés**.
- `ruff check .` : vert. `tools/relire_tests.py --exceptions tools/relire_tests.exceptions.tsv` :
  `44 littéraux distincts, 44 acceptés, 0 nouveau, 0 périmé`. `bump_version.py --check` :
  1.8.58 aux cinq emplacements. `tools/verifier_revue.py --tag v1.8.54` : relecture confirmée.
- `_check_veille.py` : `OK: all offline checks pass`. `tools/audit_sortie.py` sans réseau :
  « aucune contradiction » documentation/code ; il signale les avertissements déjà présents
  dans le journal local (CERT Santé redirigé, NCSC-FI et GitHub rate limit) et des sources sans
  nouvel article depuis 30 jours, sans rapport avec ce lot.
- Le premier lancement complet avec `pytest -X utf8` a fait apparaître un échec de décodage
  dans un test de sous-processus (`test_engine_compat`) qui lance Python sans cette option :
  le parent décode UTF-8, l'enfant écrit cp1252. Rejoué avec la commande normale du dépôt,
  il passe. Ce n'est pas un défaut du produit et aucun correctif ne l'a masqué.
- Pour Linux/WSL, le basetemp doit être sur ext4 (`/tmp/…`) : sous `/mnt/d/…`, drvfs ne
  conserve pas les modes et plusieurs tests préexistants de permissions/lock échouent. Le
  résultat vert ci-dessus utilise un basetemp `/tmp` frais, sans « x » dans le chemin
  (un secret de test d'un caractère masque sinon le chemin, comme déjà constaté ailleurs).

## Fermeture

- **Acceptés, corrigés et publiés** : MAJ-1, MAJ-2, MIN-2, MIN-3, MIN-5 et MIN-1 ; OBS-1 est
  documentaire. Le moteur a été fusionné par la PR #57 en
  `ce1aab75402fc59a70c16473ef140dd86debc87f`. Le ré-épinglage a suivi
  `tools/fetch_engine.py --sha`, `--verify`, `--verify --reseau` : le test de compatibilité
  était rouge sur `fdd0f84`, vert sur le nouveau vendor de 343 578 octets. L'application est
  fusionnée par la PR #20 en `3f555e94173f6f97301d5b4b77595aade1aac885` (version 1.8.58).
  Aucun tag, release, rebuild ni installation n'ont
  été faits.
- **Refusé** : MIN-4, avec la sonde et les tests ci-dessus. OBS-2 n'est pas un défaut.
- Le scan de secrets du diff a été rejoué avant le push : gitleaks ne trouve rien ; les
  seules valeurs ajoutées sont des identifiants de test manifestement fictifs
  (`example.org`, clé NVD « 0011… »).

## Confirmation de l'auditeur

Après réception de ce tri, l'auditeur a confirmé le 18 décembre 2026 un accord complet sur
les verdicts et formellement retiré MIN-4. Sa vérification de `veille.py` retrouve
`collecter_apis(session, since, set())` dans `_main_alert_sous_verrou()`, les 11 entrées de
`COLLECTEURS` et `EXTRA_SOURCES = 11` en plus des 32 flux de `sources_alerte()` ; le
dénominateur 43 transmis à `degradation_reason()` est donc exact. Il valide aussi les points
d'ancrage retenus : `Article.__post_init__` pour MIN-1 et la copie temporaire d'aperçu,
l'écriture sous verrou et le nettoyage de l'orphelin pour MIN-2. Cette confirmation ferme
le tri. L'utilisateur a ensuite explicitement autorisé la publication le 18 décembre après-midi.

# Audit externe « passe 3 » du 16 décembre 2026 : réponse de triage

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

## Verdicts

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

## Ce qui est corrigé, refusé, vérifié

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

## Prémisses et contrôles vérifiés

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

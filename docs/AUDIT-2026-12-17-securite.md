# Audit sécurité du 17 décembre 2026 (version précédente) : triage

Rapport examiné : `D:\IPTV projet GitHub\RAPPORT_AUDIT_SECURITE.md`, reçu le 17 décembre 2026
à 15:29. Il vise `SecDailyBrief@114eaac` (1.8.54) et `Sec_Daily_report-@1980c338`. Le tri est
refait sur l'arbre vivant : application `main` `2da7a08` (1.8.55 locale installée, non publiée)
et moteur `main` `1980c338`. Le rapport est antérieur aux lots PDF et 1.8.55 de la journée ;
ses numéros de ligne et son hypothèse d'un environnement sans Python ne sont pas ceux de la
campagne de vérification.

## Verdicts

| ID | Verdict | Preuve sur l'arbre courant et suite |
|---|---|---|
| C-1 | **accepted otherwise** | Le constat était vrai : `v1.8.54^{commit}` = `e21f53b`, `HEAD` était `114eaac`. Depuis, `main` est à `2da7a08`, porte `1.8.55` et cette version locale est construite et installée ; `git describe --tags --exact-match` échoue toujours et aucun tag ni release 1.8.55 n'existe. La publication reste une porte du propriétaire (revue indépendante + tag) et n'est pas décidée par cet audit ; `HANDOVER.md` dit explicitement « sans tag ni publication ». |
| C-2 | **accepté ; corrigé, fusionné moteur (PR #56) et ré-épinglé dans l'application** | Le fait est vrai : `MAX_EMAIL_BYTES` valait 0 par défaut et le workflow le forçait à 0. Mesure du 17 : rapport brut HTML+texte 468 700 octets, courriel encodé 641 986 octets (texte/HTML) ou 611 096 octets (PDF seul), au-dessus desquels un plafond de 8 000 000 laisse plus de dix-sept fois la marge. Correctif branche moteur `audit-2026-12-17-securite`, commit `42b9e30`, poussé et fusionné par PR #56 en `fdd0f84152dc2e29d330bbb6b15484108dd7a716` : défaut 8 000 000, workflow `main.yml` à 8 000 000, `0` reste le désactivateur explicite, `_rendre_rapport_borne` réduit par paliers sous le plafond, `_rapport_email_trop_lourd` et `_main_sous_verrou` refusent l'envoi et laissent la journée ouverte si le plancher de 40 articles dépasse encore. Quatre tests moteur dans `tests/test_audit_2026_12_17.py`. L'application est ré-épinglée sur fdd0f84 par la branche locale `audit-2026-12-17-securite`, commit `075d627` : vendor 343 018 octets, test de compatibilité rouge sur l'ancien pin (0 au lieu de 8 000 000) puis vert, version locale 1.8.56 préparée. |
| C-3 | **accepted otherwise** | La proposition « réduire `contents` à `read` au niveau workflow » est déjà en place : `main.yml:23-24` et `alerte.yml:16-17` sont `contents: read`. L'écriture est déjà limitée au seul job qui exécute le rapport et pousse la branche `data` (`main.yml:35-36`, `alerte.yml:28-29`). La séparer dans un autre job exigerait un transfert d'artefact d'état et ajouterait une surface d'actions ; les actions sont épinglées par SHA, `persist-credentials: false`, et les workflows ne se déclenchent ni sur PR ni sur fork. Test de non-régression `test_les_workflows_ne_donnent_pas_ecriture_par_defaut` ajouté ; risque résiduel MINEUR conservé et documenté. |
| M-1 | **refused, limitation documentée et assumée** | Le fallback base64 non chiffré (Linux sans trousseau, portable FAT/exFAT) est exact mais déjà explicite dans `SECURITY.md:20-27`, `docs/PROTECTION.md:115-119,158-163`, `config.py:12-17`, signalé par `--doctor` et figé par `test_secret_sans_trousseau_est_annonce_non_chiffre` ; l'issue #92 a refusé la boîte de consentement bloquante. Remplacer le stockage par un mot de passe maître serait un nouveau produit, pas un correctif d'audit. Aucun changement. |
| M-2 | **refused, déjà corrigé par la passe 3** | `_adresses_publiques` résout une fois et valide toutes les adresses ; `_get_publique` passe ces adresses à `_epingle_dns` et `_installer_epingle_dns` remplace `urllib3.util.connection.create_connection` pour la durée de la requête, qui reçoit une IP littérale et ne relance pas de DNS. `test_c1_le_dns_est_epingle_pendant_la_requete` (moteur, rejoué vert) fait répondre le rebinding `93.184.216.34` puis `127.0.0.1` : le serveur local ne reçoit rien et `appels["n"] == 1`. La note historique citée par le rapport ne décrit pas le code du pin `1980c338`. |
| M-3 | **refused, déjà documenté comme choix d'architecture** | Le moteur n'a pas de limite globale de collecte, mais `runner.py:44` fixe `DELAI_MAX = 20 * 60` et `runner.py:495-523` tue le moteur puis rend `delai`. La limite est portée par l'application, conteneur du moteur ; le lancement direct est sous la responsabilité de l'opérateur. HANDOVER.md:625-626 dit « Observation, not a finding ... No change in this lot ». Aucun changement. |
| o-1 | **refused, choix délibéré et documenté** | `main.yml:54-58` commente que `_check_veille.py` est non bloquant pour ne jamais empêcher l'envoi d'un rapport ; les contrôles bloquants sont dans `verifier.yml`. Le contrôle hors ligne rejoué ici sort 0 (`OK: all offline checks pass`). Ajouter un avertissement de visibilité n'apporte pas de garantie nouvelle et n'est pas retenu. |
| o-2 | **refused, documenté et couvert par le garde-fou du chargeur** | `docs/PROTECTION.md:146-155` dit déjà que la copie compilée PYZ n'est pas couverte par l'empreinte et reste inerte ; `engine.module()` refuse un `sys.modules["veille"]` préexistant dans un binaire figé (`engine.py:79-83`). `test_un_veille_deja_importe_est_refuse_en_fige` reste vert. Aucun changement. |
| o-3 | **refused, limite de l'environnement d'audit, pas du dépôt** | L'environnement de cette session a Python 3.12 et le venv de l'application. `fetch_engine.py --verify --reseau` : OK pour `1980c338`, `engine.json` et le contenu GitHub ; suites complètes, `_check_veille.py` et l'API rulesets rejoués (voir ci-dessous). |

## Vérifications rejouées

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

## Ce qui reste en attente

- C-2 : moteur poussé et fusionné (PR #56, merge `fdd0f84`) ; application ré-épinglée sur la
  branche locale `audit-2026-12-17-securite` (commit `075d627`), version 1.8.56 préparée.
  Reste à pousser la branche application, ouvrir et fusionner sa PR après contrôles, puis
  construire et installer 1.8.56 localement.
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

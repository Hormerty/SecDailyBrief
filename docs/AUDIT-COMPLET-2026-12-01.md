# Audit complet : SecDailyBrief (état 1.7.12, révision 1.7.14)

**Dépôt** : https://github.com/Hormerty/SecDailyBrief (clone local, branche `main`, `HEAD = fe54149`, 10 commits après le tag `v1.7.12`).
**Date** : 30 novembre 2026. **Révision** : 1er décembre 2026, après retours de l'auteur et publication de 1.7.13 et 1.7.14 (état vérifié : `ff99b12`, version 1.7.14, moteur `3b9c2d9`, 255 985 octets).
**Nature** : audit en lecture seule. Aucun fichier du dépôt n'a été modifié, aucune branche poussée, aucune tâche planifiée touchée. Les seules écritures sont des fichiers d'analyse dans `D:\Deepseek Workspace 1\audit\` et un dossier de données temporaire pour la reproduction.

---

## 1. Résumé exécutif

L'application est de bonne qualité : architecture claire, secrets chiffrés, échappement HTML systématique, aucune clé dans le dépôt ni dans l'historique, suite de tests réelle (278 tests passent sur 1.7.12, 314 sur 1.7.14). Les défauts trouvés ne sont pas des fautes de conception, mais des **angles morts de vérification** : ce qui n'est pas testé a dérivé.

Cinq constats dominent, dans l'ordre :

1. **L'assistant de premier lancement ne peut pas aboutir** (critique, reproduit). La case de consentement n'écrit jamais `brouillon["consentement"]`, et `_terminer` renvoie indéfiniment à la page de consentement. Sur une installation neuve, aucun réglage n'est enregistré. Régression introduite par le commit `9a573ce`, présent dans les versions publiées 1.7.8 à 1.7.12.
2. **« Voir un aperçu » ne produit rien le jour où le rapport est déjà parti**, et « Ouvrir le dernier rapport » n'ouvre en réalité qu'un aperçu : le moteur n'écrit jamais de copie du rapport envoyé.
3. **La suppression de toutes les données ne tient pas ses promesses** : elle ignore un run planifié en cours, et les désinstalleurs ne connaissent ni `SECDailyBrief_DATA` ni le mode portable.
4. **Le verrou mono-instance Linux devient permissif précisément dans le cas où il devait se renforcer** (repli `mkdtemp` : chaque processus obtient son propre verrou).
5. **La porte de relecture ne mesure pas ce qu'elle annonce** : `relu_le` est l'heure du tag, pas celle de la relecture, donc le contrôle « la relecture suit le commit » est tautologique. Preuve sur `v1.7.12` : 12 secondes d'écart.

**Suivi immédiat** : les cinq constats ci-dessus ont été corrigés dans 1.7.14 (1er décembre), et chaque correctif a été relu dans le code et, pour le premier, reproduit de bout en bout (§2bis). Ce qui reste ouvert est côté **moteur** : M-4 à M-7 et B-19 à B-22, à corriger dans `Sec_Daily_report-` puis à ré-épingler ; plus M-8, M-9 et le code mort, qui n'ont pas été traités.

Côté sécurité, **aucune clé exposée n'a été trouvée** (ni dans l'arbre, ni dans les 265 commits). Les faiblesses réelles sont ailleurs : secrets passés par l'environnement du processus enfant, repli en clair silencieux sous Linux, droits 0644 sur `config.json` et le journal, absence de signature des archives, et un environnement enfant hérité qui peut changer le comportement d'un run (`FORCE_VEILLE`, `PREVIEW`).

---

## 2. Méthode et périmètre

### Ce qui a été lu

- Tout `src/secdailybrief/` : `app.py` (1 584 lignes), `config.py`, `secrets.py`, `paths.py`, `runner.py`, `engine.py`, `mail.py`, `schedule.py`, `planificateur_linux.py`, `plateforme/*`, `logging_setup.py`, `updates.py`, `historique.py`, `fuseau.py`, `doctor.py`, `__main__.py`, `i18n.py` (1 210 lignes).
- `vendor/veille.py` en entier (5 332 lignes), plus ciblage sur le réseau, le rendu HTML, le scoring, l'aperçu et l'état.
- Les 7 scripts de `tools/`, les 3 workflows, `dependabot.yml`, les scripts `build/`, les 20 fichiers de test, et 12 documents.

### Ce qui a été exécuté (sur une copie de travail, sous `D:`)

| Vérification | Résultat |
|---|---|
| `pytest -q` (Python 3.12.14, dépendances épinglées), état 1.7.12 | **278 passed, 7 skipped**, 36 s |
| `pytest -q`, état 1.7.14 (`ff99b12`, moteur `3b9c2d9`) | **314 passed, 17 skipped**, 61 s |
| `ruff check --select F,E9,B src tools tests` | **All checks passed** (la revendication du projet est exacte) |
| `ruff check` (sélection par défaut 0.17) | 49 remarques, aucune erreur (modernisation, imports, `S110`) |
| `bandit -r src tools -ll` | 2 moyennes, toutes deux non exploitables (`ElementTree` sur du XML que nous générons, `urlopen` sur une URL constante) |
| Scan de secrets sur les 265 commits | **aucun** jeton réel, seulement les exemples des docs |
| Reproduction du défaut de consentement | **confirmée** (voir annexe A) |

### Limites

- Pas de test dynamique du binaire figé (PyInstaller) : les constats qui en dépendent sont marqués « conditionnel ».
- Pas de test de charge, pas de fuzzing, pas d'analyse de `feedparser` lui-même (non vendorisé).
- Les constats réseau (SSRF, taille des réponses, échéance globale) sont établis par le code, pas par une exécution contre un serveur hostile.

---

## 2bis. Suivi du 1er décembre : retours de l'auteur, correctifs vérifiés, reste ouvert

### 2bis.1 Ce que l'auteur confirme

M-4, M-5, M-6, M-7 (moteur), B-19, B-20, B-21 et B-22 sont confirmés. Pour M-4, l'auteur rappelle que l'arithmétique du rapport est un pire cas théorique, pas une mesure : l'absence d'échéance globale, elle, est réelle.

### 2bis.2 Ce que l'auteur corrige dans cet audit

| Point | Correction apportée |
|---|---|
| M-6, citations | Les lignes citées étaient celles de `ee244ff`, et deux étaient fausses : la ligne HIBP contient bien `or 0`, et la conversion risquée n'est pas `(domain or "").strip()` mais `tld_country(...)`. Dans le fichier courant (`3b9c2d9`) : `int(f.get("PwnCount") or 0)` ligne 3045, `tld_country(f.get("Domain") or "")` ligne 3046, `(adv.get("cvss") or {}).get("score")` ligne 3513. Le principe reste vrai, la démonstration est corrigée. |
| M-7, généralisation | « Toutes les autres sources d'alerte pèsent 3 » est faux (`Safeonweb (Belgique)` pèse 2, `Ransomware.live` 1). La différence d'ensembles, elle, est exacte : exactement ces six noms manquaient. |
| B-19, seconde moitié | Le mode alerte n'est pas exécuté sous `_preview_state` dans le dispatch actuel : `if PREVIEW: with _preview_state(): main()`, puis `main_alert()` seulement hors aperçu. Le constat sur `alertes_envoyees.json` est donc inatteignable aujourd'hui ; seul le cache SSVC manquant reste vrai. |
| B-20, nuance | Les passages d'alerte, toutes les 3 heures, enregistrent l'état des sources (`veille.py:5295`) : les compteurs progressent donc quand même. C'est le run quotidien, et lui seul, qui sort avant l'enregistrement. |

### 2bis.3 Politique du moteur : accord, et décalage des références

L'argument est juste et l'audit l'avait écrit dans ses limites : `vendor/veille.py` est verrouillé par une empreinte, `.gitattributes` le marque `-text` pour que Git ne convertisse jamais ses fins de ligne, et `build.sh`, `build.ps1`, les deux workflows et `runner.executer` rejouent le contrôle. Un correctif appliqué à la main serait invisible, non relu, et perdu au prochain re-pin. Le bon chemin est donc : corriger dans `Sec_Daily_report-` avec ses tests, pousser, puis `tools/fetch_engine.py --sha <commit>` et `--verify`, et livrer la version qui porte le nouveau verrou.

Deux précisions de calendrier : `ebc1cc8` est le verrou de **1.7.13** ; **1.7.14** épingle `3b9c2d9` (255 985 octets). Mon audit portait sur `ee244ff` (1.7.12), d'où le décalage de toutes les références au moteur. Les numéros de ligne donnés dans cette révision sont ceux de `3b9c2d9`.

Et comme 1.7.13 et 1.7.14 sont publiées, les correctifs moteur restants (M-4 à M-7, B-19 à B-22) demandent une **1.7.15** : un commit dans le dépôt moteur, son re-pin, la suite, la relecture, le tag.

### 2bis.4 Correctifs de 1.7.14 vérifiés dans le code

Chaque ligne a été relue dans l'arbre courant, et la suite complète passe : **314 tests, 17 ignorés**.

| Constat | Vérification |
|---|---|
| C-1 consentement | `app.py:441` écrit `self.brouillon["consentement"]` ; nouveau test `test_le_consentement_coche_enregistre_le_reglage` (`tests/test_app_smoke.py:103`). Reproduction de bout en bout : `consentement enregistre : True`, `config.json ecrit : True`, plus aucun retour à la page de consentement. |
| H-1 aperçu | `runner.py:201-204` pose `FORCE_VEILLE=1` pour le seul mode `preview` ; vérifié à l'exécution : `preview -> 1`, `run -> None`. |
| H-3 effacement | `app.py:1599` prend `lock.instance_unique()` avant d'effacer, et la garde couvre `_test_en_cours` (`:1590-1591`). |
| H-4 verrou Linux | `plateforme/linux.py:150-165` : repli fixe sous `~/.local/state/SecDailyBrief`, resserré à 0700, et refus si le dossier ne peut pas être sécurisé. |
| M-1 environnement | `runner.py:141-151` : liste blanche (`PATH`, `SYSTEMROOT`, `TEMP`, profil, langue, proxys), plus aucune variable du moteur héritée. |
| M-2 trousseau | `plateforme/linux.py` : `timeout=5` (`:44`), journalisation du repli en clair (`:65-74`), `clear` vérifié et `lookup` de contrôle (`:106-128`). |
| M-3 secrets | `secrets.py:40-53` : verrou de fichier, `mkstemp` (nom aléatoire, `O_EXCL`, 0600), `fsync`, `os.replace`. `config._ecrire` fait de même (`config.py:101-111`). |
| M-10 reprise Linux | `planificateur_linux.py:73-79` : `Restart=on-failure`, `RestartSec=15min`, `StartLimitIntervalSec=2h`. |
| M-11 interface | Langue écrite dans `brouillon` (`app.py:351`), case « même adresse » calculée (`:463`), `taille_texte` sous `try` (`:157-160`), périmètre aligné sur le moteur (tests `test_perimetre.py`). |
| M-12 planificateur | `schedule.py:228` : `timeout=10` sur PowerShell ; suppression qui vérifie son code retour ; « 1970 » corrigé côté Linux. |
| M-13 chaîne de publication | `release.yml` : lecture seule au niveau du workflow (`:15-16`), écriture sur `publier` seul (`:150-151`), contrôle tag/version dans `revue` avant les builds (`:37`) ; `tzdata` épinglé ; `build.sh` compare le paquet et `pyproject.toml`, relit le README, applique 2.35 par défaut ; `--relu-le` (`etiqueter.py:110`) et comparaison à la date du commit **relu** (`verifier_revue.py:43,63`). |
| M-14 désinstalleurs | `uninstall.ps1:23-30` lit `SECDailyBrief_DATA` et le dossier portable ; `uninstall.sh` suit `XDG_CONFIG_HOME`. |
| B-1/B-2 mail | `mail.py:30-35` : `EmailMessage`, sujet encodé, `Date`, `Message-ID` ; socket fermée en cas d'échec. |
| B-3/B-4 échappement | `schedule.py:107-108` et `:160-161` : `escape()` sur `Command` et `Arguments` ; `planificateur_linux.py:17-25` double `%`. |
| B-9 types de configuration | `config.py:172-186` : `str(...)` systématique dans la validation. |
| B-12 droits | `paths.py:78` : dossier en 0700 ; `logging_setup.py:69` : journal en 0600 ; `mkstemp` donne 0600 à `config.json` et au secret. |
| B-13 presse-papier | `app.py:1542` : `update_idletasks()` après la copie. |
| B-15 barres de défilement | Quatre `yscrollcommand` ajoutés (`app.py:416`, `:613`, `:1388`, `:1529`). |
| B-18 `--sha` | `tools/fetch_engine.py:79` : `fullmatch(r"[0-9a-fA-F]{7,40}")`, refus explicite sinon. |
| M-7 poids moteur | Les six CERT pèsent 3 dans `3b9c2d9`, et `tests/test_engine_compat.py:36` échoue si une source n'a pas de poids. |

### 2bis.5 Ce qui reste ouvert

| Constat | Statut | Où le corriger |
|---|---|---|
| M-4 échéance globale | ouvert | moteur, puis re-pin 1.7.15 |
| M-5 bornes mémoire | ouvert | moteur |
| M-6 champs JSON | ouvert | moteur |
| B-19 cache SSVC en aperçu | ouvert | moteur |
| B-20 état des sources avant le retour | ouvert | moteur |
| B-21 liens affichés non marqués vus | ouvert | moteur (`veille.py:5007-5010` face à `4096`) |
| B-22 périmètre invalide à l'import | ouvert | moteur (`veille.py:711`) |
| H-2 copie du rapport envoyé | ouvert | application : écrire `rapport.html` après envoi, ou renommer le bouton (`app.py:1372`) |
| M-8 rotation du journal en binaire figé | ouvert, conditionnel | `__main__.py:26` ouvre toujours le journal dans `--moteur` |
| M-9 enfant orphelin, verrou global | ouvert | `runner.py`, verrou par mode et verrou pris par l'enfant |
| B-14 `preview.html` avant `rapport.html` | ouvert | `app.py:1372` |
| B-5 nom de tâche dans PowerShell | ouvert (latent) | `schedule.py`, valider `nom` |
| Code mort | ouvert | voir section 6 : les 20 entrées sont toujours là, sauf celles supprimées par les correctifs |
| Diagnostic dupliqué | ouvert | `doctor.py:35-51` duplique `engine.verifier()` |

### 2bis.6 Ce que cela change dans les priorités

Le lot 0 et une bonne partie du lot 1 de l'audit sont faits, et vérifiés : la prochaine version n'a plus à les porter. Le véhicule suivant est unique et clair : une PR dans `Sec_Daily_report-` pour M-4 à M-7 et B-19 à B-22, son re-pin, puis **1.7.15**. Les correctifs applicatifs restants (H-2, M-8, M-9, B-14, code mort) peuvent suivre dans la même version ou la suivante, sans dépendre du moteur.

---

## 3. Constats

Les constats ci-dessous décrivent l'état **1.7.12** (30 novembre). Leur statut au 1er décembre est en §2bis.4 (corrigés et vérifiés) et §2bis.5 (ouverts) ; les références au moteur y sont également re-mappées sur `3b9c2d9`.

Niveaux : **critique** (fonction principale inutilisable), **haut** (perte de données, promesse de sécurité non tenue), **moyen** (défaut réel, conditionnel ou d'impact limité), **bas** (confort, robustesse), **info**.

### 3.1 Critique

#### C-1. L'assistant ne peut pas se terminer : le consentement coché n'est jamais enregistré

**Où** : `src/secdailybrief/app.py:388`, `:404-406`, `:902-904` ; `src/secdailybrief/config.py:55`.

```python
# app.py:388
self.consentement = tk.BooleanVar(value=bool(self.brouillon.get("consentement")))
# app.py:404
def _maj_bouton_consentement(self) -> None:
    self.bouton_consentement.configure(
        state="normal" if self.consentement.get() else "disabled")
# app.py:902
if not self.brouillon.get("consentement"):
    self.page_consentement()
    return
```

`self.brouillon["consentement"]` n'est écrit nulle part dans le dépôt (vérifié par recherche exhaustive). La case ne fait qu'activer le bouton ; `_terminer` exige une valeur que personne ne produit. La valeur par défaut est `False` (`config.py:55`).

**Preuve** : reproduction de bout en bout (annexe A) sur un dossier de données neuf :

```
bouton consentement actif : True
brouillon['consentement'] apres la case cochee : False
page_consentement rappelee par Terminer : ['consentement']
config.json ecrit : False
```

**Impact** : sur une installation neuve, le parcours langue → consentement → courriel → stack → planification → « Terminer » ramène à la page de consentement, case décochée, sans rien enregistrer. Boucle infinie ; l'application est inutilisable sans éditer `config.json` à la main.

**Origine** : commit `9a573ce` (« Record consent only where it was given », 28 novembre) a supprimé le `self.brouillon["consentement"] = True` qui existait dans `_terminer`, et l'a remplacé par ce garde, sans ajouter l'écriture sur la page de consentement. Le commit est un ancêtre de `v1.7.8` à `v1.7.12` : **cinq versions publiées sont touchées**. L'auteur ne le voit pas parce que sa configuration porte déjà `consentement: true` depuis une version antérieure ; les tests, eux, posent la valeur à la main (`tests/test_app_smoke.py:152, 248, 707`).

**Correction** : écrire le consentement là où il est donné.

```python
def _maj_bouton_consentement(self) -> None:
    self.brouillon["consentement"] = bool(self.consentement.get())
    self.bouton_consentement.configure(
        state="normal" if self.consentement.get() else "disabled")
```

Et ajouter un test qui **coche la case puis appelle `_terminer`** sans toucher à `brouillon`, en vérifiant que `config.json` existe avec `consentement: true`. Le test actuel vérifie le contraire (il injecte la valeur).

---

### 3.2 Haut

#### H-1. « Voir un aperçu » ne fait rien le jour où le rapport est déjà parti

**Où** : `vendor/veille.py:4800-4804` et `:5328-5331` ; `src/secdailybrief/runner.py:190-196`.

```python
# veille.py:4800
if not FORCE_VEILLE and meta_get(conn, META_DERNIERE_VEILLE) == today:
    log.info("Daily report already sent on %s: nothing to do.", today)
    return 0
```

Le mode aperçu n'exempte pas ce garde : `FORCE_VEILLE` n'est posé ni par l'application ni par `--preview` (unique occurrence dans le moteur : ligne 115 et 4800). Après l'envoi de 06:00, cliquer « Voir un aperçu » lance un run qui sort immédiatement en code 0, sans écrire `preview.html`.

**Impact** : le panneau affiche « terminé », aucun fichier n'est produit, et « Ouvrir le dernier rapport » ouvre l'aperçu de la veille (ou ne trouve rien). L'utilisateur croit que l'aperçu est à jour.

**Correction** : dans `runner.environnement`, poser `FORCE_VEILLE=1` pour le mode `preview` (et seulement lui), ou faire de l'aperçu une branche qui contourne le garde explicitement. Test : simuler `meta_get == today` et vérifier que `preview.html` est écrit.

#### H-2. « Ouvrir le dernier rapport » n'ouvre jamais un rapport envoyé

**Où** : `src/secdailybrief/app.py:1303-1310` ; absence de tout écrivain de `rapport.html` côté moteur.

```python
for nom in ("preview.html", "rapport.html"):
    chemin = self.dossier / nom
    if chemin.exists():
        webbrowser.open(chemin.as_uri())
        return
```

Recherche exhaustive : `rapport.html` n'est produit par aucun code du dépôt. Le bouton ne peut donc ouvrir qu'un aperçu, et affiche « Aucune exécution pour l'instant » après un envoi réussi si aucun aperçu n'a été généré.

**Impact** : promesse du panneau non tenue ; impossible de relire ce qui a été envoyé.

**Correction** : écrire le HTML et le texte du rapport dans le dossier de données après un envoi réussi (le moteur les a déjà en mémoire, `veille.py:4988`), ou renommer le bouton « Ouvrir le dernier aperçu » et documenter la limite.

#### H-3. La suppression de toutes les données ignore un run planifié en cours

**Où** : `src/secdailybrief/app.py:1514-1520` ; `src/secdailybrief/runner.py:288-291`.

La garde ne regarde que `self._en_cours` (lancement depuis l'interface) et `self._maj_en_cours`. Un run de 06:00 lancé par le Planificateur tourne dans un **autre processus**, protégé par `lock.instance_unique()`, verrou que l'interface ne consulte jamais.

**Impact** : exactement le scénario que le commentaire prétend interdire : suppression des fichiers sous un moteur vivant, qui réécrit ensuite `seen.json`/`stats.db`, et courriel envoyé depuis une configuration supprimée.

**Correction** : sonder le verrou avant d'effacer.

```python
with lock.instance_unique() as seule:
    if not seule:
        messagebox.showwarning(..., self._texte("panneau.effacer.occupe"))
        return
```

(et inclure `_test_en_cours` dans la garde).

#### H-4. Le verrou mono-instance Linux s'annule dans son chemin de repli

**Où** : `src/secdailybrief/plateforme/linux.py:119-128`.

```python
info = propre_dossier.lstat()
if info.st_uid != os.getuid() or info.st_mode & 0o077:
    propre_dossier = Path(tempfile.mkdtemp(prefix=f"sdb-{os.getuid()}-"))
chemin = propre_dossier / f".{propre}.lock"
```

Quand le dossier prévisible `sdb-<uid>` n'appartient pas à l'utilisateur ou est trop ouvert (le cas que C6 voulait couvrir), le repli crée un **dossier unique par appel**. Deux processus obtiennent deux chemins de verrou différents, prennent chacun `flock`, et repartent tous deux avec `True`.

**Impact** : un tiers peut désactiver la garantie mono-instance en préparant `/tmp/sdb-<uid>` (mode 0777) avant le premier lancement, et deux collectes écrivent alors `seen.json` et `stats.db` en parallèle. Le dossier de repli n'est jamais supprimé.

**Correction** : repli déterministe et privé, par exemple `~/.local/state/SecDailyBrief/` en 0700, ou verrou par socket Unix abstrait. Test : deux processus simultanés dans le chemin de repli doivent obtenir `True` puis `False`.

---

### 3.3 Moyen

#### M-1. Environnement du moteur : liste noire incomplète

**Où** : `src/secdailybrief/runner.py:138-140` et `:144-154`.

Le processus enfant hérite de tout l'environnement sauf `EMAIL_*`, `SMTP_*`, `WEBHOOKS`, `NVD_API_KEY`, `RANSOMWARE_API_KEY`, `GITHUB_TOKEN`. Or le moteur lit une vingtaine de variables (lignes 95-207, 587, 826-829, 1459-1462, 5018-5028), dont :

- `FORCE_VEILLE` : contourne le garde « un seul rapport par jour » ; la tâche quotidienne se relance toutes les 15 minutes pendant 2 heures, donc un `FORCE_VEILLE=1` hérité peut produire **plusieurs rapports le même jour** ;
- `PREVIEW` / `PREVIEW_OUT` : transforme le run planifié en aperçu, sans envoi ;
- `MODE_ALERTE` : transforme le rapport quotidien en alerte ;
- `REQUESTS_CA_BUNDLE` / `SSL_CERT_FILE` : ne sont écrasés que si `certifi.where()` existe (144-154) ; sinon la valeur de l'hôte devient l'ancre TLS du processus qui détient le mot de passe SMTP ;
- `PYTHONPATH` : s'applique à `python vendor/veille.py`, donc un module peut être résolu avant celui du bundle.

**Impact** : comportement d'un run modifié par une variable oubliée dans le profil utilisateur (les tâches planifiées héritent des variables d'environnement de l'utilisateur), et affaiblissement possible de la vérification TLS.

**Correction** : construire l'environnement par liste blanche (`PATH`, `SYSTEMROOT`, `TEMP`, `LANG`, `HOME`, `APPDATA`, `XDG_*`) au lieu d'hériter puis de filtrer.

#### M-2. Secrets : repli en clair silencieux et effacement non vérifié (Linux)

**Où** : `src/secdailybrief/plateforme/linux.py:52-63` et `:78-86`.

Le docstring du module promet qu'en l'absence de trousseau « un avertissement est journalisé » (lignes 10-11). Le module n'importe pas `logging` : **aucun avertissement n'existe**. `secret-tool store` qui échoue (trousseau verrouillé, D-Bus absent) retombe silencieusement sur du base64 en clair. Symétriquement, `oublier_secret()` jette le code de retour de `secret-tool clear` : « supprimer toutes mes données » peut se terminer sans avertissement alors que le mot de passe est toujours dans le trousseau.

**Impact** : l'utilisateur croit à un chiffrement qui n'a pas eu lieu, et à une suppression qui n'a pas eu lieu. Sur une machine sans `libsecret-tools`, c'est le cas nominal, pas l'exception.

**Correction** : journaliser le repli (nommant le cas), vérifier le code de retour de `clear` et lever, pour que `app.py:1569-1575` l'ajoute à `restants` ; ajouter `timeout=5` aux appels `secret-tool` (aujourd'hui aucun délai, et l'appel est sur le fil Tk au démarrage).

#### M-3. Écriture des secrets : provisoire prévisible, ni `O_EXCL` ni `O_NOFOLLOW`, pas de verrou

**Où** : `src/secdailybrief/secrets.py:36-45` ; même schéma `src/secdailybrief/config.py:91-102`.

```python
provisoire = chemin.with_name(chemin.name + ".tmp")
descripteur = os.open(provisoire, os.O_CREAT | os.O_WRONLY | os.O_TRUNC, 0o600)
```

Le nom est prévisible, l'ouverture suit un lien symbolique, et rien ne sérialise deux écrivains. Le module utilise pourtant déjà `plateforme.verrou_fichier` dans `historique.py:58`.

**Impact** : conditionnel (dossier de données accessible en écriture à un tiers, ou deux écrivains simultanés), mais le blob unique porte mot de passe SMTP, webhooks et clés d'API : une course peut les perdre tous. Le `chmod(0o600)` final suit un éventuel lien.

**Correction** : `tempfile.mkstemp(dir=chemin.parent)` (nom aléatoire, 0600, `O_EXCL`) sous `verrou_fichier`, et faire de même dans `config._ecrire`.

#### M-4. Un run peut dépasser largement le créneau annoncé (3 à 6 minutes)

**Où** : `vendor/veille.py:4683-4697`, `:3141-3207`, `:2332-2340`, `:2414-2431`.

Chaque appel a un délai, aucun ensemble n'a d'échéance. Pire cas arithmétique : `enrichir_ssvc` 40 GET × 15 s = 600 s ; NVD 22 × 6,5 s de sommeil + 22 requêtes ; `MAX_CVSS` 10 × 6,5 s ; et par flux jusqu'à 4 × 15 s (3 tentatives × reprise de l'adaptateur). Le planificateur Windows limite l'exécution à 30 minutes (`schedule.py:101`), le lanceur à 20 minutes (`runner.py:41`) : un run lent est tué, et le suivant peut chevaucher les fichiers d'état.

**Impact** : rapport du jour perdu ou tronqué ; chevauchement d'écritures.

**Correction** : injecter une échéance globale (`time.monotonic() + budget`) et sortir proprement des boucles d'enrichissement ; réduire les budgets quand le temps restant baisse.

#### M-5. Aucune borne sur la taille des réponses ni sur la décompression

**Où** : `vendor/veille.py:3591-3604` (EPSS), `:3252-3254` (CISA), `:3360-3362` (Metasploit) ; aucun `stream=True` dans tout le fichier (vérifié : 0 occurrence).

`r.content` charge tout en mémoire, puis `gzip.open` décompresse sans plafond. Un flux hostile ou un fichier gzip piégé fait monter le processus à plusieurs Go.

**Impact** : gel ou mort de l'application desktop, non attribué à la source fautive.

**Correction** : `stream=True` + lecture bornée (`iter_content`, plafond ~5 Mo), `zlib.decompressobj` avec limite de sortie, refus au-delà de `Content-Length`.

#### M-6. Un seul champ JSON de type inattendu supprime une source entière

**Où** : `vendor/veille.py:3045-3046` (HIBP), `:3513` (GitHub Advisory), et le même schéma ailleurs. Références du fichier courant (`3b9c2d9`) ; celles de la première version de ce rapport (`ee244ff`) étaient décalées, et deux étaient fausses (voir §2bis.2).

`int(f.get("PwnCount") or 0)`, `tld_country(f.get("Domain") or "")`, `(adv.get("cvss") or {}).get("score")` : une valeur de type inattendu lève hors de la boucle, et la source entière devient « unexpected error » alors que les autres entrées étaient exploitables.

**Impact** : disparition silencieuse d'une source du rapport, présentée comme en panne.

**Correction** : conversions défensives (`_int`, `_str`) ou `try/except (TypeError, ValueError, AttributeError): continue` autour du corps de chaque entrée.

#### M-7. Six CERT nationaux ont un poids de 0

**Où** : `vendor/veille.py:2675` (`score += SOURCE_WEIGHTS.get(source["name"], 0)`) et `:1700-1751` (table).

Sources présentes dans `RSS_SOURCES` mais absentes de `SOURCE_WEIGHTS` : `CERT Santé (FR)` (1487), `NKI (Hongrie)` (1502), `DNSC (Roumanie)` (1504), `SK-CERT (Slovaquie)` (1507), `INCIBE-CERT (Espagne)` (1509), `NCSC Ireland` (1511). Les autres sources d'alerte pèsent 3 pour la plupart, mais pas toutes (`Safeonweb (Belgique)` pèse 2, `Ransomware.live` 1) : la formulation « toutes les autres » de la première version était fausse, la différence d'ensembles est exacte.

**Impact** : ces avis perdent systématiquement 3 points, passent moins souvent le seuil « important » (`IMPORTANT_THRESHOLD = 5`, ligne 822) et sortent plus bas. Régression silencieuse et permanente.

**Correction** : ajouter les six clés (poids 3) et un test qui échoue si `{s["name"] for s in RSS_SOURCES} - set(SOURCE_WEIGHTS)` est non vide.

#### M-8. Collision de journal entre les deux processus du binaire figé (conditionnel)

**Où** : `src/secdailybrief/__main__.py:26` et `:47` ; `src/secdailybrief/logging_setup.py:58-61`.

Dans le binaire figé, `--run` ouvre `journal.log` et lance `--moteur`, qui rouvre le **même** fichier avec un `RotatingFileHandler`. Pendant le run, la rotation déclenchée par l'un échoue car l'autre tient le fichier (Windows refuse le renommage), et la ligne est perdue ; `logging` écrit l'erreur sur un `stderr` inexistant en mode fenêtré.

**Impact** : à partir de 2 Mo de journal, la sortie du moteur disparaît des journaux de run. **Non reproduit** (pas de binaire figé sous la main) : à confirmer avant correction, mais le mécanisme est établi par le code.

**Correction** : ne pas ouvrir de handler dans le processus `--moteur` (il écrit déjà sur sa sortie standard, drainée par le parent), ou journal par processus.

#### M-9. Enfant orphelin et verrou global : deux angles morts de l'exécution

**Où** : `src/secdailybrief/runner.py:307-310`, `:288-291` ; `src/secdailybrief/schedule.py:96-101`.

- Si le parent meurt (fermeture de la fenêtre, `ExecutionTimeLimit` du Planificateur), le `Popen` enfant survit : il continue la collecte et peut envoyer le courrier. Le mutex est libéré à la mort du parent, donc le run suivant démarre en parallèle.
- Un seul verrou pour `run` et `alerte` : quand la tâche d'alerte tombe pendant un run (réveil, `StartWhenAvailable` sur les deux), elle est abandonnée pour 3 heures, et **rien** n'est écrit dans l'historique (le `return` précède `historique.enregistrer`).

**Impact** : deux moteurs sur les mêmes fichiers, ou une alerte perdue sans trace.

**Correction** : faire acquérir le verrou par l'enfant lui-même (il survit alors et bloque le suivant), et un verrou par mode pour `run`/`alerte`.

#### M-10. Le planificateur Linux n'a pas la fenêtre de reprise de Windows

**Où** : `src/secdailybrief/planificateur_linux.py:52-55` face à `src/secdailybrief/schedule.py:82-86`.

Windows relance toutes les 15 minutes pendant 2 heures. Linux pose `OnCalendar` + `Persistent=true`, qui ne rattrape qu'une exécution manquée pendant l'arrêt de la machine. Si le pré-vol échoue à 06:00 (`Resultat("reseau")`), le service `oneshot` échoue et il n'y a aucun réessai avant le lendemain.

**Impact** : sur un portable dont le Wi-Fi met une minute à monter, le rapport du jour est perdu ; c'est la panne la plus banale du produit, et elle n'est traitée que sous Windows.

**Correction** : `Restart=on-failure` + `RestartSec=15min` + `StartLimitIntervalSec=2h`, ou boucle de reprise dans l'application.

#### M-11. Défauts d'interface qui coûtent des réglages

- **Langue et taille de texte non persistées** (`app.py:140`, `:319`, `:944`, `:958`, `:1178-1180`) : `_basculer_langue` écrit dans `self.reglages`, mais `_terminer` enregistre `self.brouillon`, puis écrase `self.reglages` avec ce même brouillon. Choisir FR sur un Windows anglais revient à l'anglais au redémarrage.
- **« Recevoir à la même adresse » coché d'office** (`app.py:423`) et synchronisé avant chaque test d'envoi (`app.py:519`) : ouvrir « Réglages » pour changer son mot de passe et cliquer « Tester l'envoi » écrase le destinataire configuré, sans confirmation.
- **`int(taille_texte)` non protégé** (`app.py:143`) : `{"taille_texte": "12px"}` empêche l'application de s'ouvrir, contre l'engagement du CHANGELOG 1.7.12.
- **Migration des clés anciennes non protégée en écriture** (`app.py:308`) : un `OSError` sur `config.json` sort de `__init__` et ferme l'application.
- **Barre d'activité détruite si l'on quitte le panneau pendant un run** (`app.py:1280-1286`, `:1294-1301`) : `suite` appelle `pack_forget` sur des widgets détruits, lève `TclError`, et le statut de fin n'est jamais affiché.
- **Validation du périmètre non alignée sur le moteur** (`config.py:198-240` vs `veille.py:595-679`) : `charger_perimetre` filtre les clés avant validation (sections inconnues invisibles), `null` est refusé alors que le moteur l'utilise pour supprimer un produit, `targets: []` est accepté alors que le moteur le refuse. Un fichier déclaré sain peut échouer à 06:00 ; un fichier valide peut être « restauré » et perdu.
- **Stack vide impossible** (`app.py:610-613`) : supprimer le dernier produit réinstalle les exemples à la réouverture.

#### M-12. Planificateur et diagnostic : des pannes silencieuses

**Où** : `src/secdailybrief/schedule.py:198-202`, `:219-222` ; `src/secdailybrief/planificateur_linux.py:117-123` ; `src/secdailybrief/app.py:1121`, `:1169`.

- `supprimer()` ignore le code de retour : décocher « alertes immédiates » peut laisser la tâche tourner toutes les 3 heures, contre le choix de l'utilisateur.
- `prochaine_execution()` (PowerShell sous Windows, `systemctl` sous Linux) est appelé **sur le fil Tk** à chaque affichage du panneau, sans `timeout` : environ 0,9 s mesurés ici, et un gel illimité si le service est bloqué.
- Linux : `NextElapseUSecRealtime=0` donne « 1970-01-01 » au lieu de « inconnue ».

#### M-13. CI/CD et publication

- **`relu_le` tautologique** (`tools/etiqueter.py:73`, `tools/verifier_revue.py:57`) : le champ est l'heure du tag, donc `relu <= date_commit` est toujours vrai. Sur `v1.7.12` : `relu_le = 18:11:46Z`, commit `18:11:34Z`, 12 secondes. Le contrôle « la relecture n'a pas précédé le commit » ne mesure rien ; le vrai contrôle est `relu_sur` ancêtre du tag.
- **`permissions: contents: write` au niveau du workflow** (`.github/workflows/release.yml:15-16`) : les jobs `revue`, `windows` et `linux` exécutent du code du dépôt avec un jeton d'écriture.
- **Archives non signées, non attestées** (`release.yml:158`) : le SHA256 et l'archive sont produits par le même job, et `updates.py` lit le `digest` de la même API. Le contrôle protège de la corruption de transport, pas d'une substitution.
- **Dépendances non verrouillées** : `tzdata` sans version (`requirements.txt:5`, `pyproject.toml:16`) et `pyinstaller` réinstallé sans version (`release.yml:112`) ; aucun `--require-hashes`.
- **`build.sh` ne vérifie qu'une des trois versions** (`build/build.sh:12` contre `build/build.ps1:21-26`), ne relit pas le README après `sed` (`:72`), et le plafond glibc n'est appliqué que si `SDB_GLIBC_MAX` est posé (le build local documenté ne le pose pas).
- **Aucun script de build ne compare HEAD au tag** : `main` est à 10 commits après `v1.7.12` avec `__version__ = 1.7.12` ; un `build.ps1` lancé maintenant produit `SecDailyBrief-1.7.12-win64.zip` avec du code non publié.
- **Le contrôle tag/version est dans `publier`**, après les deux constructions (`release.yml:131`, `:141-150`).

#### M-14. Désinstalleurs

- `build/uninstall.ps1:23` ignore `SECDailyBrief_DATA` et le mode portable : il propose de supprimer `%APPDATA%\SecDailyBrief` alors que les données sont ailleurs, et laisse `secret.dpapi`.
- `build/uninstall.sh:8` définit `CONFIG=${XDG_CONFIG_HOME:-~/.config}/SecDailyBrief`, dossier que l'application ne crée jamais, et supprime les unités dans `~/.config/systemd/user` en dur, en ignorant `XDG_CONFIG_HOME`.

---

### 3.4 Bas (sélection)

| Réf | Fichier:ligne | Constat |
|---|---|---|
| B-1 | `src/secdailybrief/mail.py:12`, `:69-72` | Sujet avec cadratin en UTF-8 brut, sans encodage RFC 2047, ni `Date`/`Message-ID` ; construire avec `EmailMessage`. |
| B-2 | `src/secdailybrief/mail.py:37-44` | Socket SMTP non fermée si `starttls`/`login` échoue. |
| B-3 | `src/secdailybrief/schedule.py:106-107` | `<Command>`/`<Arguments>` non échappés : un chemin contenant `&` rend le XML invalide ; latent pour l'injection d'un second `<Exec>`. |
| B-4 | `src/secdailybrief/planificateur_linux.py:62` | `ExecStart` non échappé : `%` est un spécificateur systemd, `\n` injecterait une directive. |
| B-5 | `src/secdailybrief/schedule.py:219-220` | Nom de tâche interpolé dans une commande PowerShell entre apostrophes ; constantes aujourd'hui, latent. |
| B-6 | `src/secdailybrief/historique.py:29-31` | `UnicodeDecodeError` non rattrapé, contrairement au docstring « fichier abîmé ». |
| B-7 | `src/secdailybrief/paths.py:75-78` | Le `finally` qui supprime la sonde masque le message d'erreur soigné (lecture seule). |
| B-8 | `src/secdailybrief/secrets.py:101-105` | JSON valide mais non-objet : `AttributeError` non rattrapée par `jetons_surs` ; JSON invalide : `{}` muet. |
| B-9 | `src/secdailybrief/config.py:152-166` | Valeurs non-chaîne (`"heure": 600`) : `AttributeError` dans `valider`, l'application ne s'ouvre pas. |
| B-10 | `src/secdailybrief/doctor.py:47-51` | `.get` et indexation hors du `try` : un `engine.json` en liste tue le diagnostic entier. |
| B-11 | `src/secdailybrief/doctor.py:93-106` | `verifier_dossier(dossier)` contrôle `paths.dossier_donnees()` (sans argument) et jamais les droits : un dossier 0777 avec clé en clair produit « ok ». |
| B-12 | `src/secdailybrief/logging_setup.py:58` | Journal créé en 0644 sur Linux ; `config.json` aussi (`config.py:93`). |
| B-13 | `src/secdailybrief/app.py:1467-1469` | Presse-papier non poussé (`update()`) : perte probable sur X11. |
| B-14 | `src/secdailybrief/app.py:1303-1310` | Ouvre `preview.html` même si `rapport.html` est plus récent. |
| B-15 | 4 sites (`app.py:382`, `:570`, `:1318`, `:1458`) | Barres de défilement sans `yscrollcommand` : le curseur ne suit pas. |
| B-16 | `src/secdailybrief/app.py:506-510`, `:911-914` | Messages d'erreur qui réutilisent des libellés de champ (« Erreur : Adresse d'envoi »), et « test échoué » quand aucun mot de passe n'existe. |
| B-17 | `src/secdailybrief/i18n.py:51` | « l'adresse doit commencer par https:// » alors que `config.canaux_invalides` accepte `http://` (commentaire `config.py:280-285`). |
| B-18 | `src/secdailybrief/updates.py`, `fetch_engine.py` | `--sha` accepte n'importe quelle référence (branche, tag) : `--sha main` épingle du code mouvant ; le verrou est auto-référentiel (il hache ce qui vient d'être téléchargé). |
| B-19 | `vendor/veille.py:4791` | L'aperçu ne copie pas `ssvc_cache.json` : enrichissement SSVC recalculé dans le dossier jetable. La seconde moitié (alertes déjà envoyées) est inatteignable aujourd'hui : `main_alert()` n'est pas exécuté sous `_preview_state`. |
| B-20 | `vendor/veille.py:4914` | Un jour sans nouvel article sort avant `record_source_results` (`:4930`) : le run quotidien ne met pas à jour les compteurs. Nuance : les passages d'alerte, toutes les 3 h, le font (`:5295`). |
| B-21 | `vendor/veille.py:5007-5010` | `shown_links` ignore `inject_section_articles` (rendu en `:4096` et `:4369`) : des articles affichés sont classés « masqués » et reviennent le lendemain. |
| B-22 | `vendor/veille.py:704-711` | Un `perimetre.json` invalide lève `ConfigurationError` à l'**import** du moteur, pas dans le rapport. |

---

## 4. Sécurité : ce qui a été cherché et ce qui a été trouvé

| Question | Réponse |
|---|---|
| Clés ou jetons dans l'arbre ? | **Aucun** (recherche `ghp_`, `github_pat_`, `xox[baprs]`, `AKIA`, clés privées, webhooks Discord). |
| Secrets dans l'historique (265 commits) ? | **Aucun** ; seuls les exemples des docs (`docs/ALERTES.md:33`). |
| `eval`, `exec`, `pickle`, `yaml.load`, `shell=True`, `os.system` ? | Aucun dans `src/` ni `vendor/` ; `subprocess` toujours en listes d'arguments. |
| TLS désactivé ? | Jamais : `ssl.create_default_context()` partout, aucun `verify=False`. |
| HTML injecté ? | Non : `html.escape` systématique et `_lien_html` filtre les schémas (`veille.py:4055-4066`). |
| En-têtes mail injectés ? | Non : contrôle CRLF (`mail.py:65-67`), moteur idem (`veille.py:4469-4471`). |
| Entrées non validées ? | **Oui, trois familles** : (1) environnement enfant hérité (M-1) ; (2) périmètre validé par une fonction qui n'est pas celle du moteur (M-11) ; (3) XML systemd/Planificateur non échappé (B-3, B-4). |
| Secrets exposés au repos ? | Partiellement : `config.json` et `journal.log` en 0644 sur Linux (B-12), clés héritées en clair dans `config.json` (signalé mais conservé). |
| Secrets exposés à l'exécution ? | Oui, par environnement (`EMAIL_PASSWORD`, `WEBHOOKS`, clés), documenté comme risque accepté (`AUDIT.md`, finding 9). |
| Chaîne de publication vérifiable ? | Non : archives non signées, digest lu dans la même API, actions épinglées par SHA (bien) mais jeton d'écriture sur tous les jobs. |

---

## 5. Performance

| Réf | Constat | Gain attendu |
|---|---|---|
| P-1 | `secret-tool` et `schtasks`/`powershell`/`systemctl` sans `timeout`, dont deux sur le fil Tk (M-2, M-12) | Supprime des gels d'interface de 1 s à l'infini |
| P-2 | Aucune échéance globale dans le moteur (M-4) | Run borné, plus de chevauchement |
| P-3 | Aucune borne mémoire sur les réponses (M-5) | Évite OOM sur flux hostile |
| P-4 | `record_source_results` : 2 requêtes SQL par source + `next()` linéaire, jusqu'à 3 fois par run (`veille.py:1900-1934`) | ~250 requêtes à ~120, un `executemany` |
| P-5 | Rendu : 6 tris complets par rendu, deux rendus, boucle de réduction qui refait tout (`veille.py:4079-4082`, `:4955-4967`) | Un tri en amont, un seul rendu de mesure |
| P-6 | `domaines_contactes()` relit 254 Ko à chaque page de consentement (`app.py:54-65`, `:374`) | Négligeable mais gratuit à corriger |
| P-7 | `_ouvrir_journal` lit 2 Mo pour 800 lignes (`app.py:1322`) | Lecture bornée |
| P-8 | Bandeau redessiné (74 rectangles) à chaque `<Configure>` (`app.py:1012-1041`) | 3 ms mesurés par l'auteur : acceptable, à ne pas « optimiser » sans mesure |

Points sains : sortie du moteur lue dans un fil et bornée à 200 lignes, `stream=True` sur la sonde réseau, SHA-256 de 248 Ko une fois par processus, i18n en cache, pas de rechargement de configuration à chaque accès.

---

## 6. Code mort

Vérifié par recherche exhaustive (aucune référence hors définition, ou référence uniquement dans les tests).

| Élément | Emplacement | Preuve |
|---|---|---|
| `secrets.effacer()` | `src/secdailybrief/secrets.py:74-75` | Aucun appelant ; l'effacement passe par `unlink` dans `app.py:1557`. |
| `logging_setup.ligne_horodatee`, `_NIVEAU`, `_maintenant` | `logging_setup.py:20`, `:66-83` | Utilisés uniquement par `tests/test_core.py:101,107` ; jamais en production. |
| `runner._niveau`, branche finale | `runner.py:250-258` | Dans `_drainer`, la tête a déjà été testée : `_NIVEAU.get(...)` renvoie toujours `INFO`. Seul `_TRACEBACK` sert. |
| `lock.NOM_PAR_DEFAUT` | `lock.py:15` | Aucun consommateur ; la valeur est dupliquée dans `plateforme/windows.py:26` et `linux.py:109`. |
| `plateforme.nom` / `impl.NOM` | `plateforme/__init__.py:21` | Aucun consommateur. |
| `brouillon["perimetre_restaure"]` | `app.py:241` | Écrit, jamais lu, et filtré par `config.enregistrer`. |
| Paramètres `variable`, `active` de `_aide_canal` | `app.py:789-803` | Jamais utilisés dans le corps. |
| `variable` de `_choisir_langue`, `hauteur` fixe de `_entete` | `app.py:344`, `:357`, `:323` | Jamais lus / jamais variables. |
| Branche « section inconnue » de `valider_perimetre` | `config.py:210-213` | Inatteignable : `charger_perimetre` filtre déjà (`config.py:249`). |
| `veille._entry_text`, `translate_german`, `_country_links_html` | `veille.py:1025`, `:1438`, `:3918` | Aucun appelant. |
| `SOURCE_WEIGHTS["CERT-FR avis"]` | `veille.py:1701` | Aucune source de ce nom (elle s'appelle `CERT-FR`, `:1483`). |
| `WEBHOOKS_BRUT` | `veille.py:5027` | Affecté, jamais relu. |
| Branche `if not IGNORE_SEEN and link in seen` | `veille.py:2619`, `:3283` | Inatteignable avec la valeur par défaut `True` (`:134`). |
| `verifier_moteur` du diagnostic | `doctor.py:35-51` | Duplique `engine.verifier()` avec un comportement divergent (peut lever). |
| Vérification redondante de `CHAMPS` | `tools/verifier_revue.py:96-97` | `problemes()` a déjà retourné si un champ manque. |
| `chmod(0o600)` après `os.replace` | `secrets.py:52-55` | Inutile (le provisoire est déjà 0600), et suit un lien symbolique. |
| Deux `FUSEAU_PAR_DEFAUT` | `config.py:26`, `fuseau.py:21` | Risque de divergence. |
| `range(1, 6)` en dur | `app.py:1529` | Duplique `logging_setup.SAUVEGARDES`. |
| `build/uninstall.sh` `$CONFIG` | `build/uninstall.sh:8` | Dossier jamais créé par l'application. |

Non mort malgré les apparences (vérifié) : `_country_links_text`, `_format_epss`, `prune_orphan_sources`, `SSVC_MAX_CVE`, `_SITE_ALIASES`, `Resultat.code` (donnée de résultat lue par les tests).

---

## 7. Tests

- **278 tests passent, 7 ignorés** en 36 s : la base est réelle, pas décorative.
- **Un test de sécurité ne peut pas échouer** : `tests/test_core.py:282-293` (injection d'en-tête SMTP) avale `Exception` et reste vert même si le garde `\r\n` disparaît, puisque la connexion SMTP échouerait de toute façon. Correctif : monkeypatcher `mail._ouvrir` et n'accepter que `ValueError`.
- **Aucun test n'exécute `build.ps1`, `build.sh`, `etiqueter.py`, `fetch_engine.py` ou `audit_sortie.py`** : tous les défauts de version, de glibc et de README (M-13) échappent à la suite.
- **Couverture UI fragile** : un `TclError` sur la fixture fait sauter 61 tests d'un coup (`test_app_smoke.py:31-32`) ; aucun job n'échoue sur les skips.
- **Isolation** : `tests/conftest.py` impose `SECDailyBrief_DATA` et neutralise le planificateur, ce qui est la bonne pratique. Mais la variable est recopiée en dur (`:14`) au lieu d'utiliser `paths.VARIABLE_DONNEES`.
- **Un test vérifie le harnais, pas le produit** (`test_schedule.py:160-168`).
- **Le cas d'erreur « consentement » n'est jamais testé de bout en bout** : les tests injectent `brouillon["consentement"]`, ce qui masque C-1.

---

## 8. Documentation contre code

État au 30 novembre. Depuis : D-1 (124 → 129) est corrigé en 1.7.13 ; D-2, D-3, D-4 et D-7 sont corrigés en 1.7.14 ; D-5 est traité par une reformulation du README ; D-6 (tirets cadratins) et D-9 (chiffres d'`AUDIT.md`) restent à faire.

| Affirmation | Réalité |
|---|---|
| « 124 feeds » / « 124 sources » (`README.md:9,26`) | **126** sources dans le moteur épinglé (119 flux + 7 collecteurs) ; 129 après le re-pin annoncé. |
| Diagnostic : « ten checks … plus an eleventh on Linux » (`build/README.txt:99-101`) | **11 sur Windows, 12 sur Linux** ; « Cles d'API » manque à la liste. |
| « Two workflows » (`README.md:161`) | **Trois** : `tests`, `release`, `codeql`. |
| « CI pins `LANG=C.UTF-8` » (`docs/RELEASE.md:132`) | Aucun workflow ne pose `LANG` ni `LC_ALL` ; le handover a été réécrit depuis 1.8.28, la référence de ligne ne s'applique plus. |
| Les notes de version viennent de `CHANGELOG.md` (`README.md:137-139`) | `gh release create --generate-notes` (`release.yml:190`) : notes générées par GitHub. |
| « No em dash in prose » (`README.md:187`) | Le sujet du mail de test en contient un (`mail.py:12`), et les docs en comptent une dizaine. |
| `tools/audit_sortie.py` dans le README | Un **TAB** remplace le `t` (`README.md:192`) : `ools/audit_sortie.py`. |
| « Trois déclarations de version comparées » (`README.md:132-133`) | Seulement par `build.ps1` ; `build.sh` n'en lit qu'une. |
| Désinstalleur Windows | Ignore `SECDailyBrief_DATA` et le mode portable. |
| `AUDIT.md` (chiffres, 66 fichiers, 160 tests) | Périmé : 85 fichiers, 284 fonctions de test, et deux documents s'intitulent « second audit ». |

---

## 9. Ce qui est sain et ne doit pas être « corrigé »

1. **Aucun secret dans le dépôt ni dans l'historique**, et webhooks/clés dans le magasin chiffré, jamais dans `config.json` (hors compatibilité signalée).
2. **Échappement HTML complet** et liste blanche de schémas dans `_lien_html` : aucun point d'injection trouvé dans le rendu, y compris dans les attributs.
3. **Écritures atomiques** pour la configuration, le secret et l'historique (temporaire + `fsync` + `os.replace`), avec nettoyage sur échec.
4. **Verrou d'instance système** (`flock`, mutex nommé), libéré à la mort du processus, et verrou d'instance Linux déjà durci (`O_NOFOLLOW`, propriétaire vérifié) hors repli.
5. **Aucune exécution de commande dans le moteur**, `subprocess` toujours en liste d'arguments dans l'application.
6. **Isolation par source** dans le moteur (`collect_source`), timeouts unitaires partout, reprises bornées, `Retry-After` ignoré pour ne pas bloquer une heure.
7. **Vérification SHA-256 du moteur avant exécution**, pas seulement dans le diagnostic (`runner.py:300-303`).
8. **i18n structurellement sain** : 9 langues × 117 clés, aucune manquante, aucun placeholder incohérent (vérifié par script).
9. **Secrets masqués dans tous les champs** (`show="•"`), aucun secret journalisé, aucun secret en ligne de commande.
10. **Documentation honnête sur ses limites** (`PROTECTION.md`, `RELEASE.md`) : la porte protège de l'erreur, pas de l'auteur.
11. **CodeQL, Dependabot et actions épinglées par SHA** : la base est bonne, il manque la signature.

---

## 10. Améliorations proposées, avec l'argumentation

Classées par rapport (impact / effort). Chaque lot est indépendant et peut faire l'objet d'une PR.

### Lot 0 : bloquants, avant toute publication (une demi-journée)

| # | Changement | Pourquoi |
|---|---|---|
| 0.1 | Corriger C-1 (consentement) et ajouter un test de bout en bout qui coche la case sans toucher à `brouillon` | L'application est inutilisable sur une installation neuve ; les tests actuels masquent le défaut par construction. |
| 0.2 | Faire que l'aperçu contourne le garde « déjà envoyé » (H-1) et écrire un test avec `meta == today` | Bouton visible, résultat invisible : la pire classe de défaut pour un outil de veille. |
| 0.3 | Sonder le verrou avant « Supprimer toutes mes données » (H-3) | La promesse « on refuse d'effacer sous un moteur vivant » n'est pas tenue pour un run planifié. |
| 0.4 | Repli de verrou Linux déterministe et privé (H-4) | Le correctif C6 a introduit une régression : l'exclusion mutuelle disparaît dans le seul cas où elle devait être renforcée. |
| 0.5 | Désinstalleurs : lire `SECDailyBrief_DATA`, le mode portable, `XDG_CONFIG_HOME` (M-14) | Sinon « désinstaller » laisse les secrets et les données, ce qui est un problème de vie privée. |
| 0.6 | Environnement enfant par liste blanche (M-1) | Empêche `FORCE_VEILLE`/`PREVIEW`/`SSL_CERT_FILE` hérités de changer un run ou l'ancre TLS. |

### Lot 1 : sécurité et intégrité (deux à trois jours)

| # | Changement | Pourquoi |
|---|---|---|
| 1.1 | `mkstemp` + `O_EXCL`/`O_NOFOLLOW` + verrou pour `secret.dpapi` et `config.json` (M-3) | Le blob unique porte tous les secrets ; une course ou un lien symbolique les perd ou les détourne. |
| 1.2 | `mkdir(0700)` pour le dossier de données, `config.json` et journal en 0600 (B-12) | Sur Linux multi-utilisateurs, la configuration et les clés héritées sont lisibles par les autres comptes. |
| 1.3 | Journaliser le repli en clair et vérifier `secret-tool clear` ; `timeout=5` (M-2) | Deux promesses écrites dans le code ne sont pas tenues, et un trousseau verrouillé peut figer le démarrage. |
| 1.4 | Bornes mémoire et échéance globale dans le moteur (M-4, M-5) | Un flux hostile ou un gzip piégé tue l'application ; un run lent chevauche le suivant. |
| 1.5 | Conversions défensives des champs JSON (M-6) | Une seule valeur sale supprime une source entière, silencieusement. |
| 1.6 | Ajouter les 6 poids manquants (M-7) et un test de complétude | Six CERT nationaux sont sous-notés de 3 points depuis leur ajout. |
| 1.7 | Signature des tags et attestation des archives ; `contents: read` par défaut, `write` sur `publier` ; `--require-hashes` | Le SHA256 publié ne protège pas d'une substitution, et les jobs de build n'ont pas besoin d'un jeton d'écriture. |
| 1.8 | `SECURITY.md` | Produit de sécurité sans canal de signalement privé. |

### Lot 2 : fiabilité et juste représentation (deux jours)

| # | Changement | Pourquoi |
|---|---|---|
| 2.1 | Journal par processus ou pas de handler dans `--moteur` (M-8), après confirmation sur binaire figé | À partir de 2 Mo, la sortie du moteur disparaît des journaux de run. |
| 2.2 | Verrou par mode et verrou pris par l'enfant (M-9) | Évite deux moteurs concurrents et une alerte perdue sans trace. |
| 2.3 | Fenêtre de reprise sous Linux (`Restart=on-failure`) (M-10) | Le rapport du jour est perdu au moindre hoquet réseau, seulement sur Linux. |
| 2.4 | `relu_le` = heure réelle de la relecture (`--relu-le`), ou renommer le champ et corriger la doc (M-13) | Un contrôle tautologique donne une fausse assurance ; la doc doit dire ce qui est mesuré. |
| 2.5 | `build.sh` : trois versions comparées, relecture du README, plafond glibc par défaut ; comparaison HEAD/tag dans les deux scripts | Les garde-fous existent d'un côté seulement, alors que la CI construit les deux. |
| 2.6 | `supprimer()` vérifie son code de retour ; `prochaine_execution()` hors fil UI avec `timeout` ; `0` → `None` (M-12) | Décocher les alertes doit les arrêter ; le panneau ne doit pas geler une seconde à chaque page. |

### Lot 3 : qualité et cohérence (un à deux jours)

| # | Changement | Pourquoi |
|---|---|---|
| 3.1 | Corriger les messages et clés i18n (B-16, B-17) et persister langue/taille (M-11) | Des réglages qui ne survivent pas au redémarrage sont vécus comme des bugs. |
| 3.2 | Aligner `valider_perimetre` sur le moteur, ou valider avec `veille.valider_configuration` (M-11) | Aujourd'hui l'application peut dire « sain » un fichier que le moteur refuse, et proposer de « restaurer » un fichier valide. |
| 3.3 | Supprimer le code mort (section 6) et factoriser les constantes dupliquées | Réduit la surface de divergence ; `FUSEAU_PAR_DEFAUT` et `NOM_PAR_DEFAUT` existent en double. |
| 3.4 | Corriger la documentation (section 8), y compris le TAB du README | Le premier chiffre lu (124) est faux, et la commande du README ne se copie pas. |
| 3.5 | Ajouter au CI : `ruff`, typage (`mypy`/`pyright`), couverture, et échec si des tests sont ignorés | La suite est bonne mais rien n'empêche sa dérive ; `ruff` est déjà propre sur `F,E9,B`. |
| 3.6 | Test qui exécute réellement `build.sh`/`build.ps1` sur un arbre temporaire | Les garde-fous de version ne sont couverts par aucun test, et c'est précisément là que les défauts se sont logés. |

### Ce que je ne changerais pas

- **La séparation `config.json` / `perimetre.json`** : le moteur refuse les sections inconnues, c'est une qualité.
- **Le passage des secrets par l'environnement** : à remplacer par un tube ou un fichier 0600 si le moteur accepte un chemin, mais c'est un changement des deux dépôts ; le risque est faible (même compte) et documenté.
- **Le rendu HTML maison** : correctement échappé, testé, et sans dépendance ; le remplacer n'apporterait rien.
- **Le verrou par mutex/flock** : bon mécanisme ; seuls le repli Linux et le périmètre (un verrou pour deux modes) sont à corriger.
- **Le garde « un rapport par jour »** : bonne idée, à condition que l'aperçu le contourne explicitement.

---

## Annexe A : reproduction du défaut critique

Script (`D:\Deepseek Workspace 1\audit\repro_consent.py`), exécuté avec le Python 3.12 du projet, dossier de données temporaire :

```python
application = appmod.Application(racine, base)
application.page_consentement()
application.consentement.set(True)            # l'utilisateur coche la case
application._maj_bouton_consentement()
# ... pages courriel et planification ...
application._terminer()
```

Sortie :

```
bouton consentement actif : True
brouillon['consentement'] apres la case cochee : False
page_consentement rappelee par Terminer : ['consentement']
config.json ecrit : False
```

## Annexe B : commandes de vérification

```powershell
# Suite de tests : 278 passed, 7 skipped sur 1.7.12 ; 314 passed, 17 skipped sur 1.7.14
D:\Deepseek Workspace 1\audit\venv\Scripts\python.exe -m pytest -q

# Lint revendiqué par le projet
python -m ruff check --select F,E9,B src tools tests      # All checks passed

# Sécurité statique
python -m bandit -q -r src tools -ll

# Secrets dans l'historique (265 commits)
git grep -I -n -E "ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}" $(git rev-list --all)
```

## Annexe C : chiffres

| | |
|---|---|
| Fichiers suivis | 85 (état 1.7.12) |
| Commits | 265 (état 1.7.12) |
| Lignes `src/` | 4 719 (état 1.7.12) |
| Moteur vendoré | 1.7.12 : 5 332 lignes, 254 617 octets (`ee244ff`) ; 1.7.14 : 255 985 octets (`3b9c2d9`) |
| Sources (moteur épinglé) | 1.7.12 : 126 (119 flux + 7 collecteurs) ; 1.7.13 et après : 129 (122 flux + 7) |
| Langues | 9, 117 clés chacune |
| Tests | 1.7.12 : 284 fonctions, 278 passés, 7 ignorés ; 1.7.14 : 314 passés, 17 ignorés |
| Version | audit : 1.7.12 ; état courant : 1.7.14, `main` au-delà du tag |

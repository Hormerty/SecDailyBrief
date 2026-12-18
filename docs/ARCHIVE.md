# Archive locale datée et vue tendances

Les sept derniers rapports envoyés restent dans `archive/`, dans le dossier de données. Deux
boutons du panneau les rendent utiles : **Archive** et **Tendances**.

## Ce que l'archive contient

```
D:\SecDailyBrief-data\
└── archive\
    ├── index.json            petit index des jours (date + compteurs)
    ├── index.html            page d'accueil : sélecteur de date, liste par mois
    ├── 2026-12-18.json       la source de vérité du jour
    ├── 2026-12-18.html       le rapport envoyé, précédé de sa bannière d'archive
    └── 2026-12-18.txt        le texte du rapport envoyé
```

Le **JSON daté est la source de vérité** : il porte le HTML et le texte du rapport envoyé.
Les pages datées, le texte et la page d'accueil sont des rendus de ce JSON. `archive.reconstruire()`
les refait au chargement en relisant et validant les données — sans relancer le moteur, sans
réseau, sans serveur. C'est l'équivalent local de `--archive-only` du dépôt
[deekgrs/security-briefing-bot](https://github.com/deekgrs/security-briefing-bot).

## Naviguer

- **Archive** (`Application._ouvrir_archive`) reconstruit la vue puis ouvre `archive/index.html`
  dans le navigateur. La page d'accueil contient un sélecteur `input type="date"` dont la
  valeur est vérifiée contre la liste des dates archivées, et une liste par mois qui
  fonctionne sans JavaScript (`<details>`).
- Chaque page datée porte une **bannière** : rappel de la date, lien vers toutes les archives,
  jour précédent / suivant quand ils existent, et lien vers `../rapport.html` (dernier rapport
  envoyé) quand ce fichier est là. Le reste est le HTML du rapport, inchangé.
- Toutes les URL sont relatives à des dates validées `AAAA-MM-JJ` : aucun chemin n'est lu dans
  un fichier de données.

## Rétention, revalidation, effacement

- **Sept dates** au plus (les plus récentes). Les `.json`, `.html` et `.txt` des dates qui
  sortent sont supprimés par `archive.enregistrer()`.
- Au chargement, une entrée dont la date n'est pas réelle, dont le JSON manque ou est abîmé,
  ou dont la page est vide est ignorée : l'archive continue avec les jours valides.
  Le JSON daté est plafonné à 4 000 000 octets de HTML et 2 000 000 de texte (mesuré le
  18 décembre 2026 : 228 921 et 130 255 octets).
- **Effacer toutes les données locales** retire le dossier `archive/` avec le reste
  (`_effacer_fichiers`).

## Quand un jour est archivé

Après un run réussi du rapport quotidien (`mode == "run"`, édition par défaut seulement),
`runner.executer` lit le marqueur `derniere_veille.json` écrit par le moteur (sa `date`) et
recopie `rapport.html` / `rapport.txt` dans l'archive. Un aperçu n'est jamais archivé. Une
édition nommée garde son propre dossier d'état (`etats-editions/NOM/`) et n'entre pas dans
cette archive. Un jour déjà archivé est réécrit sans bruit. Une panne d'archive est
journalisée mais ne change pas le résultat du run : le rapport est déjà parti.

`archive.archiver_depuis_rapport(dossier, source)` fait ce geste seul : sans marqueur ou sans
rapport, elle rend `None` et ne crée rien.

## Vue tendances

Le bouton **Tendances** (`Application._ouvrir_tendances`, module `tendances.py`) dessine avec
Tk, localement :

- le **volume par jour** des sept jours complets précédant aujourd'hui (barres bleues, part
  des critiques en rouge), dates et nombres lisibles ;
- la **part critique** de la fenêtre (`part_rouges`), les compteurs et la médiane du moteur ;
- les **sources les plus prolifiques** et les **sources des alertes critiques** (trois barres
  chacune), à partir de `top` et `cruciales`.

Les chiffres ne sont pas redéfinis dans l'application : `weekly_stats`, `trend_line` et
`sources_line` du moteur épinglé restent la seule définition de la tendance. La série
quotidienne lit `stats.db` (`articles.vu_le`, `articles.score`) sur la même fenêtre
`[aujourd'hui - 7 jours, aujourd'hui)` et avec le même `CRITICAL_THRESHOLD` que
`weekly_stats`. Sans base ou sans deux jours d'historique, la vue dit qu'elle n'a pas encore
de statistiques.

## Limites

- L'archive ne couvre pas les éditions nommées ni les aperçus.
- La vue tendances est un rendu : elle ne modifie aucune donnée.
- Les pages vivent dans le dossier de données : les ouvrir avec un navigateur qui interdit
  JavaScript laisse le sélecteur inerte, mais la liste par mois et ses liens restent utilisables.

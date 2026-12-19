# Editions : plusieurs vues, une seule mécanique

Une **édition** est un profil nommé qui réutilise le même moteur vérifié, la même liste de
sources et le même chemin de rendu. Elle ne contient aucun secret et ne duplique ni collecteur
ni modèle de rapport. Sans option, le comportement historique reste inchangé.

## Déclarer les profils

Créer `editions.json` dans le dossier de données de l'application : `%APPDATA%\SecDailyBrief`
sous Windows, `~/.local/share/SecDailyBrief` sous Linux, ou le dossier `data\` d'une
installation portable. Il contient un objet dont chaque clé est le nom d'une édition.

| Champ | Obligatoire | Effet |
|---|---|---|
| nom de la clé | oui | identifiant de l'édition : minuscules ASCII, chiffres, `-` et `_`, 32 caractères au plus |
| `titre` | non | libellé du sujet et du PDF, et nom affiché dans le bandeau de l'aperçu ; par défaut le nom de la clé |
| `destinataire` | non | adresse e-mail ASCII qui remplace `recipient_email` pour cette édition |
| `fenetre_heures` | non | entier de 1 à 168 remplaçant `window_hours` |
| `format` | non | `texte`, `html`, `pdf` et/ou `jpg`, ou une liste de ces formats, remplaçant `format_rapport` |
| `perimetre` | non | périmètre propre à l'édition : `countries`, `stack` et/ou `targets`, avec les mêmes règles que `perimetre.json` |

Un profil vide, un champ inconnu, une valeur mal typée ou un nom qui contient un chemin sont
refusés avant toute collecte. `titre` non renseigné prend le nom de la clé. Quand
`perimetre` est présent, il **remplace** le fichier global pour cette édition ; quand il est
absent, le fichier global est utilisé. Les sections omises dans ce périmètre propre retombent
sur les valeurs par défaut du moteur, pas sur celles du fichier global.

Exemple :

```json
{
  "direction": {
    "titre": "Direction — synthèse",
    "destinataire": "direction@example.org",
    "fenetre_heures": 72,
    "format": ["html", "pdf"],
    "perimetre": {
      "targets": ["Microsoft 365", "SAP"]
    }
  },
  "veille": {
    "titre": "Veille générale",
    "destinataire": "veille@example.org"
  }
}
```

Ces adresses sont des exemples ; choisir les siennes. Un mot de passe SMTP, un webhook ou un
jeton d'API n'a rien à faire dans ce fichier : un champ inconnu le fait refuser.

## Utiliser une édition

```powershell
python -m secdailybrief --preview --edition direction
python -m secdailybrief --run --edition direction
```

Dans l'exécutable figé, remplacer `python -m secdailybrief` par `SecDailyBrief.exe`.
`--edition` n'est accepté qu'avec `--run` ou `--preview`, jamais avec `--alerte` ni pour
ouvrir l'interface.

- L'aperçu d'une édition s'écrit à la racine des données sous `preview-direction.html` et
  `preview-direction.txt`. Le fichier HTML porte le bandeau « LOCAL PREVIEW — NOTHING SENT »,
  le titre de l'édition et le format d'envoi prévu.
- Un envoi nommé possède son propre dossier `etats-editions/<nom>/` : mémoire `seen.json`,
  statistiques, caches, marqueur du jour et copies `rapport.html`/`rapport.txt`. Le marqueur
  « rapport déjà envoyé aujourd'hui » du rapport par défaut n'empêche donc pas une seconde
  édition de partir. Chaque édition collecte néanmoins les sources pour elle-même.
- Le titre choisi préfixe le sujet et le titre du PDF. Le HTML envoyé par courriel garde le
  rendu du moteur ; seul l'aperçu local reçoit la vue compacte de l'application.

Les formats se combinent : `["texte", "html", "pdf", "jpg"]` envoie les deux corps alternatifs,
le PDF et les pages JPG. Un JPG est une image sans liens cliquables : le format HTML cliquable
est donc ajouté automatiquement dès que `jpg` est choisi. Les anciennes valeurs seules restent
lues : `"texte"` valait texte + HTML et `"pdf"` le PDF seul.

Pour une exécution récurrente, créer une tâche système qui appelle directement le programme
avec `--run --edition direction --planifie`. L'écran de planification de l'application ne crée
et ne met à jour que les deux tâches par défaut ; il ne faut pas éditer une tâche existante à
la main pour la transformer en édition.

## Limites de cette première version

Le moteur épinglé décide de ses rubriques et publie en anglais. Un profil peut donc borner sa
fenêtre, son périmètre, sa présentation et son destinataire, mais pas retirer arbitrairement
une rubrique ni traduire le rapport. Ces choix demanderaient une évolution du moteur, pas un
second pipeline dans l'application.

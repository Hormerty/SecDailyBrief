# Examens GitHub — classification consolidée (18 décembre 2026)

Fiche canonique des dépôts examinés le 18 décembre 2026. Les notes de travail détaillées restent
dans `.tmp/` (brouillon, jetable) ; c'est ce document versionné qui fait foi. Les douze dépôts
et sources ont été lus en local (clone sous `.tmp/`), aucune modification ni publication n'a
été faite sur ces dépôts.

## Classification

| Dépôt | Verdict | Éléments retenus |
|---|---|---|
| [swoodsec/SwoodDailyBriefingStaticSite](https://github.com/swoodsec/SwoodDailyBriefingStaticSite) | Aucun intérêt comme code | Exemple de carte « Why it matters » uniquement |
| [sfc-gh-jasvestis/sec_daily_brief](https://github.com/sfc-gh-jasvestis/sec_daily_brief) | Bonne idée, autrement | Archive locale datée ; texte d'impact déterministe en second |
| [chagnti/daily-brief-app](https://github.com/chagnti/daily-brief-app) | Copie ancienne, verdict faible | Confirme qu'un digest déterministe sans modèle est possible |
| [deekgrs/security-briefing-bot](https://github.com/deekgrs/security-briefing-bot) | Meilleure référence IA contrôlée, mais non adoptée | Architecture d'archive reconstruite hors ligne ; contrôles CVE et champs fermés |
| [aktezed/wazuh-daily-brief](https://github.com/aktezed/wazuh-daily-brief) | Intérêt seulement pour un futur volet SOC | Présentation par actif ; pipeline dangereux sur de vraies données |
| [digitaloconnor/security-awareness-briefing](https://github.com/digitaloconnor/security-awareness-briefing) | Un seul point retenu | Escalade en DM si Slack renvoie `ok:false` (pattern d'alerte d'échec) ; le reste écarté |
| [sarthaksha9709/DarkBrief](https://github.com/sarthaksha9709/DarkBrief) | Aucun intérêt — coquille vide | — (aucun code : README seul, 2 commits) |
| [joemurillo-ai/azure-ai-security-briefing-agent](https://github.com/joemurillo-ai/azure-ai-security-briefing-agent) | Aucun intérêt — stub non implémenté | — (script qui écrit un Markdown fixe ; intégrations Azure « planned ») |
| [Continuum-AI-Corp/Orca-AI-Incident-Archive](https://github.com/Continuum-AI-Corp/Orca-AI-Incident-Archive) | **Source retenue en principe, intégration progressive** — archive d'incidents IA vérifiée par sources | Source d'incidents et vulnérabilités IA : d'abord le rapport seulement ; alertes éventuellement après observation. Filtre A/B, non contesté, IA confirmée, `kind` incident ou vulnérabilité ; attribution CC BY 4.0 ; version, commit et provenance visibles |
| [responsible-ai-collaborative/aiid](https://github.com/responsible-ai-collaborative/aiid) | Non retenu comme source automatique | Aucun collecteur : plateforme lourde, données MongoDB et API avec compte/jeton ; consultation manuelle ponctuelle seulement |
| [webpro255/awesome-ai-agent-attacks](https://github.com/webpro255/awesome-ai-agent-attacks) | Recoupement manuel seulement, pas une source | Contrôle humain d'une fiche ou d'un oubli éventuel ; pas de parsing Markdown automatisé |
| [mitre-atlas/atlas-data](https://github.com/mitre-atlas/atlas-data) | Taxonomie retenue pour plus tard | Référence de classification IA épinglée (version 2026.11, Apache 2.0), sans collecte quotidienne |

## Réserves levées

- **`sec_daily_brief` : 59 commits, pas 1.** Le premier clone était superficiel (`--depth 1`,
  `.git/shallow`). Après `git fetch --unshallow`, `git rev-list --count HEAD` donne 59, et
  l'API GitHub concorde (`Link: ...page=59`). Dernier commit `b22622b`, 2026-03-24 ; premier
  commit 2025-10-01. Le verdict ne change pas : la profondeur de l'historique n'était pas
  l'argument.
- **Comptes des autres dépôts, vérifiés après dé-shallow** :
  - Swood : 1 commit (confirmé après `--unshallow`) ;
  - chagnti : 52 commits, copie en retard de 2 commits de `anushav3/daily-brief-app` (54) ;
  - deekgrs : 86 commits ;
  - wazuh : 6 commits ;
  - digitaloconnor : 2 commits (clone complet, non superficiel) ;
  - DarkBrief : 2 commits (clone complet, non superficiel) ;
  - azure-ai-security-briefing-agent : 15 commits (clone complet, non superficiel).
- **Sortie de `.tmp`** : la classification ci-dessus est dans ce document du dépôt ; `.tmp/`
  n'est plus que brouillon et ne fait pas foi.

## Décisions

- Ordre retenu : **archive locale datée d'abord**, vue graphique des tendances ensuite.
- Architecture d'archive retenue (référence deekgrs) : JSON par jour comme source de vérité,
  pages HTML reconstruites hors ligne depuis ces JSON, Markdown par date, page d'accueil et
  sélecteur ; revalidation au chargement ; pas de serveur ni d'appel au modèle.
- Si un enrichissement par modèle est ajouté un jour : validation stricte des CVE contre le
  texte source et champs fermés (allow-lists). Pas le pipeline Gemini, pas de conseils générés
  non vérifiés.
- Repris aussi de deekgrs (bonne idée, autrement) : structure index + pages datées + données
  datées, revalidation/reconstruction depuis les données, filtres à compteurs si la vue est
  HTML. Écartés pour ce lot : validation LLM, « Also covered », glossaire par public,
  non-écrasement du run vide (déjà acquis).
- `digitaloconnor/security-awareness-briefing` : seul point retenu, l'escalade d'un échec de
  livraison (DM si Slack renvoie `ok:false`) ; les autres pistes (volet sensibilisation, format
  5 histoires + 3 conseils, boutons Slack) sont écartées. Chez nous, l'alerte non livrée n'est
  déjà pas mémorisée. Rien n'est ajouté au lot de 12h05.
- `sarthaksha9709/DarkBrief` : aucun élément retenu (coquille vide : README seul, aucun code ;
  l'installation cite un dépôt GrooveXlabs inexistant et un `.env.example` absent).
- `joemurillo-ai/azure-ai-security-briefing-agent` : aucun élément retenu (stub documentaire :
  `--input` ignoré, Markdown fixe ; intégrations Defender/Sentinel/Entra « planned »).

## Sources IA — décisions approuvées le 18 décembre 2026

Après l'analyse planifiée de 12h10, l'utilisateur a donné son accord à la recommandation
priorisée. Ces décisions sont donc retenues, sans être encore implémentées :

- **Orca AI Incident Archive** : retenu comme future source d'incidents et vulnérabilités IA,
  d'abord dans le **rapport quotidien seulement**. Pas d'alerte, pas de conversion de sa
  gravité éditoriale en score de notre moteur, pas de Gemini. Après une période d'observation,
  les alertes pourront être envisagées pour les nouveautés A/B, non contestées, IA confirmée,
  Critical/High. Le snapshot lu doit être vérifié et sa version, son commit et son empreinte
  enregistrés. Filtres pressentis pour le rapport : `kind` incident ou vulnérabilité,
  `confidence` A/B, `disputed: false`, `ai_involvement: confirmed`.
- **awesome-ai-agent-attacks** : uniquement un outil de recoupement manuel, pas un flux.
- **MITRE ATLAS** : taxonomie à réutiliser plus tard pour la sécurité de l'IA, sans collecte
  quotidienne ; OWASP LLM Top 10 reste un complément éventuel.
- **AIID** : pas de collecteur automatique ; l'API demande un compte et le périmètre est plus
  large.
- **Sans clé Gemini** : aucune des deux fonctions retenues — archive locale datée et vue
  graphique des tendances — n'utilise de modèle. Pas de Gemini, pas de LLM local, pas
  d'embeddings pour ce lot.

Le snapshot Orca vérifié pendant l'analyse était la version de données `2026-12-16`
(497 fiches, commit `ccbf1c4d3d445823d338096668b1007dbe6b7eb4`) ; ces chiffres évoluent avec
le dépôt et ne sont pas un engagement de version future.

## Méthode (leçon)

- Un clone `--depth 1` fausse `git rev-list --count` : vérifier
  `git rev-parse --is-shallow-repository`, dé-shallower avant de compter, ou recouper avec
  l'API GitHub (`Link ... rel="last"`). Ne jamais annoncer un nombre de commits lu sur un
  clone superficiel.
- Une synthèse d'examen va dans le dépôt (`SecDailyBrief/docs/`), pas seulement dans `.tmp` ;
  un tableau consolidé vaut mieux que des fiches éparses.

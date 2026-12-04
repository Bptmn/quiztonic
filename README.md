# QuizTonic

QuizTonic est une API Python qui génère des quiz à choix multiples vérifiés à partir d'un document (PDF, texte ou Markdown).

Chaque question cite le passage du document qui la justifie. Un second modèle, d'une autre famille, revérifie les réponses avant livraison.
Quand ce vérifieur ne peut pas trancher sur une mauvaise réponse, un troisième modèle, qui ne connaît pas la bonne réponse, s'assure qu'aucune autre option n'est défendable ([DESIGN](DESIGN.md) §9.3).
Le rapport de génération indique le coût réel, la couverture et les éventuels avertissements.

- [PRD](PRD.md) : le produit (quoi et pourquoi)
- [DESIGN](DESIGN.md) : l'architecture (comment)
- Documentation interactive de l'API : `/docs` (schéma brut : `/openapi.json`) une fois le serveur lancé

## Prérequis

- Docker (ou Python 3.14 et [uv](https://docs.astral.sh/uv/) pour lancer sans conteneur)
- Une clé OpenRouter : `OPENROUTER_API_KEY` est **obligatoire**. Créez-la sur [openrouter.ai](https://openrouter.ai/keys) et fixez-lui une limite de crédit.

## Démarrage rapide

1. **Générer une clé client** (celle que vos intégrateurs enverront dans `Authorization: Bearer …`) :

   ```bash
   uv run quiztonic hash-key
   ```

   La commande affiche la clé (à transmettre au client, elle n'est montrée qu'une fois) et son empreinte SHA-256.
   Ne mettez dans la configuration **que l'empreinte**, jamais la clé.

2. **Configurer** : copiez `.env.example` vers `.env`, puis renseignez au minimum :

   ```dotenv
   OPENROUTER_API_KEY=sk-or-...
   QUIZTONIC_API_KEY_HASHES=<empreinte-1>,<empreinte-2>
   ```

   Les autres variables (modèles, échéance, plafonds, CORS, LangSmith) sont décrites dans `.env.example` et dans DESIGN §13.

3. **Lancer** :

   ```bash
   docker compose up -d --build
   curl http://localhost:8000/v1/ready   # {"status":"ready"} une fois le catalogue OpenRouter validé
   ```

   Sans Docker : `make run` (ou `uv run --env-file .env uvicorn quiztonic.api.app:create_app --factory`).
   Pour essayer la page de démo avec une clé jetable, sans toucher à `.env` : `make demo` (voir « Interface de test »).
   Les variables `QUIZTONIC_*` et `OPENROUTER_API_KEY` sont lues dans `.env` par l'application elle-même, mais le SDK LangSmith ne lit que les vraies variables d'environnement :
   hors Docker, chargez `.env` avec `uv run --env-file .env …` (ce que font `make run` et les cibles payantes `make quality-*` quand `.env` existe), sinon les `LANGSMITH_*` sont ignorées.
   Avec Docker, `compose.yaml` charge déjà `.env`.

4. **Générer un quiz** (remplacez `$KEY` par la clé client) :

   ```bash
   # Depuis du Markdown ou du texte
   curl -X POST http://localhost:8000/v1/quizzes \
     -H "Authorization: Bearer $KEY" -H "Content-Type: application/json" \
     -d '{"source": {"type": "markdown", "text": "# Photosynthèse\n..."},
          "options": {"count": 5, "difficulty": {"easy": 2, "medium": 2, "hard": 1}}}'

   # Depuis un PDF
   curl -X POST http://localhost:8000/v1/quizzes/from-file \
     -H "Authorization: Bearer $KEY" \
     -F "file=@cours.pdf;type=application/pdf" \
     -F 'options={"count": 5, "focus": {"pages": {"from": 1, "to": 3}}}'
   ```

   La réponse contient `quiz` et `report`. L'en-tête `X-Trace-ID` (repris dans `report.trace_id`) identifie la trace LangSmith ; il figure aussi sur les réponses d'erreur dès que la génération a commencé.
   Les erreurs suivent la RFC 9457 (`application/problem+json`) avec un champ `code` stable (DESIGN §12.4). Un champ inconnu dans la requête est refusé (422 `validation_error`), un corps qui n'est pas du JSON aussi (400 `invalid_request`).

La génération est synchrone : une requête peut durer plusieurs dizaines de secondes (échéance serveur : 120 s par défaut).

## Interface de test

Une page minimale est servie par l'API elle-même sur `/demo` (la racine `/` y redirige).

### En une commande

```bash
make demo
```

`make demo` lance `./start_demo.sh`, qui :

1. vérifie que `uv` est installé, que `.env` existe (sans en lire le contenu) et que le port est libre. Si le port est pris, le script dit qui l'occupe, par exemple le conteneur `docker compose`, et propose de l'arrêter ou de changer de port ;
2. génère une **clé client éphémère** avec `quiztonic hash-key --plain`. Seule son empreinte est transmise au serveur, par variable d'environnement : elle remplace pour ce serveur les empreintes de `.env`, qui n'est jamais modifié ;
3. lance uvicorn sur `127.0.0.1`, avec rechargement à chaque modification de `src/`. Le serveur reçoit `.env` par `uv run --env-file`, donc les `LANGSMITH_*` sont prises en compte ;
4. attend `/v1/ready`, puis vérifie gratuitement que la clé est acceptée : une requête vide est refusée en 422, sans appel de modèle ;
5. affiche l'adresse de la page et la clé, qu'il copie aussi dans le presse-papiers (`pbcopy` sur macOS), puis ouvre la page dans le navigateur ;
6. affiche les journaux du serveur en direct, en lignes lisibles et colorées ;
7. au **Ctrl+C**, arrête uvicorn et tous ses processus, puis libère le port. La clé éphémère cesse alors de fonctionner.

Options : `make demo PORT=8001` (ou `./start_demo.sh --port 8001`) pour un autre port, `ARGS=--no-open` (ou `--no-open`) pour ne pas ouvrir le navigateur. La variable `READY_TIMEOUT` règle le délai d'attente du serveur (60 s par défaut) et `NO_COLOR=1` retire les couleurs.

### À la main

Lancez le serveur (`make run` ou `docker compose up`), puis ouvrez <http://localhost:8000/demo>. Il vous faut alors une clé client dont l'empreinte figure dans `QUIZTONIC_API_KEY_HASHES` (étape 1 du démarrage rapide).

### Utiliser la page

1. Collez la **clé client** : celle qu'affiche `make demo`, ou la vôtre.
2. Choisissez un fichier : un **PDF** (ses pages scannées ou sans texte sont lues par OCR, 30 au plus), ou un fichier **Markdown** (`.md`) ou **texte** (`.txt`), que la page lit et envoie en JSON à `POST /v1/quizzes`. Vous pouvez aussi coller un texte ou du Markdown (500 caractères minimum).
3. Réglez le nombre de questions, la part de questions à réponses multiples et la langue, puis cliquez sur **Générer le quiz**.

Le quiz s'affiche avec un résumé du rapport (questions livrées, coût réel, latence, couverture, avertissements avec les pages PDF concernées, trace). Pour chaque question, cochez vos réponses puis **Corriger** : la page montre les bonnes réponses, l'explication et les extraits cités avec leur page. La réponse brute de l'API reste consultable en JSON.

La page n'est qu'un client de l'API : elle appelle `POST /v1/quizzes` et `POST /v1/quizzes/from-file` avec votre clé, sans logique côté serveur. Elle ne charge aucune ressource externe et n'apparaît pas dans le contrat OpenAPI. Pour la désactiver (par exemple sur une instance publique) : `QUIZTONIC_DEMO_ENABLED=false`.

## État du MVP

Critères de sortie du MVP ([PRD](PRD.md) §10.2), vérifiés le 2026-11-27 sur la branche `feat/mvp` :

| Critère | État | Preuve |
|---|---|---|
| Quiz vérifié depuis un texte et depuis un PDF, dans Docker, avec `single` et `multiple` | ✅ | Image Docker lancée par `docker compose`. Markdown (`plate_tectonics.md`) : 200, 6/6 questions (3 `single`, 3 `multiple`), 65 s, 0,016 $ ; PDF (`photosynthese.pdf`) : 200, 5/5 (3 `single`, 2 `multiple`), 106 s, 0,017 $. Coût complet et citations présentes dans les deux cas. |
| 100 % de citations valides, aucune erreur 500 sur l'évaluation minimale | ✅ | Citations valides à 100 % et aucune erreur sur les 4 documents (`evals/results/2026-11-27_6e97ef0b.md`). |
| Coût réel et latence dans chaque rapport | ✅ | `report.cost` (total, par tâche, `complete`) et `report.latency_ms` dans chaque réponse et dans chaque rapport d'évaluation. |
| Une trace LangSmith par génération | ⏳ | Le traçage est branché (`trace_id` renvoyé, run racine `quiz_generation`) et un test hors ligne vérifie qu'une génération donne exactement une trace, régénérations, contrôle à l'aveugle et remplacements compris. Le contrôle en conditions réelles reste à faire : le quota gratuit de LangSmith a été épuisé le 2 décembre par les outils de mesure, qui ne tracent plus par défaut. |
| CI verte (lint, typage, tests, build Docker, scan de secrets) | ⏳ | Équivalent local : `ruff check`, `ruff format --check`, `mypy --strict`, 391 tests et `docker build` passent. CI sur GitHub : en attente du premier push. |
| Mesure de référence versionnée | ✅ | `evals/results/2026-11-27_30d59308.{json,md}` (référence) et `2026-11-27_6e97ef0b.{json,md}` (configuration finale). |

### Premières mesures (suite `mini`)

Ces premières mesures datent du MVP. La suite `mini` est retirée depuis le 2026-12-04 : ses documents sont dans le banc qualité (voir plus bas).

Suite `mini` : 4 documents originaux (2 FR, 2 EN ; texte, Markdown, 2 PDF), 36 questions demandées, une seule exécution par configuration (à cette taille, 2 à 3 questions d'écart sont du bruit).
Modèles : génération `anthropic/claude-haiku-5.5`, vérification `openai/gpt-6-luna`, juge `google/gemini-4-hydrogen`.

| Métrique | Référence `30d59308` | Finale `6e97ef0b` | Cible de réglage |
|---|---|---|---|
| Taux de livraison | 72,2 % (26/36) | **100 %** (36/36) | ≥ 90 % : atteinte |
| Rejet au premier passage | 56,2 % | 47,5 % | ≤ 35 % : **manquée** |
| Citations valides | 100 % | 100 % | 100 % : atteinte |
| Couverture@N (**borne basse** : calculée avec la première citation de chaque question, corrigée depuis) | 84,3 % | 72,5 % | — |
| Juge (non calibré) : fidélité / clé exacte | 100 % / 100 % | 100 % / 100 % | ≥ 95 % : atteinte |
| Juge (non calibré) : distracteurs plausibles | 84,6 % | 80,6 % | ≥ 85 % : **manquée** |
| Juge (non calibré) : justesse de difficulté | 88,5 % | 88,9 % | ≥ 75 % : atteinte |
| Latence p50 / p95 | 94 s / 114 s | 45 s / 84 s | p95 ≤ 90 s : atteinte sur cette mesure, pas de façon fiable |
| Coût par quiz (génération) | ≈ 0,028 $ | ≈ 0,025 $ | ≤ 0,10 $ : atteinte |

Les scores du juge sont **indicatifs** : aucune annotation humaine ne l'a encore calibré, et il ne constitue pas un critère de sortie.
Les deux cibles manquées (rejet au premier passage, plausibilité des distracteurs) sont documentées avec leurs causes probables et les leviers de l'itération 1 dans [`evals/results/TUNING.md`](evals/results/TUNING.md).
Un tour de réduction du coût, mesuré sur 3 runs par configuration (commande `quiztonic eval`, retirée depuis), est décrit dans [`evals/results/COST.md`](evals/results/COST.md). Il a montré qu'un run unique varie d'environ 10 points sur le rejet au premier passage (33,5 % en moyenne sur 3 runs de la configuration actuelle), et qu'aucun levier indépendant du modèle ne baissait le coût par question livrée (environ 0,003 $) au-delà de ce bruit.
Depuis le PRD 0.8, il n'y a plus de cible de coût chiffrée : la configuration par défaut est celle du meilleur rapport prix/qualité mesuré par le benchmark des modèles, avec la fidélité et la clé exacte comme limites dures.
Le journal de ce benchmark est [`evals/results/BENCHMARK.md`](evals/results/BENCHMARK.md). Il a été fait avec la commande `quiztonic benchmark`, retirée le 2026-12-04 avec les suites : on compare désormais des modèles en lançant le banc qualité une fois par configuration, puis `quiztonic quality compare`. `quiztonic replay-verifier` rejoue toujours des questions enregistrées à travers un autre vérifieur (crédits OpenRouter, rapports dans `evals/benchmark/`).
Résultat du 2026-12-02 : le vérifieur par défaut devient `openai/gpt-oss-120b`, avec `anthropic/claude-haiku-5.5` en génération. Le coût passe d'environ 0,0029 $ à 0,0019 $ par question livrée, sans baisse de qualité mesurée par le juge. Ce vérifieur est en revanche plus permissif au rejeu ; les réserves sont détaillées dans le journal.
La couverture des résultats versionnés est une borne basse : le calcul initial ne regardait que la première citation de chaque question, alors que le PRD compte toutes les citations. Il est corrigé dans le code, sans réexécution payante des mesures.

### Deux bancs de mesure

Depuis le 2026-12-04, deux outils mesurent QuizTonic, chacun nommé par ce qu'il teste :

| Banc | Ce qu'il mesure | Commandes | Coût |
|---|---|---|---|
| **Banc qualité** | Génère des quiz sur un jeu figé de documents et mesure leur qualité | `make quality-verify`, `make quality-estimate` ; `make quality-smoke`, `make quality-dev`, `make quality-test` ; `make quality-compare` (`quiztonic quality …`) | gratuit pour vérifier et comparer ; ≈ 0,08 $ (smoke) à ≈ 0,55 $ (dev) par mesure |
| **Banc lecture** | Lit des fichiers de tous formats, sans modèle, et vérifie que le texte extrait n'a pas changé | `make reading-fetch`, `make reading-check`, `make reading-bench-check` (`quiztonic reading check`) | gratuit, hors ligne |

Les anciens noms (`make bench-*`, `make corpus`, `make corpus-check`, `quiztonic bench`, `make eval`) marchent encore pendant une version, avec un avertissement. Les suites d'évaluation `mini`, `fiction` et `long` sont retirées : leurs documents font partie du banc qualité.

Le banc qualité est un **benchmark figé**, en service depuis le 2026-12-03 : [`evals/datasets/bench-v1/`](evals/datasets/bench-v1/README.md), 33 documents (75 % des questions en français, 2 à 86 pages), un jeu `dev` pour régler et un jeu `test` réservé aux jalons. Chaque fichier est épinglé par son empreinte, et une modification fait échouer les tests. `make quality-compare` dit si l'écart entre deux runs dépasse le bruit. L'approche est expliquée simplement dans [`docs/BENCHMARK.md`](docs/BENCHMARK.md). La méthode et ses sources sont dans [`docs/research/BENCHMARK_STRATEGY.md`](docs/research/BENCHMARK_STRATEGY.md), l'historique des runs dans `evals/results/bench-v1/HISTORY.md` et la première mesure dans [`evals/results/bench-v1/REFERENCE.md`](evals/results/bench-v1/REFERENCE.md).
Depuis le 2026-12-04, les mesures coûtent moins cher : `quiztonic quality run` n'appelle le juge qu'avec `--judge` (≈ 0,024 $ par question), et rejouent depuis un cache local (`.cache/quiztonic/`) les appels de modèle déjà payés, avec leur coût et leur durée d'origine. Les rapports gardent ainsi le coût réel du produit et donnent à côté la dépense effective du run ; `--no-cache` repaie chaque appel. Après un changement du seul vérifieur, une relance ne paie que la vérification ([DESIGN](DESIGN.md) C-30).

## Où vont vos données

QuizTonic ne stocke rien : ni le document, ni le quiz, ni les clés en clair. Le contenu du document transite néanmoins par des tiers :

- **OpenRouter**, qui le transmet aux fournisseurs des modèles configurés (génération, vérification, contrôle à l'aveugle, embeddings).
  QuizTonic envoie par défaut la politique `data_collection: deny` (les fournisseurs qui conservent ou entraînent sur les données sont exclus) ;
  `QUIZTONIC_OPENROUTER_ZDR=true` restreint en plus aux fournisseurs en rétention zéro (ZDR).
- **LangSmith**, uniquement si le traçage est actif (`LANGSMITH_TRACING=true`) : les prompts (extraits du document) et les réponses des modèles y sont enregistrés,
  avec une conservation de 14 jours sur l'offre gratuite, à raison d'une trace par quiz généré. Sans cette variable, aucun appel n'est fait vers LangSmith.
  Les commandes de mesure (`quiztonic quality`, rejeux) ne tracent jamais, même avec cette variable, sauf si on leur passe `--langsmith`.
  Les étapes d'ingestion et d'indexation n'y envoient qu'un résumé (type, tailles, empreinte), jamais le texte complet du document.
- Les logs de QuizTonic (JSON sur la sortie standard) ne contiennent ni texte de document ni clé.

### Configurer LangSmith

```dotenv
LANGSMITH_TRACING=true
LANGSMITH_API_KEY=lsv2_...
LANGSMITH_PROJECT=quiztonic
# Région UE uniquement ; laisser vide pour la région US par défaut (https://api.smith.langchain.com)
LANGSMITH_ENDPOINT=https://eu.api.smith.langchain.com
```

La clé doit appartenir à la région de `LANGSMITH_ENDPOINT` : une clé créée sur `eu.smith.langchain.com` est refusée (HTTP 401) par le point d'accès US, et inversement.
Hors Docker, ces variables ne sont prises en compte que si `.env` est chargé dans l'environnement (`uv run --env-file .env …`, `make run`, `make quality-*`).
`LANGSMITH_TRACING=true` trace l'API, une trace par quiz. Les commandes `quiztonic` qui appellent des modèles ne tracent que si on leur passe `--langsmith` (par exemple `make quality-smoke ARGS=--langsmith`) : une trace par document pour les runs du banc qualité, une par commande pour les rejeux.
Sans cette option, elles n'envoient rien, ce qui évite d'épuiser le quota gratuit (environ 5 000 traces par mois).

## Développement

```bash
uv sync
make lint typecheck test   # ruff, shellcheck, mypy --strict, pytest (aucun appel réseau)
```

Le contrat OpenAPI est figé dans `tests/api/openapi.snapshot.json` ; après un changement voulu :
`UPDATE_SNAPSHOT=1 uv run pytest tests/api/test_openapi_contract.py`.

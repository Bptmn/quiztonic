# QuizTonic

> *English: [README.md](README.md).* Vous voulez simplement essayer QuizTonic ? Suivez le [guide du testeur](docs/TESTER.md).

QuizTonic est une API Python qui génère des quiz à choix multiples vérifiés à partir d'un document (PDF, Word, PowerPoint, OpenDocument, livre EPUB, sous-titres de vidéo, image, texte, Markdown ou page web).

Chaque question cite le passage du document qui la justifie. Un second modèle, d'une autre famille, revérifie les réponses avant livraison.
Quand ce vérifieur ne peut pas trancher sur une mauvaise réponse, un troisième modèle, qui ne connaît pas la bonne réponse, s'assure qu'aucune autre option n'est défendable ([DESIGN](DESIGN.md) §9.3).
Le rapport de génération indique le coût réel, la couverture et les éventuels avertissements.

- [PRD](PRD.md) : le produit (quoi et pourquoi)
- [DESIGN](DESIGN.md) : l'architecture (comment)
- [docs/STATUS.md](docs/STATUS.md) : où en est le projet ; [docs/README.md](docs/README.md) : index de toute la documentation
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

   # Depuis une page web, par son adresse
   curl -X POST http://localhost:8000/v1/quizzes \
     -H "Authorization: Bearer $KEY" -H "Content-Type: application/json" \
     -d '{"source": {"type": "url", "url": "https://fr.wikipedia.org/wiki/Cycle_de_l%27eau"},
          "options": {"count": 5}}'

   # Depuis un fichier : PDF, Word (.docx), PowerPoint (.pptx), OpenDocument (.odt, .odp),
   # livre EPUB (.epub), sous-titres (.srt, .vtt), image (.png, .jpg, .webp),
   # Markdown (.md) ou texte (.txt)
   curl -X POST http://localhost:8000/v1/quizzes/from-file \
     -H "Authorization: Bearer $KEY" \
     -F "file=@cours.pdf;type=application/pdf" \
     -F 'options={"count": 5, "focus": {"pages": {"from": 1, "to": 3}}}'
   ```

   Le format du fichier est reconnu à son contenu, pas à son type déclaré. Un format reconnu mais pas encore lu (image GIF, TIFF, BMP ou HEIC, Excel, OpenDocument, RTF, HTML, sous-titres) reçoit une erreur 415 qui le nomme, dit quoi envoyer à la place et liste les formats acceptés. Une présentation est lue slide par slide, et les citations donnent le numéro de la slide ; une slide qui ne montre que des images est lue par OCR, comme une page PDF scannée. Une image PNG, JPEG ou WebP (photo de cours, capture d'écran, page scannée) est lue par OCR comme une page ; une photo HEIC d'iPhone est à envoyer en JPEG.

   Une page web est lue par le serveur lui-même : seul son texte principal est gardé (ni menu, ni bandeau, ni pied de page), et chaque citation donne l'adresse de la page. Seules les pages du web public sont lues, en HTML, 5 Mo et 10 secondes au plus ; une adresse qui mène à un PDF reçoit une erreur qui invite à l'envoyer en fichier. Une page construite par JavaScript dans le navigateur n'est pas lue : copiez son texte, ou imprimez-la en PDF. Un HTML collé dans le champ texte est converti de la même façon (avertissement `html_converted`).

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

Options : `make demo PORT=8001` (ou `./start_demo.sh --port 8001`) pour un autre port, `ARGS=--no-open` (ou `--no-open`) pour ne pas ouvrir le navigateur, `ARGS=--no-review` (ou `--no-review`) pour une page sans le mode relecture (voir plus bas). La variable `READY_TIMEOUT` règle le délai d'attente du serveur (60 s par défaut) et `NO_COLOR=1` retire les couleurs.

### À la main

Lancez le serveur (`make run` ou `docker compose up`), puis ouvrez <http://localhost:8000/demo>. Il vous faut alors une clé client dont l'empreinte figure dans `QUIZTONIC_API_KEY_HASHES` (étape 1 du démarrage rapide).

### Utiliser la page

1. Collez la **clé client** : celle qu'affiche `make demo`, ou la vôtre.
2. Choisissez un fichier : un **PDF** (ses pages scannées ou sans texte sont lues par OCR, 30 au plus), un document **Word** (`.docx`), une présentation **PowerPoint** (`.pptx`), un document ou une présentation **OpenDocument** (`.odt`, `.odp`), un livre **EPUB**, des **sous-titres** de vidéo (`.srt`, `.vtt` : les citations donnent l'instant de la vidéo), une **image** PNG, JPEG ou WebP (lue par OCR), ou un fichier **Markdown** (`.md`) ou **texte** (`.txt`). La page l'envoie tel quel à `POST /v1/quizzes/from-file`. Vous pouvez aussi coller un texte ou du Markdown (500 caractères minimum), ou donner l'adresse d'une page web (onglet « Page web »).
3. Réglez le nombre de questions, la part de questions à réponses multiples, la difficulté (mixte par défaut, ou toutes faciles, moyennes ou difficiles) et la langue, puis cliquez sur **Générer le quiz**.

Le quiz s'affiche avec un résumé du rapport (questions livrées, coût réel, latence, couverture, avertissements avec les pages PDF concernées, trace). Pour chaque question, cochez vos réponses puis **Corriger** : la page montre les bonnes réponses, l'explication et les extraits cités avec leur page. La réponse brute de l'API reste consultable en JSON.

La page n'est qu'un client de l'API : elle appelle `POST /v1/quizzes` et `POST /v1/quizzes/from-file` avec votre clé, sans logique côté serveur. Elle ne charge aucune ressource externe et n'apparaît pas dans le contrat OpenAPI. Pour la désactiver (par exemple sur une instance publique) : `QUIZTONIC_DEMO_ENABLED=false`.

### Mode relecture : juger les quiz de vos propres documents

`make demo` ouvre la page en **mode relecture**. Il sert à noter des quiz faits sur vos propres documents, pour que vos jugements ne se perdent pas dans une conversation. Il complète le banc qualité sans le remplacer : il trouve des défauts que le banc n'a pas, et il permet de comparer les étiquettes posées automatiquement par Claude (niveau, justesse) aux vôtres.

1. Générez un quiz comme d'habitude. Le niveau de chaque question reste caché jusqu'à la correction, pour ne pas influencer votre ressenti.
2. Essayez de répondre, puis cliquez sur **Corriger** (ou **Afficher toutes les réponses**). Sous chaque option apparaît votre verdict : vraie, fausse ou indéterminable. Il est pré-rempli avec la réponse annoncée par le quiz : cliquez seulement là où vous n'êtes pas d'accord. Une option modifiée est encadrée en pointillés.
3. Pour chaque question, indiquez la difficulté ressentie (facile, moyenne, difficile) et, d'un clic, ses défauts éventuels : porte sur le document lui-même, détail sans intérêt, ambiguë, plusieurs bonnes réponses, l'extrait ne prouve pas la réponse, mal formulée, mauvaise langue, trop facile à deviner sans le texte. Un commentaire est possible. « Ne pas compter cette question » l'exclut des statistiques.
4. En bas du quiz, cochez les défauts d'ensemble (questions répétitives, couverture incomplète, trop facile ou trop dur dans l'ensemble), ajoutez un commentaire si besoin, puis cliquez sur **Enregistrer la relecture**.

Une relecture de 10 questions demande une quinzaine de clics. Rien n'est enregistré avant le bouton ; d'ici là, un brouillon reste dans le navigateur et survit à un rechargement de la page (il faut alors rechoisir le fichier, que le navigateur ne garde pas).

**Où vont les données.** Chaque relecture devient un dossier dans `.reviews/` à la racine du dépôt principal (partagé par les worktrees) : le quiz complet avec son rapport (coût, modèles, temps, avertissements), les options demandées, vos verdicts, étiquettes et commentaires, le commit et les réglages du serveur, et une copie du document envoyé (ou du texte collé, ou l'adresse de la page web) avec son empreinte SHA-256. Ce dossier reste sur votre machine : git et Docker l'ignorent, il n'entre jamais dans le banc ni dans un rapport versionné, et les journaux du serveur ne contiennent ni le document, ni le nom du fichier, ni vos commentaires. Si le traçage LangSmith est actif, seuls des chiffres (part des réponses que vous confirmez, nombre de défauts, niveau ressenti) sont aussi recopiés sur la trace du quiz, jamais vos commentaires ni le document. Pour l'effacer, supprimez le dossier. Pour l'activer hors de `make demo`, ou le déplacer : `QUIZTONIC_DEMO__REVIEW_DIR=/chemin/du/dossier`.

**Analyse.** `uv run quiztonic reviews summary` résume toutes les relectures, gratuitement et hors connexion : accord entre vos verdicts et la réponse annoncée (par type de question et par niveau), niveau annoncé contre niveau ressenti, et nombre de chaque défaut. Le résultat s'affiche dans le terminal seulement ; `--comments` ajoute vos commentaires.

## État du projet

Le MVP est livré : ses critères de sortie ([PRD](PRD.md) §10.2) ont été vérifiés le 2026-11-27, et la CI (lint, typage, tests, scan de secrets, build Docker) tourne sur chaque pull request.
L'état à jour (versions du PRD et de DESIGN, modèles par défaut, mesures de référence, décisions en attente) est dans [`docs/STATUS.md`](docs/STATUS.md).
Le bilan du MVP et ses premières mesures sont archivés dans [`docs/MVP.md`](docs/MVP.md).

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

- **OpenRouter**, qui le transmet aux fournisseurs des modèles configurés (génération, vérification, contrôle à l'aveugle, embeddings, et OCR, qui reçoit l'image des pages PDF sans texte exploitable, des slides qui ne montrent que des images et des images envoyées).
  QuizTonic envoie par défaut la politique `data_collection: deny` (les fournisseurs qui conservent ou entraînent sur les données sont exclus) ;
  `QUIZTONIC_OPENROUTER_ZDR=true` restreint en plus aux fournisseurs en rétention zéro (ZDR).
- **LangSmith**, uniquement si le traçage est actif (`LANGSMITH_TRACING=true`) : une trace par quiz généré, conservée 14 jours sur l'offre gratuite. Sans cette variable, aucun appel n'est fait vers LangSmith.
  Par défaut, le texte y est masqué (`QUIZTONIC_TRACE_CONTENT=masked`) : la trace garde les étapes, les modèles, les verdicts, les codes de refus, les tokens et les coûts, mais chaque texte qui peut venir du document (prompts, extraits, questions, justifications) est remplacé par sa longueur.
  `QUIZTONIC_TRACE_CONTENT=full` envoie les prompts et les réponses des modèles en entier, pour déboguer sur vos propres documents.
  Les commandes de mesure (`quiztonic quality`, rejeux) ne tracent jamais, même avec cette variable, sauf si on leur passe `--langsmith`.
  Les étapes d'ingestion et d'indexation n'y envoient qu'un résumé (type, tailles, empreinte), jamais le texte complet du document.
- **Le site d'une page web** dont vous donnez l'adresse : le serveur QuizTonic la télécharge lui-même, en une requête, sans cookie ni identifiant. Les logs et les traces ne gardent que le nom du site, jamais le reste de l'adresse.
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
make install               # dépendances, puis hooks pre-commit (ruff, gitleaks)
make lint typecheck test   # ruff, shellcheck, mypy --strict, pytest (aucun appel réseau)
```

Le contrat OpenAPI est figé dans `tests/api/openapi.snapshot.json` ; après un changement voulu :
`UPDATE_SNAPSHOT=1 uv run pytest tests/api/test_openapi_contract.py`.

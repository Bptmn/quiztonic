# QuizTonic

QuizTonic est une API Python qui génère des quiz à choix multiples vérifiés à partir d'un document (PDF, texte ou Markdown).

Chaque question cite le passage du document qui la justifie. Un second modèle, d'une autre famille, revérifie les réponses avant livraison.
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

   Sans Docker : `make run` (ou `uv run uvicorn quiztonic.api.app:create_app --factory`).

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

   La réponse contient `quiz` et `report`. L'en-tête `X-Trace-ID` (repris dans `report.trace_id`) identifie la trace LangSmith.
   Les erreurs suivent la RFC 9457 (`application/problem+json`) avec un champ `code` stable (DESIGN §12.4).

La génération est synchrone : une requête peut durer plusieurs dizaines de secondes (échéance serveur : 120 s par défaut).

## Où vont vos données

QuizTonic ne stocke rien : ni le document, ni le quiz, ni les clés en clair. Le contenu du document transite néanmoins par des tiers :

- **OpenRouter**, qui le transmet aux fournisseurs des modèles configurés (génération, vérification, embeddings).
  QuizTonic envoie par défaut la politique `data_collection: deny` (les fournisseurs qui conservent ou entraînent sur les données sont exclus) ;
  `QUIZTONIC_OPENROUTER_ZDR=true` restreint en plus aux fournisseurs en rétention zéro (ZDR).
- **LangSmith**, uniquement si le traçage est actif (`LANGSMITH_TRACING=true`) : les prompts (extraits du document) et les réponses des modèles y sont enregistrés,
  avec une conservation de 14 jours sur l'offre gratuite. Sans cette variable, aucun appel n'est fait vers LangSmith.
- Les logs de QuizTonic (JSON sur la sortie standard) ne contiennent ni texte de document ni clé.

## Développement

```bash
uv sync
make lint typecheck test   # ruff, mypy --strict, pytest (aucun appel réseau)
```

Le contrat OpenAPI est figé dans `tests/api/openapi.snapshot.json` ; après un changement voulu :
`UPDATE_SNAPSHOT=1 uv run pytest tests/api/test_openapi_contract.py`.

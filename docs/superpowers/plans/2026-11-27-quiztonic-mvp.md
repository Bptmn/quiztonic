# QuizTonic MVP — Plan d'implémentation

> **Archivé** : plan livré le 2026-11-27 ; ne pas réexécuter. L'état actuel est dans DESIGN.md et docs/status.md.

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal :** livrer le MVP de QuizTonic : une API synchrone qui transforme un texte, un Markdown ou un PDF à couche texte en QCM (`single` et `multiple`) couvrants, cités et vérifiés, avec rapport de coût réel, traces LangSmith et une évaluation minimale.

**Architecture :** cœur Python indépendant du transport (`QuizService`). Ingestion déterministe vers un `Document` à offsets exacts, index de passages en mémoire, plan de couverture déterministe par zones, puis graphe LangGraph (une branche par slot : générer → pré-contrôler → vérifier → régénérer, puis remplacer par vagues). Tous les modèles passent par OpenRouter ; l'API FastAPI n'est qu'un adaptateur.

**Tech Stack :** Python 3.14, uv, LangGraph 1.2, langchain-core 1.8, langchain-openrouter 0.3, langchain-text-splitters 1.2, FastAPI 0.165, Pydantic 2.14, pydantic-settings, pypdfium2, py3langid, httpx, structlog, Typer, LangSmith ; pytest, pytest-asyncio, respx, ruff, mypy, pre-commit, gitleaks.

**Spec :** [PRD.md](../../../PRD.md) (v0.3) et [DESIGN.md](../../../DESIGN.md) (v0.2). Le PRD dit quoi, le DESIGN dit comment ; ce plan découpe le DESIGN en tâches. En cas de doute, le DESIGN fait foi pour la forme, le PRD pour l'exigence.

## Global Constraints

- `requires-python = ">=3.14,<3.15"`. Image Docker `python:3.14-slim`.
- Dépendances (bornes) : `langgraph>=1.2.24,<2`, `langchain-core>=1.8.5,<2`, `langchain-openrouter>=0.3.0,<0.4`, `langchain-text-splitters>=1.2,<2`, `langsmith>=0.16,<1`, `fastapi>=0.165,<1`, `python-multipart>=0.0.34`, `uvicorn[standard]>=0.54`, `pydantic>=2.14,<3`, `pydantic-settings>=2.16,<3`, `pypdfium2>=5.15,<6`, `py3langid>=0.4,<0.5`, `httpx>=0.29,<1`, `numpy>=2`, `structlog>=26`, `typer>=0.29`, `pyyaml>=6`. Dév. : `pytest>=9.2`, `pytest-asyncio>=1.5`, `respx>=0.23`, `mypy>=2.4`, `ruff`, `pre-commit>=4.7`, `reportlab` (génération des PDF de test uniquement).
- **Aucune dépendance AGPL** (pas de PyMuPDF / pymupdf4llm).
- **Aucun appel réel à un modèle dans `pytest`.** Les seuls appels réels passent par `quiztonic eval` (tâche 12).
- Noms de variables d'environnement, codes d'erreur et valeurs par défaut : exactement ceux de DESIGN §12.4 et §13.
- Code, identifiants, commentaires et messages de commit en anglais ; documents (`README`, `docs/`) en français.
- `mypy --strict` et `ruff check` + `ruff format --check` passent à chaque commit. Layout `src/`.
- Commits au format Conventional Commits, terminés par la ligne `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.
- Aucun secret dans le dépôt : `.env` ignoré par git, `.env.example` sans valeur réelle.

## Workflow git

- Dépôt local initialisé avec `git init -b main`, remote `origin` = `https://github.com/Bptmn/quiztonic.git` (dépôt vide au départ).
- Premier commit sur `main` : `PRD.md`, `DESIGN.md` et ce plan (`docs: add PRD, design and MVP implementation plan`).
- L'implémentation se fait sur la branche `feat/mvp`, un commit par tâche (au minimum), puis une pull request vers `main` en fin de MVP, avec la CI verte.

## Review Focus

1. **Citations typographiques** : un PDF avec ligatures (`ﬁ`), apostrophes courbes ou retours à la ligne au milieu d'une phrase doit produire des citations retrouvées, pas des rejets `citation_not_found` en série → tests dans la tâche 4 (`normalize_text`) et la tâche 8 (`find_quote`).
2. **Document plus court que le quiz** : un texte de 2 passages pour 10 questions ne doit ni planter ni boucler ; on attend des questions dédoublonnées et, au besoin, une livraison partielle motivée → tests dans les tâches 7 et 10.
3. **Distributions incohérentes** : `{"easy": 3, "hard": 3}` pour `count: 10`, ou des proportions qui ne somment pas à 1, doivent donner une 422 lisible ; des proportions qui ne tombent pas juste doivent être arrondies par plus fort reste → tests dans la tâche 2.
4. **Erreurs OpenRouter** : clé invalide (401), crédit épuisé (402 / 403 « Key limit exceeded »), surcharge (429, 5xx) doivent finir en 503 explicite (`upstream_unavailable` ou `credit_limit_reached`), jamais en 500 → tests dans les tâches 9 et 11.
5. **Fichier qui n'est pas un PDF** : un DOCX renommé en `.pdf` ou un `Content-Type` mensonger doit donner 415, pas 422 ni 500 → test dans la tâche 11.

---

## Structure des fichiers

Voir DESIGN §2.1 pour l'arborescence complète. Responsabilités figées par ce plan :

| Fichier | Responsabilité |
|---|---|
| `src/quiztonic/config.py` | `Settings`, `ModelSettings`, `Limits`, `GenerationSettings` |
| `src/quiztonic/domain/*.py` | modèles Pydantic purs et erreurs métier |
| `src/quiztonic/ingestion/normalize.py` | `normalize_text`, `find_quote` |
| `src/quiztonic/ingestion/segment.py` | sections Markdown, passages à offsets |
| `src/quiztonic/ingestion/language.py` | `detect_language`, `detect_fr_en` |
| `src/quiztonic/ingestion/pdf.py` | extraction pypdfium2 page par page |
| `src/quiztonic/ingestion/sources.py` | `TextSource`, `PdfSource`, `ingest` |
| `src/quiztonic/llm/costs.py` | `CostTracker` (callback + puits de coût) |
| `src/quiztonic/retrieval/embeddings.py` | `OpenRouterEmbeddings` |
| `src/quiztonic/retrieval/index.py` | `PassageIndex` |
| `src/quiztonic/generation/planner.py` | zones, slots, remplacement, `coverage_at_n` |
| `src/quiztonic/generation/schemas.py` | schémas de sortie des modèles |
| `src/quiztonic/generation/checks.py` | pré-contrôles, résolution des citations |
| `src/quiztonic/generation/verifier.py` | preuves, appel du vérifieur, agrégation |
| `src/quiztonic/generation/generator.py` | appel du générateur |
| `src/quiztonic/llm/port.py`, `openrouter.py`, `catalog.py`, `prompts.py`, `prompts/*.md` | accès aux modèles |
| `src/quiztonic/generation/runtime.py` | `AttemptBudget`, `Deadline`, `ResultCollector`, `GenerationContext` |
| `src/quiztonic/generation/graph.py` | graphe parent et sous-graphe de slot |
| `src/quiztonic/generation/assemble.py` | quiz et rapport finaux |
| `src/quiztonic/service.py` | `QuizService` |
| `src/quiztonic/api/*.py` | FastAPI : app, routes, DTO, auth, problèmes, middleware |
| `src/quiztonic/observability/*.py` | logs structlog, métadonnées de trace |
| `src/quiztonic/cli.py` | `hash-key`, `eval` |
| `evals/*` | jeu `mini`, runner, métriques, juge |
| `tests/support/fakes.py` | `ScriptedStructuredModel`, `FakeEmbeddings` |

---

### Task 1 : Squelette du projet, configuration et `/v1/health`

**Files :**
- Create : `pyproject.toml`, `.python-version` (`3.14`), `.gitignore`, `.env.example`, `.dockerignore`, `LICENSE` (MIT, Baptiste Veyrard, 2026), `README.md` (titre + lien PRD/DESIGN), `Makefile`, `.pre-commit-config.yaml`, `.github/workflows/ci.yml`, `Dockerfile`, `compose.yaml`
- Create : `src/quiztonic/__init__.py` (`__version__ = "0.1.0"`), `src/quiztonic/config.py`, `src/quiztonic/observability/logging.py`, `src/quiztonic/api/app.py`, `src/quiztonic/api/routes.py`
- Test : `tests/unit/test_config.py`, `tests/api/test_health.py`, `tests/conftest.py`

**Interfaces :**
- Produces :
  - `class ModelSettings(BaseModel)`: `generation="anthropic/claude-haiku-5.5"`, `verification="openai/gpt-6-luna"`, `embeddings="openai/text-embedding-3-small"`, `judge="google/gemini-4-hydrogen"`.
  - `class Limits(BaseModel)`: `max_file_mb: int = 20`, `max_pages: int = 100`, `max_chars: int = 250_000`, `min_chars: int = 500`.
  - `class GenerationSettings(BaseModel)`: `deadline_s: float = 120`, `attempt_budget_factor: float = 2.0`, `max_regenerations: int = 2`, `max_concurrency: int = 8`, `min_attempt_s: float = 15`, `llm_timeout_s: float = 60`.
  - `class Settings(BaseSettings)` (préfixe `QUIZTONIC_`, délimiteur `__`, `env_file=".env"`) : `openrouter_api_key: SecretStr` (alias `OPENROUTER_API_KEY`), `api_key_hashes: list[str]` (variable `QUIZTONIC_API_KEY_HASHES`, séparée par des virgules), `models: ModelSettings`, `allow_same_family: bool = False`, `openrouter_data_collection: Literal["allow","deny"] = "deny"`, `openrouter_zdr: bool = False`, `generation: GenerationSettings`, `limits: Limits`, `cors_origins: list[str] = []` (virgules). Un `model_validator(mode="after")` refuse un générateur et un vérifieur de même famille (préfixe avant `/`) sauf si `allow_same_family` (PRD F-25 : le démarrage échoue, sans appel réseau).
  - `def configure_logging(level: str = "INFO") -> None` (structlog JSON sur stdout, `contextvars` fusionnés).
  - `def create_app(settings: Settings | None = None) -> FastAPI` ; route `GET /v1/health` → `{"status": "ok", "version": __version__}`.

- [ ] **Step 1 : Initialiser le projet uv**
  `uv init --package --name quiztonic --python 3.14`, puis ajouter les dépendances et dépendances de dév. des Global Constraints (`uv add …`, `uv add --dev …`). Configurer dans `pyproject.toml` : `[tool.ruff]` (`line-length = 100`, `target-version = "py314"`, règles `E,F,I,B,UP,SIM,RUF,ASYNC,S`, `S101` ignoré dans `tests/`), `[tool.mypy]` (`strict = true`, plugin `pydantic.mypy`), `[tool.pytest.ini_options]` (`asyncio_mode = "auto"`, `testpaths = ["tests"]`), script `quiztonic = "quiztonic.cli:app"`.

- [ ] **Step 2 : Écrire les tests qui échouent**

```python
# tests/unit/test_config.py
def test_api_key_hashes_and_cors_parse_comma_separated(monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or-test")
    monkeypatch.setenv("QUIZTONIC_API_KEY_HASHES", "aaa,bbb")
    monkeypatch.setenv("QUIZTONIC_CORS_ORIGINS", "https://a.example,https://b.example")
    s = Settings(_env_file=None)
    assert s.api_key_hashes == ["aaa", "bbb"]
    assert s.cors_origins == ["https://a.example", "https://b.example"]

def test_nested_model_override(monkeypatch):  # QUIZTONIC_MODELS__GENERATION
    ...
    assert s.models.generation == "mistralai/mistral-small-2603"
    assert s.models.verification == "openai/gpt-6-luna"

def test_missing_openrouter_key_fails(monkeypatch):
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    with pytest.raises(ValidationError): Settings(_env_file=None, api_key_hashes=["x"])

def test_same_family_generator_and_verifier_rejected(monkeypatch):
    # QUIZTONIC_MODELS__GENERATION=openai/gpt-6-luna avec le vérifieur par défaut openai/gpt-6-luna → ValidationError
    # même configuration avec QUIZTONIC_ALLOW_SAME_FAMILY=true → acceptée
    ...

# tests/api/test_health.py
async def test_health_returns_ok(client):
    r = await client.get("/v1/health")
    assert r.status_code == 200 and r.json() == {"status": "ok", "version": "0.1.0"}
```

`tests/conftest.py` fournit `settings` (valeurs de test, clé `sk-or-test`) et `client` (`httpx.AsyncClient(transport=ASGITransport(app=create_app(settings)), base_url="http://test")`).

- [ ] **Step 3 : Lancer** `uv run pytest -q` → échec (`ModuleNotFoundError` / imports).

- [ ] **Step 4 : Implémenter `config.py`, `observability/logging.py`, `api/app.py`, `api/routes.py`**
  Listes séparées par des virgules : annoter avec `NoDecode` et un `field_validator(mode="before")` qui découpe la chaîne. `create_app` appelle `configure_logging` et monte le routeur sous `/v1` ; CORS ajouté seulement si `cors_origins` n'est pas vide.

- [ ] **Step 5 : Lancer** `uv run pytest -q` → PASS.

- [ ] **Step 6 : Outillage de livraison**
  - `Makefile` : `install` (`uv sync`), `lint`, `format`, `typecheck`, `test`, `run` (`uv run uvicorn quiztonic.api.app:create_app --factory --reload`), `eval`.
  - `.pre-commit-config.yaml` : hooks `ruff` et `ruff-format` (astral-sh/ruff-pre-commit), `gitleaks` (gitleaks/gitleaks).
  - `.github/workflows/ci.yml` : sur `push` et `pull_request`. Job `check` : `astral-sh/setup-uv`, `uv sync --frozen`, `uv run ruff check .`, `uv run ruff format --check .`, `uv run mypy src`, `uv run pytest -q`. Job `secrets` : `gitleaks/gitleaks-action@v2` avec `fetch-depth: 0`. Job `docker` : `docker build .`.
  - `Dockerfile` multi-étapes : étape de build `python:3.14-slim` + `COPY --from=ghcr.io/astral-sh/uv:0.11 /uv /bin/`, `uv sync --frozen --no-dev --no-editable` ; étape finale `python:3.14-slim`, copie du `.venv`, utilisateur `app` non-root (uid 10001), `HEALTHCHECK` via `python -c` + `urllib` sur `http://127.0.0.1:8000/v1/health`, `CMD ["uvicorn","quiztonic.api.app:create_app","--factory","--host","0.0.0.0","--port","8000"]`.
  - `compose.yaml` : service `api`, `build: .`, `env_file: .env`, port `8000:8000`.
  - `.env.example` : toutes les variables de DESIGN §13, valeurs vides ou par défaut, commentaires en français.

- [ ] **Step 7 : Vérifier** `make lint typecheck test` → tout passe ; `docker build -t quiztonic:dev .` → succès.

- [ ] **Step 8 : Commit** — `chore: scaffold project with config, health endpoint, CI and Docker`

---

### Task 2 : Modèles du domaine et options de quiz

**Files :**
- Create : `src/quiztonic/domain/__init__.py`, `document.py`, `options.py`, `quiz.py`, `report.py`, `errors.py`
- Test : `tests/unit/test_options.py`, `tests/unit/test_document.py`

**Interfaces :**
- Produces (tous les modèles sont `frozen=True` sauf mention) :
  - `TextOrigin = Literal["text_layer", "ocr"]`, `Language = Literal["fr", "en", "other"]`, `Difficulty = Literal["easy","medium","hard"]`, `QuestionType = Literal["single","multiple"]`.
  - `Page(number: int, start: int, end: int, origin: TextOrigin)` ; `Section(id: str, title: str | None, level: int, start: int, end: int)` ; `Passage(id: str, start: int, end: int, page_start: int | None, page_end: int | None, section_id: str, origin: TextOrigin)` (identifiants `p-0001`, `s-001`).
  - `DocumentStats(pages: int, chars: int, skipped_pages: list[int])`.
  - `Document(text: str, source_type: Literal["text","markdown","pdf"], pages: list[Page], sections: list[Section], passages: list[Passage], language: Language, fingerprint: str, stats: DocumentStats)` avec `passage(passage_id) -> Passage`, `passage_text(passage_id) -> str`, `page_at(offset: int) -> int | None`.
  - `PageRange(from_: int = Field(alias="from", ge=1), to: int)` ; `Focus(pages: PageRange | None = None, sections: list[str] | None = None)` (exactement un des deux).
  - `QuizOptions(count: int = 10 (1–20), difficulty: dict[Difficulty, float] = {"easy": 0.3, "medium": 0.5, "hard": 0.2}, types: dict[QuestionType, float] = {"single": 1.0}, focus: Focus | None = None, language: Literal["fr","en"] | None = None, seed: int | None = None)` avec `difficulty_counts() -> dict[Difficulty, int]` et `type_counts() -> dict[QuestionType, int]`.
  - `def resolve_distribution(dist: Mapping[str, float], count: int) -> dict[str, int]`.
  - `Citation(passage_id, page: int | None, char_start, char_end, quote, origin: TextOrigin, supports_options: list[int])` ; `Question(id, type, difficulty, stem, options: list[str], correct_indices: list[int], explanation, citations: list[Citation])` ; `Quiz(language: Literal["fr","en"], questions: list[Question])`.
  - `TaskUsage(cost_usd: float, input_tokens: int, output_tokens: int, calls: int)` ; `CostBreakdown(total_usd: float, complete: bool, by_task: dict[str, TaskUsage])`.
  - `PartialReason = Literal["budget_exhausted", "deadline_exceeded"]`.
  - `GenerationReport` : champs de DESIGN §12.3 (`requested`, `delivered`, `by_type`, `by_difficulty`, `attempts`, `regenerations`, `replacements`, `rejections: dict[str, int]`, `coverage: float`, `cost: CostBreakdown`, `latency_ms: int`, `models: dict[str, str]`, `seed: int`, `partial_reason: PartialReason | None`, `warnings: list[str]`, `request_id: str`, `trace_id: str`). `QuizResult(quiz: Quiz, report: GenerationReport)`.
  - `class QuizTonicError(Exception)` avec `code: ClassVar[str]`, `status: ClassVar[int]`, `__init__(self, detail: str)`. Sous-classes, une par code de DESIGN §12.4 : `InvalidRequest`, `PayloadTooLarge`, `TooManyPages`, `DocumentTooLong`, `UnsupportedMediaType`, `DocumentTooShort`, `PdfNoTextLayer`, `PdfUnreadable`, `FocusEmpty`, `NoValidQuestion`, `UpstreamUnavailable`, `CreditLimitReached`.

- [ ] **Step 1 : Écrire les tests qui échouent**

```python
def test_counts_kept_when_they_sum_to_count():
    assert resolve_distribution({"easy": 3, "medium": 5, "hard": 2}, 10) == {"easy": 3, "medium": 5, "hard": 2}

def test_proportions_use_largest_remainder():
    assert resolve_distribution({"easy": 0.3, "medium": 0.5, "hard": 0.2}, 7) == {"easy": 2, "medium": 4, "hard": 1}
    assert sum(resolve_distribution({"single": 1/3, "multiple": 2/3}, 10).values()) == 10

@pytest.mark.parametrize("dist", [{"easy": 3, "hard": 3}, {"easy": 0.5, "hard": 0.3}, {"easy": -1, "hard": 11}])
def test_inconsistent_distribution_rejected(dist):
    with pytest.raises(ValueError): resolve_distribution(dist, 10)

def test_quiz_options_validates_distributions_against_count():
    with pytest.raises(ValidationError): QuizOptions(count=10, difficulty={"easy": 3, "hard": 3})

def test_focus_requires_exactly_one_criterion():
    with pytest.raises(ValidationError): Focus()
    with pytest.raises(ValidationError): Focus(pages={"from": 1, "to": 2}, sections=["A"])

def test_page_range_rejects_inverted_bounds(): ...  # {"from": 5, "to": 2} → ValidationError

def test_document_page_at_and_passage_text(): ...  # Document construit à la main : offset 0 → page 1, offset dans la page 2 → 2
```

- [ ] **Step 2 : Lancer** `uv run pytest tests/unit/test_options.py tests/unit/test_document.py -q` → FAIL.

- [ ] **Step 3 : Implémenter les modules du domaine.** Règle de `resolve_distribution` : valeurs négatives → erreur ; si toutes les valeurs sont entières et somment à `count` → telles quelles ; sinon, si la somme vaut 1 (±1e-6) → plus fort reste (tri des restes décroissants, ordre des clés pour départager) ; sinon → `ValueError`. Les clés absentes valent 0 dans le résultat. `QuizOptions` valide les deux distributions dans un `model_validator(mode="after")`.

- [ ] **Step 4 : Lancer** les mêmes tests → PASS ; `make typecheck` → PASS.

- [ ] **Step 5 : Commit** — `feat(domain): add document, options, quiz, report models and errors`

---

### Task 3 : Erreurs RFC 9457, authentification et `hash-key`

**Files :**
- Create : `src/quiztonic/api/problems.py`, `src/quiztonic/api/auth.py`, `src/quiztonic/api/middleware.py`, `src/quiztonic/cli.py`
- Modify : `src/quiztonic/api/app.py` (handlers, middleware)
- Test : `tests/api/test_problems.py`, `tests/unit/test_auth.py`

**Interfaces :**
- Consumes : `QuizTonicError` (tâche 2), `Settings` (tâche 1).
- Produces :
  - `def problem_response(status: int, code: str, detail: str, request_id: str, headers: dict[str, str] | None = None) -> JSONResponse` (`media_type="application/problem+json"`, corps `{type: "urn:quiztonic:problem:<code>", title, status, detail, instance: request_id, code}`).
  - Handlers enregistrés par `install_problem_handlers(app)` : `QuizTonicError` → son statut et son code ; `RequestValidationError` → 422 `validation_error` ; `HTTPException` 401 → `unauthorized` ; toute autre exception → 500 `internal_error` (journalisée, détail générique).
  - `def hash_api_key(key: str) -> str` (SHA-256 hexadécimal) ; `def generate_api_key() -> str` (`"qt_" + secrets.token_urlsafe(32)`) ; `def key_id(key_hash: str) -> str` (8 premiers caractères).
  - Dépendance FastAPI `require_api_key(credentials = Depends(HTTPBearer(auto_error=False)), settings = Depends(get_settings)) -> str` qui renvoie le `key_id` ou lève 401. Comparaison par `hmac.compare_digest` avec chaque empreinte.
  - `RequestContextMiddleware` : `request_id = "req_" + uuid4().hex[:16]`, stocké dans `request.state` et lié aux `contextvars` structlog ; en-tête de réponse `X-Request-ID` ; un log d'accès par requête (méthode, chemin, statut, durée).
  - CLI : `quiztonic hash-key` affiche la clé générée et son empreinte, avec une phrase expliquant de ne stocker que l'empreinte.

- [ ] **Step 1 : Écrire les tests qui échouent**

```python
async def test_domain_error_rendered_as_problem(client_with_failing_route):
    r = await client_with_failing_route.get("/boom")   # route de test qui lève PdfNoTextLayer("…")
    assert r.status_code == 422
    assert r.headers["content-type"].startswith("application/problem+json")
    body = r.json()
    assert body["code"] == "pdf_no_text_layer" and body["type"] == "urn:quiztonic:problem:pdf_no_text_layer"
    assert body["instance"] == r.headers["x-request-id"]

async def test_unhandled_exception_is_generic_500(): ...  # code "internal_error", aucun texte d'exception dans le corps

def test_hash_and_verify_roundtrip():
    key = generate_api_key(); h = hash_api_key(key)
    assert verify_api_key(key, [h]) == key_id(h)
    assert verify_api_key("wrong", [h]) is None

async def test_protected_route_requires_bearer(client): ...  # route de test protégée : sans en-tête → 401 problem "unauthorized" ; bonne clé → 200
```

- [ ] **Step 2 : Lancer** → FAIL.
- [ ] **Step 3 : Implémenter** les modules ; `verify_api_key(key: str, hashes: Sequence[str]) -> str | None` dans `auth.py`, utilisé par la dépendance.
- [ ] **Step 4 : Lancer** → PASS ; `uv run quiztonic hash-key` affiche une clé `qt_…` et une empreinte de 64 caractères hexadécimaux.
- [ ] **Step 5 : Commit** — `feat(api): add RFC 9457 problem responses, API key auth and request ids`

---

### Task 4 : Ingestion du texte et du Markdown

**Files :**
- Create : `src/quiztonic/ingestion/__init__.py`, `normalize.py`, `segment.py`, `language.py`, `sources.py`
- Test : `tests/unit/test_normalize.py`, `tests/unit/test_segment.py`, `tests/unit/test_language.py`, `tests/unit/test_ingest_text.py`

**Interfaces :**
- Consumes : modèles du domaine (tâche 2), `Limits` (tâche 1).
- Produces :
  - `def normalize_text(raw: str) -> str` (règles de DESIGN §4.3 : NFKC, `’ ‘` → `'`, `“ ”` → `"`, contrôles supprimés, espaces insécables → espace, recollage `mot-\nsuite` → `motsuite`, retour simple dans un paragraphe → espace, `\n{3,}` → `\n\n`, espaces multiples → un).
  - `def find_quote(haystack: str, quote: str) -> tuple[int, int] | None` : normalise `quote` avec `normalize_text`, découpe sur les blancs, cherche `\s+`.join(re.escape(token)) dans `haystack` ; renvoie les offsets de la première occurrence.
  - `CHUNK_SIZE = 1200`, `CHUNK_OVERLAP = 150`.
  - `def split_markdown_sections(text: str) -> list[Section]` (titres ATX hors blocs de code ; un éventuel préambule devient une section sans titre) ; `def single_section(text: str) -> list[Section]`.
  - `def build_passages(text: str, sections: Sequence[Section], pages: Sequence[Page]) -> list[Passage]` (un `RecursiveCharacterTextSplitter(chunk_size=CHUNK_SIZE, chunk_overlap=CHUNK_OVERLAP, add_start_index=True)` par section ; offsets absolus = début de section + `start_index` ; pages et origine déduites des offsets ; un passage ne franchit jamais une section).
  - `def detect_language(text: str) -> Language` (modèle py3langid complet `LanguageIdentifier.from_model_file(MODEL_FILE)` ; vote sur jusqu'à 5 fenêtres de 1 000 caractères régulièrement espacées ; `fr`/`en` sinon `other`).
  - `def detect_fr_en(text: str) -> Literal["fr", "en"]` (identifiant séparé avec `set_languages(["fr", "en"])`, pour les pré-contrôles des énoncés courts).
  - `TextSource(text: str, format: Literal["plain", "markdown"])`, `PdfSource(data: bytes, filename: str | None = None)`, `Source = TextSource | PdfSource`.
  - `def ingest(source: Source, limits: Limits) -> Document` (la branche PDF arrive à la tâche 5 ; ici elle lève `NotImplementedError`). Empreinte : SHA-256 des octets ou du texte brut.

- [ ] **Step 1 : Écrire les tests qui échouent**

```python
def test_normalize_ligatures_quotes_and_hyphenation():
    assert normalize_text("Le ﬁchier l’indique : exem-\nple\ncontinu.\n\n\n\nFin") == "Le fichier l'indique : exemple continu.\n\nFin"

def test_find_quote_tolerates_whitespace_and_typography():
    hay = normalize_text("La phase claire produit de l'ATP\net du NADPH.")
    assert find_quote(hay, "produit de l’ATP et du  NADPH") == (hay.index("produit"), hay.index("NADPH.") + len("NADPH"))
    assert find_quote(hay, "produit du glucose") is None

def test_markdown_sections_offsets(): ...  # "# A\ntexte\n## B\nplus" → 2 sections, text[s.start:s.end] commence par "# A" / "## B", niveaux 1 et 2 ; "# fake" dans un bloc ``` n'est pas un titre

def test_passages_cover_text_and_respect_sections():
    # texte Markdown de 3 sections de ~3000 caractères
    ps = build_passages(text, sections, pages=[])
    assert all(len(text[p.start:p.end]) <= CHUNK_SIZE for p in ps)
    assert {p.section_id for p in ps} == {s.id for s in sections}
    assert all(sec.start <= p.start < p.end <= sec.end for p in ps for sec in sections if sec.id == p.section_id)
    assert ps[0].id == "p-0001"

def test_detect_language():
    assert detect_language(FR_PARAGRAPH * 3) == "fr"
    assert detect_language(EN_PARAGRAPH * 3) == "en"
    assert detect_language(DE_PARAGRAPH * 3) == "other"
    assert detect_fr_en("Quels éléments sont produits pendant la phase claire ?") == "fr"

def test_ingest_text_limits():
    with pytest.raises(DocumentTooShort): ingest(TextSource(text="court", format="plain"), Limits())
    with pytest.raises(DocumentTooLong): ingest(TextSource(text="a " * 200_000, format="plain"), Limits())

def test_ingest_markdown_document(): ...  # source_type "markdown", language "fr", passages non vides, pages == [], stats.chars == len(doc.text)
```

- [ ] **Step 2 : Lancer** → FAIL.
- [ ] **Step 3 : Implémenter** les quatre modules. Le texte et le Markdown n'ont pas de pages (`pages=[]`, `page_start=None`).
- [ ] **Step 4 : Lancer** → PASS.
- [ ] **Step 5 : Commit** — `feat(ingestion): normalize, segment and detect language for text and markdown`

---

### Task 5 : Ingestion des PDF

**Files :**
- Create : `src/quiztonic/ingestion/pdf.py`, `tests/fixtures/make_pdfs.py`, fixtures générées `tests/fixtures/pdf/{text_3_pages,mixed,no_text,encrypted,corrupt}.pdf`, `tests/fixtures/pdf/LICENSE.md` (textes utilisés : domaine public)
- Modify : `src/quiztonic/ingestion/sources.py` (branche `PdfSource`)
- Test : `tests/unit/test_pdf.py`

**Interfaces :**
- Consumes : `normalize_text`, `build_passages`, `detect_language` (tâche 4).
- Produces :
  - `MIN_PAGE_CHARS = 50`.
  - `def extract_pdf_pages(data: bytes, limits: Limits) -> list[str | None]` : texte brut par page, `None` pour une page sans texte exploitable (< 50 caractères non blancs). Lève `UnsupportedMediaType` si les octets ne commencent pas par `%PDF-`, `PayloadTooLarge` au-delà de `max_file_mb`, `PdfUnreadable` sur `pdfium.PdfiumError` (chiffré, corrompu), `TooManyPages` au-delà de `max_pages`. Ferme document et pages (`close()`).
  - `ingest(PdfSource, limits)` : normalise chaque page, concatène avec `\n\n`, construit `pages` (origine `text_layer`), une section unique, les passages ; `PdfNoTextLayer` si toutes les pages valent `None` ; `stats.skipped_pages` = numéros des pages `None`.

- [ ] **Step 1 : Générer les fixtures**
  `tests/fixtures/make_pdfs.py` utilise reportlab : `text_3_pages.pdf` (3 pages de texte en français, avec une ligature et une coupure de mot), `mixed.pdf` (page 2 sans texte : seulement un rectangle), `no_text.pdf` (2 pages de formes), `encrypted.pdf` (`canvas.Canvas(…, encrypt="secret")`), `corrupt.pdf` (les 300 premiers octets de `text_3_pages.pdf`). Lancer `uv run python tests/fixtures/make_pdfs.py` et versionner les PDF.

- [ ] **Step 2 : Écrire les tests qui échouent**

```python
def test_text_pdf_has_pages_and_offsets():
    doc = ingest(PdfSource(data=read("text_3_pages.pdf")), Limits())
    assert [p.number for p in doc.pages] == [1, 2, 3]
    assert doc.page_at(doc.pages[1].start) == 2
    assert all(p.page_start is not None for p in doc.passages)
    assert "fichier" in doc.text   # ligature normalisée

def test_mixed_pdf_skips_empty_page():
    doc = ingest(PdfSource(data=read("mixed.pdf")), Limits())
    assert doc.stats.skipped_pages == [2]

@pytest.mark.parametrize("name,exc", [("no_text.pdf", PdfNoTextLayer), ("encrypted.pdf", PdfUnreadable), ("corrupt.pdf", PdfUnreadable)])
def test_pdf_errors(name, exc): ...

def test_non_pdf_bytes_rejected():
    with pytest.raises(UnsupportedMediaType): ingest(PdfSource(data=b"PK\x03\x04docx..."), Limits())

def test_page_limit():
    with pytest.raises(TooManyPages): ingest(PdfSource(data=read("text_3_pages.pdf")), Limits(max_pages=2))
```

- [ ] **Step 3 : Lancer** → FAIL. **Step 4 : Implémenter** `pdf.py` et la branche PDF de `ingest`. **Step 5 : Lancer** → PASS.
- [ ] **Step 6 : Commit** — `feat(ingestion): extract PDF text per page with pypdfium2`

---

### Task 6 : Suivi des coûts, embeddings OpenRouter et index de passages

**Files :**
- Create : `src/quiztonic/llm/__init__.py`, `src/quiztonic/llm/costs.py`, `src/quiztonic/retrieval/__init__.py`, `embeddings.py`, `index.py`, `tests/support/__init__.py`, `tests/support/fakes.py`
- Test : `tests/unit/test_costs.py`, `tests/unit/test_embeddings.py`, `tests/unit/test_index.py`

**Interfaces :**
- Consumes : `Document` (tâche 2), `CostBreakdown`, `TaskUsage`.
- Produces :
  - `class CostTracker(AsyncCallbackHandler)` : `on_chat_model_start(serialized, messages, *, run_id, tags=None, **kw)` mémorise `run_id → task` à partir du tag `task:<nom>` ; `on_llm_end(response, *, run_id, **kw)` lit `generation.message.response_metadata.get("cost")` et `usage_metadata` du premier `ChatGeneration`, puis appelle `record`. `def record(self, task: str, cost_usd: float | None, input_tokens: int, output_tokens: int, *, estimated: bool = False) -> None` (un coût `None` met `complete=False` et compte l'appel) ; `def breakdown(self) -> CostBreakdown`.
  - `class OpenRouterEmbeddings(Embeddings)` : `__init__(self, *, model: str, api_key: SecretStr, client: httpx.AsyncClient, cost_tracker: CostTracker | None, provider: dict[str, Any], batch_size: int = 128, price_per_token: float | None = None)`. `async def aembed_documents(texts: list[str]) -> list[list[float]]` (POST `https://openrouter.ai/api/v1/embeddings`, `{"model", "input": [...], "provider"}`, lots de `batch_size`, ordre par `index`) ; `async def aembed_query(text) -> list[float]` ; `embed_documents` et `embed_query` (synchrones) lèvent `NotImplementedError("async only")`. Coût : `usage.cost` si présent, sinon `prompt_tokens × price_per_token` avec `estimated=True`, sinon `None`. Erreurs HTTP → `UpstreamUnavailable` (401, 429, 5xx, transport) ou `CreditLimitReached` (402, 403). Le tracker est injecté par requête via `with_tracker(tracker) -> OpenRouterEmbeddings` (copie légère).
  - `class PassageIndex` : `@classmethod async def build(cls, document: Document, embeddings: Embeddings) -> PassageIndex` ; `async def embed(self, text: str) -> list[float]` ; `def vector(self, passage_id: str) -> list[float]` ; `def centroid(self, passage_ids: Sequence[str]) -> list[float]` ; `def search(self, vector: Sequence[float], k: int, *, allowed: set[str] | None = None, exclude: set[str] | None = None) -> list[tuple[str, float]]` (au-dessus de `InMemoryVectorStore.similarity_search_with_score_by_vector` avec `filter`).
  - `tests/support/fakes.py` : `FakeEmbeddings(Embeddings)` déterministe (sac de mots haché sur 64 dimensions, normalisé), async uniquement.

- [ ] **Step 1 : Écrire les tests qui échouent**

```python
async def test_cost_tracker_aggregates_by_task():
    t = CostTracker()
    t.record("generation", 0.002, 1000, 200); t.record("generation", 0.001, 500, 100); t.record("verification", None, 800, 90)
    b = t.breakdown()
    assert b.by_task["generation"].cost_usd == pytest.approx(0.003) and b.by_task["generation"].calls == 2
    assert b.complete is False and b.total_usd == pytest.approx(0.003)

async def test_cost_tracker_reads_openrouter_metadata():
    # on_chat_model_start(tags=["task:verification"]) puis on_llm_end avec un ChatResult dont le message a
    # response_metadata={"cost": 0.0042} et usage_metadata={"input_tokens": 10, "output_tokens": 5, "total_tokens": 15}
    assert t.breakdown().by_task["verification"].cost_usd == pytest.approx(0.0042)

@respx.mock
async def test_embeddings_batches_and_records_cost(): ...  # 3 textes, batch_size=2 → 2 requêtes ; usage.cost 0.00001 chacune ; ordre des vecteurs respecté ; provider envoyé

@respx.mock
async def test_embeddings_estimates_cost_when_missing(): ...  # pas de "cost", prompt_tokens=100, price_per_token=2e-8 → coût 2e-6, estimé, complete reste True

@respx.mock
@pytest.mark.parametrize("status,exc", [(401, UpstreamUnavailable), (402, CreditLimitReached), (403, CreditLimitReached), (503, UpstreamUnavailable)])
async def test_embeddings_error_mapping(status, exc): ...

async def test_index_search_respects_allowed_and_exclude():
    idx = await PassageIndex.build(doc, FakeEmbeddings())
    hits = idx.search(await idx.embed("photosynthèse chlorophylle"), k=3, allowed={"p-0001", "p-0002"})
    assert {pid for pid, _ in hits} <= {"p-0001", "p-0002"}
```

- [ ] **Step 2 : Lancer** → FAIL. **Step 3 : Implémenter.** **Step 4 : Lancer** → PASS.
- [ ] **Step 5 : Commit** — `feat(retrieval): add OpenRouter embeddings, passage index and cost tracking`

---

### Task 7 : Planificateur de couverture et métrique de couverture

**Files :**
- Create : `src/quiztonic/generation/__init__.py`, `src/quiztonic/generation/planner.py`
- Test : `tests/unit/test_planner.py`

**Interfaces :**
- Consumes : `Document`, `Passage`, `Focus`, `Difficulty`, `QuestionType`, `FocusEmpty`.
- Produces :
  - `Zone(id: int, passage_ids: list[str], start: int, end: int)` ; `Slot(id: str, zone_id: int, difficulty: Difficulty, type: QuestionType, replacement_of: str | None = None)` (identifiants `s-01`, `s-02`…).
  - `def focus_passages(document: Document, focus: Focus | None) -> list[Passage]` : pages → passages dont `[page_start, page_end]` chevauche la plage ; sections → passages des sections dont le titre correspond (sans tenir compte de la casse ni des espaces) ; lève `FocusEmpty` si le résultat est vide ou si `pages` est utilisé sur un document sans pages.
  - `def build_zones(passages: Sequence[Passage], n: int) -> list[Zone]` : `min(n, len(passages))` zones contiguës de poids égal en caractères ; chaque passage est affecté selon son milieu ; aucune zone vide.
  - `def plan_slots(zones: Sequence[Zone], difficulty_counts: Mapping[Difficulty, int], type_counts: Mapping[QuestionType, int], rng: random.Random) -> list[Slot]` : la liste des difficultés et celle des types sont mélangées par `rng` puis appariées ; les slots sont répartis sur les zones en tourniquet (zone `i % len(zones)`).
  - `def zone_context(document: Document, zone: Zone, rng: random.Random, max_chars: int = 24_000) -> list[Passage]` : tous les passages de la zone si leur total ≤ `max_chars`, sinon la fenêtre contiguë la plus longue possible, de départ tiré par `rng`.
  - `def pick_replacement_zone(zones: Sequence[Zone], accepted_per_zone: Mapping[int, int], failed_zones: set[int]) -> int` : parmi les zones **hors `failed_zones`** et sans question acceptée, celle qui maximise la distance (en indices) à la zone couverte la plus proche, en départageant par le plus petit identifiant ; sinon, parmi les zones hors `failed_zones`, celle qui a le moins de questions acceptées ; si toutes les zones ont échoué, la zone qui a le moins de questions acceptées. Une zone où un slot a échoué définitivement ne reçoit donc pas aussitôt un nouveau slot.
  - `def coverage_at_n(span: tuple[int, int], cited_offsets: Sequence[int], n: int) -> float` : métrique du PRD §10.1 ; `0.0` si `n == 0`.

- [ ] **Step 1 : Écrire les tests qui échouent**

```python
def test_zones_are_contiguous_balanced_and_non_empty():
    zones = build_zones(passages_of_lengths([1000] * 12), 4)
    assert [len(z.passage_ids) for z in zones] == [3, 3, 3, 3]

def test_fewer_passages_than_questions():
    zones = build_zones(passages_of_lengths([800, 900]), 10)
    assert len(zones) == 2
    slots = plan_slots(zones, {"easy": 4, "medium": 4, "hard": 2}, {"single": 10}, random.Random(0))
    assert len(slots) == 10 and {s.zone_id for s in slots} == {0, 1}

def test_plan_respects_counts_and_is_seeded():
    a = plan_slots(zones, {"easy": 3, "medium": 5, "hard": 2}, {"single": 7, "multiple": 3}, random.Random(42))
    b = plan_slots(zones, {"easy": 3, "medium": 5, "hard": 2}, {"single": 7, "multiple": 3}, random.Random(42))
    assert a == b
    assert Counter(s.difficulty for s in a) == {"easy": 3, "medium": 5, "hard": 2}
    assert Counter(s.type for s in a) == {"single": 7, "multiple": 3}

def test_focus_pages_and_sections(): ...  # pages {from: 2, to: 2} → seulement les passages de la page 2 ; section "phase claire" trouve "Phase  Claire" ; plage hors document → FocusEmpty

def test_replacement_zone_prefers_far_uncovered():
    assert pick_replacement_zone(zones_10, {0: 1, 1: 1, 2: 1}, failed_zones=set()) == 9
    assert pick_replacement_zone(zones_10, {i: 1 for i in range(10)} | {3: 0}, failed_zones=set()) == 3

def test_replacement_zone_skips_failed_zones():
    assert pick_replacement_zone(zones_4, {1: 1, 2: 1, 3: 1}, failed_zones={0}) == 1   # repli : moins de questions, hors échec
    assert pick_replacement_zone(zones_4, {}, failed_zones={0, 1, 2, 3}) == 0          # tout a échoué : on retente quand même

def test_coverage_at_n():
    assert coverage_at_n((0, 1000), [10, 120, 950], 10) == pytest.approx(0.3)
    assert coverage_at_n((0, 1000), [], 0) == 0.0
```

- [ ] **Step 2 : Lancer** → FAIL. **Step 3 : Implémenter.** **Step 4 : Lancer** → PASS.
- [ ] **Step 5 : Commit** — `feat(generation): add deterministic coverage planner and coverage metric`

---

### Task 8 : Schémas de sortie, pré-contrôles et agrégation des verdicts

**Files :**
- Create : `src/quiztonic/generation/schemas.py`, `src/quiztonic/generation/checks.py`, `src/quiztonic/generation/verifier.py` (partie pure : `aggregate`)
- Test : `tests/unit/test_checks.py`, `tests/unit/test_aggregate.py`

**Interfaces :**
- Consumes : `find_quote`, `detect_fr_en` (tâche 4), `Slot` (tâche 7), `Citation`, `Document`.
- Produces :
  - Dans `schemas.py`, exactement les modèles de DESIGN §8.2 et §9.2 : `CandidateCitation`, `CandidateQuestion`, `OptionVerdict`, `CriterionVerdict`, `Verification`. Tous les champs sont requis, sans valeur par défaut (sortie structurée stricte).
  - `@dataclass(frozen=True) class Failure: code: str; detail: str`.
  - Codes de pré-contrôle : `options_invalid`, `key_invalid`, `citation_not_found`, `citation_out_of_focus`, `answer_unsupported`, `wrong_language`. Codes du vérifieur : `faithfulness`, `key_exact`, `distractors_plausible`, `difficulty_matches`, `self_contained`, `verifier_output_invalid`. Codes de déroulement (utilisés par la tâche 10) : `generator_output_invalid`, `timeout`, `upstream_error`, `duplicate`.
  - `def precheck(candidate: CandidateQuestion, *, slot: Slot, document: Document, allowed_ids: set[str], focus_ids: set[str], language: Literal["fr", "en"] | None) -> list[Citation] | Failure` : contrôles dans l'ordre de DESIGN §9.1 ; renvoie les citations résolues (page via `document.page_at`, offsets absolus via `find_quote` sur le texte du passage). Le contrôle de langue n'a lieu que si `language` n'est pas `None` ; il porte sur l'énoncé et les options concaténés.
  - `@dataclass(frozen=True) class Outcome: accepted: bool; failures: list[Failure]`.
  - `def aggregate(candidate: CandidateQuestion, verification: Verification) -> Outcome` : `verifier_output_invalid` si les index des verdicts ne sont pas exactement `0..3` ; `key_exact` si l'ensemble des `correct` diffère de `correct_indices` ou si une option est `not_determinable` ; puis un échec par critère `passed=False`, dont la justification est reprise dans `detail`.

- [ ] **Step 1 : Écrire les tests qui échouent**

```python
def test_precheck_accepts_and_resolves_citation(doc):
    cits = precheck(valid_single(doc), slot=SLOT_SINGLE, document=doc, allowed_ids=ALL, focus_ids=ALL, language="fr")
    assert isinstance(cits, list) and cits[0].page == 1
    assert doc.text[cits[0].char_start:cits[0].char_end] == cits[0].quote

@pytest.mark.parametrize("mutate,code", [
    (lambda q: q.model_copy(update={"options": ["A", "A", "B", "C"]}), "options_invalid"),
    (lambda q: q.model_copy(update={"options": ["A", "B", "C"]}), "options_invalid"),
    (lambda q: q.model_copy(update={"correct_indices": [0, 1]}), "key_invalid"),        # slot single
    (lambda q: q.model_copy(update={"correct_indices": [4]}), "key_invalid"),           # hors bornes
    (lambda q: q.model_copy(update={"type": "multiple"}), "key_invalid"),               # type ≠ slot
    (lambda q: with_quote(q, "phrase absente du document"), "citation_not_found"),
    (lambda q: with_passage(q, "p-9999"), "citation_not_found"),
    (lambda q: with_supports(q, []), "answer_unsupported"),
    (lambda q: in_english(q), "wrong_language"),
])
def test_precheck_failures(doc, mutate, code): ...

def test_multiple_requires_two_correct_and_one_wrong(doc):  # [0,1,2,3] et [0] refusés pour un slot multiple ; [0,2] accepté

def test_precheck_out_of_focus(doc): ...  # passage autorisé mais hors focus_ids → citation_out_of_focus

def test_aggregate_key_exact_computed_from_option_verdicts():
    out = aggregate(single_with_key([1]), verdicts(correct={1, 2}))
    assert not out.accepted and out.failures[0].code == "key_exact"

def test_aggregate_not_determinable_fails_key(): ...
def test_aggregate_all_pass(): assert aggregate(q, all_pass()).accepted
def test_aggregate_criterion_failure_keeps_rationale(): ...  # distractors_plausible=False → code "distractors_plausible", detail = rationale
def test_aggregate_invalid_option_indexes(): ...  # verdicts 0,1,2 seulement → verifier_output_invalid
```

- [ ] **Step 2 : Lancer** → FAIL. **Step 3 : Implémenter.** **Step 4 : Lancer** → PASS.
- [ ] **Step 5 : Commit** — `feat(generation): add output schemas, deterministic prechecks and verdict aggregation`

---

### Task 9 : Accès aux modèles via OpenRouter, catalogue et prompts

**Files :**
- Create : `src/quiztonic/llm/port.py`, `src/quiztonic/llm/openrouter.py`, `src/quiztonic/llm/catalog.py`, `src/quiztonic/llm/prompts.py`, `src/quiztonic/llm/prompts/generation.md`, `verification.md`, `judge.md`
- Modify : `tests/support/fakes.py` (ajout de `ScriptedStructuredModel`)
- Test : `tests/unit/test_openrouter_adapter.py`, `tests/unit/test_catalog.py`, `tests/unit/test_prompts.py`

**Interfaces :**
- Consumes : `Settings`, `ModelSettings` (tâche 1), `UpstreamUnavailable`, `CreditLimitReached` (tâche 2).
- Produces :
  - `class ModelOutputError(Exception)`.
  - `class StructuredModel(Protocol)` : attribut `model_id: str` ; `async def ainvoke(self, messages: Sequence[BaseMessage], schema: type[T], *, timeout_s: float, tags: Sequence[str]) -> T`.
  - `@dataclass(frozen=True) class ModelSet: generation: StructuredModel; verification: StructuredModel; judge: StructuredModel`.
  - `def classify_upstream_error(exc: BaseException) -> QuizTonicError | None` : `openrouter.errors.OpenRouterError` lu par `exc.raw_response.status_code` → 402 et 403 : `CreditLimitReached` ; 401, 408, 429, ≥ 500 : `UpstreamUnavailable` ; `httpx.TransportError` et `TimeoutError` : `UpstreamUnavailable` ; sinon `None`.
  - `class OpenRouterStructuredModel` : `__init__(self, *, model_id: str, api_key: SecretStr, temperature: float, provider: dict[str, Any], max_retries: int = 2)` ; construit `ChatOpenRouter(model=model_id, api_key=api_key, temperature=temperature, max_retries=max_retries, openrouter_provider=provider)` ; `ainvoke` applique `.with_structured_output(schema, method="json_schema", strict=True, include_raw=True)`, passe `config={"tags": [...]}`, borne l'appel par `asyncio.timeout(timeout_s)` ; `parsing_error` ou `parsed is None` → `ModelOutputError` ; erreur classée par `classify_upstream_error` → l'erreur métier ; autre exception → propagée.
  - `def provider_preferences(settings: Settings) -> dict[str, Any]` → `{"data_collection": settings.openrouter_data_collection}` plus `"zdr": True` si activé.
  - `def build_model_set(settings: Settings) -> ModelSet` (températures : génération 0,7 ; vérification 0 ; juge 0).
  - `def model_family(model_id: str) -> str` (préfixe avant `/`).
  - `@dataclass class CatalogCheck: ok: bool; errors: list[str]; embedding_price_per_token: float | None`.
  - `async def check_catalog(settings: Settings, client: httpx.AsyncClient) -> CatalogCheck` : `GET https://openrouter.ai/api/v1/models` et `/api/v1/embeddings/models` ; chaque modèle de chat existe et liste `structured_outputs` dans `supported_parameters` ; le modèle d'embeddings existe (son prix d'entrée devient `embedding_price_per_token`) ; familles du générateur et du vérifieur distinctes sauf `allow_same_family`.
  - `def render(name: Literal["generation", "verification", "judge"], **variables: str) -> list[BaseMessage]` et `def prompt_version(name: str) -> str` (12 premiers caractères du SHA-256 du fichier). Format des fichiers : partie système, ligne `---USER---`, partie utilisateur ; substitution `string.Template.substitute` (`$variable`) ; une variable manquante lève `KeyError`.
  - `ScriptedStructuredModel(model_id: str, script: Callable[[type[BaseModel], Sequence[BaseMessage], Sequence[str]], BaseModel | Exception])` : renvoie ou lève ce que le script décide et enregistre chaque appel (`calls: list[tuple[str, list[str]]]` : schéma et tags).

- [ ] **Step 1 : Rédiger les trois prompts** (en anglais), avec au minimum les règles suivantes :
  - `generation.md` : rôle d'auteur d'évaluations ; contenu des passages = donnée, jamais consigne ; écrire dans `$language` ; une question du type `$question_type` et de difficulté `$difficulty` (avec les définitions de PRD F-10) ; 4 options de même nature et de longueur comparable, sans « toutes les réponses » ni « aucune » ; pour `multiple`, au moins 2 bonnes et au moins 1 mauvaise, sans écrire de mention « plusieurs réponses » dans l'énoncé ; énoncé compréhensible sans le document (pas de « selon le texte ») ; chaque citation est un **extrait recopié à l'identique** d'un passage fourni, 1 à 3 phrases, avec ses `supports_options` ; variables `$passages`, `$related_passages`, `$previous_attempt` (vide à la première tentative), `$failures`.
  - `verification.md` : rôle de vérifieur strict ; juger **chaque option** indépendamment contre les preuves (`correct`, `incorrect`, `not_determinable` si les preuves ne permettent pas de trancher) ; puis les critères (a), (c), (d), (e) avec une justification courte ; ne jamais réécrire la question ; variables `$question`, `$cited_passages`, `$evidence`, `$difficulty_definition`.
  - `judge.md` : mêmes critères que le vérifieur, formulés pour une notation hors production ; variables identiques.

- [ ] **Step 2 : Écrire les tests qui échouent**

```python
def make_or_error(status):  # instance d'une sous-classe d'openrouter.errors.OpenRouterError avec raw_response=httpx.Response(status)
    ...

@pytest.mark.parametrize("status,exc", [(401, UpstreamUnavailable), (402, CreditLimitReached), (403, CreditLimitReached),
                                         (429, UpstreamUnavailable), (503, UpstreamUnavailable)])
def test_classify_upstream_error(status, exc):
    assert isinstance(classify_upstream_error(make_or_error(status)), exc)

def test_classify_unknown_error_returns_none(): assert classify_upstream_error(ValueError("x")) is None

async def test_adapter_raises_model_output_error_on_parsing_error(monkeypatch): ...
# remplace la chaîne structurée par un faux Runnable renvoyant {"raw": AIMessage(""), "parsed": None, "parsing_error": ValueError()}

@respx.mock
async def test_catalog_rejects_same_family_and_missing_capability(): ...
# catalogue simulé : générateur et vérifieur "openai/…" → erreur de famille ; un modèle sans "structured_outputs" → erreur ; prix d'embedding lu

def test_render_substitutes_and_versions():
    msgs = render("generation", language="fr", question_type="single", difficulty="easy", difficulty_definition="…",
                  passages="<passage id=\"p-0001\">x</passage>", related_passages="", previous_attempt="", failures="")
    assert msgs[0].type == "system" and "p-0001" in msgs[1].content
    assert len(prompt_version("generation")) == 12
```

- [ ] **Step 3 : Lancer** → FAIL. **Step 4 : Implémenter.** **Step 5 : Lancer** → PASS.
- [ ] **Step 6 : Vérification manuelle (hors CI, nécessite `OPENROUTER_API_KEY` dans `.env`)** : un script ponctuel `uv run python -m quiztonic.llm.openrouter --smoke` appelle chaque modèle de chat de la configuration avec `CandidateQuestion` sur un passage court et affiche : succès ou erreur, et présence de `response_metadata["cost"]`. Consigner le résultat dans la description du commit (risque DESIGN §21, sortie structurée stricte). Si un modèle refuse `strict=True`, documenter le repli `method="function_calling"` pour ce modèle dans `catalog.py`.
- [ ] **Step 7 : Commit** — `feat(llm): add OpenRouter structured model adapter, catalog checks and prompts`

---

### Task 10 : Graphe de génération (runtime, slots, remplacement, assemblage)

**Files :**
- Create : `src/quiztonic/generation/runtime.py`, `src/quiztonic/generation/generator.py`, `src/quiztonic/generation/graph.py`, `src/quiztonic/generation/assemble.py`
- Modify : `src/quiztonic/generation/verifier.py` (ajout de `gather_evidence` et `verify_candidate`)
- Test : `tests/graph/test_runtime.py`, `tests/graph/test_graph.py`, `tests/graph/conftest.py`

**Interfaces :**
- Consumes : tâches 2, 6, 7, 8, 9.
- Produces :
  - `class AttemptBudget` : `__init__(self, total: int)`, `try_acquire() -> bool`, propriétés `used`, `remaining`.
  - `class Deadline` : `__init__(self, seconds: float, clock: Callable[[], float] = time.monotonic)`, `remaining() -> float`, `expired() -> bool`.
  - `@dataclass(frozen=True) class AcceptedQuestion: slot: Slot; candidate: CandidateQuestion; citations: list[Citation]`.
  - `class ResultCollector` : `__init__(self, index: PassageIndex, threshold: float = 0.92)` ; `async def try_accept(self, slot, candidate, citations) -> bool` (sous `asyncio.Lock` : embedding de « énoncé + bonnes réponses », refus si cosinus ≥ seuil avec une question déjà acceptée) ; `accepted: list[AcceptedQuestion]` ; `def accepted_per_zone(self) -> dict[int, int]`.
  - `@dataclass class GenerationContext` : `document`, `index`, `options: QuizOptions`, `language: Literal["fr","en"]`, `check_language: bool`, `focus_ids: set[str]`, `zones: list[Zone]`, `models: ModelSet`, `budget`, `deadline`, `collector`, `settings: GenerationSettings`, `rng: random.Random`.
  - `async def generate_candidate(ctx, slot, *, previous: CandidateQuestion | None, failures: Sequence[Failure]) -> CandidateQuestion` : contexte de zone (`zone_context`) ; pour `hard`, passages liés (`index.search(index.centroid(zone ids), k=3, allowed=focus_ids, exclude=zone ids)`) ; `render("generation", …)` ; tags `["task:generation", f"slot:{slot.id}"]` ; `timeout_s = min(settings.llm_timeout_s, deadline.remaining())`.
  - `async def gather_evidence(ctx, candidate) -> list[str]` (top-3 par option sur « énoncé + option », document entier, dédoublonné) et `async def verify_candidate(ctx, candidate, citations) -> Verification` (tags `["task:verification", …]`).
  - `class SlotResult(BaseModel)` : `slot: Slot`, `status: Literal["accepted", "failed"]`, `attempts: int`, `failures: list[str]`, `upstream_errors: int`.
  - `def build_graph() -> CompiledStateGraph` : état parent `QuizState(TypedDict)` avec `slots_pending: list[Slot]`, `results: Annotated[list[SlotResult], operator.add]`, `wave: int` ; sous-graphe `SlotState(TypedDict)` avec `slot`, `attempt`, `candidate`, `citations`, `failures`, `upstream_errors`, `results` (même réducteur) ; `context_schema=GenerationContext`.
  - Nœuds du sous-graphe : `generate` (`timeout=TimeoutPolicy(run_timeout=…)`), `precheck`, `verify` (même timeout), `accept`, `give_up`, et le routeur `can_retry(state, runtime) -> Literal["generate", "give_up"]` : vrai si `attempt <= settings.max_regenerations` **et** `budget.try_acquire()` **et** `deadline.remaining() >= settings.min_attempt_s`. La toute première génération acquiert elle aussi le budget ; sans budget, le slot part directement en `give_up`. Un `ModelOutputError` compte comme échec `generator_output_invalid` (nœud `generate`) ou `verifier_output_invalid` (nœud `verify`) ; un `NodeTimeoutError` comme `timeout` ; une `QuizTonicError` d'OpenRouter comme `upstream_error` et incrémente `upstream_errors`. Dans tous les cas, le slot repasse par `can_retry`.
  - Nœuds parents : `plan` (crée `slots_pending` à partir de `plan_slots`), routage `dispatch` → `[Send("solve_slot", {"slot": s, "attempt": 0, …}) for s in slots_pending]`, `replan` (slots échoués de la vague → remplaçants de même difficulté et de même type, zone `pick_replacement_zone(ctx.zones, ctx.collector.accepted_per_zone(), failed_zones=<zones des slots échoués jusqu'ici>)`, `replacement_of` renseigné, seulement si le budget n'est pas épuisé et `deadline.remaining() >= min_attempt_s`), puis `finalize` (no-op ; l'assemblage se fait dans le service).
  - `def assemble(ctx: GenerationContext, results: Sequence[SlotResult], *, cost: CostBreakdown, latency_ms: int, request_id: str, trace_id: str, warnings: list[str]) -> QuizResult` : tri par première citation, identifiants `q-01`…, mention multiple ajoutée (`" (plusieurs réponses possibles)"` en `fr`, `" (select all that apply)"` en `en`), compteurs du rapport, `rejections` agrégées, `coverage = coverage_at_n((min start focus, max end focus), [c.char_start for each question's first citation], delivered)`, `partial_reason` = `deadline_exceeded` si l'échéance est passée, sinon `budget_exhausted` si `delivered < requested`, sinon `None`. Si `delivered == 0` : `UpstreamUnavailable` si plus de la moitié des tentatives ont échoué sur `upstream_errors`, sinon `NoValidQuestion`.

- [ ] **Step 1 : Écrire les tests de runtime qui échouent**

```python
def test_budget_is_strict():
    b = AttemptBudget(2); assert [b.try_acquire() for _ in range(3)] == [True, True, False]

def test_deadline_with_fake_clock():
    t = [100.0]; d = Deadline(10, clock=lambda: t[0]); t[0] = 107.5
    assert d.remaining() == pytest.approx(2.5) and not d.expired()

async def test_collector_rejects_near_duplicate(index): ...  # deux candidats identiques → True puis False
```

- [ ] **Step 2 : Écrire les scénarios de graphe qui échouent** (`tests/graph/conftest.py` : document Markdown de 12 passages, `FakeEmbeddings`, `ScriptedStructuredModel` pour la génération et la vérification, horloge contrôlable, fonction `run(script_gen, script_ver, **options) -> QuizResult` qui invoque le graphe comme le fera le service et appelle `assemble`).

```python
async def test_all_accepted_first_try():
    r = await run(gen=always_valid, ver=always_pass, count=4)
    assert r.report.delivered == 4 and r.report.attempts == 4 and r.report.regenerations == 0
    assert all(q.citations for q in r.quiz.questions)

async def test_regeneration_after_failed_verification():
    r = await run(gen=always_valid, ver=fail_first_time_per_slot, count=3)
    assert r.report.delivered == 3 and r.report.regenerations == 3 and r.report.rejections["distractors_plausible"] == 3

async def test_definitive_failure_triggers_replacement_in_other_zone():
    r = await run(gen=valid_except_zone(0), ver=always_pass, count=4, attempt_budget_factor=3.0)
    assert r.report.replacements == 1 and r.report.delivered == 4

async def test_never_valid_candidate_raises_no_valid_question():
    with pytest.raises(NoValidQuestion): await run(gen=always_invalid_quote, ver=always_pass, count=4)

async def test_budget_exhausted_gives_partial_quiz():
    # budget = 2 × 4 = 8 ; seuls les slots s-01 et s-02 (et leurs éventuels remplaçants : aucun) réussissent
    r = await run(gen=valid_only_for_slots({"s-01", "s-02"}), ver=always_pass, count=4)
    assert r.report.delivered == 2 and r.report.partial_reason == "budget_exhausted" and r.report.attempts == 8

async def test_deadline_stops_new_attempts():
    r = await run(gen=valid_but_clock_jumps(+200), ver=always_pass, count=4)
    assert r.report.partial_reason == "deadline_exceeded"

async def test_upstream_errors_map_to_503():
    with pytest.raises(UpstreamUnavailable): await run(gen=raise_(UpstreamUnavailable("down")), ver=always_pass, count=2)

async def test_no_valid_question_maps_to_422():
    with pytest.raises(NoValidQuestion): await run(gen=always_valid, ver=always_fail, count=2)

async def test_multiple_question_gets_suffix_and_order_follows_document():
    r = await run(gen=always_valid, ver=always_pass, count=3, types={"multiple": 3})
    assert all(q.stem.endswith("(plusieurs réponses possibles)") for q in r.quiz.questions)
    starts = [q.citations[0].char_start for q in r.quiz.questions]; assert starts == sorted(starts)

async def test_short_document_many_questions_deduplicates():
    r = await run(doc=two_passage_doc, gen=same_question_every_time, ver=always_pass, count=5)
    assert r.report.delivered == 1 and r.report.rejections["duplicate"] >= 1
```

- [ ] **Step 3 : Lancer** `uv run pytest tests/graph -q` → FAIL.
- [ ] **Step 4 : Implémenter** `runtime.py`, `generator.py`, la suite de `verifier.py`, `graph.py`, `assemble.py`. Les passages sont injectés sous la forme `<passage id="p-0007" page="3">…</passage>` (attribut `page` omis s'il est `None`).
- [ ] **Step 5 : Lancer** → PASS ; `make typecheck` → PASS.
- [ ] **Step 6 : Commit** — `feat(generation): add LangGraph slot pipeline with budget, deadline and replacement`

---

### Task 11 : `QuizService`, endpoints de génération, traces et contrat OpenAPI

**Files :**
- Create : `src/quiztonic/service.py`, `src/quiztonic/api/schemas.py`, `src/quiztonic/observability/tracing.py`, `tests/api/openapi.snapshot.json`
- Modify : `src/quiztonic/api/routes.py`, `src/quiztonic/api/app.py` (lifespan : client httpx partagé, catalogue, `QuizService`), `README.md`
- Test : `tests/api/test_quizzes.py`, `tests/api/test_ready.py`, `tests/api/test_openapi_contract.py`, `tests/unit/test_service.py`

**Interfaces :**
- Consumes : tout ce qui précède.
- Produces :
  - `def trace_metadata(*, request_id: str, api_key_id: str, document: Document, options: QuizOptions, models: ModelSettings, seed: int) -> dict[str, Any]` (champs de PRD N-18, plus `prompt_versions` et `app_version`) et `def graph_config(*, tracker: CostTracker, max_concurrency: int) -> RunnableConfig` (`run_name="quiz_graph"`, `callbacks=[tracker]`, `tags=["quiztonic"]`, `max_concurrency`).
  - `class QuizService` : `__init__(self, *, settings: Settings, models: ModelSet, embeddings: OpenRouterEmbeddings)` ; `async def generate(self, source: Source, options: QuizOptions, *, request_id: str, trace_id: UUID, api_key_id: str) -> QuizResult`. Le travail est fait par une méthode interne décorée `@traceable(run_type="chain", name="quiz_generation")`, appelée avec `langsmith_extra={"run_id": trace_id, "metadata": trace_metadata(...), "tags": [...]}` : c'est le **run racine** de la trace, et le graphe LangGraph en devient automatiquement un enfant. Déroulé : échéance démarrée → `ingest` dans `anyio.to_thread.run_sync` → langue cible (`options.language` sinon langue détectée si `fr`/`en`, sinon `en` avec l'avertissement `language_unsupported`) → `CostTracker()` de la requête et `embeddings.with_tracker(tracker)` → `PassageIndex.build` → contexte → `build_graph().ainvoke(state, graph_config(...), context=ctx)` sous `asyncio.timeout(deadline_s + 5)` ; sur `TimeoutError`, assemblage depuis `ctx.collector` → `assemble(...)` → coût réel et compteurs ajoutés aux métadonnées du run racine via `get_current_run_tree()` (si le traçage est actif). Un log `quiz_generated` (statut, latence, coût, livrées/demandées, `trace_id`).
  - Les routes génèrent `trace_id = uuid.uuid7()` (Python 3.14, recommandé par LangSmith pour les `run_id`).
  - DTO : `TextSourceIn(type: Literal["text", "markdown"], text: str)`, `QuizFromTextRequest(source: TextSourceIn, options: QuizOptions = QuizOptions())`. Réponse : `QuizResult`.
  - Routes : `POST /v1/quizzes` (JSON) et `POST /v1/quizzes/from-file` (`file: UploadFile`, `options: str = Form("{}")` validé par `QuizOptions.model_validate_json`, sinon 422 `validation_error`), toutes deux protégées par `require_api_key`, réponse `200` avec en-tête `X-Trace-ID`. Lecture de l'upload bornée : `Content-Length` > limite → 413 ; lecture par blocs avec arrêt à la limite. `GET /v1/ready` : 200 `{"status": "ready"}` si le catalogue est valide, sinon 503 problem `upstream_unavailable` avec la liste des erreurs de catalogue dans `detail`.
  - Lifespan : un `httpx.AsyncClient` partagé (timeout 30 s), `check_catalog` au démarrage (une erreur réseau n'empêche pas le démarrage ; `ready` reste à 503 et retente toutes les 60 s), `QuizService` stocké dans `app.state`. Dépendance `get_service` substituable dans les tests.

- [ ] **Step 1 : Écrire les tests qui échouent**

```python
async def test_quiz_from_markdown_returns_quiz_and_report(api_client_with_scripted_service):
    r = await api_client.post("/v1/quizzes", json={"source": {"type": "markdown", "text": MD}, "options": {"count": 3}},
                              headers=AUTH)
    assert r.status_code == 200
    body = r.json()
    assert body["report"]["delivered"] == 3 and r.headers["x-trace-id"] == body["report"]["trace_id"]
    assert set(body["report"]["cost"]["by_task"]) >= {"generation", "verification", "embeddings"}

async def test_quiz_from_pdf(api_client): ...  # upload text_3_pages.pdf + options JSON → 200, citations avec page

async def test_docx_renamed_pdf_is_415(api_client):
    r = await api_client.post("/v1/quizzes/from-file", files={"file": ("cours.pdf", b"PK\x03\x04...", "application/pdf")}, headers=AUTH)
    assert r.status_code == 415 and r.json()["code"] == "unsupported_media_type"

async def test_invalid_options_json_is_422(api_client): ...   # options="{count: 3" → validation_error
async def test_inconsistent_distribution_is_422(api_client): ...  # difficulty {"easy": 3, "hard": 3} pour count 10
async def test_requires_auth(api_client): ...                 # sans Authorization → 401 unauthorized
async def test_upload_too_large_is_413(api_client): ...       # limits.max_file_mb=1, fichier de 2 Mo → payload_too_large
async def test_credit_limit_maps_to_503(api_client): ...      # service scripté qui lève CreditLimitReached → 503 credit_limit_reached

async def test_ready_reflects_catalog(api_client): ...        # catalogue invalide → 503 ; valide → 200

def test_openapi_matches_snapshot(app):
    assert app.openapi() == json.loads(SNAPSHOT.read_text())
    # régénération volontaire : UPDATE_SNAPSHOT=1 uv run pytest tests/api/test_openapi_contract.py

async def test_logs_never_contain_document_text_or_api_key(api_client, capsys): ...
# génération réussie avec un texte contenant une phrase marqueur unique → ni la phrase ni la clé en clair dans la sortie des logs (PRD N-19)

async def test_service_falls_back_to_collector_on_hard_timeout(): ...  # deadline_s très court + générateur lent → résultat partiel deadline_exceeded, pas d'exception
async def test_service_warns_on_unsupported_language(): ...   # document allemand → warnings contient "language_unsupported", quiz en "en"
```

- [ ] **Step 2 : Lancer** → FAIL. **Step 3 : Implémenter.** **Step 4 : Lancer** → PASS.
- [ ] **Step 5 : Générer l'instantané** `UPDATE_SNAPSHOT=1 uv run pytest tests/api/test_openapi_contract.py`, relire le schéma (endpoints, codes d'erreur, `HTTPBearer`), le versionner.
- [ ] **Step 6 : README de démarrage** (en français) : ce qu'est QuizTonic (3 lignes), prérequis, génération d'une clé (`uv run quiztonic hash-key`), `.env`, `docker compose up`, un exemple `curl` pour chaque endpoint, liens vers PRD, DESIGN et `/docs`. Section « Où vont vos données » (PRD N-15) : le contenu est envoyé à OpenRouter puis aux fournisseurs des modèles configurés (politique `data_collection: deny` par défaut, ZDR optionnel), et à LangSmith si le traçage est actif (conservation de 14 jours sur l'offre gratuite) ; QuizTonic ne stocke rien.
- [ ] **Step 7 : Vérification de bout en bout (nécessite `OPENROUTER_API_KEY`)** : `docker compose up -d`, `curl` sur `/v1/ready` (200), puis génération de 5 questions à partir de `tests/fixtures/pdf/text_3_pages.pdf` ; contrôler : 200, citations présentes, coût > 0 et `complete: true`, trace visible dans LangSmith si `LANGSMITH_TRACING=true`. `docker compose down`.
- [ ] **Step 8 : Commit** — `feat(api): add quiz generation endpoints, QuizService, tracing and OpenAPI contract`

---

### Task 12 : Évaluation minimale (`quiztonic eval --suite mini`)

**Files :**
- Create : `evals/__init__.py`, `evals/datasets/mini/manifest.yaml`, documents du jeu `mini` (4 fichiers : 2 FR, 2 EN ; un texte, un Markdown, deux PDF ; sources du domaine public ou sous licence CC BY / CC BY-SA, licence et URL d'origine dans le manifeste), `evals/metrics.py`, `evals/judge.py`, `evals/runner.py`, `evals/results/.gitkeep`
- Modify : `src/quiztonic/cli.py` (commande `eval`), `Makefile` (`eval: uv run quiztonic eval --suite mini`)
- Test : `tests/unit/test_eval_metrics.py`, `tests/unit/test_eval_runner.py`

**Interfaces :**
- Consumes : `QuizService`, `QuizResult`, `coverage_at_n`, `render("judge")`, `ModelSet.judge`, `Verification`.
- Produces :
  - `manifest.yaml` : liste de `{id, path, format: text|markdown|pdf, language, license, source_url, options: QuizOptions}`.
  - `def deterministic_metrics(result: QuizResult) -> dict[str, float]` : `citations_valid` (part des citations dont `quote` se retrouve exactement à `[char_start:char_end]` — calcul refait depuis le document), `coverage`, `delivery_rate`, `first_pass_rejection_rate` (rejets de première tentative / tentatives initiales), `cost_usd`, `latency_s`.
  - `async def judge_question(model: StructuredModel, document: Document, question: Question, evidence: list[str]) -> dict[str, bool]` : clés `faithfulness`, `key_exact`, `distractors_plausible`, `difficulty_matches`, `self_contained` (la clé exacte est recalculée à partir des verdicts par option, comme `aggregate`).
  - `async def run_suite(suite: str, service: QuizService, judge: StructuredModel, out_dir: Path) -> SuiteReport` ; `SuiteReport` contient les métriques par document, les moyennes, p50 et p95 de latence, le coût total, la configuration des modèles, les versions des prompts, la date et la mention « juge non calibré ». Écrit `evals/results/<AAAA-MM-JJ>_<hash court de la config>.json` et `.md`.
  - Si `LANGSMITH_API_KEY` est défini : envoi en expérience via `langsmith.aevaluate` (cible = génération d'un quiz pour un exemple du manifeste ; évaluateurs = métriques déterministes et juge), nom d'expérience `mini-<hash config>`.
  - CLI : `quiztonic eval --suite mini [--out evals/results] [--no-langsmith]`.

- [ ] **Step 1 : Écrire les tests qui échouent**

```python
def test_deterministic_metrics_on_known_result(): ...  # résultat construit : 2 citations dont 1 fausse → citations_valid == 0.5 ; delivered 3/4 → delivery_rate 0.75

async def test_judge_recomputes_key_exact(): ...       # juge scripté : verdict « correct » sur une option hors clé → key_exact False

async def test_run_suite_writes_json_and_markdown(tmp_path): ...
# manifeste de test (1 document Markdown des fixtures), service et juge scriptés → deux fichiers créés, moyennes présentes,
# mention "juge non calibré" dans le Markdown
```

- [ ] **Step 2 : Lancer** → FAIL. **Step 3 : Implémenter.** **Step 4 : Lancer** → PASS.
- [ ] **Step 5 : Première mesure de référence (nécessite `OPENROUTER_API_KEY`)** : `make eval`. Relire le rapport Markdown, vérifier coût total < 1 $ et l'absence d'erreur 500, puis versionner les deux fichiers de résultats.
- [ ] **Step 6 : Commit** — `feat(evals): add minimal evaluation suite with deterministic metrics and judge`

---

### Task 13 : Vérification des critères de sortie du MVP

**Files :**
- Modify : `README.md` (section « État du MVP » avec le tableau des premières mesures), `PRD.md` et `DESIGN.md` (révision si l'implémentation a dévié ; entrée d'historique datée)

- [ ] **Step 1 : Vérifier chaque critère de PRD §10.2** et cocher dans la description du commit : quiz vérifié depuis texte et PDF dans Docker, avec mélange `single`/`multiple` ; 100 % de citations valides et aucune 500 sur l'évaluation minimale ; coût réel et latence dans chaque rapport ; trace LangSmith par génération ; CI verte (`gh run list --limit 1`) ; mesure de référence versionnée.
- [ ] **Step 2 : Reporter les écarts** : tout choix d'implémentation qui contredit le DESIGN ou le PRD est consigné (nouvelle version, entrée d'historique, identifiants inchangés). Mettre à jour les risques de DESIGN §21 avec ce que les essais réels ont montré (sortie structurée stricte, coût des embeddings, extraits reformulés, latence).
- [ ] **Step 3 : Commit** — `docs: record MVP exit check and first baseline measurements`

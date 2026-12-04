# Leviers de coût (rejets au premier passage, raisonnement) — Plan d'implémentation

> **Archivé** : plan livré le 2026-12-01 ; ne pas réexécuter. L'état actuel est dans DESIGN.md et docs/STATUS.md.

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal :** baisser le coût par question livrée d'environ 30 % sans dépendre d'un modèle précis. On réduit les tentatives perdues (rejets au premier passage) et les tokens de sortie inutiles (raisonnement, justifications), et on mesure chaque étape avec les evals.

**Architecture :**
- Chaque slot garde l'historique complet de ses tentatives. Cet historique sert à deux choses : le retour donné à la régénération (1a), et l'instrumentation des evals (1f), qui le reçoit par un crochet optionnel de `QuizService.generate`.
- Un pré-contrôle déterministe rejette les bonnes options recopiées d'une citation (1b).
- Un réglage `reasoning.effort` par rôle, validé contre le catalogue OpenRouter, est transmis à `ChatOpenRouter` (2a).
- Les prompts du générateur et du vérifieur demandent des justifications courtes (2b). Le prompt du juge ne change pas.
- La définition de « moyen » devient opérationnelle (1c, en A/B séparé).

**Tech Stack :** Python 3.14, uv, LangGraph 1.2.24, langchain-core 1.8.5, langchain-openrouter 0.3.0 (SDK `openrouter` 1.3.211), Pydantic 2, structlog, Typer, pytest, mypy `--strict`, ruff.

**Spec :** [docs/superpowers/specs/2026-12-01-cost-levers-design.md](../specs/2026-12-01-cost-levers-design.md). Contexte : [PRD.md](../../../PRD.md) (F-10, F-13, F-14, Q-13), [DESIGN.md](../../../DESIGN.md) (C-12, §9, §13), [evals/results/TUNING.md](../../../evals/results/TUNING.md).

## Global Constraints

- **Aucun appel réel à un modèle dans `pytest`.** Les appels réels passent uniquement par `quiztonic eval`, lancé par le contrôleur aux points de contrôle.
- `.env` contient de vrais secrets : ne jamais le lire, l'afficher, le modifier ni le copier. Les runs réels passent par `uv run --env-file .env …`.
- `uv run mypy src evals` (strict), `uv run ruff check .`, `uv run ruff format --check .` et `uv run pytest -q` passent à chaque commit.
- Code, identifiants, commentaires et messages de commit en anglais. Documents (`PRD.md`, `DESIGN.md`, `docs/`, `evals/results/*.md`) en français.
- Commits :
  - Conventional Commits, fichiers ajoutés un par un (jamais `git add -A`) ;
  - message terminé par `Co-Authored-By: <modèle qui a écrit le commit> <noreply@anthropic.com>`, et pour le contrôleur `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` ;
  - ni push ni merge.
- Indépendance vis-à-vis du modèle : aucun identifiant ni valeur propre à un modèle dans le code de production.
- Les logs (`slot_finished` et les autres) ne portent que des codes, jamais de contenu. Le contenu des tentatives ne va que dans les objets internes et dans le JSON des evals.
- Le prompt `judge.md` ne change qu'à la tâche 7, pour garder le critère (d) identique à celui du vérifieur (règle R26).
- Variables d'environnement : préfixe `QUIZTONIC_`, imbrication par `__` (R10). Tout nouveau réglage va dans le tableau de DESIGN §13 et dans `.env.example`.

## Review Focus

1. **Une tentative échouée sur une erreur d'appel au modèle** (expiration, sortie illisible, pas de candidate) reste dans l'historique et dans le JSON des evals. Elle n'apparaît jamais comme un bloc « Attempt N » vide dans le retour de régénération. Couvert par la tâche 3.
2. **Apostrophes typographiques, casse et accents** (« l’homme » et « L'homme ») doivent compter comme les mêmes mots dans le pré-contrôle de recopie. Sinon une recopie passe en douce en français. Couvert par la tâche 4.
3. **Un document qui ne livre aucune question** : le coût par question livrée ne divise pas par zéro, et la clé est absente plutôt que fausse. Couvert par la tâche 2.
4. **`--repeat` avec un document en erreur dans l'un des runs** : la synthèse se calcule quand même sur les métriques disponibles. Couvert par la tâche 2.
5. **Hash de configuration inchangé** quand aucun réglage de raisonnement n'est défini, pour rester comparable aux résultats déjà versionnés. Couvert par la tâche 5.

---

### Task 1 : Historique des tentatives par slot et crochet du service

**Files :**
- Modify : `src/quiztonic/generation/checks.py` (nouveau `AttemptRecord`)
- Modify : `src/quiztonic/generation/nodes.py` (`SlotState.history`, `_rejected`, `_call_failed`, `on_node_timeout`, `_result`)
- Modify : `src/quiztonic/generation/runtime.py` (`SlotResult.history`)
- Modify : `src/quiztonic/service.py` (`generate` et `_run` acceptent `on_slots`)
- Test : `tests/graph/test_graph.py`, `tests/graph/test_runtime.py`

**Interfaces :**
- Produces :
  - `@dataclass(frozen=True) class AttemptRecord: attempt: int; candidate: CandidateQuestion | None; failures: tuple[Failure, ...]` dans `checks.py`. `candidate` vaut `None` quand l'appel au modèle a échoué.
  - `SlotState["history"]: list[AttemptRecord]`, concaténé à la main comme `failures`.
  - `SlotResult.history: list[AttemptRecord] = []`.
  - `QuizService.generate(source, options, *, request_id, trace_id, api_key_id, on_slots: Callable[[Sequence[SlotResult]], None] | None = None) -> QuizResult`. `on_slots` est appelé une fois, avec les `SlotResult` du graphe (une liste vide après un arrêt dur), avant l'assemblage.

- [ ] **Step 1 : écrire les tests qui échouent**
  - `test_rejected_attempt_is_kept_in_slot_history` (graphe) : un slot rejeté une fois par le vérifieur sur `difficulty_matches`, puis accepté. Son `SlotResult.history` contient un `AttemptRecord`, avec `attempt == 1`, `candidate is not None` et `failures[0].code == "difficulty_matches"`, dont le détail est la justification du vérifieur.
  - `test_failed_model_call_is_kept_with_no_candidate` : une génération qui lève `ModelOutputError`. On obtient un enregistrement avec `candidate is None` et `failures[0].code == "generator_output_invalid"`.
  - `test_generate_reports_slot_results_to_on_slots` (service) : `on_slots` reçoit autant de résultats que de slots exécutés, et le `QuizResult` est inchangé.
- [ ] **Step 2 : lancer les tests.** Commande : `uv run pytest tests/graph -q`. Attendu : échec (`history` n'existe pas).
- [ ] **Step 3 : implémenter.**
  - `_rejected` ajoute `AttemptRecord(state["attempt"], state.get("candidate"), tuple(failures))`.
  - `_call_failed` ajoute un enregistrement sans candidate. Il reçoit pour cela le numéro de tentative : les appelants de `generate` et `on_node_timeout` passent la tentative incrémentée.
  - `_result` copie l'historique dans `SlotResult`.
  - Le log `slot_finished` ne change pas.
- [ ] **Step 4 : vérifier.** Commande : `uv run pytest -q && uv run mypy src evals`. Attendu : tout passe.
- [ ] **Step 5 : commit** `feat(generation): keep every attempt of a slot and expose slot results to callers`

---

### Task 2 : Instrumentation des evals (1f)

**Files :**
- Modify : `evals/report.py` (modèles, agrégats, Markdown, synthèse des répétitions)
- Modify : `evals/runner.py` (capture des slots et des questions, `repeat`)
- Modify : `evals/metrics.py` (`cost_per_delivered_usd`)
- Modify : `src/quiztonic/cli.py` (option `--repeat`)
- Test : `tests/unit/test_eval_runner.py`, `tests/unit/test_eval_metrics.py`

**Interfaces :**
- Consumes : `QuizService.generate(..., on_slots=...)`, `SlotResult.history` et `AttemptRecord` (tâche 1).
- Produces :
  - `DocumentReport` gagne trois champs :
    - `slots: list[SlotRecord] = []` ;
    - `questions: list[dict[str, Any]] = []`, les questions livrées en `model_dump(mode="json")` ;
    - `usage_by_task: dict[str, dict[str, float]] = {}`, avec les clés `input_tokens`, `output_tokens`, `calls` et `cost_usd`, tirées de `report.cost.by_task`.
  - `class SlotRecord(BaseModel)` avec les champs `id`, `zone_id`, `difficulty`, `type`, `replacement_of: str | None`, `status`, `attempts: int` et `history: list[AttemptRow]`.
  - `class AttemptRow(BaseModel)` avec les champs `attempt: int`, `candidate: dict[str, Any] | None` et `failures: list[dict[str, str]]` (clés `code` et `detail`).
  - `Totals` gagne quatre champs :
    - `first_pass_by_difficulty: dict[str, dict[str, int]]`, clés `slots` et `rejected`, sur les slots initiaux seulement (`replacement_of is None`), avec la règle de `assemble._first_attempt_failed` ;
    - `rejections_by_difficulty: dict[str, dict[str, int]]`, qui compte les codes d'échec de tous les historiques par difficulté du slot ;
    - `cost_per_delivered_usd: float | None` ;
    - `tokens_by_task: dict[str, dict[str, float]]`.
  - `deterministic_metrics` ajoute `cost_per_delivered_usd` seulement si `delivered > 0`.
  - `report_stem(report: SuiteReport, run: int | None = None) -> str` ajoute `_r{run}` quand `run` est donné.
  - `class MetricSpread(BaseModel): mean: float; min: float; max: float`.
  - `class RepeatSummary(BaseModel)` avec les champs `suite`, `date`, `config_hash`, `judge_skipped`, `runs: int`, `report_stems: list[str]` et `metrics: dict[str, MetricSpread]`.
  - `summarize_runs(reports: Sequence[SuiteReport]) -> RepeatSummary`. Métriques couvertes :
    - `delivery_rate` (des totaux) ;
    - `first_pass_rejection_rate` (moyenne par document, celle de `TUNING.md`) ;
    - `first_pass_rejection_rate_global` (rejets / demandées) ;
    - `cost_per_delivered_usd`, `generation_cost_usd`, `attempts_per_delivered`, `latency_p50_s` et `latency_p95_s` ;
    - chaque clé de `judge_averages` présente dans au moins un run, moyennée sur les runs qui l'ont.
  - `run_eval(suite, out_dir, settings, *, use_langsmith, use_judge=True, repeat: int = 1) -> Path`. Avec `repeat > 1`, il écrit les N rapports `<stem>_r{k}.{json,md}` puis `<stem>_x{N}.{json,md}`, et renvoie le chemin du Markdown de synthèse.
  - CLI : `quiztonic eval --suite mini [--no-judge] [--repeat N]`, avec `N ≥ 1`.
  - Markdown du rapport :
    - « Coût par question livrée » dans la synthèse ;
    - une section « Rejet au premier passage par difficulté » ;
    - une section « Rejets par motif et par difficulté » (tableau motif × difficulté) ;
    - une section « Tokens par tâche ».
  - Markdown de la synthèse : un tableau métrique / moyenne / min / max.

- [ ] **Step 1 : écrire les tests qui échouent**, avec le `QuizService` factice de `tests/support/service.py`.
  - `test_document_report_records_slots_and_questions` : les slots et leurs historiques (code et détail des échecs) apparaissent dans le JSON, ainsi que les questions livrées.
  - `test_totals_break_rejections_down_by_difficulty` : un slot moyen rejeté une fois sur `difficulty_matches` donne `rejections_by_difficulty["medium"]["difficulty_matches"] == 1` et `first_pass_by_difficulty["medium"] == {"slots": 1, "rejected": 1}`.
  - `test_cost_per_delivered_is_absent_when_nothing_is_delivered` (Review Focus 3).
  - `test_repeat_writes_one_report_per_run_and_a_summary` : `repeat=3` écrit `_r1`, `_r2`, `_r3` et `_x3`, et la synthèse donne la moyenne, le minimum et le maximum de `first_pass_rejection_rate`.
  - `test_summary_tolerates_a_failed_document_in_one_run` (Review Focus 4).
  - `test_eval_cli_repeat_option` : `--repeat 3` arrive jusqu'à `run_eval`, et `--repeat 0` est refusé.
- [ ] **Step 2 : lancer les tests.** Commande : `uv run pytest tests/unit/test_eval_runner.py tests/unit/test_eval_metrics.py -q`. Attendu : échec.
- [ ] **Step 3 : implémenter.** Le runner passe à `generate` un `on_slots` qui remplit une liste locale à chaque document, et convertit `AttemptRecord` en `AttemptRow` (la candidate via `model_dump(mode="json")`). Le chemin LangSmith (`run_experiment`) reçoit les mêmes champs, parce qu'il réutilise `_Evaluator`.
- [ ] **Step 4 : vérifier.** Commande : `uv run pytest -q && uv run mypy src evals && uv run ruff check .`. Attendu : tout passe.
- [ ] **Step 5 : commit** `feat(evals): record slot histories, break rejections down by difficulty and repeat runs`

---

### Point de contrôle C1 (contrôleur) : mesure de référence et calibration

- [ ] Lancer `uv run --env-file .env quiztonic eval --suite mini --no-judge --repeat 3`, en tâche de fond. Coût estimé : environ 0,30 $.
- [ ] Noter la synthèse `_x3` : moyenne, minimum et maximum du rejet au premier passage, du coût par question livrée et de la latence.
- [ ] Calibrer le seuil `COPY_RUN_MAX_WORDS` de la tâche 4, hors ligne, sur les JSON des 3 runs.
  - Méthode : pour chaque candidate d'un slot moyen ou difficile (tentatives rejetées et questions livrées), calculer la plus longue suite de mots consécutifs partagée entre chaque bonne option et les citations, avec la normalisation de la tâche 4.
  - Choisir le plus petit seuil qui attrape au moins la moitié des rejets `difficulty_matches` des slots moyens et difficiles, avec au plus un faux positif parmi leurs questions livrées.
  - Écrire la valeur et la courbe dans le journal. Si aucun seuil ne convient, sauter la tâche 4 et le noter.

---

### Task 3 : Retour enrichi à la régénération (1a)

**Files :**
- Modify : `src/quiztonic/generation/verifier.py` (`aggregate` : détail de `key_exact`)
- Modify : `src/quiztonic/generation/generator.py` (`generate_candidate` prend l'historique ; `_format_history`)
- Modify : `src/quiztonic/generation/nodes.py` (`generate` passe `history`, suppression de `feedback`)
- Modify : `src/quiztonic/llm/prompts/generation.md` (en-tête et consigne de la partie utilisateur)
- Test : `tests/unit/test_aggregate.py`, `tests/graph/test_graph.py`

**Interfaces :**
- Consumes : `AttemptRecord`, `SlotState["history"]` (tâche 1).
- Produces :
  - `generate_candidate(ctx, slot, *, previous: CandidateQuestion | None, history: Sequence[AttemptRecord]) -> CandidateQuestion` ;
  - `_format_history(history: Sequence[AttemptRecord]) -> str`, qui ignore les enregistrements sans candidate, numérote les blocs avec le numéro de tentative et renvoie une chaîne vide s'il ne reste rien.

- [ ] **Step 1 : écrire les tests qui échouent**
  - `test_key_exact_detail_names_each_option_with_the_verifier_rationale` : l'option 2 est `not_determinable`, avec la justification « the passages never date it ». Le détail contient `option 2`, le texte de l'option, `not_determinable` et cette justification. Format de chaque partie : `option {i} "{text}": verifier says {status}, declared {correct|incorrect}: {rationale}`, avec `; ` comme séparateur.
  - `test_regeneration_prompt_lists_every_rejected_attempt_oldest_first` : un slot rejeté sur `difficulty_matches`, puis sur `key_exact`. Le message utilisateur de la troisième génération contient `Attempt 1:` avant `Attempt 2:`, et chaque bloc liste ses `- code: detail`.
  - `test_failed_call_does_not_appear_in_regeneration_feedback` (Review Focus 1) : un essai rejeté, puis une expiration. Le retour du troisième essai ne contient que `Attempt 1:`.
- [ ] **Step 2 : lancer les tests.** Commande : `uv run pytest tests/unit/test_aggregate.py tests/graph -q`. Attendu : échec.
- [ ] **Step 3 : implémenter.** Dans `generation.md`, l'en-tête « Reasons the previous attempt was rejected (empty on the first attempt): » devient « Reasons earlier attempts were rejected, oldest first (empty on the first attempt): ». La dernière ligne devient : « Write the question now. If earlier attempts were rejected, produce a new question that fixes every listed reason of every attempt; you may test another fact of the main passages. »
- [ ] **Step 4 : vérifier.** Commande : `uv run pytest -q && uv run mypy src evals`. Attendu : tout passe.
- [ ] **Step 5 : commit** `feat(generation): feed every rejected attempt and per-option verifier reasons to regeneration`

---

### Task 4 : Pré-contrôle de recopie (1b)

**Files :**
- Modify : `src/quiztonic/generation/checks.py`
- Test : `tests/unit/test_checks.py`

**Interfaces :**
- Consumes : la valeur `COPY_RUN_MAX_WORDS` calibrée en C1 (reportée ici par le contrôleur avant l'envoi de la tâche).
- Produces :
  - `FailureCode` gagne `"copies_citation"` ;
  - `COPY_RUN_MAX_WORDS: int` ;
  - `longest_shared_run(text: str, quotes: Sequence[str]) -> int`.

- [ ] **Step 1 : écrire les tests qui échouent**
  - `test_medium_option_copying_a_citation_is_rejected` : une bonne option qui reprend `COPY_RUN_MAX_WORDS` mots consécutifs de la citation donne `Failure.code == "copies_citation"`. Le détail cite l'option et dit de reformuler, ou de demander une cause, une conséquence ou un exemple.
  - `test_hard_option_copying_a_citation_is_rejected`, dont le détail dit de combiner les faits de deux passages ou de demander une conclusion qu'aucune phrase n'énonce.
  - `test_easy_option_may_copy_its_citation`.
  - `test_run_just_below_threshold_passes` : `COPY_RUN_MAX_WORDS - 1` mots recopiés, pas d'échec.
  - `test_shared_run_ignores_case_accents_form_and_typographic_apostrophes` (Review Focus 2) : `longest_shared_run("La Déclaration des droits de l’homme", ["la déclaration des droits de l'homme"]) == 7`.
  - `test_distractor_copying_a_citation_is_not_checked` : seules les bonnes options sont contrôlées.
- [ ] **Step 2 : lancer les tests.** Commande : `uv run pytest tests/unit/test_checks.py -q`. Attendu : échec.
- [ ] **Step 3 : implémenter.**
  - Normalisation des mots :
    - `unicodedata.normalize("NFKC", …)` ;
    - remplacer `’ ‘ ʼ` par `'` ;
    - `casefold()` ;
    - puis `re.findall(r"\w+", …)`.
  - La plus longue sous-suite commune contiguë se calcule par programmation dynamique sur les listes de mots.
  - Le contrôle s'exécute dans `precheck`, après celui de `answer_unsupported` et avant celui de la langue, pour les slots `medium` et `hard`, sur chaque bonne option, contre toutes les citations résolues.
- [ ] **Step 4 : vérifier.** Commande : `uv run pytest -q && uv run mypy src evals`. Attendu : tout passe.
- [ ] **Step 5 : commit** `feat(generation): reject correct options that copy a cited sentence before verification`

---

### Point de contrôle C2 (contrôleur)

- [ ] `uv run --env-file .env quiztonic eval --suite mini --no-judge --repeat 3` (environ 0,30 $). Comparer avec C1. Garder les tâches 3 et 4 si le rejet au premier passage ne monte pas au-delà de l'écart observé en C1, et si le coût par question livrée baisse. Sinon, en annuler une par `git revert` et le noter.

---

### Task 5 : Réglage du raisonnement par rôle (2a)

**Files :**
- Modify : `src/quiztonic/config.py`
- Modify : `src/quiztonic/llm/openrouter.py`
- Modify : `src/quiztonic/llm/catalog.py`
- Modify : `src/quiztonic/observability/tracing.py`, `src/quiztonic/service.py`
- Modify : `evals/runner.py` (`config_hash`), `evals/report.py` (`SuiteReport.reasoning`, ligne du Markdown)
- Modify : `DESIGN.md` §13 (tableau), `.env.example`
- Test : `tests/unit/test_config.py`, `tests/unit/test_openrouter_adapter.py`, `tests/unit/test_catalog.py`, `tests/unit/test_eval_runner.py`, et le test de tracing existant

**Interfaces :**
- Produces :
  - `ReasoningEffort = Literal["none", "minimal", "low", "medium", "high", "xhigh", "max"]` dans `config.py` ;
  - `class ReasoningSettings(BaseModel): generation: ReasoningEffort | None = None; verification: ReasoningEffort | None = None; judge: ReasoningEffort | None = None` ;
  - `Settings.reasoning: ReasoningSettings` (variables `QUIZTONIC_REASONING__GENERATION`, `__VERIFICATION` et `__JUDGE`) ;
  - `OpenRouterStructuredModel(..., reasoning_effort: ReasoningEffort | None = None)`, qui transmet `ChatOpenRouter(reasoning={"effort": value})` seulement si la valeur est définie ;
  - `trace_metadata(..., reasoning: ReasoningSettings)`, qui ajoute la clé `"reasoning"` ;
  - `SuiteReport.reasoning: dict[str, str | None]`.

- [ ] **Step 1 : écrire les tests qui échouent**
  - `test_reasoning_settings_read_from_nested_env` et `test_unknown_reasoning_effort_is_rejected`.
  - `test_reasoning_effort_is_sent_only_when_set` : capturer les arguments de `ChatOpenRouter`. On attend `reasoning={"effort": "low"}` avec `low`, et `reasoning` absent ou `None` sans réglage.
  - Catalogue, avec un réglage défini :
    - `test_catalog_rejects_effort_outside_supported_efforts` ;
    - `test_catalog_rejects_none_on_mandatory_reasoning` ;
    - `test_catalog_rejects_effort_on_model_without_reasoning_control` (pas de `"reasoning"` dans `supported_parameters`, ou pas de `supported_efforts`) ;
    - `test_catalog_accepts_supported_effort_and_skips_check_when_unset`.
    - Chaque message nomme la tâche, le modèle et la variable `QUIZTONIC_REASONING__<TÂCHE>`.
  - `test_config_hash_unchanged_when_reasoning_unset_and_changed_when_set` (Review Focus 5) : la charge du hash ne contient la clé `reasoning` que si une valeur est définie.
  - `test_trace_metadata_carries_reasoning_settings`.
- [ ] **Step 2 : lancer les tests.** Commande : `uv run pytest tests/unit -q`. Attendu : échec.
- [ ] **Step 3 : implémenter.**
  - `build_model_set` passe `settings.reasoning.generation`, `.verification` et `.judge`.
  - Le catalogue lit, dans la ligne du modèle, `reasoning.supported_efforts` et `reasoning.mandatory`, ainsi que `supported_parameters`.
  - DESIGN §13 : ajouter la ligne `QUIZTONIC_REASONING__GENERATION`, `__VERIFICATION`, `__JUDGE` | vide (défaut du modèle) | Effort de raisonnement OpenRouter (`none` … `max`), validé contre le catalogue.
  - `.env.example` : ajouter ces trois variables, commentées.
- [ ] **Step 4 : vérifier.** Commande : `uv run pytest -q && uv run mypy src evals && uv run ruff check .`. Attendu : tout passe.
- [ ] **Step 5 : commit** `feat(llm): add a per-task reasoning effort setting validated against the OpenRouter catalog`

---

### Task 6 : Justifications courtes (2b)

**Files :**
- Modify : `src/quiztonic/llm/prompts/verification.md` (lignes 12 et 14)
- Modify : `src/quiztonic/llm/prompts/generation.md` (règle 9)
- Test : `tests/unit/test_prompts.py` (à créer s'il n'existe pas)

Texte exact :
- `verification.md`, ligne 12 : « - `rationale`: one short sentence (at most 20 words). »
- `verification.md`, ligne 14 : « Then judge four criteria, each as `passed` true or false with a `rationale` of one short sentence (at most 20 words). When a criterion fails, its rationale says exactly what to change: it is sent back to the author of the question. »
- `generation.md`, règle 9, début : « The explanation says in one or two sentences why the correct option(s) are right, in $language. » La suite de la règle ne change pas.
- `judge.md` ne change pas.

- [ ] **Step 1 : écrire les tests qui échouent.**
  - `test_verifier_asks_for_one_short_sentence_per_rationale` : le rendu de `verification` contient « at most 20 words ».
  - `test_judge_prompt_keeps_its_rationale_wording` : le rendu de `judge` contient encore « one or two short sentences ».
- [ ] **Step 2 : lancer les tests.** Attendu : échec.
- [ ] **Step 3 : modifier les deux prompts.**
- [ ] **Step 4 : vérifier.** Commande : `uv run pytest -q`. Attendu : tout passe.
- [ ] **Step 5 : commit** `feat(prompts): ask the verifier and the generator for shorter justifications`

---

### Point de contrôle C3 (contrôleur)

- [ ] Variante A, justifications courtes seules : `uv run --env-file .env quiztonic eval --suite mini --no-judge --repeat 3` (environ 0,30 $).
- [ ] Variante B, A plus un effort réduit : `QUIZTONIC_REASONING__GENERATION=low QUIZTONIC_REASONING__VERIFICATION=low uv run --env-file .env quiztonic eval --suite mini --no-judge --repeat 3` (environ 0,25 $).
- [ ] Si B fait monter le rejet au premier passage au-delà du bruit, mesurer chaque rôle séparément (environ 0,50 $).
- [ ] Retenir la variante pour la mesure finale avec juge (C5). Les valeurs retenues sont un réglage, pas du code : documenter la valeur recommandée pour ces modèles dans le journal et dans `.env.example`.

---

### Task 7 : Rubrique « moyen » opérationnelle et critère (d) de conformité (1c)

**Files :**
- Modify : `src/quiztonic/generation/generator.py` (`DIFFICULTY_DEFINITIONS["medium"]`)
- Modify : `src/quiztonic/llm/prompts/verification.md` et `judge.md` (ligne 17, critère (d), texte identique dans les deux)
- Modify : `PRD.md` F-10 (définition de « moyen »), Q-13 (tranchée)
- Test : `tests/unit/test_prompts.py`, `tests/unit/test_eval_runner.py` (le test de la version de rubrique existe déjà)

Texte exact :
- `DIFFICULTY_DEFINITIONS["medium"]` : « comprehension or application: answering requires understanding a main passage rather than spotting its words. The stem and the correct option say it in other words (never more than four consecutive words of the passage, except names and technical terms), or ask for a cause, a consequence or an example that the passage explains »
- Critère (d), dans `verification.md` et `judge.md` : « - difficulty_matches (d): the question meets the target difficulty ($difficulty: $difficulty_definition), judged from the reasoning needed to establish the correct option(s) from the passages, not from the length or the framing of the stem. »
- PRD F-10, en français : « **moyen** = compréhension ou application : répondre demande de comprendre un passage, pas d'en repérer les mots ; l'énoncé et la bonne réponse le disent avec d'autres mots (jamais plus de quatre mots consécutifs du passage, sauf noms et termes techniques), ou demandent une cause, une conséquence ou un exemple que le passage explique ».

- [ ] **Step 1 : écrire les tests qui échouent.**
  - `test_verifier_prompt_never_mentions_lower_levels` : pour les cibles `medium` et `hard`, le rendu de `verification` en minuscules ne contient ni « easy » ni « recall ». Ce test fige la leçon des itérations 1 à 3, 5 et 6 de `TUNING.md`.
  - `test_medium_definition_is_operational` : `target_definition("medium", "single")` contient « other words » et « cause ».
  - `test_judge_and_verifier_share_criterion_d` : la ligne (d) est identique dans les deux rendus.
- [ ] **Step 2 : lancer les tests.** Attendu : échec.
- [ ] **Step 3 : appliquer les textes ci-dessus.** Le prompt du générateur, ses consignes « How to reach each level » comprises, ne change pas.
- [ ] **Step 4 : vérifier.** Commande : `uv run pytest -q && uv run mypy src evals`. Attendu : tout passe.
- [ ] **Step 5 : commit** `feat(prompts): make the medium level operational and check difficulty as conformity`

---

### Point de contrôle C4 (contrôleur)

- [ ] `uv run --env-file .env quiztonic eval --suite mini --no-judge --repeat 3`, avec la variante de raisonnement retenue en C3 (environ 0,30 $).
- [ ] Garder la tâche 7 seulement si le rejet au premier passage baisse au-delà de l'écart observé en C1 et C2. Sinon, `git revert` du commit de la tâche 7, et Q-13 reste ouverte avec le constat.

### Point de contrôle C5 (contrôleur) : mesure finale avec juge

- [ ] `uv run --env-file .env quiztonic eval --suite mini`, avec les réglages retenus (environ 0,65 $).
- [ ] Garde-fous :
  - fidélité et exactitude de la clé à 100 % ;
  - difficulté ≥ 85 % ;
  - distracteurs pas plus de 7 points sous 80,6 % ;
  - livraison ≥ 97 % ;
  - p95 ≤ 90 s.
- [ ] En cas d'échec, un run avec juge sur la configuration de C2 pour localiser l'étape fautive (environ 0,65 $), puis revert de cette étape.

---

### Task 8 : Journal et changelogs

**Files :**
- Create : `evals/results/COST.md` (journal de ce tour, même forme que `TUNING.md`)
- Modify : `PRD.md` (changelog 0.6 ; Q-13 ; cible de rejet au premier passage, si elle change)
- Modify : `DESIGN.md` (changelog 0.7 ; décisions C-17 et suivantes : historique des tentatives, pré-contrôle de recopie, réglage du raisonnement, justifications courtes, et 1c s'il est gardé ; tableau des risques, ligne « Rejets de difficulté et de distracteurs dominants » ; §9 pour le retour de régénération)
- Modify : `README.md`, seulement si une section décrit les métriques d'eval ou les réglages

- [ ] **Step 1 : écrire `COST.md`.**
  - Un tableau par point de contrôle (C1 à C5), avec les colonnes : configuration, hypothèse, changement, livraison, rejet au premier passage (moyenne, min–max), rejets par motif et par difficulté, coût par question livrée, p50 et p95, retenue.
  - La courbe de calibration du seuil de recopie.
  - Une conclusion sur les gains, et sur ce qui dépend du modèle (les valeurs d'effort).
- [ ] **Step 2 : mettre à jour les changelogs et les décisions, en citant les commits.**
- [ ] **Step 3 : vérifier.** Commande : `uv run pytest -q`. Attendu : tout passe ; les documents ne cassent aucun test.
- [ ] **Step 4 : commit** `docs: record the cost-lever round in PRD 0.6, DESIGN 0.7 and the evaluation journal`

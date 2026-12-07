# LangSmith: what to do with it for the demo, and what it does not replace

> **Status as of 2026-12-07**: steps 1 to 4 implemented, one PR per step: real cost and configuration fingerprint in traces (DESIGN 0.50, C-56); document text masked by default (0.52, C-57); demo review figures as feedback (0.53); bench runs mirrored as experiments (0.54, C-58). Testers' feedback does not go to LangSmith: there is no hosted instance, everyone runs the repository with their own keys. The four `dev` latency runs (reference `47c6db2c`, hedging `801e2fcf` ×3) are published in the dataset `quiztonic-bench-v1-dev`. Workspace settings (usage alert, old datasets, alerts): not applied, awaiting the maintainer's decision.

| | |
|---|---|
| **Date** | 2026-12-07 |
| **Question** | How should QuizTonic use LangSmith: (a) to observe the product (API, hosted demo); (b) do its model and prompt testing features do better than the quality bench? |
| **Basis** | DESIGN 0.47 (§14, C-7, C-21, C-29, C-30, C-37), SDK `langsmith` 0.16.2, LangSmith documentation read on 2026-12-07 (pages cited by short path: `/langsmith/cost-tracking` = `https://docs.langchain.com/langsmith/cost-tracking`) |
| **Workspace** | Read without changing anything, through the LangSmith MCP server: projects, usage limits, retention, rules, alerts, datasets, price tables, billed usage |
| **Spend** | $0: no model call, no trace sent |

## 1. In short, for the maintainer

**What we keep as is.** The quality bench remains the tool that decides. It does things LangSmith does not: frozen, verified documents, refusal to compare two runs that did not read the same text, spending cap, a cache that replays calls already paid for, confidence intervals, results versioned in git, and all of it offline. LangSmith computes no confidence interval and knows neither our caps nor our cache (§5).

**What we adopt, in four steps (§7).**

1. **The real cost in LangSmith** (half a day). Today LangSmith shows a zero cost for our three default models: its price table does not recognise OpenRouter's model names. We will send it the real cost OpenRouter bills, the one in our reports. Cost dashboards and alerts then become correct, with no price table to maintain. We also add the bench's configuration fingerprint to each trace, to link a real quiz to the measured configuration.
2. **Hide document content in traces** (one day), before people from the owner's circle send their own documents. Today the traced model calls contain excerpts of the document and the questions produced. Masking (F-31, planned but not done) keeps the structure, timings, costs and rejection codes, without the text.
3. **Testers' feedback** (one day). A thumbs up or down per question on the demo page, attached to the quiz trace. The reviews the maintainer already does in review mode would be copied there as figures. Feedback does not count against the trace quota.
4. **Bench runs in LangSmith's comparison view** (one day), through a free command that uploads a run already made, without re-running it. Each document becomes a row there, with its scores, and LangSmith colours in red and green what regresses or improves. It is the portfolio showcase, not the decision tool.

**What we do not adopt.** Launching measurements from LangSmith (`evaluate`), automatic judges on every real quiz, the Prompt Hub as the source of prompts, the pytest plugin, annotation queues for testers, and Insights, reserved for paid plans (§6).

**Quota and cost.** The whole plan uses about 300 to 500 traces a month: the demo's quizzes (one trace each), plus one trace per document for each bench run uploaded (3 for a `smoke`, 16 for a `dev`). The free plan gives 5,000. The risk remains November's: a tool that traces thousands of isolated calls. The current rule (no command traces without `--langsmith`) covers it and stays in place.

**What the maintainer must decide (§8).**

- **Raise the December limit?** The workspace is capped at 5,371 traces a month, a limit the maintainer set on 2026-10-27, and December already counts 5,404. Without a change, no quiz is traced before 1 January. Raising the limit to 6,500 would cost at most $2.79 more this month.
- **LangSmith's region.** It cannot be read here (it is in `.env`). If it is the US region, the documents of the owner's circle would pass through it. With masking, only their structure remains; an organisation in the EU region would be cleaner for an open demo.
- **Four small workspace settings**, which Claude can apply after the maintainer's approval: a usage alert at 80% of the limit, deleting the four old experiment datasets (late November and early December), an alert on the error rate, and one on cost, the latter after step 1.

## 2. The workspace today (read only)

- **A single personal workspace, shared with another of the owner's projects.** Projects: `quiztonic`, `evaluators`, and four projects of the other application. The two applications share the same monthly limit: a spike in the other one can cut QuizTonic's traces, and vice versa.
- **Usage limits set by the maintainer on 2026-10-27**: 5,371 traces a month, of which 5,055 in extended retention; no alert threshold set. The free tier of the Developer plan is 5,000 traces a month, and it blocks automatically only when no payment method is on file (`/langsmith/usage-and-billing`, "Plan-level monthly unique traces limit"). Billed usage appears in the billing API (a few units a month): a payment method is therefore probably on file, and it is the maintainer's own limit that blocks.
- **December**: 5,404 traces at 2026-12-04, of which 4,945 on 2 December (the replay tools before the C-29 fix); nothing since 4 December. The limit is reached, so further traces are refused by LangSmith (error 429), including those of API quizzes.
- **Price, deduced from billing**: December's "Extended Trace Upgrades" line is exactly 151 extended traces × $0.0025. The extra cost of an extended trace is therefore $2.50 per 1,000 traces, and the price of a base trace beyond the free tier is probably the same. The documentation does not give these prices: they are on the pricing page.
- **Retention**: default setting (`is_custom: false`), i.e. 14 days for base traces and 180 days for extended traces (`/langsmith/usage-and-billing`, table of durations; 400 days before September 2026).
- **Displayed cost**: across the 92 quizzes traced in November and December, the total cost is 0 at trace level. Per model, it is null (`null`) for `anthropic/claude-haiku-5.5`, `openai/gpt-oss-120b` and `deepseek/deepseek-v4-flash-0731`, our three default models. The built-in price table expects `claude-haiku-5-5` (with hyphens) or `anthropic/claude-haiku-5-5`, whereas OpenRouter writes `claude-haiku-5.5`. A few trial models have a cost, computed from public prices and not from what OpenRouter billed.
- **Timing**: across these 92 quizzes, p50 51 s, p99 120 s; 3 errors (3%).
- **Nothing else set**: no automatic rule, no alert, no custom price. Four experiment datasets remain from the old `aevaluate` commands (`quiztonic-mini-*`, `quiztonic-bench-v1-*`), retired on 2026-12-04, and an `evaluators` project (300 traces of their evaluators).

## 3. Observing the product: what we have, what is missing

### 3.1 Trace shape: good

One trace per quiz, `quiz_generation`, whose identifier is the `trace_id` returned to the client ([operations.md](../operations.md), former DESIGN §14; C-29). Document reading and the index send only a summary. The graph sits below, one subtree per question, with each model call tagged `task:*`. This is the shape LangSmith recommends: one root run per request, children per step, metadata for filtering (`/langsmith/add-metadata-tags`, `/langsmith/filter-traces`). Nothing to change in the shape.

### 3.2 Metadata: add what links a quiz to the bench

What we already have on the root run (N-18): request and key identifiers, document fingerprint, options, models, reasoning, seed, application version, prompt and rubric versions; at the end of generation, the cost per task (C-7), the number of questions delivered and requested, the reason for a partial quiz.

What is missing:

- **`config_hash`**, the bench's configuration fingerprint (`evals/runner.py`). It allows filtering the real quizzes of the configuration measured by a given run. Its computation must move into the product package (`observability/`): the `api` layer must not import `evals`. A test checks that the fingerprint stays identical, otherwise the names of runs already made would no longer match.
- **Simple numeric values to group by**: `latency_s`, `delivery_rate`, `first_pass_rejections`, and an `over_n7` flag (more than 90 s). LangSmith's filter compares numbers only in `metadata` (`/langsmith/filter-traces`, "Match a JSON key").
- **The same keys on model calls**: LangSmith does not propagate the root run's metadata to its children (`/langsmith/dashboards`, note under "Group by"). Passing them in the graph's LangChain configuration (`graph_config`), which does propagate to child runnables, allows grouping calls by configuration and by difficulty level.

### 3.3 Cost: send OpenRouter's cost, not a price table

C-7 set aside LangSmith's price tables: OpenRouter bills the real cost, prompt cache and provider keys included (`llm/costs.py`), and our reports use it. But LangSmith knows nothing of it. The `ChatOpenRouter` adapter sends it the provider (`openrouter`), the model name and the token counts. The cost itself stays in `response_metadata` (`langchain_openrouter/chat_models.py`), and LangSmith does not read it. Hence the zero cost noted in §2.

LangSmith accepts a cost sent directly, for any run type, in `usage_metadata.total_cost` (`/langsmith/cost-tracking`, "Other runs: Send costs" and "LLM calls: Send costs directly"). SDK 0.16.2 allows it through `run.set(usage_metadata=...)`. Proposal:

- **Safe**: write the quiz's real cost (`CostTracker`) to `usage_metadata.total_cost` of the root run, in addition to the current metadata. The trace's sum becomes correct, which is enough for cost dashboards and alerts.
- **To check during step 1**: the cost per model call. It would mean adding `input_cost`, `output_cost` and `total_cost` to the `usage_metadata` of the message returned by the adapter. Nothing guarantees that LangSmith reads these fields in the message of a LangChain run: one real traced quiz will tell (about $0.01).
- **Set aside**: custom prices for our five models. They would need updating at every model change, would ignore the cache discount and provider keys, and LangSmith does not recompute traces already received (`/langsmith/cost-tracking`).

### 3.4 Dashboards and alerts

- **Dashboard**: LangSmith generates one per project (trace count, error rate, tokens, cost, feedback scores), and others can be created. Its charts give latency as mean, p50 or p99, can be grouped by tag or by metadata key, and filtered (`/langsmith/dashboards`). Proposal, once step 1 is done: a "QuizTonic demo" dashboard on `quiz_generation` runs, with the number of quizzes, p50 and p99 latency, error rate, cost per quiz, share of quizzes delivered in full, and testers' scores, grouped by `config_hash`. No code: a workspace setting, to apply after the maintainer's approval.
- **Alerts**: they cover run count, cost, errors (count or percentage), feedback scores and mean latency, over a 5- or 15-minute window. They go to Slack, PagerDuty or a webhook (`/langsmith/alerts`). **A "p95 > 90 s" alert does not exist**: only mean latency is offered. For a low-traffic demo, two alerts are enough: `quiz_generation` error rate above 20% over 15 minutes, and cost above $0.50 over 15 minutes (a loop or abuse). The cost alert only makes sense after step 1. N-7 (90 s) is tracked in the bench and on the dashboard, not by an alert.
- **Insights** (automatic grouping of traces by theme): reserved for the Plus and Enterprise plans (`/langsmith/insights`). No.

### 3.5 Retention

14 days for a base trace is a good default for third-party documents: nothing stays long. Two pitfalls to know:

- **Feedback sent by the SDK moves the trace to extended retention** (180 days, paid beyond the tier): `create_feedback` has `extend_trace_retention=True` by default in SDK 0.16.2, whereas the documentation implies it must be requested (`/langsmith/usage-and-billing`, "Data retention auto-upgrades"). It will have to be set explicitly to `False`.
- **Automatic rules and online evaluators also extend retention by default.** One more reason not to create any (§6).

Experiments uploaded from the bench are in extended retention by default (`/langsmith/upload-existing-experiments`, example response with `"trace_tier": "longlived"`). They contain only the bench's openly licensed documents, which is not a problem.

### 3.6 Content masking (F-31): to do before opening the demo

Today the root run, reading and the index are summarised, but **each traced model call contains the prompt (passages of the document) and the response (the questions)**. [operations.md](../operations.md) says so, and it is acceptable for the owner's documents. It no longer is for those of the owner's circle.

What LangSmith offers (`/langsmith/mask-inputs-outputs`, `/langsmith/conditional-tracing`):

- `LANGSMITH_HIDE_INPUTS` and `LANGSMITH_HIDE_OUTPUTS`: hide everything, everywhere, including our summaries. Too blunt.
- `Client(hide_inputs=fn, hide_outputs=fn)` or `create_anonymizer`: a function applied to each run before sending.
- `tracing_context(replicas=[{"project_name": ..., "updates": {"inputs": {}, "outputs": {}}}])`: masking per request. The documentation warns that `updates` may be ignored if the replica targets the same project as the active trace: fragile.
- In LangSmith itself, the `runs:read-inputs` and `runs:read-outputs` permissions hide content from other members. Useless here: the only member is the maintainer.

Proposal: a `QUIZTONIC_TRACING__CONTENT` setting with two values.

- `masked`, the default: a `Client` whose `hide_inputs` and `hide_outputs` functions keep the structure, message roles, numbers, booleans and a closed list of short fields (rejection codes, verdicts, levels), and replace any other text by its length (`"<masked text: 1,234 characters>"`).
- `full`: nothing is masked. The maintainer uses it for the owner's own documents, for example with `make demo`.

A single policy per process, simple to test. An offline test (`tests/support/tracing.py`, `capture_runs`) generates a quiz and checks that no run sent contains an excerpt of the document, like the logs test (N-19). To check along the way: that LangChain's LLM runs do go through this same client. The LangChain tracer takes the SDK's default client, which the setting must therefore replace.

## 4. Testers' feedback

### 4.1 What LangSmith offers

- **Feedback on a trace**: `client.create_feedback(trace_id=..., run_id=..., key=..., score=..., value=..., comment=...)`. With `trace_id`, the Python client sends it in the background (`/langsmith/attach-user-feedback`). Feedback is not a trace: it does not count against the quota.
- **Presigned links**: a time-limited link (3 hours by default) that a browser calls directly, without a key (`/langsmith/presigned-feedback-tokens`).
- **Annotation queues**: a queue of traces to review in the interface, with a rubric (`/langsmith/annotation-queues`).
- **Dashboards and alerts** on feedback scores (§3.4).

### 4.2 Proposal

- **For the owner's circle: a demo route, not a presigned link.** The page sends to `POST /demo/feedback` (outside the OpenAPI contract, like `/demo/reviews`) a thumb per question and, optionally, one of a few labels ("the correct answer is wrong", "two possible answers", "off topic"). The server calls `create_feedback` on the quiz trace with `extend_trace_retention=False`, and writes a log line without content. Compared with presigned links: no call from the browser to a third party, it also works with tracing off (only the log remains), we keep control of the rate, and the API contract does not move.
  - Keys: `user_question_ok` (score 0 or 1; the question index in `value`) and `user_problem` (category).
  - No free comment in `masked` mode: it would often quote the document.
- **For the maintainer's review mode: keep `.reviews/` as the source, copy its figures.** The local folder remains the reference: it keeps the document, it works offline, and `quiztonic reviews summary` reads it. When a review is saved, we also send on the trace (the `trace_id` is in the saved `QuizResult`): the share of options judged correct (`review_correct_rate`), the number of defects per label, and the perceived difficulty. These figures then appear on the dashboards, next to the configuration and the cost.
- **No annotation queue for testers.** With content masked, a queue has nothing to show. And the maintainer does not want long human annotation: Claude remains the bench's reference annotator.
- **Consent.** Before sending, the page says: "Your document is used to generate the quiz; it is not kept. The quiz's run (timings, cost, steps, without the text) and your feedback are recorded in LangSmith, at LangChain, for 14 days." The README ("where your data goes") is updated in the same PR.

## 5. Testing models and prompts: LangSmith versus the bench

### 5.1 What LangSmith offers (checked on 2026-12-07)

- **Datasets** versioned by date tag (`as_of`), with splits, metadata and attachments, kept with no time limit (`/langsmith/manage-datasets`, `/langsmith/manage-datasets-programmatically`, `/langsmith/evaluate-with-attachments`).
- **Experiments** through `evaluate` or `aevaluate` (`num_repetitions`, `max_concurrency`, `metadata`, `upload_results=False` to send nothing), with code evaluators, LLM judges (openevals), summary evaluators and pairwise comparison (`evaluate_comparative`) (`/langsmith/evaluate-llm-application`, `/langsmith/repetition`, `/langsmith/llm-as-judge-sdk`, `/langsmith/evaluate-pairwise`, `/langsmith/local`). Each example makes a trace; evaluators are traced in an `evaluators` project unless `disable_evaluator_tracing=True` (hence the 300 traces in §2).
- **Comparison view**: rows coloured red or green depending on whether they regress or improve against a chosen experiment, row counts per score, metadata filters, side-by-side diffs, charts across experiments (`/langsmith/compare-experiment-results`, `/langsmith/analyze-an-experiment`). **No statistical test**: no confidence interval, no p-value.
- **Prompt Hub and Playground**: prompts versioned by commit, `staging` and `production` tags, trials in the Playground. An "OpenAI-compatible" endpoint is set there by its URL; OpenRouter should work, not checked (`/langsmith/manage-prompts`, `/langsmith/playground-model-providers`). Keeping prompts in git and pushing a copy to the Hub has no dedicated feature: the documentation describes the opposite direction, from the Hub to GitHub (`/langsmith/prompt-commit`).
- **pytest plugin**: `@pytest.mark.langsmith` turns each test into an example and each run into an experiment; `LANGSMITH_TEST_TRACKING=false` sends nothing (`/langsmith/pytest`).
- **Online evaluators**: judges that score a sample of production traces, with a sampling rate. They extend the retention of scored traces by default (`/langsmith/online-evaluations-llm-as-judge`, `/langsmith/usage-and-billing`).
- **Upload an experiment made elsewhere**: `POST /api/v1/datasets/upload-experiment` creates an experiment from results already computed (inputs, outputs, scores, start and end of each row), in an "externally managed" dataset created by the same call (`/langsmith/upload-existing-experiments`). SDK 0.16.2 does not wrap it: a direct HTTP call. Tokens and cost are not accepted: they go into scores or metadata.

### 5.2 Honest comparison

| Criterion | Quality bench (current) | LangSmith alone |
|---|---|---|
| Input reproducibility | Documents frozen by SHA-256, fingerprint of the text read, refusal to replay or compare on a different text (C-34) | Dataset versioned by date, with no notion of text read and no refusal |
| What is compared | The whole product (reading, plan, generation, verification, replacements) per document, seeded plan | Whatever the target function does; `QuizService.generate` could be put there |
| Cost of a run | `--budget-usd` cap checked before and between documents, prior estimate, a cache that replays paid calls (C-30) | No cap; `LANGSMITH_TEST_CACHE` caches HTTP calls for the pytest plugin, with no per-repetition space |
| Decision | `quality compare`: paired gap per document, t and bootstrap intervals, thresholds and verdict fixed in advance | Red and green colours per row, with no statistical test |
| Judge | Calibrated against a reference (C-28), on request | Generic LLM judges, to calibrate yourself |
| Results | JSON and Markdown versioned in git, re-read by replays | In the SaaS; experiments kept 180 days |
| Offline, free | Yes, except model calls | No; each example uses a trace |
| Quota | None | One trace per example and per repetition, plus evaluators: a `dev` with 3 repetitions and 2 traced evaluators makes about 150 traces |
| Reading, sharing, portfolio | Markdown reports | Very good: comparison view, charts, public links |

Conclusion: LangSmith does not test our models and prompts better. It shows them better. The bench decides: it knows the text read, the budget, the cache and the statistics. LangSmith presents runs already made. This is the hybrid adopted (§7, step 4): no regeneration, no model spend, and C-21 and C-29 remain true.

### 5.3 A bench run in LangSmith: the shape

- **Dataset**: `quiztonic-bench-v1-<tier>[-<profile>]`, externally managed, created on the first upload. One row per document, with a stable identifier (`uuid5` of the document identifier), so that the comparison view aligns the same documents from one run to the next. Inputs: identifier, language, format, genre, contamination, number of questions and requested distribution; never the text, which is in git.
- **Experiment**: named like the run (`2026-12-07_dev_47c6db2c_nojudge`), with its pins as metadata (`config_hash`, core, profile, commit, models, prompt versions, text read, "Ref." if it is a reference).
- **Scores per document**: `delivery_rate`, `coverage`, `citations_valid`, `first_pass_rejection_rate`, `cost_per_delivered_usd`, `latency_s`, share of answers grounded in their citation; the judge's scores if it ran.
- **Summary scores**: those of the report, p95 included.
- **Outputs**: the delivered questions, readable in the side-by-side view. The bench documents are under open licences.
- **Start and end of each row**: the document's latency. The report keeps only the duration per document, and the API requires each row to fit within the experiment's window: we rebuild consistent times from the run's start and the durations, without claiming real times. The run's report remains the reference.
- **Quota**: one extended trace per row: 3 for a `smoke`, 16 for a `dev`, 33 for a `full`. Uploading the existing references (about ten runs) makes about 150 traces.

## 6. What we do not adopt, and why

| Feature | Why not |
|---|---|
| `evaluate` / `aevaluate` as the bench launcher | Already tried then retired (C-29): no stop at the cap between two documents, no per-repetition cache, no refusal on a different text read, extra evaluator traces |
| Online evaluators (judge on every real quiz) | The verifier already judges each question before delivery; one more judge costs about $0.02 per question, extends retention by default and has no content to read once masking is in place |
| Prompt Hub as the source of prompts | Prompts are versioned files whose fingerprint enters `config_hash`: two sources would contradict each other. The Playground remains useful for an occasional trial by the maintainer, without code |
| pytest plugin | Our tests run offline with scripted models; the plugin would send traces or do nothing (`LANGSMITH_TEST_TRACKING=false`) |
| Annotation queues for testers | Nothing to read once content is masked; no long human annotation (the maintainer's decision) |
| Insights | Plus and Enterprise plans only |
| Custom prices for our models | OpenRouter's real cost is better, and maintenance-free (§3.3) |
| Trace sampling (`LANGSMITH_TRACING_SAMPLING_RATE`) | Would lose real quizzes; the demo's volume is low (C-29) |

## 7. Step-by-step integration plan

Each step gets its own PR, with `make lint typecheck test` green, and updates the reference pages ([operations.md](../operations.md), former DESIGN §14; C-7 or C-29 in [decisions.md](../decisions.md) if needed) and [status.md](../status.md). The order matters: step 2 must precede any opening of the demo to third parties.

### Step 0: workspace settings (maintainer, 10 minutes, no code)

See the decisions in §8. Claude can apply them through the LangSmith MCP server after a written approval for each.

### Step 1: cost and useful metadata (half a day)

- **Files**:
  - `src/quiztonic/observability/tracing.py`: `config_hash` moved here, `trace_metadata` completed, metadata propagated through `graph_config`;
  - `src/quiztonic/service.py`: `run.set(usage_metadata={"total_cost": ...})` on the root run, final numeric metadata;
  - `evals/runner.py`: re-exports `config_hash`;
  - [operations.md](../operations.md) (former `DESIGN.md` §14) and C-7: the cost is also sent to LangSmith.
- **Tests**:
  - `tests/unit/test_tracing.py`: the root run carries `usage_metadata.total_cost` equal to the report's cost, `config_hash` and the numeric values;
  - `tests/api/test_tracing.py`: still a single root per quiz;
  - a test checks that `config_hash` gives the same fingerprint as before on a fixed configuration.
- **Real check**: one traced quiz (about $0.01), then reading through the LangSmith MCP server: non-zero cost, grouping by `config_hash`. The same quiz settles the question of cost per call (§3.3).
- **Quota**: no extra trace.

### Step 2: content masking, F-31 (one day, before opening the demo)

- **Files**:
  - `src/quiztonic/config.py`: `TracingSettings.content: Literal["masked", "full"] = "masked"`;
  - `src/quiztonic/observability/masking.py`: new module, `hide_inputs` and `hide_outputs` functions with an allow-list of fields;
  - `src/quiztonic/wiring.py`: the default LangSmith client is replaced once at startup;
  - `start_demo.sh`: `full` for the owner's documents, configurable;
  - `README.md` (where your data goes), [operations.md](../operations.md) (former `docs/EXPLOITATION.md` §5), `.env.example`, former DESIGN §14; F-31 in [product.md](../product.md) moves to delivered.
- **Tests**:
  - a scripted quiz with a sample document: no captured run (`capture_runs`) contains a sentence of the document, in `masked` mode; in `full` mode, the content is there;
  - rejection codes and numbers remain readable.
- **Quota**: no extra trace.

### Step 3: testers' feedback (one day)

- **Files**:
  - `src/quiztonic/api/feedback.py`: new, `POST /demo/feedback`, outside OpenAPI, client key required, mounted only with the demo;
  - `src/quiztonic/api/review.py`: copies a review's figures;
  - `src/quiztonic/observability/feedback.py`: a single place that calls `create_feedback` with `extend_trace_retention=False`, and does nothing when tracing is off;
  - `src/quiztonic/api/static/demo.html`: thumbs, labels, consent text;
  - [api.md](../api.md) (former DESIGN §12.6) and [operations.md](../operations.md) (former DESIGN §14).
- **Tests**:
  - route: validation, size limit, key required, 404 outside the demo;
  - the feedback goes to the right `trace_id` (in-memory client);
  - the log contains neither text nor comment;
  - OpenAPI unchanged.
- **Quota**: no trace (feedback is not one).

### Step 4: bench runs in LangSmith (one day)

- **Files**:
  - `src/quiztonic/cli/measure/publish.py`: new, `quiztonic quality publish RUN... [--yes]`. Without `--yes`, it shows what would be sent and the number of traces; it refuses a run already uploaded (existing experiment name) and never launches a model;
  - `evals/bench/publish.py`: building the request body from a run's JSON;
  - `Makefile`: `make quality-publish RUN=...`;
  - the `.claude/skills/benchmark` skill: when to publish (references and milestone runs, not every trial);
  - [quality-bench.md](../quality-bench.md) (former DESIGN §15.1) and C-29: a LangSmith experiment comes back, as a mirror of the reports, never as the measure.
- **Tests**:
  - the request body built from a recorded run: stable row identifiers, scores, times within the window;
  - the HTTP call mocked with `respx`;
  - without `--yes`, nothing is sent;
  - the command requires `LANGSMITH_API_KEY` and says so;
  - an entry in `tests/unit/test_cli_tracing.py`.
- **Quota**: 3 to 33 extended traces per uploaded run; about 150 to upload the existing references.

### Step 5, later: dashboard and alerts (settings, one hour)

After step 1 and the maintainer's approval: the "QuizTonic demo" dashboard and the two alerts of §3.4, created through the LangSmith MCP server. No code. A public link to an experiment or a dashboard can serve the portfolio.

### What the whole plan costs

- **Effort**: about 4 days of Claude's work.
- **Model calls**: about $0.06 (a few traced quizzes to check).
- **Quota**: 300 to 500 traces a month in normal operation.
- **LangSmith**: nothing as long as we stay under the free tier; beyond it, about $2.50 per 1,000 traces (deduced price, §2).

## 8. Decisions and settings proposed to the maintainer

Nothing has been changed in the workspace. Each row awaits the maintainer's approval.

| # | Proposal | Why | Cost |
|---|---|---|---|
| 1 | Monthly trace limit: from 5,371 to 6,500, right away | December has been blocked since 2026-12-02: no quiz is traced any more, neither the demo nor step 1's checks | At most 1,129 more traces, about $2.79 this month |
| 2 | Usage alert threshold at 80% of the limit | No longer discover the block after the fact | Free |
| 3 | Check the region (empty `LANGSMITH_ENDPOINT` = US); if US, consider an organisation in the EU region for the open demo | Third-party documents; GDPR | New key, projects to recreate |
| 4 | Delete the four old experiment datasets (`quiztonic-mini-*`, `quiztonic-bench-v1-*`) | They date from the retired commands and would be confused with step 4's mirror | Free, irreversible |
| 5 | Keep the default retention (14 days for base traces) | Good default for third-party documents | Free |
| 6 | After step 1: alerts "error rate > 20%" and "cost > $0.50 in 15 minutes"; channel to choose (Slack, webhook) | See an outage or abuse of the demo | Free |
| 7 | Separate the other application and QuizTonic (another workspace, or per-project limits if they exist) | They share the same monthly limit | Depends on the plan |

## 9. Sources

LangSmith documentation (`https://docs.langchain.com` + path), read on 2026-12-07:

- **Observability**:
  - cost: `/langsmith/cost-tracking`;
  - masking and conditional tracing: `/langsmith/mask-inputs-outputs`, `/langsmith/conditional-tracing`, `/langsmith/redact-secrets`, `/langsmith/security-overview`;
  - metadata and filters: `/langsmith/add-metadata-tags`, `/langsmith/filter-traces`;
  - dashboards, alerts, Insights: `/langsmith/dashboards`, `/langsmith/alerts`, `/langsmith/insights`;
  - regions: `/langsmith/regions-faq`.
- **Quota and billing**: `/langsmith/usage-and-billing` (retention durations, monthly limits, automatic retention extension), `/langsmith/billing`.
- **Feedback**: `/langsmith/attach-user-feedback`, `/langsmith/presigned-feedback-tokens`, `/langsmith/annotation-queues`.
- **Evaluation**:
  - datasets: `/langsmith/manage-datasets`, `/langsmith/manage-datasets-programmatically`, `/langsmith/evaluate-with-attachments`;
  - experiments: `/langsmith/evaluate-llm-application`, `/langsmith/repetition`, `/langsmith/local`, `/langsmith/evaluate-existing-experiment`;
  - judges and pairs: `/langsmith/llm-as-judge-sdk`, `/langsmith/evaluate-pairwise`;
  - comparison: `/langsmith/compare-experiment-results`, `/langsmith/analyze-an-experiment`;
  - uploading experiments made elsewhere: `/langsmith/upload-existing-experiments`;
  - pytest plugin and online evaluators: `/langsmith/pytest`, `/langsmith/online-evaluations-llm-as-judge`, `/langsmith/evaluators`, `/langsmith/rules`.
- **Prompts**: `/langsmith/manage-prompts`, `/langsmith/manage-prompts-programmatically`, `/langsmith/prompt-commit`, `/langsmith/playground-model-providers`.

Code read:

- `langsmith` 0.16.2: `Client.create_feedback`, with `extend_trace_retention=True` by default; `RunTree.set(usage_metadata=...)`; `evaluate` (`upload_runs`, `disable_evaluator_tracing`); no wrapper for `upload-experiment`;
- `langchain-openrouter` 0.3.0: `ls_provider="openrouter"`, cost in `response_metadata` only.

Workspace: read through the LangSmith MCP server on 2026-12-07 (projects, usage limits, retention setting, billed usage for November and December, usage per day and per project, `quiztonic` project run statistics per model, rules, alerts, datasets, price tables).

# Models and costs

How QuizTonic reaches its models and accounts for what they cost: the model port and its OpenRouter implementation, routing per task, the catalog validation at startup, the data policy, cost tracking, and the cost and latency figures. For a short tour, read [Models and costs](README.md#models-and-costs) in the guide first; the current default models are in [status.md](status.md#default-configuration).

> Formerly `DESIGN.md` §10 (model access: 10.1 → [Model port and implementation](#model-port-and-implementation), 10.2 → [Routing per task](#routing-per-task), 10.3 → [Startup validation](#startup-validation), 10.4 → [Data policy](#data-policy)) and §11 (costs and latency: 11.1 → [Cost tracking](#cost-tracking), 11.2 → [Cost estimate for the reference quiz](#cost-estimate-for-the-reference-quiz), 11.3 → [Latency](#latency)). Identifiers: `F-n`, `N-n`, `Q-n` are in [product.md](product.md); `D-n` and `C-n` in [decisions.md](decisions.md).

## Model port and implementation

```python
class StructuredModel(Protocol):
    async def ainvoke(self, messages: list[BaseMessage], schema: type[T], *,
                      task: Task, timeout_s: float) -> T: ...
```

- **Implementation:** `ChatOpenRouter(model=…, temperature=…, max_retries=2, openrouter_provider={...})` then `.with_structured_output(schema, method="json_schema", include_raw=True)`. `include_raw` tells a parsing error (raises `ModelOutputError`, counted as a failed attempt) from a network error.
- **Tests:** `ScriptedStructuredModel` returns predefined objects per task. Graph tests therefore never call a real model (N-22) *(C-6)*.
- **Tags:** each call carries the LangChain tags `task:<name>` and `slot:<id>`, which the `CostTracker` and LangSmith read.
- **Callbacks:** the adapter accepts an optional `callbacks` parameter (outside the `StructuredModel` protocol), which `smoke_model` and the evaluation judge use to attach a `CostTracker`. `smoke_model` is a model's smoke check: one real structured-output call, whose answer must parse.
- **Timeouts:** a timeout in the adapter surfaces as `TimeoutError` (not `UpstreamUnavailable`), so that the graph tells it from a provider error in the report, while counting it as a provider failure for Q-5, except when the deadline cut it ([architecture.md](architecture.md#three-level-deadline)).
- **Every other exception** of the call becomes a domain error, so that a failed call costs an attempt and not the whole request:
  - any OpenRouter HTTP error gives `UpstreamUnavailable`, except the credit limit (402, or a 403 whose message names a key or credit limit, [retrieval.md](retrieval.md#embeddings) → `CreditLimitReached`);
  - so do no response, transport errors and any unexpected exception (for example `langchain_openrouter`'s `ValueError` when OpenRouter answers 200 with an `error` field or without `choices`);
  - only programming errors (`ImportError`, `NameError`, `NotImplementedError`, `AssertionError`) surface as they are;
  - the `model_call_failed` log keeps only the exception's type, never its message.

## Routing per task

F-25.

| Task | Use | Default model *(benchmark of 2026-12-02, [`evals/results/BENCHMARK.md`](../evals/results/BENCHMARK.md))* | OpenRouter price (input/output, $/M tokens) |
|---|---|---|---|
| `generation` | candidate questions | `anthropic/claude-haiku-5.5` | 0.10 / 0.50 |
| `verification` | verdicts | `openai/gpt-oss-120b` (reasoning mandatory, effort `medium` by default; `openai/gpt-6-luna` until 2026-12-02) | 0.03 / 0.19 (recorded 2026-12-02) |
| `embeddings` | index, evidence, duplicates | `openai/text-embedding-3-small` | 0.02 |
| `blind` (v0.18) | blind check of undeterminable options ([verification.md](verification.md#blind-check)), called only in that case | `deepseek/deepseek-v4-flash-0731` (effort `low`, temperature 0) | $0.0003 to $0.0004 per call measured ([`evals/results/UNDETERMINED.md`](../evals/results/UNDETERMINED.md)) |
| `judge` (evaluation only) | scoring outside production | `google/gemini-4-hydrogen` | 1.50 / 7.50 |
| `ocr` (v0.27) | transcription of PDF pages without usable text (F-35), called only for them | `google/gemini-3.1-flash-lite` (temperature 0, output capped at 8,000 tokens; measured 2026-12-04, [`evals/results/OCR.md`](../evals/results/OCR.md), C-36) | 0.25 / 1.50; about $0.0015 per dense book page, $0.0013 per course page |

The coverage plan being deterministic (C-5), it has no model (the product requirements were updated accordingly).

## Startup validation

`catalog.py`. At startup, the catalog `GET /api/v1/models` (public) is loaded once. For each task, it checks that:

- the model exists;
- it supports `structured_outputs`, and for OCR image input (`architecture.input_modalities` contains `image`); the OCR model is checked only if OCR is on (`QUIZTONIC_OCR__ENABLED`);
- the generator and the verifier have different provider prefixes, and the blind solver (`blind`) a prefix different from both, unless `QUIZTONIC_ALLOW_SAME_FAMILY=true` (an exemption recorded in the report);
- the requested reasoning effort (`QUIZTONIC_REASONING__<TASK>`) is among those the model announces.

If OpenRouter is unreachable at startup, the application starts but `/v1/ready` returns 503 until validation succeeds. This route is public: its answer only says that the check fails, and the reasons (model ids, provider error) go to the server log (`catalog_check_failed`), which `make demo` shows on failure.

## Data policy

N-26. The parameter `openrouter_provider={"data_collection": "deny"}` is sent by default; `QUIZTONIC_OPENROUTER_ZDR=true` adds `"zdr": true`. The same setting applies to embeddings.

## Cost tracking

F-26.

- **`CostTracker`:** a LangChain `BaseCallbackHandler`, created per request. In `on_llm_end`, it reads `response_metadata["cost"]` (filled by `ChatOpenRouter` from `usage.cost`) and `usage_metadata` (tokens), and aggregates per task thanks to the `task:*` tag. Embeddings write to it directly ([retrieval.md](retrieval.md#embeddings)).
- **Incomplete cost.** The report holds the total cost and the cost per task, the tokens, and `cost.complete: false`, with the warning `cost_incomplete`, if a call returned no cost or was **cut by a timeout**: LangChain then sends neither end nor error, but the provider may bill the call. The `CostTracker` therefore counts any call started and never finished, with an unknown cost; the total becomes a minimum. An HTTP error is not billed and is not counted. `by_task.<task>.estimated: true` flags an estimated cost ([retrieval.md](retrieval.md#embeddings)). OCR (v0.27) is a task like the others: `by_task["ocr"]`, and `models["ocr"]` only when pages were sent to vision.
- **Provider key (BYOK).** When the operator routes a model through their own provider key on OpenRouter, `cost` holds only OpenRouter's fees (0 within its free quota), and the provider bills `cost_details.upstream_inference_cost` directly. On a normal call, this field is also present but already included in `cost` (the two are equal). The `CostTracker` therefore adds the `upstream_inference_cost` to the cost only when it exceeds `cost` (`openrouter_call_cost`), and the report gives this part in `cost.provider_billed_usd`. OpenRouter's documentation does not state this rule explicitly: it was established on real calls on 2026-12-02 (Haiku through an Anthropic key: `cost` = 0, `upstream_inference_cost` = 3.8e-06; `gpt-oss-120b` without a key: both at 8.51e-06).
- **Response cache of the measurements** (v0.21, C-30): the commands `quality run`, `quality baseline` and `quality baseline-judge` (before v0.28: `eval`, `benchmark` and `bench run`) replay identical model calls from `.cache/quiztonic/llm.sqlite`, with their recorded cost and duration. The replayed cost goes through the same callbacks, so the report keeps the **product cost** (what the measurement would have cost without cache); beside it, it gives the run's **actual spend** and the share of replayed calls. The API and the service never have a cache.
- **LangSmith:** the real cost per task and the total cost are written to the root run's metadata. LangSmith's native cost column, computed from its own price tables, is only indicative for OpenRouter models *(C-7)*. How each model call carries its cost into LangSmith: [operations.md](operations.md).

## Cost estimate for the reference quiz

10 questions, 30 pages. Assumptions: about 19,000 tokens of document; 13 generations (30 % regenerations); about 5,000 input and 700 output tokens per generation; about 5,000 input and 600 output tokens per verification.

| Item | Tokens (input / output) | Cost with the MVP models |
|---|---|---|
| Embeddings (index and queries) | ~25,000 | $0.0005 |
| Generation | 65,000 / 9,000 | $0.011 |
| Verification | 65,000 / 8,000 | $0.011 |
| **Total** | | **≈ $0.02** |

- With a mid-range model ($2 / $10 per million tokens) for generation and verification, the same quiz would cost about $0.44. Only light models are therefore an option. This is a central argument for the README.
- The product requirements (PRD 0.8) no longer set a numeric cost target: the default configuration is the best price/quality ratio measured by the benchmark (F-38), with faithfulness and exact key as hard limits.
- The MVP models cost about $0.0029 per delivered question on the `mini` suite; verification by `gpt-6-luna` accounts for $0.0012 to $0.0014 of it ([`evals/results/BENCHMARK.md`](../evals/results/BENCHMARK.md)).

## Latency

**Estimate.** A generation-plus-verification round trip takes 10 to 20 s on a light model. With 8 slots in parallel, the first wave of a 10-question quiz lasts 20 to 45 s, and a wave of replacements adds 15 to 45 s. The p95 ≤ 90 s target (N-7) seems reachable; it is measured from the MVP on. If the p95 exceeds the target, the planned lever is **continuous replacement**: a slot that gives up starts its replacement at once, instead of waiting for the end of the wave *(C-8)*.

**Measured on 2026-12-07** *(0.46, [research/latency.md](research/latency.md))*:

- A document's time is decided by writing (two thirds of an attempt) and verification (one third); reading, index and checks count for a few seconds.
- A document goes over 90 s for one of three reasons: the queue of 20-question quizzes (fixed, `max_concurrency` at 20, [architecture.md](architecture.md#concurrency-and-retries)), a verification stuck until the 60 s timeout (hedging as an option, [architecture.md](architecture.md#concurrency-and-retries)), or a question refused several times then replaced.
- Continuous replacement (C-8) would gain little: the question that fails is usually the last of its wave.
- Worst time of the `dev` bench: 97 s for the reference; with both levers, 81 s on average over three runs (95, 79 and 69 s), under the N-7 target *(0.48, C-54)*. The run that exceeds it owes it to hard questions refused in a chain, hence to the quality of the first draft.

# Models and costs

How QuizTonic reaches its models and accounts for what they cost: the model port and its OpenRouter implementation, routing per task, the catalog validation at startup, the data policy, cost tracking, and the cost and latency figures. For a short tour, read [Models and costs](README.md#models-and-costs) in the guide first; the routing table below is the single source of the default models.

> Identifiers: `F-n`, `N-n`, `Q-n` are in [product.md](product.md); `Dn` and `C-n` in [decisions.md](decisions.md).

## Model port and implementation

```python
class StructuredModel(Protocol):
    model_id: str

    async def ainvoke(self, messages: Sequence[BaseMessage], schema: type[T], *,
                      timeout_s: float, tags: Sequence[str]) -> T: ...
```

`llm/port.py`. The task travels as the `task:<name>` tag, not as a parameter. `VisionModel`, used by OCR outside the graph, is the same protocol with extra `callbacks` and `temperature` arguments.

- **Implementation:** `ChatOpenRouter(model=…, temperature=…, max_retries=2, openrouter_provider={...})` then `.with_structured_output(schema, method="json_schema", include_raw=True)`. `include_raw` tells a parsing error (raises `ModelOutputError`, counted as a failed attempt) from a network error.
- **Tests:** `ScriptedStructuredModel` returns predefined objects per task. Graph tests therefore never call a real model (N-22) *(C-6)*.
- **Tags:** each call carries the LangChain tags `task:<name>` and `slot:<id>`, which the `CostTracker` and LangSmith read.
- **Callbacks:** the adapter accepts an optional `callbacks` parameter (outside the `StructuredModel` protocol), which `smoke_model` and the evaluation judge use to attach a `CostTracker`. `smoke_model` is a model's smoke check: one real structured-output call, whose answer must parse.
- **Timeouts:** a timeout in the adapter surfaces as `TimeoutError` (not `UpstreamUnavailable`), so that the graph tells it from a provider error in the report, while counting it as a provider failure for Q-5, except when the deadline cut it ([architecture.md](architecture.md#three-level-deadline)).
- **Every other exception** of the call becomes a domain error, so that a failed call costs an attempt and not the whole request:
  - any OpenRouter HTTP error gives `UpstreamUnavailable`, except the credit limit, which gives `CreditLimitReached` (rule below);
  - so do no response, transport errors and any unexpected exception (for example `langchain_openrouter`'s `ValueError` when OpenRouter answers 200 with an `error` field or without `choices`);
  - only programming errors (`ImportError`, `NameError`, `NotImplementedError`, `AssertionError`) surface as they are;
  - the `model_call_failed` log keeps only the exception's type, never its message.
- **Credit limit** (`llm/upstream.py`, shared by the chat models and the embeddings): HTTP 402 → `CreditLimitReached`; HTTP 403 → `CreditLimitReached` only if the error message names a key or credit limit ("Key limit exceeded", "credit limit") or insufficient credits, otherwise `UpstreamUnavailable`. "limit" or "credit" alone are not enough: a rate limit, a context length or a bank card check would stop the whole quiz wrongly. Only the response's `error.message` field is read, never the input a moderation refusal returns in `error.metadata`.

## Routing per task

F-25.

| Task | Use | Default model (`QUIZTONIC_MODELS__<TASK>`; chosen by the benchmark of 2026-12-02, [`evals/results/BENCHMARK.md`](../evals/results/BENCHMARK.md)) | OpenRouter price (input/output, $/M tokens) |
|---|---|---|---|
| `generation` | candidate questions | `anthropic/claude-haiku-5.5` | 0.10 / 0.50 |
| `verification` | verdicts | `openai/gpt-oss-120b` (reasoning mandatory; QuizTonic sends no effort, so the model's own default applies) | 0.03 / 0.19 (recorded 2026-12-02) |
| `embeddings` | index, evidence, duplicates | `openai/text-embedding-3-small` | 0.02 |
| `blind` | blind check of undeterminable options ([verification.md](verification.md#blind-check)), called only in that case | `deepseek/deepseek-v4-flash-0731` (effort `low`, temperature 0) | $0.0003 to $0.0004 per call measured ([`evals/results/UNDETERMINED.md`](../evals/results/UNDETERMINED.md)) |
| `judge` (evaluation only) | scoring outside production | `google/gemini-4-hydrogen` | 1.50 / 7.50 |
| `ocr` | transcription of PDF pages without usable text (F-35), called only for them | `google/gemini-3.1-flash-lite` (temperature 0, output cap `QUIZTONIC_OCR__MAX_OUTPUT_TOKENS`, [configuration.md](configuration.md); measured 2026-12-04, [`evals/results/OCR.md`](../evals/results/OCR.md), C-36) | 0.25 / 1.50; about $0.0015 per dense book page, $0.0013 per course page |

The coverage plan being deterministic (C-5), it has no model.

## Startup validation

`catalog.py`. At startup, the catalog `GET /api/v1/models` (public) is loaded once. For each task, it checks that:

- the model exists;
- it supports `structured_outputs`, and for OCR image input (`architecture.input_modalities` contains `image`); the OCR model is checked only if OCR is on (`QUIZTONIC_OCR__ENABLED`);
- the generator and the verifier have different provider prefixes, and the blind solver (`blind`) a prefix different from both, unless `QUIZTONIC_ALLOW_SAME_FAMILY=true`;
- the requested reasoning effort (`QUIZTONIC_REASONING__<TASK>`) is among those the model announces.

If OpenRouter is unreachable at startup, the application starts but `/v1/ready` returns 503 until validation succeeds. This route is public: its answer only says that the check fails, and the reasons (model ids, provider error) go to the server log (`catalog_check_failed`), which `make start` shows on failure.

## Data policy

N-26. The parameter `openrouter_provider={"data_collection": "deny"}` is sent by default; `QUIZTONIC_OPENROUTER_ZDR=true` adds `"zdr": true`. The same setting applies to embeddings.

## Cost tracking

F-26.

- **`CostTracker`:** a LangChain `BaseCallbackHandler`, created per request. In `on_llm_end`, it reads `response_metadata["cost"]` (filled by `ChatOpenRouter` from `usage.cost`) and `usage_metadata` (tokens), and aggregates per task thanks to the `task:*` tag. Embeddings write to it directly ([retrieval.md](retrieval.md#embeddings)).
- **Incomplete cost.** The report holds the total cost and the cost per task, the tokens, and `cost.complete: false`, with the warning `cost_incomplete`, if a call returned no cost or was **cut by a timeout**: LangChain then sends neither end nor error, but the provider may bill the call. The `CostTracker` therefore counts any call started and never finished, with an unknown cost; the total becomes a minimum. An HTTP error is not billed and is not counted. `by_task.<task>.estimated: true` flags an estimated cost ([retrieval.md](retrieval.md#embeddings)). OCR is a task like the others: `by_task["ocr"]`, and `models["ocr"]` only when pages were sent to vision.
- **Provider key (BYOK).** When the operator routes a model through their own provider key on OpenRouter, `cost` holds only OpenRouter's fees (0 within its free quota), and the provider bills `cost_details.upstream_inference_cost` directly. On a normal call, this field is also present but already included in `cost` (the two are equal). The `CostTracker` therefore adds the `upstream_inference_cost` to the cost only when it exceeds `cost` (`openrouter_call_cost`), and the report gives this part in `cost.provider_billed_usd`. OpenRouter's documentation does not state this rule explicitly: it was established on real calls ([history.md](history.md), PRD 0.10).
- **Response cache of the measurements** (C-30): the commands `quality run`, `quality baseline` and `quality baseline-judge` replay identical model calls from `.cache/quiztonic/llm.sqlite`, with their recorded cost and duration. The replayed cost goes through the same callbacks, so the report keeps the **product cost** (what the measurement would have cost without cache); beside it, it gives the run's **actual spend** and the share of replayed calls. The API and the service never have a cache.
- **LangSmith:** the real cost per task and the total cost are written to the root run's metadata. LangSmith's native cost column, computed from its own price tables, is only indicative for OpenRouter models *(C-7)*. How each model call carries its cost into LangSmith: [operations.md](operations.md).

## Cost estimate for the reference quiz

10 questions, 30 pages. Assumptions: about 19,000 tokens of document; 13 generations (30 % regenerations); about 5,000 input and 700 output tokens per generation; about 5,000 input and 600 output tokens per verification.

| Item | Tokens (input / output) | Cost with the MVP models |
|---|---|---|
| Embeddings (index and queries) | ~25,000 | $0.0005 |
| Generation | 65,000 / 9,000 | $0.011 |
| Verification | 65,000 / 8,000 | $0.011 |
| **Total** | | **≈ $0.02** |

- With a mid-range model ($2 / $10 per million tokens) for generation and verification, the same quiz would cost about $0.44. Only light models are therefore an option.
- There is no numeric cost target ([product.md](product.md#103-v1-targets-revisable-after-the-benchmark-end-of-iteration-1)): the default configuration is the best price/quality ratio measured by the benchmark (F-38), with faithfulness and exact key as hard limits.
- The measured cost per question of the current defaults is in [status.md](status.md) and [`evals/results/COST.md`](../evals/results/COST.md).

## Latency

A generation-plus-verification round trip takes 10 to 20 s on a light model; every slot of the first wave runs in parallel (`max_concurrency` 20), and a wave of replacements adds 15 to 45 s. The target is p95 ≤ 90 s (N-7).

**Measured on 2026-12-07** *([research/latency.md](research/latency.md))*:

- A document's time is decided by writing (two thirds of an attempt) and verification (one third); reading, index and checks count for a few seconds.
- A document goes over 90 s for one of three reasons: the queue of 20-question quizzes (fixed, `max_concurrency` at 20, [architecture.md](architecture.md#concurrency-and-retries)), a verification stuck until the 60 s timeout (hedged after 20 s by default, [architecture.md](architecture.md#concurrency-and-retries)), or a question refused several times then replaced.
- Continuous replacement (a slot that gives up starts its replacement at once, C-8) would gain little: the question that fails is usually the last of its wave.
- Worst time of the `dev` bench: 97 s for the reference; with both levers, 81 s on average over three runs (95, 79 and 69 s), under the N-7 target *(C-54)*. The run that exceeds it owes it to hard questions refused in a chain, hence to the quality of the first draft.

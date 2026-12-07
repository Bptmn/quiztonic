# Retrieval and coverage plan

How QuizTonic finds passages and spreads questions over a document: the embeddings adapter, the per-request passage index, the three uses of search, and the deterministic coverage plan that turns a document into one zone per question. For a short tour, read [Index and plan](README.md#index-and-plan) in the guide first.

> Formerly `DESIGN.md` §5 (index and search: 5.1 → [Embeddings](#embeddings), 5.2 → [Index](#index), 5.3 → [Three uses of search](#three-uses-of-search)) and §6 ([Coverage plan](#coverage-plan)). Identifiers: `F-n`, `N-n`, `Q-n` are in [product.md](product.md); `D-n` and `C-n` in [decisions.md](decisions.md).

## Embeddings

`langchain-openrouter` provides no embeddings class. An `OpenRouterEmbeddings` adapter implements the `langchain_core.embeddings.Embeddings` interface on top of `POST https://openrouter.ai/api/v1/embeddings` with httpx *(C-3)*:

- **Batches:** sent in batches (array input), asynchronously.
- **Cost:** reports `usage` to the `CostTracker` on each call. If the response holds no cost, the cost is **estimated** (tokens × the model's price read at startup from `/api/v1/embeddings/models`) and the task is marked `cost.by_task.embeddings.estimated: true`. Without cost or token count, the cost is unknown (incomplete report), never an estimate of zero (F-26: never a silent zero).
- **Data policy:** the same (`provider`) as the chat models ([models-and-costs.md](models-and-costs.md#data-policy)).
- **Retries** (N-10): each batch is replayed 2 times, with a short exponential backoff (0.5 s then 1 s), on transport error, timeout, HTTP 408, 429 and 5xx; never on 400, 401, 402 or 403.
- **Vector count:** a batch whose vectors do not match the inputs exactly (missing vector, extra one or repeated index) raises `UpstreamUnavailable` instead of silently shifting the passages; `PassageIndex.build` also checks the number of vectors.
- **Credit limit:** HTTP 402 → `CreditLimitReached`; HTTP 403 → `CreditLimitReached` only if the error message names a key or credit limit ("Key limit exceeded", "credit limit") or insufficient credits, otherwise `UpstreamUnavailable` (the same rule as the chat models, `llm/upstream.py`). "limit" or "credit" alone are not enough (v0.37): a rate limit, a context length or a bank card check would stop the whole quiz wrongly. Only the response's `error.message` field is read, never the input a moderation refusal returns in `error.metadata`.

The alternative, langchain-openai's `OpenAIEmbeddings(base_url=…)`, was set aside: it reports neither usage nor cost, and its length check relies on OpenAI's tokenizer.

## Index

`PassageIndex` keeps its own numpy matrix of passage vectors and computes cosine similarity itself *(C-4, revised in v0.3)*: the vectors are needed for the zone centroid and for deduplication, and `InMemoryVectorStore` would have forced re-embedding the text or reading its private `store` attribute.

- It lives for one request and is never serialized (D2).
- It is passed to the graph through the LangGraph **runtime context**, not through the state ([architecture.md](architecture.md#state-and-context)).
- Indexing cost of a 30-page document: about 20,000 tokens, about $0.0004 with `openai/text-embedding-3-small`.

## Three uses of search

D3.

| Use | Query | Scope | k |
|---|---|---|---|
| Related passages, for hard questions and distractors | centroid of the zone's passages | targeted zone (`focus`), outside the current zone, so that citations stay in the focus | 3 |
| Evidence for the verification of each option | stem + option | whole document | 3 per option, deduplicated |
| Duplicate detection | stem + correct answers | questions already accepted | 1 |

Dense search only in the MVP. If evaluation shows missed evidence on proper names, dates or numbers, a hybrid search (BM25 + dense, RRF fusion) will be added in iteration 1.

## Coverage plan

F-8, F-10, F-11, F-37. The plan is **deterministic**, with no model call *(C-5)*. This is what guarantees coverage by construction, at zero cost, and it is consistent with the Coverage@N metric (zones of equal size, Q-10).

1. **Targeted zone:** the passages in the `focus` (page range, or section titles for Markdown), otherwise the whole document.
2. **Zones:** the targeted zone is split into N contiguous zones of equal weight in characters, N being the number of questions asked. A zone holds at least one passage. If there are fewer passages than questions, several slots share a zone, and deduplication avoids redundant questions.
3. **Slots:** a slot = `(slot_id, zone_id, difficulty, type)`. The requested difficulties and types are spread over the zones by a pseudo-random shuffle initialized by a seed (`seed`), returned in the report to replay exactly the same plan.
4. **Zone context:** the zone's passages, within 6,000 estimated tokens (4 characters per token) *(default choice)*. If the zone is larger, a contiguous window is chosen in the zone (position set by the seed). A selection by "salience" is a lead for iteration 1 (Q-11).
5. **Hard questions:** the zone context is completed by the related passages ([Three uses of search](#three-uses-of-search)), to allow a synthesis across several passages. Since v0.41 (*C-48*), related passages also exclude the neighbours that overlap the zone (150 characters of overlap, [ingestion.md](ingestion.md#sections-and-passages)): a neighbour repeats the zone's edge and does not provide a second, distinct fact. If the targeted zone is too small to find another one, the search runs again without this exclusion.
6. **Zone without two distinct passages** (v0.41, *C-48*): a hard question combines facts from two passages that do not overlap (F-10). When the targeted zone does not contain two (the largest set of pairwise disjoint passages, computed by `distinct_passage_count`, has fewer than two elements), the requested hard questions become medium (`plannable_difficulty_counts`, applied by `plan` and by the service) and the report carries the warning `hard_as_medium` ([api.md](api.md#response)). The delivered distribution then differs from the request, and the warning says so.

### Replacement

F-15. A slot that fails for good is replaced by a slot of the same difficulty and type, placed in the **least covered** zone, that is without an accepted question and the farthest from the zones already covered, **excluding the zones where a slot has already failed for good**. Otherwise the least covered zone would almost always be the one that just failed.

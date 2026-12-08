# Screening subset of `dev`: noise, cost and cache replay

> **Status as of 2026-12-08:** current. The noise was measured for free on stored `dev` runs; paid screening runs now exist (generator screen of 2026-12-08, [GENERATOR_SCREEN.md](GENERATOR_SCREEN.md)). Baseline of the current default configuration: `2026-12-07_dev_f529e94b_nojudge`, restricted to the six documents (`compare --subset screen`).

## In brief

- A **screening run** (`make quality-screen`, `quality run --tier dev --subset screen`) asks the default configuration's questions on 6 of the 16 `dev` documents: 68 questions of 182, about **$0.16** for the current defaults instead of about $0.43 for the whole split.
- It is a **first filter for large effects** before a full `dev` run, for model swaps and big prompt changes. It cannot see small ones: its intervals are about **1.5 to 1.9 times wider** than `dev`'s (table below).
- It needs **no paid baseline**: `compare --subset screen` restricts a stored full `dev` run to the same six documents.
- If the idea is promoted, the full `dev` run with the same configuration **replays the six screened documents from the response cache**: it pays about $0.27 to $0.29 instead of $0.43, so the two stages together cost about the same as going straight to `dev`, and a rejected idea costs about 40 % of it.

## The six documents

| Document | Language | Genre | Format | Questions | Why |
|---|---|---|---|---|---|
| `mini-fr-photosynthese` | fr | course | PDF | 8 | short course |
| `mini-en-vaccines` | en | course | PDF | 8 | short course, English |
| `fiction-en-halvren-tide-clock` | en | course (invented facts) | text | 10 | the only guessability test immune to world knowledge |
| `long-fr-thiers-revolution` | fr | history book | PDF | 20 | long document, 20 questions |
| `hal-fr-magnetostatique` | fr | lecture notes | PDF (6.5 MB) | 10 | technical, heavy PDF |
| `anssi-fr-cybersecurite-startups` | fr | guide | PDF (3.8 MB) | 12 | practical guide, institutional layout |

Of the two invented-fact fictions, `fiction-en-halvren-tide-clock` was chosen over `fiction-fr-archipel-kerstal`: it brings English to a third of the subset (31 % of `dev`, against 17 % with the French fiction), and it is not in `smoke`, so a screening run adds a document a quick test has not already seen. Five of the six are PDFs (10 of 16 in `dev`): the subset over-weights PDF reading slightly. The list is pinned by `tests/unit/test_bench_subsets.py` and never changes; another list would be another name.

## Noise: how big a gap screening can see

Nine pairs of `dev` runs of one configuration (identical code and models, so every gap is chance), compared on the whole split, then restricted to the six documents. Half-width of the 95 % interval the verdicts use, averaged over the pairs (`docs/research/scripts/screen_noise.py`, free):

| Metric | `dev` ± | screen ± | Ratio | Screen verdicts on the nine identical pairs |
|---|---|---|---|---|
| Delivery | 1.6 pts | 2.4 pts | 1.5 | 8 stable, 1 inconclusive |
| Coverage | 5.3 pts | 10.2 pts | 1.9 | 9 stable |
| First-attempt rejection | 8.0 pts | 13.2 pts | 1.6 | 4 stable, 4 inconclusive, **1 regression** |
| Cost per question | 14 % | 23 % | 1.7 | 4 stable, 4 inconclusive, **1 improvement** |
| Latency per document | 32 % | 58 % | 1.8 | 3 stable, 5 inconclusive, **1 regression** |

Runs used: `801e2fcf` (3 runs), `243cce92` (3), `4627ea8a` (2), `f6d0da0a` easy-single (2); the `f6d0da0a` and `5a5c6f66` mixed repeats are left out because an ingestion change separates them on one document outside the subset.

What it means:

- With six documents the interval uses a t quantile with 5 degrees of freedom: the widening is a little larger than the square root of 16/6 (1.6) on coverage and latency.
- Three of the 45 screening verdicts on identical configurations were a "regression" or an "improvement" (non-blocking metrics). A screening verdict alone is not enough: decide on the size of the gap against the widths above, with the rule written before the run ([docs/quality-bench.md](../../../docs/quality-bench.md#screening-subset-stage-1-before-dev)).
- Guessability (`answer-check`, `blind-solve` on the screening run's questions) was not measured here: its replays read the questions a run kept, and their noise on six documents remains to be measured. Expect it to be wider than on `dev` in the same proportion.

## Cost of a screening run (current defaults)

The default configuration's last `dev` run, `2026-12-07_dev_f529e94b_nojudge`, cost $0.157 on the six documents (product cost) of $0.427 in all. `quality estimate --tier dev --subset screen` gives $0.16 (68 questions at $0.0023). Without the judge; `--judge` adds about $1.6 (68 × $0.024).

## Does stage 2 really pay only the other ten documents?

Yes, up to a few calls, read from the code and checked offline:

- **The cache key** (`src/quiztonic/llm/cache.py`) is the run number of `--repeat`, the occurrence of an identical request within the run, and a digest of the model's settings and the full messages. It holds neither the tier, nor the subset, nor the other documents: the same document with the same configuration produces the same requests.
- **Occurrences do not cross documents.** `quality run` evaluates documents one after the other (`run_tier`), and every chat request carries its own document's text, so requests of one document never collide with another's; their occurrence counts are the same whether the document runs alone or among sixteen, in any order. Embeddings are keyed by their texts only.
- **Offline test:** `test_a_full_run_replays_the_documents_a_screening_run_recorded` (`tests/unit/test_llm_cache.py`) runs a document alone, then a new document followed by the first one through the real OpenRouter adapter (HTTP mocked): the second pass pays nothing for the screened document, gives the same quiz at the same product cost, and pays the new document.
- **Already seen in the history:** the same mechanism links `smoke` and `dev`, which share three documents. `dev` after `smoke` with the same configuration replayed 74 calls of a 73-call `smoke` (`3349b5aa`), 50 of 50 (`5a5c6f66`), 65 of 67 (`44748ea0`, medium-single) and 72 of 80 (`fb1649a4`, hard-single).

What can still cost a little: within one document, slots run concurrently. A replayed call waits for its recorded duration, so the order of events is nearly that of the original run, but not exactly: when a race resolves differently (a duplicate detected in another slot, a replacement wave), the next request differs, misses, and the rest of that slot is paid. The history above shows 0 to 10 % of the earlier run's calls missed. What breaks the replay entirely: any change of configuration between the two stages (model, prompt, setting, profile), `--no-cache`, or starting stage 2 as run 2 of a `--repeat` (run 1 is the one that replays). A screening run and the replayed part of the stage-2 run are then **one sample**, not two: for a second `dev` sample use `--repeat 2`, whose run 2 is new.

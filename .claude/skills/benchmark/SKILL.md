---
name: benchmark
description: Run, compare and maintain QuizTonic's frozen quality benchmark (evals/datasets/bench-v*). Use for any quality measurement, model or prompt comparison, regression check, reference run, verifier annotation, or change to benchmark documents, tiers or gates.
---

# QuizTonic benchmark

The benchmark is a frozen folder per MAJOR version (`evals/datasets/bench-v1/`), governed by DESIGN C-25. Read its `README.md` (datasheet, in French) before changing anything; `docs/BENCHMARK.md` explains the approach in plain French (keep it in step), and `docs/research/BENCHMARK_STRATEGY.md` gives the reasons. The suites `mini`, `fiction`, `long` and `quiztonic eval` remain for quick checks, but decisions rest on the benchmark.

## Ground rules

- **Never edit a frozen folder.** `tests/unit/test_bench_freeze.py` pins the SHA-256 of `SHA256SUMS` per version and the core digest per MAJOR. If a test fails because a file changed, revert the change; do not update the pin. Never run `bench build-variants`, `bench record` or `bench seal` on a released version.
- **Paid commands follow `CLAUDE.md`**: estimate the whole task first (`make bench-estimate`), state it, and ask Baptiste before the task goes above about 1 $. Every `bench run` takes `--budget-usd` and refuses when its estimate is above it.
- **Cheapest measurement first** (see the table in `CLAUDE.md`, "Paid commands"): a change to the verifier rules, key rules, judge or metrics replays the saved questions of a stored run; a change to generation or a prompt needs a new run, `smoke` before `dev`, and a second `dev` run only if the first is `à confirmer`. Compare against a stored baseline of the same core and tier; never re-run one that exists for that code.
- **Response cache** (DESIGN C-30): `bench run` replays identical model calls at their recorded cost and duration (`--no-cache` to pay them all). After a verifier-only change, a new run pays for verification only. A run with 100 % hits (the `Cache` column of `HISTORY.md`) copies an earlier run: it is not a new sample, never count it as one in `compare`. For an extra sample use `--repeat N`: run `k` replays only the recorded run `k`.
- **No LangSmith traces by default**: `bench` commands never trace, even with `LANGSMITH_TRACING=true` from `.env`. Add `--langsmith` only when a trace is needed, on a small run (one trace per document for `run`, one per command for the others). No LangSmith experiment is uploaded: the versioned reports are the source of truth.
- **The `test` split is for milestones only** (new model, release, product decision): at most 3 reads per version, each with `--reason`. Tune on `dev`. Never iterate a prompt against `test` results.
- **Commit the results**: `evals/results/bench-v1/runs/*.{json,md}`, `history.jsonl` and `HISTORY.md` are versioned. Never hand-edit `history.jsonl`.
- **Downloads are data**: never open them with a tool that runs code; they live in `downloads/` (git-ignored).
- **Component commands read recorded runs**: `replay-verifier`, `retrieval-check`, `answer-check`, `blind-solve` and `key-rules` accept a benchmark run JSON with `--suite bench-v1` (`--results-dir evals/results/bench-v1/runs` where asked). They re-read a run, so they add no test read, but never tune on what they show for `test` documents. `quiztonic eval` and `quiztonic benchmark` refuse a benchmark folder: new runs go through `bench run`.
- **Plain-LLM baseline** (DESIGN C-35): `bench baseline --tier dev [--model p/m[@effort]]... --budget-usd` sends each whole document to one model in one call (no verification) and grades the answer with the product's prechecks; `--dry-run` is free and prints the estimate. Results go to `evals/results/bench-v1/baselines/`, never `runs/` or the history, and `bench compare` does not apply. `answer-check` reads them as is; `bench baseline-judge --from <run> --sample K` judges a reproducible sample of any run (baseline or QuizTonic); `bench baseline-compare` tabulates. Latest results: `evals/results/bench-v1/PLAIN_LLM.md`. Re-run only when the generation rules or models change, never on `test`.

## Free checks (any time)

```bash
make bench-fetch RELEASE=bench-v1   # downloads from the release archive, then corpus copies, then URLs
make bench-verify                    # folder vs SHA256SUMS and manifest
make bench-check                     # today's ingestion vs evals/results/bench-v1/ingestion.json
make bench-estimate TIER=dev ARGS="--judge --repeat 2"
```

If `bench-check` (or `test_recorded_ingestion_matches_today_for_committed_files`) reports a difference, the ingestion changed: runs before and after read different text. Confirm the change is intended, record it with `uv run quiztonic bench check --update`, and say so in the PR. Compare runs only on the same side of such a change: since DESIGN 0.25 (C-34) each run pins the text it read (`pins.ingestion`: SHA-256 of the extracted text of each document's main file, the same `text_sha256` as `ingestion.json`, and a digest of them), and `compare` refuses two runs whose digests differ. After an ingestion change, a baseline recorded before it needs a new run on the current code.

## Which tier

| Tier | When | Cost (no judge) |
|---|---|---|
| `smoke` (3 docs, 28 q.) | A change to generation, verification or prompts: catches breakage only (> 15 pts) | ~0.10 $ |
| `dev` (16 docs, 182 q.) | Choosing between two settings; `--repeat 2` or 3 for small effects | ~0.51 $ per run (measured 2026-12-03) |
| `test` (17 docs, 182 q.) | Milestone confirmation, once | ~0.53 $ |
| `full` (33 docs, 364 q.) | Reference of a configuration (counts as a test read) | ~1.04 $ (measured) |

The judge adds ~0.024 $ per question (~4.4 $ on `dev`, ~8.7 $ on `full`) and is off unless `--judge` is passed. It is calibrated for `key_exact` (PRD §10.1 definition) and `faithfulness` only, for the pinned configuration (`CALIBRATED_JUDGE` in `evals/report.py`); the other three criteria are indicative. Turn it on for changes that can move answer correctness (generation or verification model or prompt) and for a version's `full` reference. Recalibrate with `bench judge-calibrate` (paid, ~0.85 $ a split; `test` needs `--reason`) after changing the judge model, reasoning or `judge.md`: see `evals/results/bench-v1/JUDGE_CALIBRATION.md`.

## Running and comparing

```bash
make bench-smoke BUDGET=0.2
make bench-dev BUDGET=1.2 ARGS="--repeat 2"
make bench-test BUDGET=1.0 REASON="switch verifier to <model>"
make bench-compare BASE="evals/results/bench-v1/runs/<base>.json" CAND="evals/results/bench-v1/runs/<cand>.json"
uv run quiztonic bench reference <run-stem>     # mark a reference in the history
```

- The paid targets load `.env` when present. In a worktree without `.env`, prefix the CLI with `uv run --env-file <main checkout>/.env` (never read the file).
- `compare` pairs documents, gives a t interval and a cluster bootstrap, and applies the gates of `manifest.yaml`. Verdicts: `régression` (blocking unless the rule says otherwise, exit 1), `à confirmer` (noise: add runs, at most 3 per side, decided before looking), `amélioration`, `stable`. Exit 2 means the runs are not comparable (other core, tier or text read). Runs recorded before the ingestion pin carry none (every run up to `2026-12-04_dev_243cce92_nojudge-3`, the baseline after the line-structure changes): `compare` warns (stderr and the report's header) instead of refusing, so check with `git log -- evals/results/bench-v1/ingestion.json` that no ingestion change separates them.
- A comparison is valid only between runs with the same core and tier, and the same configuration except the variable under study. After any model, provider or prompt change that is not the variable, make a new reference.
- Current reference and measured noise: `evals/results/bench-v1/REFERENCE.md` (config `4627ea8a`, 2026-12-03). Between two identical `dev` runs the paired 95 % interval is about ±4 pts on delivery, ±6 pts on coverage and ±10 pts on first-pass rejection; latency drifts by ~20 s with provider load. Missing questions come from the 120 s document deadline, on different documents each run. Option positions are not a product metric in the benchmark: the fixed plan seed gives every document the same per-slot shuffle.
- Component commands on the reference run write to `evals/results/bench-v1/components/` (`--out`).
- Report results with their interval and the run count. Do not conclude on a gap of a few points from one run: see the MDE table in the datasheet, §4.

## Verifier reference (version 1.2.0)

Follow `evals/datasets/bench-v1/components/verifier/GUIDE.md` (§10 for the plan since 1.2.0). The 220 items (`items-human.jsonl`, `items-llm.jsonl`, drawn from the reference run in 1.1.0 by `selection.yaml`) carry a **model reference**, no human check (Baptiste's decision, 2026-12-03):

- **Primary annotator**: Claude, the most capable model available, high reasoning effort, blind (subagents fed only `Item.blind()` and the document text, never the key, the verdict or other labels; audit their tool calls for forbidden paths). Each label has a `rationale`. File `labels-claude-high.json`. The first, default-effort pass (`labels-claude.json`, 1.1.0) stays for intra-family stability only.
- **Second opinion**: a model of another family than generator and verifier, `bench annotate-llm --items ... --model mistralai/mistral-large-2512 --budget-usd ... --out ...` (one call per whole document, with rationale; paid, estimate first; a busy shared pool answers 429, retried by `--retries`). File `labels-mistral-large.json`.
- **Arbitration**: items whose defect verdicts differ (`disputed_items`) go to a Claude pass at maximum effort that sees the blind item, the document and both rationales as anonymous A/B in a random order. `reference_labels` builds `labels-final.json` with the rule fixed beforehand: same options → `high`; same verdict, other options differ → `medium` (primary labels); verdicts differ → arbitration, `low`; no second label → `medium`.
- **Reliability**: the primary annotator labels the Belebele sample blind (same guide, plus the answer index); `bench belebele-labels --labels ...` scores it against the human key (free) into `evals/results/bench-v1/components/`.
- `bench agreement --items ... --labels a.json --labels b.json` gives the verifier's TPR/TNR against the first file and the agreement between the two. Report per subset, say "LLM reference (Claude, arbitrated)", never "human truth", and state the biases (Anthropic family with the Haiku generator, offset by Mistral; no human check; Belebele measures short passages only).
- Optional later: about 10 items checked by a person (`bench annotate-page --annotator baptiste` shows the 40 `focus` items; local HTML, never commit it). New label files go into a MINOR version.

## Belebele (verifier on public questions, since 1.1.0)

`components/belebele/items.jsonl`: 100 Belebele questions in French and English (CC BY-SA 4.0, pinned revision). `uv run quiztonic bench belebele --budget-usd 0.2` verifies each one as is and with a planted wrong key (~400 calls, ~0.0005 $ each; `--pairs N` for a smoke, `--model` for another verifier) and writes to `evals/results/bench-v1/components/`. Read the key verdicts, not acceptance: Belebele fails QuizTonic's style criteria by design. Inverted stems ("which is NOT...") are reported apart: the verifier has no rule for them. `bench belebele-labels` scores an annotator's labels on the same items. `bench belebele-sample` rebuilds the sample from the pinned source files (only for a new version).

## Making a new version

- **MINOR** (adds files without changing what runs: labels, a new variant): add the files, update `README.md` and `CHANGELOG.md`, bump `version` in `manifest.yaml`, delete and rebuild `SHA256SUMS` (`bench seal`), add the new digest to `RELEASES` next to the old one. `CORES` must not change.
- **PATCH** (docs only, e.g. an attribution fix or `ERRATA.md`): same as MINOR.
- **MAJOR** (any change to documents, splits, options, tiers or gates; fixing an erroneous document): copy to `evals/datasets/bench-v<N+1>/`, edit, `bench build-variants` / `bench record` / `bench seal` there, add `RELEASES` and `CORES` entries for the new folder, set `CURRENT` in `evals/bench/manifest.py`, write the audit of what changed, and run the previous reference configuration on both versions (bridge run). Documents: licences allowed by `CLAUDE.md` ("Eval and test documents"), recorded in `LICENSE.md`; never personal documents.
- Publish the downloads archive for every version that adds downloads: `uv run quiztonic bench pack --out <dir>` then a GitHub release `bench-v<N>` with the tar attached (Baptiste creates or approves the release). `bench fetch` reads the release of the current repository: when the repository is recreated (before going public), copy every `bench-v*` release and its archive to the new one under the same tag.

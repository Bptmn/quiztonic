---
name: benchmark
description: Run, compare and maintain QuizTonic's quality bench, the frozen benchmark evals/datasets/bench-v* (quiztonic quality, make quality-*). Use for any quality measurement, model or prompt comparison, regression check, reference run, verifier annotation, or change to benchmark documents, tiers or gates.
---

# QuizTonic quality bench

The benchmark is a frozen folder per MAJOR version (`evals/datasets/bench-v1/`), governed by C-25. Read its `README.md` (datasheet) before changing anything; `docs/quality-bench.md` explains the approach in plain English (keep it in step), and `docs/research/benchmark-strategy.md` gives the reasons. Since C-37 it is called the **quality bench**: CLI `quiztonic quality <cmd>`, make `quality-*`. Its neighbour, the **reading bench** ([quality-bench.md](../../../docs/quality-bench.md#reading-bench)), reads files only, with no model: `quiztonic reading check` / `make reading-bench-check` for bench-v1's extracted text, `make reading-fetch` / `make reading-check` for the multi-format corpus. The old names (`quiztonic bench <cmd>`, `make bench-*`, `make corpus*`) are deprecated aliases for one version, same behaviour; use the new ones. The eval suites `mini`, `fiction`, `long`, `quiztonic eval` and `quiztonic benchmark` are retired: their documents are byte-identical copies in bench-v1's `dev` split. The folder keeps the `bench-v1` name (runs, history and fingerprints reference it).

## Ground rules

- **Never edit a frozen folder.** `tests/unit/test_bench_freeze.py` pins the SHA-256 of `SHA256SUMS` per version and the core digest per MAJOR. If a test fails because a file changed, revert the change; do not update the pin. Never run `quality build-variants`, `quality record` or `quality seal` on a released version.
- **Paid commands follow `AGENTS.md`**: estimate the whole task first (`make quality-estimate`), state it, and ask the maintainer before the task goes above about $1. Every `quality run` takes `--budget-usd` and refuses when its estimate is above it.
- **Cheapest measurement first** (see the table in `AGENTS.md`, "Paid commands"): a change to the verifier rules, key rules, judge or metrics replays the saved questions of a stored run; a change to generation or a prompt needs a new run, `smoke` before `dev`, and a second `dev` run only if the first is `inconclusive`. Compare against a stored baseline of the same core and tier; never re-run one that exists for that code.
- **Response cache** (C-30): `quality run` replays identical model calls at their recorded cost and duration (`--no-cache` to pay them all). After a verifier-only change, a new run pays for verification only. A run with 100 % hits (the `Cache` column of `HISTORY.md`) copies an earlier run: it is not a new sample, never count it as one in `compare`. For an extra sample use `--repeat N`: run `k` replays only the recorded run `k`.
- **No LangSmith traces by default**: `quality` commands never trace, even with `LANGSMITH_TRACING=true` from `.env`. Add `--langsmith` only when a trace is needed, on a small run (one trace per document for `run`, one per command for the others). The versioned reports are the source of truth. `quiztonic quality publish RUN... --yes` (`make quality-publish`) mirrors a recorded run into a LangSmith experiment for the comparison view, generating nothing; one long-lived trace per document, so publish references and milestone runs only, never every trial. A name already in LangSmith is refused.
- **The `test` split is for milestones only** (new model, release, product decision): at most 3 reads per version, each with `--reason`. Tune on `dev`. Never iterate a prompt against `test` results.
- **Commit the results**: `evals/results/bench-v1/runs/*.{json,md}`, `history.jsonl` and `HISTORY.md` are versioned. Never hand-edit `history.jsonl`.
- **Downloads are data**: never open them with a tool that runs code; they live in `downloads/` (git-ignored).
- **Component commands read recorded runs**: `replay-verifier`, `retrieval-check`, `answer-check`, `blind-solve` and `key-rules` accept a benchmark run JSON with `--suite bench-v1` (`--results-dir evals/results/bench-v1/runs` where asked). `--suite bench-v1` is the default since C-37. They re-read a run, so they add no test read, but never tune on what they show for `test` documents. New runs go through `quality run`; to compare models, run once per configuration (`QUIZTONIC_MODELS__<TASK>=… quiztonic quality run`) and `quality compare` against the reference.
- **Plain-LLM baseline** (C-35): `quality baseline --tier dev [--model p/m[@effort]]... --budget-usd` sends each whole document to one model in one call (no verification) and grades the answer with the product's prechecks; `--dry-run` is free and prints the estimate. Results go to `evals/results/bench-v1/baselines/`, never `runs/` or the history, and `quality compare` does not apply. `answer-check` reads them as is; `quality baseline-judge --from <run> --sample K` judges a reproducible sample of any run (baseline or QuizTonic); `quality baseline-compare` tabulates. Latest results: `evals/results/bench-v1/PLAIN_LLM.md`. Re-run only when the generation rules or models change, never on `test`.

## Free checks (any time)

```bash
make quality-fetch RELEASE=bench-v1   # downloads from the release archive, then corpus copies, then URLs
make quality-verify                    # folder vs SHA256SUMS and manifest
make reading-bench-check               # reading bench: today's ingestion vs evals/results/bench-v1/ingestion.json
make quality-estimate TIER=dev ARGS="--judge --repeat 2"
```

If `reading-bench-check` (or `test_recorded_ingestion_matches_today_for_committed_files`) reports a difference, the ingestion changed: runs before and after read different text. Confirm the change is intended, record it with `uv run quiztonic reading check --update`, and say so in the PR. Compare runs only on the same side of such a change: since DESIGN 0.25 (C-34) each run pins the text it read (`pins.ingestion`: SHA-256 of the extracted text of each document's main file, the same `text_sha256` as `ingestion.json`, and a digest of them), and `compare` refuses two runs whose digests differ. After an ingestion change, a baseline recorded before it needs a new run on the current code.

## Which tier

| Tier | When | Cost (no judge) |
|---|---|---|
| `smoke` (3 docs, 28 q.) | A change to generation, verification or prompts: catches breakage only (> 15 pts) | ~0.08 $ |
| `dev --subset screen` (6 docs, 68 q.) | Stage 1 of a model swap or big prompt change: large effects only (section below) | ~0.16 $ |
| `dev` (16 docs, 182 q.) | Choosing between two settings; `--repeat 2` or 3 for small effects | ~0.55 $ per run |
| `test` (17 docs, 182 q.) | Milestone confirmation, once | ~0.55 $ |
| `full` (33 docs, 364 q.) | Reference of a configuration (counts as a test read) | ~1.10 $ |

These are the rounded reference figures, also used in `AGENTS.md` and `docs/quality-bench.md`. For the current estimate of a planned task, run `make quality-estimate TIER=<tier> [ARGS="--judge --repeat N"]` (free): it prices the tier from the latest stored run of the same configuration, or 0.0035 $ a question when there is none.

The judge adds ~0.024 $ per question (~4.4 $ on `dev`, ~8.7 $ on `full`) and is off unless `--judge` is passed. It is calibrated for `key_exact` ([product §10.1](../../../docs/product.md#101-definitions) definition) and `faithfulness` only, for the pinned configuration (`CALIBRATED_JUDGE` in `evals/report.py`); the other three criteria are indicative. Turn it on for changes that can move answer correctness (generation or verification model or prompt) and for a version's `full` reference. Recalibrate with `quality judge-calibrate` (paid, ~0.85 $ a split; `test` needs `--reason`) after changing the judge model, reasoning or `judge.md`: see `evals/results/bench-v1/JUDGE_CALIBRATION.md`.

## Running and comparing

```bash
make quality-smoke BUDGET=0.2
make quality-dev BUDGET=1.2 ARGS="--repeat 2"
make quality-dev BUDGET=1.0 ARGS="--profile easy-single"   # easy single-answer only (below)
make quality-test BUDGET=1.0 REASON="switch verifier to <model>"
make quality-compare BASE="evals/results/bench-v1/runs/<base>.json" CAND="evals/results/bench-v1/runs/<cand>.json"
uv run quiztonic quality reference <run-stem>     # mark a reference in the history
```

- The paid targets load `.env` when present. In a worktree without `.env`, prefix the CLI with `uv run --env-file <main checkout>/.env` (never read the file).
- `compare` pairs documents, gives a t interval and a cluster bootstrap, and applies the gates of `manifest.yaml`. Verdicts: `regression` (blocking unless the rule says otherwise, exit 1), `inconclusive` (noise: add runs, at most 3 per side, decided before looking), `improvement`, `stable`. Exit 2 means the runs are not comparable (other core, tier, text read or request profile). Runs recorded before the ingestion pin carry none (every run up to `2026-12-04_dev_243cce92_nojudge-3`, the baseline after the line-structure changes): `compare` warns (stderr and the report's header) instead of refusing, so check with `git log -- evals/results/bench-v1/ingestion.json` that no ingestion change separates them.
- A comparison is valid only between runs with the same core, tier and request profile, and the same configuration except the variable under study. After any model, provider or prompt change that is not the variable, make a new reference.
- Current `dev` reference: `2026-12-04_dev_f6d0da0a_nojudge-3` (config `f6d0da0a`, OCR text, `mixed` request profile; `nojudge-2` is a second sample of the same config and text, pass both as `--baseline`). There is no `easy-single` reference yet: the first `easy-single` `dev` run of the current code will be one. Runs before the OCR (PR #16) read other text for `dinum-fr-guide-ia-agents`: `compare` refuses the pinned ones (`f6d0da0a_nojudge`, `5a5c6f66_nojudge`) and only warns on the unpinned older ones, which are just as invalid. Measured noise and the first reference: `evals/results/bench-v1/REFERENCE.md` (config `4627ea8a`, 2026-12-03). Between two identical `dev` runs the paired 95 % interval is about ±4 pts on delivery, ±6 pts on coverage and ±10 pts on first-pass rejection; latency drifts by ~20 s with provider load. Missing questions come from the 120 s document deadline, on different documents each run. Option positions are not a product metric in the benchmark: the fixed plan seed gives every document the same per-slot shuffle.
- Component commands on the reference run write to `evals/results/bench-v1/components/` (`--out`).
- Report results with their interval and the run count. Do not conclude on a gap of a few points from one run: see the MDE table in the datasheet, §4.

## Screening subset (C-60)

A model swap or a big prompt change costs 2 to 5 $ on full `dev`. Stage 1 runs the same configuration on `screen`, 6 fixed `dev` documents (68 questions; `evals/bench/subsets.py`, pinned by `tests/unit/test_bench_subsets.py`: another list is another name). Stage 2 is the full `dev` run, only for a promoted idea. Figures and reasons: `evals/results/bench-v1/SCREEN.md`.

```bash
make quality-estimate TIER=dev ARGS="--subset screen"
make quality-screen BUDGET=0.3                     # quality run --tier dev --subset screen
make quality-compare BASE="evals/results/bench-v1/runs/2026-12-07_dev_f529e94b_nojudge.json" \
  CAND="evals/results/bench-v1/runs/<date>_dev-screen_<cfg>_nojudge.json" SUBSET=screen
make quality-dev BUDGET=0.6                        # stage 2, same configuration: the cache replays the 6 docs
```

- **Free baseline:** `compare --subset screen` restricts every run to the 6 documents (report, pins, text pin), so a stored full `dev` run of the baseline configuration is the screening baseline. Current defaults: `2026-12-07_dev_f529e94b_nojudge`. Without `--subset`, `compare` refuses a screening run against a full run (exit 2); replays and `baseline-compare` refuse to read them together.
- The run records `pins.subset`, the stem `<date>_dev-screen[-<profile>]_<config>…`, the report header and `dev (screen)` in `HISTORY.md`. `--profile` combines with it.
- **Stage 2:** the cache key holds neither tier nor other documents, so the full `dev` run with the same configuration replays the screened documents (0 to 10 % of their calls missed, from concurrency races within a document) and pays roughly the other 10: about 0.28 $ instead of 0.43 $ for the current defaults. Change nothing between stages, keep the cache, start stage 2 as run 1. The replayed documents are the same sample as the screening run: never count them twice; a second `dev` sample is `--repeat 2`.
- **Decision rule, written before the run** (target metric, cost and latency limits). Measured screen 95 % half-widths on identical-config pairs: delivery ±2.4 pts, coverage ±10 pts, first-attempt rejection ±13 pts, cost/question ±23 %, latency ±58 % (1.5 to 1.9× `dev`). **Drop** if a hard gate fails, a blocking regression, the target metric worse by more than its width, or cost/latency past the limits. **Promote** to full `dev` if the target metric improves by more than its width (coverage > 10 pts, first-attempt rejection > 13 pts) without blocking regression; `dev` decides the adoption. Otherwise **inconclusive**: `dev` only on strong priors, else drop; never re-run screen for another draw. Verdict labels alone mislead (3 false non-blocking verdicts of 45 on identical pairs): read the gap against the widths.
- Not for small prompt tweaks (a few points): go to `dev`, `--repeat` if needed. N-7 latency is checked on `dev`. Guessability replays (`answer-check`, `blind-solve`) work on a screening run but their 6-document noise is not measured.

## Request profiles (C-39)

The frozen manifest fixes each document's options: 20–30 % easy questions and about 30 % `multiple` on most documents. A **request profile** overrides the difficulty and type mix of every document for a whole run, without touching the frozen folder (`evals/bench/profiles.py`):

| Profile | Mix | Use |
|---|---|---|
| `mixed` (default) | the manifest as is | regression checks, references of the full product |
| `easy-single` | every question easy, single answer; count, focus, language and seed kept | the quality phase, first step (`docs/research/quality-phase.md`) |
| `medium-single` | every question medium, single answer | the quality phase, medium level (`docs/research/difficulty-levels.md`) |
| `hard-single` | every question hard, single answer | the quality phase, hard level (same document) |

```bash
make quality-estimate TIER=dev ARGS="--profile easy-single"
make quality-smoke BUDGET=0.15 ARGS="--profile easy-single"
make quality-dev BUDGET=1.0 ARGS="--profile easy-single"
```

- The run records its profile: `pins.profile`, the stem (`<date>_<tier>-easy-single_<config>…`; unchanged for `mixed`), the report header and the `Profil` column of `HISTORY.md`. Runs recorded before profiles read as `mixed`.
- `quality compare` refuses runs of different profiles (exit 2), on either side or between repeats, like the ingestion pin. Every replay command (`replay-verifier`, `retrieval-check`, `answer-check`, `key-rules`, `blind-solve`) and `baseline-compare` refuse to read runs of two profiles together, before any call. A replay's profile is the profile of the runs it read. The plain-LLM baseline uses the manifest's options, so it reads as `mixed`.
- `quality estimate --profile` prices from the latest run of the same configuration and profile, else from the same configuration under another profile (the basis says so; easy questions are usually cheaper, so it is an upper bound).
- Every profile needs its own baseline: an `easy-single` candidate compares only with an `easy-single` baseline of the same tier.
- A profile's definition never changes once a run used it (`tests/unit/test_bench_profiles.py` pins them): another mix is another name. Add one with an entry in `PROFILES` and in `ProfileName` (`src/quiztonic/cli/measure/common.py`).
- Level indicators (C-48): every run reports, per difficulty, the passages behind the key (one, or two distinct) and the reworded share; `answer-check --condition retrieved_passage` (ordering of the levels, a hurried reader with the top-1 passage) and `--condition single_passage --condition cited_passages` (necessity of each passage of a hard question) are on demand, a few cents each. The medium and hard model references follow `evals/results/bench-v1/components/levels-reference/INSTRUCTIONS.md` and `docs/research/scripts/levels_reference.py`.

## Verifier reference (version 1.2.0)

Follow `evals/datasets/bench-v1/components/verifier/GUIDE.md` (§10 for the plan since 1.2.0). The 220 items (`items-human.jsonl`, `items-llm.jsonl`, drawn from the reference run in 1.1.0 by `selection.yaml`) carry a **model reference**, no human check (the maintainer's decision, 2026-12-03):

- **Primary annotator**: Claude, the most capable model available, high reasoning effort, blind (subagents fed only `Item.blind()` and the document text, never the key, the verdict or other labels; audit their tool calls for forbidden paths). Each label has a `rationale`. File `labels-claude-high.json`. The first, default-effort pass (`labels-claude.json`, 1.1.0) stays for intra-family stability only.
- **Second opinion**: a model of another family than generator and verifier, `quality annotate-llm --items ... --model mistralai/mistral-large-2512 --budget-usd ... --out ...` (one call per whole document, with rationale; paid, estimate first; a busy shared pool answers 429, retried by `--retries`). File `labels-mistral-large.json`.
- **Arbitration**: items whose defect verdicts differ (`disputed_items`) go to a Claude pass at maximum effort that sees the blind item, the document and both rationales as anonymous A/B in a random order. `reference_labels` builds `labels-final.json` with the rule fixed beforehand: same options → `high`; same verdict, other options differ → `medium` (primary labels); verdicts differ → arbitration, `low`; no second label → `medium`.
- **Reliability**: the primary annotator labels the Belebele sample blind (same guide, plus the answer index); `quality belebele-labels --labels ...` scores it against the human key (free) into `evals/results/bench-v1/components/`.
- `quality agreement --items ... --labels a.json --labels b.json` gives the verifier's TPR/TNR against the first file and the agreement between the two. Report per subset, say "LLM reference (Claude, arbitrated)", never "human truth", and state the biases (Anthropic family with the Haiku generator, offset by Mistral; no human check; Belebele measures short passages only).
- Optional later: about 10 items checked by a person (`quality annotate-page --annotator baptiste` shows the 40 `focus` items; `baptiste` is the annotator id recorded in the frozen `selection.yaml`; local HTML, never commit it). New label files go into a MINOR version.

## Belebele (verifier on public questions, since 1.1.0)

`components/belebele/items.jsonl`: 100 Belebele questions in French and English (CC BY-SA 4.0, pinned revision). `uv run quiztonic quality belebele --budget-usd 0.2` verifies each one as is and with a planted wrong key (~400 calls, ~0.0005 $ each; `--pairs N` for a smoke, `--model` for another verifier) and writes to `evals/results/bench-v1/components/`. Read the key verdicts, not acceptance: Belebele fails QuizTonic's style criteria by design. Inverted stems ("which is NOT...") are reported apart: the verifier has no rule for them. `quality belebele-labels` scores an annotator's labels on the same items. `quality belebele-sample` rebuilds the sample from the pinned source files (only for a new version).

## Making a new version

- **MINOR** (adds files without changing what runs: labels, a new variant): add the files, update `README.md` and `CHANGELOG.md`, bump `version` in `manifest.yaml`, delete and rebuild `SHA256SUMS` (`quality seal`), add the new digest to `RELEASES` next to the old one. `CORES` must not change.
- **PATCH** (docs only, e.g. an attribution fix or `ERRATA.md`): same as MINOR.
- **MAJOR** (any change to documents, splits, options, tiers or gates; fixing an erroneous document): copy to `evals/datasets/bench-v<N+1>/`, edit, `quality build-variants` / `quality record` / `quality seal` there, add `RELEASES` and `CORES` entries for the new folder, set `CURRENT` in `evals/bench/manifest.py`, write the audit of what changed, and run the previous reference configuration on both versions (bridge run). Documents: licences allowed by `AGENTS.md` ("Eval and test documents"), recorded in `LICENSE.md`; never personal documents.
- Publish the downloads archive for every version that adds downloads: `uv run quiztonic quality pack --out <dir>` then a GitHub release `bench-v<N>` with the tar attached (the maintainer creates or approves the release). `quality fetch` reads the release of the current repository: when the repository is recreated (before going public), copy every `bench-v*` release and its archive to the new one under the same tag.

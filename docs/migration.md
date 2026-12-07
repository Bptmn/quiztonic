# Documentation migration to English

> **Temporary page.** It plans the move of every French document to its English target, in four batches that can run in parallel, then a short cleanup. It is deleted by the cleanup step, together with the *pending* marks in [index.md](index.md), [README.md](README.md) and [decisions.md](decisions.md).

## Already done (phase A)

- English `README.md` (front page), [docs/README.md](README.md) (guide), [docs/index.md](index.md) (agents' map with the target layout), [docs/status.md](status.md) (translated from `docs/STATUS.md`), [docs/decisions.md](decisions.md) (repository decisions complete, `D-n`/`C-n` titled, bodies pending), [docs/tester-guide.md](tester-guide.md) (from `docs/TESTER.en.md`).
- Dropped, not translated: `README.fr.md` and `docs/TESTER.md` (French copies of English pages). The test feedback form is English only.
- `CONTRIBUTING.md` and `SECURITY.md` updated for the English-only rule.
- `AGENTS.md` (new) holds the generic rules for every coding agent; `CLAUDE.md` imports it. Personal workflow rules (language of chat replies, currency, trackers) left the repository; the `benchmark` skill says "the maintainer".

## Rules for every batch

1. **English only, generic.** No contributor named as an addressee or a decision maker: "Baptiste decided" becomes "the maintainer decided", "Baptiste's documents" becomes "the owner's documents", "ask Baptiste" becomes "ask the maintainer". Authorship stays only in `LICENSE` and `pyproject.toml`; the PRD's *Author* header line is dropped. No personal tracker, artifact link (`claude.ai/artifact/…`), workspace path or chat-style instruction.
2. **Money in US dollars**, the currency providers bill and reports record. A threshold that was set in euros keeps its euro value with the dollar equivalent, for example "€0.005 (about $0.006)", at the rate the source document gives beside it (about 1 € = 1.16 $ in December 2026).
3. **Translate, do not rewrite the facts.** Keep every identifier (`F-n`, `N-n`, `D-n`, `C-n`, `Q-n`), date, number, run name and file path. A fact that looks wrong or stale is flagged in the pull request, not silently changed.
4. **Shape for agents, not for prose:** short sections, one fact per bullet where possible, tables for settings. A reference page opens with one paragraph saying what it covers and links to its guide section ([docs/README.md](README.md)). The status line of a conclusion document reads `> **Status as of YYYY-MM-DD:** …`.
5. **File names:** lowercase kebab-case in `docs/` (`quality-bench.md`, `research/difficulty-levels.md`). Top-level community files keep their usual names.
6. **One move, one deletion.** A French source owned by a single batch is deleted (`git rm`) in the same pull request that adds its English target, and every link to it in the repository is updated (`git grep -n '<old path>'`). `PRD.md` and `DESIGN.md`, read by several batches, are deleted only by the cleanup step.
7. **Never edit a frozen folder** (`evals/datasets/bench-v1/`) or a generated measurement record (`evals/results/**/runs/`, `components/`, `baselines/`, dated reports in `evals/results/`, `evals/benchmark/`, `.json`, `.jsonl`). See "Not migrated" below.
8. **No code changes.** Code comments, report generators and the demo page belong to the code audit (see "Code that writes French").
9. **Checks before pushing:** `make lint typecheck test` (the docs have no test yet, but links inside code and the OpenAPI snapshot do), and a link check of the touched Markdown files.

## The four batches

Batches are disjoint by the files they **write**. Several batches may **read** `PRD.md` and `DESIGN.md`; none edits them.

### Batch 1 — product, decisions, history

| French source | English target |
|---|---|
| `PRD.md` §1–10, §12–14 | `docs/product.md` |
| `PRD.md` §11 (`D-n`) and `DESIGN.md` §22 (`C-n`) | `docs/decisions.md`: replace each *pending* row with a `### ID — title` section under its topic (decided, last changed, decision, alternatives set aside, reason) |
| `PRD.md` §15, `DESIGN.md` version history, `docs/MVP.md` | `docs/history.md` (one changelog, newest first; former PRD and DESIGN version numbers kept as labels) |

Deletes `docs/MVP.md`. About 900 lines of source.

### Batch 2 — design topic pages

| French source | English target |
|---|---|
| `DESIGN.md` §1 Principles, §2 Overview and tree, §3 Request flow, §7 Graph | `docs/architecture.md` |
| `DESIGN.md` §4 Ingestion (4.1–4.8) | `docs/ingestion.md` |
| `DESIGN.md` §5 Index and search, §6 Coverage plan | `docs/retrieval.md` |
| `DESIGN.md` §8 Generation | `docs/generation.md` |
| `DESIGN.md` §9 Verification | `docs/verification.md` |
| `DESIGN.md` §10 Model access, §11 Costs and latency | `docs/models-and-costs.md` |
| `DESIGN.md` §12 REST API (with the review mode, §12.6) | `docs/api.md` |
| `DESIGN.md` §13 Configuration | `docs/configuration.md` |
| `DESIGN.md` §16 Tests, §17 Tooling and CI, §18 Dependencies, §19 P1 anchors, §20 Build order, §21 Early risks | `docs/development.md` |

Deletes nothing (`DESIGN.md` goes in the cleanup). About 1,000 lines of source; the largest batch, but one author keeps the cross-references between parts consistent.

### Batch 3 — operations, measurement, glossary

| French source | English target |
|---|---|
| `docs/EXPLOITATION.md`, `DESIGN.md` §14 Observability | `docs/operations.md` |
| `docs/BENCHMARK.md`, `DESIGN.md` §15 Evaluation | `docs/quality-bench.md` |
| `docs/GLOSSAIRE.md` | `docs/glossary.md` |
| `evals/results/README.md` | same path, English |
| `evals/results/COST.md`, `BENCHMARK.md`, `TUNING.md`, `OCR.md`, `RETRIEVAL.md`, `UNDETERMINED.md` (conclusion documents, hand-written) | same paths, English |
| `evals/results/bench-v1/JUDGE_CALIBRATION.md`, `PLAIN_LLM.md`, `PROMPT_A.md`, `REFERENCE.md`, `RULE_B.md` | same paths, English |
| `evals/results/bench-v1/components/{easy-single-echo,easy-single-indicators,easy-single-levers,easy-single-reference,easy-single-rejected,levels-reference}/README.md` | same paths, English |
| `evals/datasets/corpus/README.md`, `evals/datasets/corpus/LICENSE.md` (not frozen) | same paths, English |
| `tests/fixtures/pdf/LICENSE.md` | same path, English |

Deletes `docs/EXPLOITATION.md`, `docs/BENCHMARK.md`, `docs/GLOSSAIRE.md`. About 2,300 lines of source.

### Batch 4 — research and archive

| French source | English target |
|---|---|
| `docs/research/AUDIT_BENCHMARK_V1.md` | `docs/research/benchmark-v1-audit.md` |
| `docs/research/BENCHMARK_STRATEGY.md` | `docs/research/benchmark-strategy.md` |
| `docs/research/CITATION_SUPPORT.md` | `docs/research/citation-support.md` |
| `docs/research/COST_LEVERS.md` | `docs/research/cost-levers.md` |
| `docs/research/DIFFICULTY_LEVELS.md` | `docs/research/difficulty-levels.md` |
| `docs/research/FORMATS.md` (drop its private artifact link) | `docs/research/formats.md` |
| `docs/research/GUESSABILITY.md` | `docs/research/guessability.md` |
| `docs/research/INGESTION_OSS.md` | `docs/research/ingestion-oss.md` |
| `docs/research/LANGSMITH.md` | `docs/research/langsmith.md` |
| `docs/research/LATENCY.md` | `docs/research/latency.md` |
| `docs/research/QUALITY_PHASE.md` | `docs/research/quality-phase.md` |
| `docs/research/URL_PROPOSAL.md` | `docs/research/url-proposal.md` |
| `docs/research/fixtures/LICENSE.md`, `docs/research/results/guessability/LICENSE.md` | same paths, English |
| `docs/review/2026-12-REVIEW.md` | `docs/archive/2026-12-review.md` |
| `docs/OPEN_SOURCE.md` | `docs/archive/publication-audit.md`, once the repository is public (its click list is still in use until then) |
| `docs/superpowers/` (plans and specs, delivered, "do not re-execute") | **deleted**, not translated: about 1,700 lines of finished plans, kept in Git history |

Deletes every French source above. Updates the links to them across the repository, including `docs/status.md` and the conclusion documents. About 4,300 lines of source: the longest batch; it can split by file if needed, since research files do not depend on each other.

`docs/research/prompts/*.md`, `docs/research/results/guessability/*.md` (generated) and `evals/bench/baseline_prompt.md` are already English or generated: untouched.

## Cleanup (after batches 1–4 are merged)

1. Delete `PRD.md` and `DESIGN.md`.
2. Repository-wide, replace references: `DESIGN §x` → the topic page, `DESIGN C-n` / `PRD D-n` → `C-n` / `D-n` (in [decisions.md](decisions.md)), `PRD F-n` → `F-n` (in `product.md`). In docs only; code comments go to the code audit.
3. Remove the *pending* marks and migration notes from [index.md](index.md), [README.md](README.md), the front page and [decisions.md](decisions.md); repoint the guide's links to the English pages; delete this page.
4. Check that no French remains outside data: `git grep -l -E ' (le|la|les|des|une) ' -- '*.md' ':!evals/datasets' ':!evals/results/**/runs'` and read what it finds.

## Not migrated: decision needed

**Frozen bench folder** (`evals/datasets/bench-v1/`, pinned by `tests/unit/test_bench_freeze.py`). French narrative files: `README.md` (datasheet, 193 lines), `CHANGELOG.md`, `LICENSE.md`, `components/verifier/GUIDE.md` (152 lines). Personal mentions: "Baptiste" in `CHANGELOG.md` (2), `LICENSE.md` (1), `GUIDE.md` (11), and `components/verifier/selection.yaml` (`annotators: [baptiste, claude]`, used by the tooling and asserted by `test_bench_freeze.py` and `test_bench_tooling.py`). Options:

- **(a) Leave as is:** a frozen record, linked as "French" from the English pages.
- **(b) A docs-only PATCH release 1.2.1:** translate and de-personalize the four Markdown files, regenerate `SHA256SUMS`, add the 1.2.1 digest to `RELEASES` and a CHANGELOG entry; `CORES` (the files that run) do not change, so runs stay comparable. The freeze test was designed for this ("MINOR or PATCH for additions and docs"). `selection.yaml` stays, as renaming an annotator is not a docs change.

Recommended: (b), as its own small pull request after batch 3 (which writes `quality-bench.md` and links the datasheet).

**Generated measurement records.** Dated reports and their JSON (`evals/results/bench-v1/runs/`, `components/`, `baselines/`, `evals/results/20*.md`, `fiction/`, `long/`, `ocr/`, `evals/benchmark/`, `evals/datasets/corpus/results/`, `docs/research/results/`) are written in French by the measurement code and are records: never translated or regenerated. The only "Baptiste" matches in JSON records are the economist Jean-Baptiste Say, in document content. `evals/results/bench-v1/HISTORY.md` and `components/easy-single-levers/compare.md` are generated too: they turn English when the generators do, at the next run.

## Code that writes French (for the code audit, not these batches)

- **Report generators** emit French Markdown: `evals/report.py`, `evals/answer.py`, `evals/blind.py`, `evals/key_rules.py`, `evals/ocr.py`, `evals/replay.py`, `evals/retrieval.py`, `evals/bench/baseline.py`, `evals/bench/belebele.py`, `evals/bench/run.py` (`HISTORY.md`). Making them English changes every future report; old reports stay French.
- **The `/demo` page** (`src/quiztonic/api/static/demo.html`) is in French; the tester guide says so.
- **Personal mentions in code comments:** `tests/unit/test_cli_tracing.py` and `tests/support/tracing.py` ("as in Baptiste's `.env`" → "as in a developer's `.env`"). `tests/unit/test_bench_tooling.py` and `test_bench_freeze.py` use the annotator name `baptiste`, mirroring the frozen `selection.yaml`: leave them while the folder is frozen.
- **References to `DESIGN` and `PRD` in code comments** (about 230, mostly `DESIGN C-n`): after the cleanup, `C-n` alone still resolves, in `docs/decisions.md`.

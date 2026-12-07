# Documentation migration to English

> **Temporary page.** It plans the move of every French document to its English target, in four batches that can run in parallel, then a cleanup. It is deleted by the cleanup, together with the *pending* marks in [index.md](index.md), [README.md](README.md) and [decisions.md](decisions.md).

## Already done (phase A)

- English `README.md` (front page), [docs/README.md](README.md) (guide), [docs/index.md](index.md) (agents' map with the target layout), [docs/status.md](status.md) (translated from `docs/STATUS.md`), [docs/decisions.md](decisions.md) (repository decisions complete, `D-n`/`C-n` titled, bodies pending), [docs/tester-guide.md](tester-guide.md) (from `docs/TESTER.en.md`).
- Dropped, not translated: `README.fr.md` and `docs/TESTER.md` (French copies of English pages). The test feedback form is English only.
- `CONTRIBUTING.md` and `SECURITY.md` updated for the English-only rule.
- The code audit (#62) made the measurement reports, `HISTORY.md` and the `/demo` page English; compare verdicts are now `regression` / `inconclusive` / `improvement` / `stable` / `not measured`, and `HISTORY.md` marks references `Ref.`.
- `AGENTS.md` (new) holds the generic rules for every coding agent; `CLAUDE.md` imports it. Personal workflow rules (language of chat replies, currency, trackers) left the repository; the `benchmark` skill says "the maintainer".

## Rules for every batch

1. **English only, generic.** No contributor named as an addressee or a decision maker: "Baptiste decided" becomes "the maintainer decided", "Baptiste's documents" becomes "the owner's documents", "ask Baptiste" becomes "ask the maintainer". Authorship stays only in `LICENSE` and `pyproject.toml`; the PRD's *Author* header line is dropped. No personal tracker, artifact link (`claude.ai/artifact/…`), workspace path or chat-style instruction.
2. **Money in US dollars**, the currency providers bill and reports record. A threshold that was set in euros keeps its euro value with the dollar equivalent, for example "€0.005 (about $0.006)", at the rate the source document gives beside it (about 1 € = 1.16 $ in December 2026).
3. **Translate, do not rewrite the facts.** Keep every identifier (`F-n`, `N-n`, `D-n`, `C-n`, `Q-n`), date, number, run name and file path. A fact that looks wrong or stale is flagged in the pull request, not silently changed.
4. **Shape for agents, not for prose:** short sections, one fact per bullet where possible, tables for settings. A reference page opens with one paragraph saying what it covers and links to its guide section ([docs/README.md](README.md)). The status line of a conclusion document reads `> **Status as of YYYY-MM-DD:** …`.
5. **File names:** lowercase kebab-case in `docs/` (`quality-bench.md`, `research/difficulty-levels.md`). Top-level community files keep their usual names.
6. **Create, never delete; stay in your files.** A batch writes only the files listed for it below: it creates its English targets and translates in place the files it owns. It deletes no French source and edits no shared file; the cleanup does both, once all batches are merged, so that no two sessions ever write the same file. Links in a new page point to the English **target** paths, even when another batch has not merged yet.
7. **Shared files belong to the cleanup:** `PRD.md`, `DESIGN.md`, `README.md`, `docs/README.md`, `docs/index.md`, `docs/status.md`, `docs/migration.md`, `AGENTS.md`, `CLAUDE.md`, `CONTRIBUTING.md`, `.claude/skills/benchmark/SKILL.md`. A batch that finds something to change there lists it in its pull request for the cleanup.
8. **Port what moved meanwhile.** Before opening its pull request, a batch merges the base branch and ports into its targets any change made since it started to the sections it translates (other work keeps updating `DESIGN.md`, `PRD.md` and the French docs until the cleanup): `git log -p <start>..origin/feat/mvp -- <sources>`.
9. **Never edit a generated measurement record** (`evals/results/**/runs/`, `components/**` except the README files listed in batch 3, `baselines/`, dated reports in `evals/results/`, `evals/benchmark/`, `docs/research/results/`, any `.json` or `.jsonl`). The frozen bench folder changes only through batch 3's docs-only release, by its versioning rules.
10. **No code changes**, except the one `RELEASES` line batch 3 adds. Use the English report terms the code now writes (verdicts above, `Ref.`), not the old French ones.
11. **Checks before pushing:** `make lint typecheck test` (the docs have no test yet, but links inside code and the OpenAPI snapshot do), and a link check of the touched Markdown files.

## The four batches

Batches are disjoint by the files they **write**: each file below appears in one batch only, and no batch writes a shared file (rule 7).

- **`PRD.md` and `DESIGN.md` are owned by the cleanup**, run by the batch 1 session once batches 2–4 are merged. Batches 1–4 only **read** them.
- The batches can start together, from the same base commit, and merge in any order.

### Batch 1 — product, decisions, history

| French source | English target |
|---|---|
| `PRD.md` §1–10, §12–14 | `docs/product.md` |
| `PRD.md` §11 (`D-n`) and `DESIGN.md` §22 (`C-n`) | `docs/decisions.md`: replace each *pending* row with a `### ID — title` section under its topic (decided, last changed, decision, alternatives set aside, reason) |
| `PRD.md` §15, `DESIGN.md` version history, `docs/MVP.md` | `docs/history.md` (one changelog, newest first; former PRD and DESIGN version numbers kept as labels) |

Writes `docs/product.md`, `docs/decisions.md`, `docs/history.md`. Then runs the cleanup (below). About 900 lines of source.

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

Writes the nine pages above. About 1,000 lines of source; the largest batch, but one author keeps the cross-references between parts consistent.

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
| `evals/datasets/bench-v1/README.md`, `CHANGELOG.md`, `LICENSE.md`, `components/verifier/GUIDE.md` | same paths, English, in a docs-only PATCH release 1.2.1 (below) |

Writes the targets and in-place files above, plus `evals/datasets/bench-v1/manifest.yaml` (version), `evals/datasets/bench-v1/SHA256SUMS` and one new line in `tests/unit/test_bench_freeze.py`. About 2,700 lines of source.

**The bench docs release 1.2.1**, by the PATCH rule of the `benchmark` skill ("docs only: same as MINOR"):

1. Translate and de-personalize the four Markdown files ("Baptiste" → "the maintainer"; the annotator id `baptiste` stays where it names the id in `selection.yaml`). Add a `## 1.2.1 (date)` entry at the top of `CHANGELOG.md`: docs translated to English, nothing a run measures changed.
2. Bump `version` to `1.2.1` in `manifest.yaml`. Translate nothing else there: if its French descriptions are part of the core digest, changing them is a MAJOR change.
3. Rebuild `SHA256SUMS` (`uv run quiztonic quality seal`), then **add** `"1.2.1": "<digest>"` to `RELEASES` in `test_bench_freeze.py`, under the existing lines, which stay untouched. `CORES` must not change: if `test_bench_freeze.py` reports a core change, revert and stop.
4. Check `make quality-verify` and `make test`, and that `quiztonic quality compare` still accepts two stored 1.2.0 runs as before. If comparing a 1.2.1 run against a 1.2.0 baseline would be refused (a check on the version or the manifest hash rather than the core), stop and report before merging.
5. `components/verifier/selection.yaml` and every file a run reads stay as they are.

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

Writes the targets above. Deleting `docs/superpowers/` and the moved sources is left to the cleanup. About 4,300 lines of source: the longest batch; it can split by file if needed, since research files do not depend on each other.

`docs/research/prompts/*.md`, `docs/research/results/guessability/*.md` (generated) and `evals/bench/baseline_prompt.md` are already English or generated: untouched.

## Cleanup (after batches 1–4 are merged)

Run by the batch 1 session, alone.

1. Delete `PRD.md`, `DESIGN.md` and every French source moved by a batch: `docs/MVP.md`, `docs/EXPLOITATION.md`, `docs/BENCHMARK.md`, `docs/GLOSSAIRE.md`, `docs/research/` uppercase files, `docs/review/`, `docs/superpowers/`, and `docs/OPEN_SOURCE.md` once the repository is public. Port into the English pages anything merged into them since the batches started (rule 8).
2. Repository-wide, replace references: `DESIGN §x` → the topic page, `DESIGN C-n` / `PRD D-n` → `C-n` / `D-n` (in [decisions.md](decisions.md)), `PRD F-n` → `F-n` (in `product.md`). In docs only; code comments go to the code audit.
3. Update the shared files (rule 7): remove the *pending* marks and migration notes from [index.md](index.md), [README.md](README.md), the front page and [decisions.md](decisions.md); repoint every link to the English pages, in them and across the repository; set the bench version to 1.2.1 in [status.md](status.md); delete this page.
4. Check that no French remains outside data: `git grep -l -E ' (le|la|les|des|une) ' -- '*.md' ':!evals/datasets' ':!evals/results/**/runs'` and read what it finds.

## Not migrated

**Generated measurement records.** Dated reports and their JSON (`evals/results/bench-v1/runs/`, `components/`, `baselines/`, `evals/results/20*.md`, `fiction/`, `long/`, `ocr/`, `evals/benchmark/`, `docs/research/results/`) are records: never translated by hand or regenerated for the language. The code audit (#62) re-rendered in English the run reports its renderer reproduces byte for byte, rebuilt `HISTORY.md` and regenerated `evals/datasets/corpus/results/ingestion_check.md`; the older reports stay French. The only "Baptiste" matches in JSON records are the economist Jean-Baptiste Say, in document content.

**The annotator id `baptiste`** in the frozen `components/verifier/selection.yaml`, asserted by `test_bench_freeze.py` and `test_bench_tooling.py`, stays: renaming it is not a docs change.

## For the code audit, after the cleanup

- **References to `DESIGN` and `PRD` in code comments** (about 230, mostly `DESIGN C-n`): `C-n` alone still resolves, in `docs/decisions.md`; `DESIGN §x` should become the topic page.

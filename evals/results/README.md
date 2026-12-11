# Measurement results

What QuizTonic's measurements produced: conclusion documents, each answering one question, and the raw reports behind them. The measurement code is in `evals/`.

> **New here?** Read [`EVALUATION.md`](../../EVALUATION.md) first: the question, the method, three key results and the honest limits, in two minutes. Then the headline comparison with plain models, [`bench-v1/PLAIN_LLM.md`](bench-v1/PLAIN_LLM.md), and every benchmark run on one line each in [`bench-v1/HISTORY.md`](bench-v1/HISTORY.md).

## What is in this folder

| Path | What it is |
|---|---|
| Upper-case `.md` files here and in `bench-v1/` | The conclusion documents: one question each, with a status line (table below) |
| [`bench-v1/`](bench-v1/) | The quality bench: its runs, history, component measurements and baselines (details below) |
| [`ocr/`](ocr/) | Raw reports of the OCR measurements (`quiztonic ocr-check`), summarized in [`OCR.md`](OCR.md) |
| `mini/`, `fiction/`, `long/` | Raw reports of the retired eval suites, kept as history (below) |
| `UNDETERMINED_sample.csv` | The sample of answers classified one by one for [`UNDETERMINED.md`](UNDETERMINED.md) |

**Where the reference stands.** The latest `dev` reference is the three runs [`bench-v1/runs/2026-12-07_dev_801e2fcf_nojudge.md`](bench-v1/runs/2026-12-07_dev_801e2fcf_nojudge.md), `-2` and `-3`; the one before was [`2026-12-04_dev_f6d0da0a_nojudge-3`](bench-v1/runs/2026-12-04_dev_f6d0da0a_nojudge-3.md). References are marked in the `Ref.` column of [`bench-v1/HISTORY.md`](bench-v1/HISTORY.md), and [`docs/status.md`](../../docs/status.md) says which are valid for the current code. Older runs read a different text (OCR, C-36, changed one document of the `dev` split and two of the `test` split): do not compare them with it. The `test` split has no valid reference yet. The project's state is kept in [`docs/status.md`](../../docs/status.md).

### Inside `bench-v1/`

- `runs/`: one report per run, readable (`.md`) and complete (`.json`);
- `components/`: measurements of separate parts, without generating quizzes: verifier replayed on errors slipped in on purpose, public Belebele questions, blind check, answer test without the document, judge calibration. Also:
  - model-made references on whole runs: `easy-single-reference/` (easy questions) and `levels-reference/` (medium and hard questions, with each question's level; conclusions in [`docs/research/difficulty-levels.md`](../../docs/research/difficulty-levels.md));
  - verifier replays judging faithfulness on quotes alone (`*_quotes_delivered*`, conclusions in [`docs/research/citation-support.md`](../../docs/research/citation-support.md));
  - `quote-extension/` (quotes widened to their whole sentences, judged by Claude, same document);
- `baselines/`: the comparison with a plain model (see `PLAIN_LLM.md`);
- `HISTORY.md`: one line per run; the `Ref.` column marks the references. It is generated from `history.jsonl`: do not edit it by hand;
- `ingestion.json`: the fingerprint of the text read in each document, to see whether file reading changed (`make reading-bench-check`).

### The retired eval suites

`mini/`, `fiction/` and `long/` hold the runs of the former `quiztonic eval` command, one folder per suite, from 2026-11-27 to 2026-12-02. These suites are retired since 2026-12-04 and their documents are part of the quality bench's `dev` split. Their figures do not compare with bench runs; the historical conclusion documents (`BENCHMARK.md`, `COST.md`, `TUNING.md`, `UNDETERMINED.md`, `RETRIEVAL.md`) cite them.

## The conclusion documents

What the status means:

- **current:** describes the current product; it can be relied on;
- **historical:** the decision that came out of it holds, but the figures, commands or suites have changed since. Read it to understand why;
- **superseded:** its conclusion was replaced. Do not apply it; the status line says where to look.

| Document | The question | Status |
|---|---|---|
| [`OCR.md`](OCR.md) | Which model reads PDF pages without text, with what quality, at what cost? | current |
| [`bench-v1/JUDGE_CALIBRATION.md`](bench-v1/JUDGE_CALIBRATION.md) | Can the judge that scores delivered questions be trusted? | current |
| [`bench-v1/PLAIN_LLM.md`](bench-v1/PLAIN_LLM.md) | What does QuizTonic bring compared with a plain model reading the whole document? | current |
| [`bench-v1/SCREEN.md`](bench-v1/SCREEN.md) | How large a gap can a screening run on 6 `dev` documents see, what does it cost, and does the full `dev` run replay it? | current |
| [`bench-v1/GENERATOR_SCREEN.md`](bench-v1/GENERATOR_SCREEN.md) | Do bigger generators, or a rule against general-knowledge answers, make questions harder to guess, overall or on hard questions? | current |
| [`bench-v1/PROMPT_A.md`](bench-v1/PROMPT_A.md) | Are wrong answers written as genuine rival answers harder to rule out? | current |
| [`bench-v1/RULE_B.md`](bench-v1/RULE_B.md) | What is gained by no longer refusing a question outright when the verifier cannot settle a wrong answer? | current |
| [`bench-v1/REFERENCE.md`](bench-v1/REFERENCE.md) | What does the first quality bench measurement give, and which gap is only chance? | superseded |
| [`RETRIEVAL.md`](RETRIEVAL.md) | Should the verifier see the whole document or a few passages? | superseded |
| [`BENCHMARK.md`](BENCHMARK.md) | Which models to choose for generating and for verifying? | historical |
| [`COST.md`](COST.md) | Can the cost per question be lowered without changing models? | historical |
| [`TUNING.md`](TUNING.md) | How to get hard questions accepted without loosening the verifier? | historical |
| [`UNDETERMINED.md`](UNDETERMINED.md) | What to do when the verifier cannot settle a wrong answer? | historical |

## How files are named

- **Quality bench runs:** `bench-v1/runs/<date>_<tier>[-<subset>][-<profile>]_<config>[_nojudge][_rN][-N]`.
  - The tier is `smoke`, `dev`, `test` or `full`; `-screen` marks a screening run on 6 `dev` documents, `-easy-single` and the like a request profile.
  - `<config>` is the 8-character fingerprint of the configuration (models, prompts, settings): two runs with the same fingerprint measure the same system.
  - `_nojudge`: the judge did not run.
  - `_rN`: N-th run of one command launched with `--repeat`.
  - `-2`, `-3`: a new run that would have had the same name as an existing run.
- **Former suites** (`mini/`, `fiction/`, `long/`): `<date>_<config>[_nojudge][_rN | _xN]`, where `_xN` is the summary of N repeats.
- **Components and baselines:** the date, the measurement (`answer` for the answer test, `replay` for the replayed verifier, `judge-calibration`…), most often the model, then a fingerprint of the inputs.
- Each report exists as `.md`, to read, and as `.json`, complete, which the comparison and replay commands read back.

## Where to start

1. [`docs/quality-bench.md`](../../docs/quality-bench.md): how quality is measured.
2. [`bench-v1/HISTORY.md`](bench-v1/HISTORY.md): every quality bench run at a glance.
3. The latest quality work: [`docs/research/difficulty-levels.md`](../../docs/research/difficulty-levels.md) and [`docs/research/citation-support.md`](../../docs/research/citation-support.md), then `bench-v1/GENERATOR_SCREEN.md` and `PLAIN_LLM.md`; `OCR.md`; `JUDGE_CALIBRATION.md` before using the judge; `RULE_B.md` and `PROMPT_A.md` for older generation changes.

Historical and superseded documents only serve to find out why a decision was taken.

## Four things are called "benchmark"

- [`docs/quality-bench.md`](../../docs/quality-bench.md): the reference page of the quality bench (method, tiers, commands, costs). This is the one to read.
- [`evals/results/BENCHMARK.md`](BENCHMARK.md): the log of the model choice of 2026-12-02, measured on the former `mini` suite. Historical.
- `evals/benchmark/`: a folder of raw reports. It keeps those of the former `quiztonic benchmark` command (lists of candidate models, runs per candidate), and receives by default those of the replay commands (`replay-verifier`, `retrieval-check`, `answer-check`, `key-rules`, `blind-solve`).
- `evals/bench/`: the Python code of the quality bench (manifest, integrity, runs, comparison, statistics, annotation, judge calibration, baseline). The frozen documents it measures are in `evals/datasets/bench-v1/`.

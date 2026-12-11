# How QuizTonic is evaluated

A two-minute read on how the quality of QuizTonic's quizzes is measured, what the measurements show, and what they do not show yet. Every figure below comes from a recorded run; the links at the end lead to the full reports.

## The question

**Is a QuizTonic quiz better than what you get by asking a strong model for a quiz in one call?** "Better" means questions you can trust: the answer is backed by a real quote from the document, the questions cover the whole document, the quiz arrives complete, in time and at a sensible cost.

## The method

- **A frozen benchmark.** 33 real documents (25 French, 8 English, 2 to 86 pages: course notes, old history books, a slide deck, a web page, guides), frozen on 2026-12-03 so every run reads exactly the same text. 16 documents are for tuning (`dev`), 17 are kept apart for milestones (`test`). [Datasheet](evals/datasets/bench-v1/README.md).
- **Checks in code on every question.** Each quote must exist word for word in the document, the options must be well formed, a hard question must rest on two distinct passages.
- **A second model as a check.** Inside QuizTonic, a model from another vendor family re-checks every answer. For measurement, a separate judge model, itself tested against reference answers first, scores a sample of questions for a correct answer key and faithful quotes.
- **Honest statistics.** Results come with 95 % confidence intervals; small gaps from a single run are called noise, not progress. Each run records its models, prompts and the text it read, so it can be compared or replayed.
- **The same rules for the rivals.** In the comparison below, each plain model gets the whole document and the exact generation rules QuizTonic uses, in one call.

## Three key results

![Questions passing every check and document coverage: QuizTonic 182 of 182 and 94 %, Opus 5.5 alone 160 and 86 %, Haiku 5.5 alone 117 and 77 %, GPT-6 Luna alone 165 and 80 %, Gemini 3.8 Flash alone 157 and 76 %](docs/images/evaluation-chart.svg)

*Same 16 documents, 182 questions asked. QuizTonic: one run of its current default settings on 2026-12-07. Plain models: one call each per document on 2026-12-08. [Full report](evals/results/bench-v1/PLAIN_LLM.md).*

1. **Every question arrives and passes the checks.** QuizTonic delivered all 182 questions, each with a verified quote. A single call to a plain model loses some: invented or misplaced quotes, malformed questions, or, on long documents, the model runs out of room and the whole quiz is lost. The best plain model passes 165 of 182.
2. **The whole document is covered.** QuizTonic gives each question its own part of the document: 94 % of it is covered, against 86 % for the best plain model (Opus 5.5) and 76 to 80 % for the others.
3. **Fast and cheap.** About $0.002 per question, 12 times cheaper than Opus 5.5 alone, and 43 s per quiz on average against 63 to 110 s for the plain models.

## What it does not prove yet

- **More correct answers.** With the same rules, every model writes correct answers: the judge sees no gap on samples of 20 questions, too small to see anything but a large one.
- **Hard-to-guess wrong options.** About 8 in 10 QuizTonic questions can be answered from the options alone, without the document (75 % for Opus 5.5 alone). A bigger generator did not help ([screening](evals/results/bench-v1/GENERATOR_SCREEN.md)).
- **Truly hard questions.** A "hard" question cites two distinct passages, which is enforced, but only about 8 % need real multi-step reasoning; about 10 % of hard questions have quotes that do not fully prove the answer (target 3 %) ([difficulty levels](docs/research/difficulty-levels.md)).
- **Scale.** One run per system on 16 documents: conclusions hold for gaps above about 6 points.

## Why you may see other numbers

Two kinds of measurement appear in the project, and their figures differ on purpose:

- **The comparison above** is one run of QuizTonic's current default settings (2026-12-07, 16 documents, 182 questions): 182 of 182 delivered, 43 s on average, 59 s for the slowest quizzes (95th percentile).
- **The `dev` reference** is three earlier runs of a configuration one generation-rule change behind (2026-12-07, 3 × 16 documents): 544 of 545 questions delivered, and the slowest quizzes took 95, 79 and 69 s, 81 s on average, under the 90 s target. Timing moves from run to run, mostly because of hard questions refused several times in a row. [Status](docs/status.md) says which reference is valid for the current code.

## Going further

- [`docs/quality-bench.md`](docs/quality-bench.md): the method in full (splits, tiers, metrics, costs, how to compare runs).
- [`evals/results/bench-v1/PLAIN_LLM.md`](evals/results/bench-v1/PLAIN_LLM.md): the comparison with plain models, every measure and caveat.
- [`evals/results/bench-v1/HISTORY.md`](evals/results/bench-v1/HISTORY.md): every benchmark run, one line each.
- [`evals/results/bench-v1/JUDGE_CALIBRATION.md`](evals/results/bench-v1/JUDGE_CALIBRATION.md): how far the judge model can be trusted.
- [`evals/results/`](evals/results/README.md): every measurement report and conclusion document.

The chart is drawn from the recorded comparison by `uv run python scripts/make_evaluation_chart.py`; a test fails if it drifts.

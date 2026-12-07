# QuizTonic against a plain model (bench-v1 benchmark, development split)

> **Status as of 2026-12-04:** up to date. The only comparison with a plain model ([C-35](../../../docs/decisions.md)), made before OCR on run `243cce92_nojudge-3`. Redo it only if the generation rules or models change.

*Measured on 2026-12-04: 16 documents, 182 questions, one pass per system, judge on 20 questions per system.*

## In short

Three models, on their own, were each given every document of the development split in full, with QuizTonic's instructions in condensed form: number of questions, difficulties, verbatim citations, no "which of these is not". One call per document, with no verification at all. The three models are Claude Haiku 5.5 (QuizTonic's own generator), OpenAI's GPT-6 Luna (same price) and Google's Gemini 3.8 Flash (about 8 times more expensive).

- **Answers are correct everywhere, within the precision of this measurement.** The judge confirms the right answer on 19 or 20 questions out of 20 for each of the four systems: 95 % for QuizTonic, 100 % for plain Haiku and GPT-6 Luna, 95 % for Gemini Flash. With 20 questions the margin of error is about ±15 points: the measurement only shows large gaps, and there are none. If QuizTonic's verification makes answers more correct, the gain is below about fifteen points on this split, perhaps much smaller. This measurement cannot see it.
- **Citations hold, except with Gemini Flash.** Plain Haiku and GPT-6 Luna find 99 % of their citations verbatim, and the judge finds them faithful. Gemini Flash invents more: 94 % found, 85 % judged faithful. Only 85 % of its questions pass the product's automatic checks, and one document out of 16 came back unreadable.
- **On its own, a model leaves clues.** GPT-6 Luna puts the right answer in first position 87 times out of 100, Haiku 39 times (chance: 25; QuizTonic: 14, because it shuffles the options). With plain Haiku the right answer is the longest 62 times out of 100, against 42 with QuizTonic. Shuffling could be added to a plain model at no cost; length could not. Yet a model guessing from the (shuffled) options alone does about as well everywhere: 78 % for QuizTonic, 81 to 85 % for the plain models, a gap within the noise.
- **QuizTonic covers the document better:** 88 % of the document's parts have a question, against 72 to 84 % for the plain models. On its own, a model lingers on some parts and forgets others.
- **Price per delivered question:** plain Haiku ($0.0007) and GPT-6 Luna ($0.0003) cost 3 to 8 times less than QuizTonic ($0.0025). Gemini Flash costs twice as much ($0.0048) for a worse result. Waiting times are comparable: 39 to 71 s on average per quiz, 57 s for QuizTonic.

**What it means for QuizTonic.** QuizTonic cannot be sold on the idea that "a plain LLM is often wrong": with good instructions, a good small model produces correct, well-cited questions, for much less. What is measured in QuizTonic's favour:
- coverage of the whole document;
- no position or length clues;
- the guarantee that every citation exists;
- robustness against a less reliable model (Gemini Flash), whose errors the pipeline would have filtered out.

The value of verification for answer correctness remains to be proven with a finer measurement.

**To decide (maintainer).**
1. Should the gain from verification be proven? It would take judging every question: about $4.4 per system, ~$17 for all four. Another route would be to measure on harder documents, where a plain model makes more mistakes.
2. Should the product pitch move towards coverage, guarantees and the absence of clues?
3. Should the pipeline's cost be revisited? It is 3 to 8 times more expensive than a single well-guided call.

## Full table

| Measure | QuizTonic (run `243cce92_nojudge-3`) | Haiku 5.5 alone | GPT-6 Luna alone | Gemini 3.8 Flash alone |
|---|---|---|---|---|
| Failed documents | 0/16 | 0/16 | 0/16 | 1/16 (unreadable response) |
| Questions delivered | 180/182 (99 %) | 181/182 (99 %) | 181/182 (99 %) | 172/182 (95 %) |
| Compliant with the product's automatic checks | 180/182 (99 %) | 180/182 (99 %) | 174/182 (96 %) | 154/182 (85 %) |
| Citations found verbatim | 100 % | 99.6 % | 99.0 % | 93.8 % |
| **Exact key (calibrated judge, 20 q.)** | 95 % (19/20, CI 76-99 %) | 100 % (20/20, CI 84-100 %) | 100 % (20/20, CI 84-100 %) | 95 % (19/20, CI 76-99 %) |
| **Citation faithfulness (calibrated judge, 20 q.)** | 100 % (CI 84-100 %) | 100 % (CI 84-100 %) | 100 % (CI 84-100 %) | 85 % (17/20, CI 64-95 %) |
| Document coverage (Coverage@N) | 88 % | 74 % | 84 % | 72 % |
| Negated stems | 0 % | 0 % | 0.6 % (1) | 0 % |
| Right answer in 1st position (chance: 25 %) | 14 % | 39 % | 87 % | 24 % |
| Right answer = longest option | 42 % | 62 % | 53 % | 38 % |
| Difficulty and type mix respected | (guaranteed by the plan) | 14/16 documents | 16/16 | 13/16 |
| Guessable from the options alone (gpt-oss-120b, shuffled options) | 78 % | 81 % | 85 % | 81 % |
| Cost per delivered question | $0.0025 | $0.0007 | $0.0003 | $0.0048 |
| Cost of the split (16 quizzes) | $0.45 | $0.13 | $0.06 | $0.82 |
| Mean / p95 time per quiz | 57 s / 116 s | 53 s / 112 s | 39 s / 58 s | 71 s / 117 s |

CI: 95 % confidence interval (Wilson). One pass per system: gaps of a few points are within the noise. The "guessable" test has a margin of about ±6 points. The gaps in position, length, coverage and Gemini Flash's citations, on the other hand, are clear.

Detail:
- **Failures of the automatic checks**
  - Plain Haiku: one question with 3 options, one citation not found.
  - GPT-6 Luna: 6 citations not found, one invalid key, one negated stem.
  - Gemini Flash: 18 citations not found.
- **Questions rejected by the judge**
  - QuizTonic: one key judged inexact (`dinum-fr-guide-ia-agents`).
  - Gemini Flash: two unfaithful citations (`mdn-fr-redirections`) and one question both wrong and badly cited (`anssi-fr-cybersecurite-startups`).

Files, in `baselines/`:
- the three plain-model measurements: `2026-12-04_dev_*.json` and `.md`;
- the "guessable" tests: `2026-12-04_answer_*`;
- the judged samples: `*_judge20_s0.json`, drawn with seed 0 and spread across documents;
- the raw table: `2026-12-04_dev_comparison.md`, produced by `quiztonic bench baseline-compare`.

## Method

- **Command:** `quiztonic bench baseline --tier dev --model … --budget-usd …` ([quality-bench.md](../../../docs/quality-bench.md), C-35). One call per document: the full extracted text, the same one QuizTonic reads, with fingerprint `c0b903afcfd4`. The document's options: number, difficulties, types, language. The prompt `evals/bench/baseline_prompt.md` condenses the rules of `generation.md`. Temperature 0.7, like the product's generation, the model's default reasoning, at most 32,000 output tokens. No verification, no retry.
- **Scoring:** the product's deterministic checks (`precheck`), with citations searched in the whole text. A question with invalid options or key is not delivered. A citation not found, a correct option without a citation, a negated stem or a wrong language count against the contract. The free metrics (coverage, key position and length) are computed as for QuizTonic.
- **QuizTonic:** the recorded run `2026-12-04_dev_243cce92_nojudge-3`, with no new run. Its "guessable" test was redone on that run (`2026-12-04_answer_openai-gpt-oss-120b_44e2c9e6`, 78 %, like the 78.5 % of run `-2`).
- **Judge:** `quiztonic bench baseline-judge --sample 20 --seed 0`, calibrated configuration (Gemini 4 Hydrogen, `judge.md` 03b91c2fe417), with the same evidence as in a run (cited passages and three nearby passages per option). It is calibrated only for exact key and citation faithfulness (C-28).
- **Actual spend:** generation $0.13 (plain Haiku), $0.06 (GPT-6 Luna) and $0.82 (Gemini Flash); "guessable" tests $0.10; judge $1.60 ($0.34 to $0.45 per system). **Total: $2.71.** The unreadable Gemini call may need to be added, its cost was not reported (around $0.05). No model call was replayed from the cache, only a few text-similarity computations.

## Caveats

- **Text read:** the QuizTonic run predates the change in line structure of plain text (commit `d074e19`, C-33). For the 3 plain-text documents out of 16 (`mini-fr-revolution-francaise`, `fiction-en-halvren-tide-clock`, `long-fr-maspero-egyptologie`), it read a text with slightly different line breaks from the plain models'. The content is the same; the comparison stays indicative for these three documents.
- **Strong prompt:** the plain model receives QuizTonic's rules, condensed. A user who wrote "make me a quiz" would probably get worse. What is measured here is what the pipeline adds to a model that is already well guided.
- **One pass per system**, no repetition. The conclusions concern large gaps only.
- **Plain Haiku and the output cap:** on the two longest documents (20 questions), Haiku produced about 29,000 tokens, reasoning included, close to the 32,000 cap. No response was cut off.
- **Judge on 20 questions:** about ±15 points. It only sees large gaps. "No gap seen" does not mean "no gap".
- **Judge and Gemini Flash:** the judge (Gemini 4 Hydrogen) judged a model from its own family, with a risk of leniency. Even so, Gemini Flash is the worst on citations.
- **Gemini Flash and option shuffling:** its right answer is in first position only 24 times out of 100, without any shuffling on our side.

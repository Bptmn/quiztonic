# Verification

How a candidate question is checked before delivery: the deterministic prechecks, the optional extension of quotes to whole sentences, the LLM verifier and its verdicts, aggregation in code, the blind check of undeterminable options, duplicate detection, and the assembly of the final quiz. Requirements F-13 to F-15. For a short tour, read [Verification](README.md#verification) in the guide first.

> Formerly `DESIGN.md` §9: 9.1 → [Deterministic prechecks](#deterministic-prechecks), 9.2 → [LLM verifier](#llm-verifier), 9.3 → [Aggregation in code](#aggregation-in-code) and [Blind check](#blind-check), 9.4 → [Duplicates](#duplicates), 9.5 → [Assembly](#assembly). Identifiers: `F-n`, `N-n`, `Q-n`, `US-n` are in [product.md](product.md); `C-n` in [decisions.md](decisions.md).

## Deterministic prechecks

`checks.py`. Run before any call to the verifier, from the cheapest to the most expensive. The first failure produces a rejection reason, recorded in the trace:

| Check | Rejection reason |
|---|---|
| Exactly 4 options, non-empty, distinct after normalization | `options_invalid` |
| Valid key: 1 index for `single`; ≥ 2 correct and ≥ 1 wrong for `multiple`; type matching the slot | `key_invalid` |
| Stem not inverted: it asks neither for the false option nor for the exception ("Laquelle n'est pas…", "Quelle affirmation est fausse ?", "le moins probable", "Which … NOT", "EXCEPT"), in French as in English *(C-27, v0.18)* | `negated_stem` |
| If `QUIZTONIC_GENERATION__KEY_LENGTH_CHECK` (off by default), `single` question: the correct answer is not clearly the longest, that is at least 10 characters and 10 % more than each wrong answer *(C-43, v0.36)* | `length_cue` |
| Each citation: existing passage, and extract found as is, after whitespace normalization, in the passage | `citation_not_found` |
| Each citation in the targeted zone (`focus`) | `citation_out_of_focus` |
| Each correct answer covered by at least one citation (`supports_options`) | `answer_unsupported` |
| Hard question: the citations that support a correct answer come from at least two distinct passages that do not overlap *(C-48, v0.41)*; the refusal message tells the generator to combine a fact from a related passage, or from a non-neighbouring main passage, and to cite both | `hard_one_passage` |
| With `QUIZTONIC_GENERATION__HARD_GRID` *(C-53, v0.47)*, hard question: the grid exists; its two facts come from distinct passages that do not overlap and are both cited as supporting the correct answer; `distractor_plan` lists each wrong answer once, with its exact text (case and spaces ignored); neither fact alone rules out every wrong answer (`generation/grid.py`). The grid is a statement by the generator: the check forces it to build the grid and keep it consistent with the question; it does not prove the grid right | `hard_grid` |
| Language of the stem = target language (py3langid) | `wrong_language` |

A validated citation is **resolved** to absolute offsets, page and extract. This is the form returned to the integrator (F-9, US-4).

### Quotes extended to whole sentences

v0.45, *C-51*, off by default. `QUIZTONIC_GENERATION__QUOTE_EXTENSION` widens each resolved citation, before verification (`generation/quotes.py`, `sentence_span`):

- `sentence`: to the sentence or sentences it touches;
- `sentence_next`: to those and the next sentence;
- `sentence_cut`, a cautious variant: to the next sentence only when the quote stopped mid-sentence, and never across a table row, a code block, a Markdown link, an HTML entity, a formula, a header or footer, nor towards an ending in a colon (that side keeps the generator's edge).

Bounds and rules:

- The extension never leaves the cited passage's section and does not exceed 600 characters (`QUOTE_EXTENSION_MAX_CHARS`, about three sentences): beyond that, the citation stays as the generator wrote it.
- Sentence splitting, without dependency, works for French and English: a sentence ends at `.`, `!`, `?` or `…` (closing quotes and parentheses included) followed by a space and a capital letter or a digit, except after a known abbreviation ("M.", "cf.", "p.", "Dr.", "e.g.") or an initial; at an empty line; at a line break, except a wrapped line that continues in lowercase (a PDF page break mid-sentence included) or a long wrapped Markdown line before a capital letter.
- A list item is a sentence and loses its bullet; a decimal number never splits.
- Two citations of the same passage that became the same sentence make only one, with the options of both.
- The extension happens before verification so that everything after it (verifier with `QUOTE_FAITHFULNESS`, assembly, report) sees the quote the learner will see; the default verifier reads the passages, not the quotes, so nothing else changes.

Measured on 2026-12-07 on the 268 questions of the citation reference (no paid call):

- `sentence`: 5 of the 28 faulty hard questions and 3 of the 6 medium ones are repaired; the faulty share of hard questions drops from 16 % to 13 % (rule fixed beforehand: at most 10 %), and 3 good questions out of 40 become less readable (Markdown syntax, dangling sentence end); median quote length 113 → 165 characters.
- `sentence_next` would repair more but doubles the length (median 252) and adds footers.
- `sentence_cut`, measured afterwards with a rule fixed beforehand and a new sample, damages only 1 good question out of 40 (median 169 characters) but repairs the same 8 faults (hard 13 %).

Hence the setting is off. Measurement: [research/citation-support.md](research/citation-support.md) §6.

## LLM verifier

Input: the question, the cited passages and the **evidence per option** ([retrieval.md](retrieval.md#three-uses-of-search)), that is the whole document as seen by search. Structured output:

```python
class OptionVerdict(BaseModel):
    index: int
    status: Literal["correct", "incorrect", "not_determinable"]
    evidence_passage_ids: list[str]
    rationale: str

class CriterionVerdict(BaseModel):
    passed: bool
    rationale: str

class Verification(BaseModel):
    options: list[OptionVerdict]
    faithfulness: CriterionVerdict          # (a)
    distractors_plausible: CriterionVerdict # (c)
    difficulty_matches: CriterionVerdict    # (d)
    self_contained: CriterionVerdict        # (e)
```

### Faithfulness judged on quotes only

v0.44, *C-50*, off by default. `QUIZTONIC_GENERATION__QUOTE_FAITHFULNESS` appends the list of quotes, as the learner sees them, to the end of the verifier's message, and the rule `llm/prompts/verification_quotes.md` to the end of its prompt: criterion (a) fails when an element of a correct answer (fact, name, number, date, cause, condition) is given only by the passage around a quote or by another passage, and the verifier can name it; a rewording or a conclusion drawn from the quotes passes.

- Without this setting, the verifier reads whole passages (1,200 characters) and accepts a quote that gives only the context of the answer: this is the case of 16 % of hard questions and 7 % of medium ones according to the reference made by models.
- Replayed on 2026-12-07 on 268 questions from two `dev` runs, the current verifier (`gpt-oss-120b`) does not separate these questions from the good ones well enough: a first wording catches 66 % but refuses 18 % of the good questions; the kept wording refuses 4.5 % but catches only 27 % (rule fixed before the measurement: at least 50 % caught and at most 5 % of good questions refused).

Hence the setting is off. Measurement: [research/citation-support.md](research/citation-support.md).

## Aggregation in code

- **Exact key (b)** = the set of `correct` options equals `correct_indices`. A `not_determinable` distractor alone does not fail the key; a `not_determinable` correct answer fails it, since it is not judged correct. Code computes this from the per-option verdicts; the model is not asked. The `key_exact` reason keeps the form "verifier disagrees on options [...]" and adds "not determinable: options [...]" when options are undeterminable.
- **Undeterminable option** (v0.18, C-26): a `not_determinable` option no longer rejects the question by itself. If the key is confirmed and criteria (a), (c), (d), (e) pass, the question goes to the **blind check** below. Before v0.18, any undeterminable option rejected the question; evaluations and replays keep this strict rule (`aggregate(..., strict=True)`), to stay comparable with past measurements. The evaluation judge, for its part, has followed the definition of the product's success metrics (formerly [product §10.1](product.md#101-definitions), [product.md](product.md)) since v0.19 (C-28).
- **Accepted** = exact key ∧ (a) ∧ (c) ∧ (d) ∧ (e) ∧ (blind check passed, if it ran). Criterion (f) is covered by the prechecks.
- The failure reasons (criterion, rationale, disputed options) feed regeneration (F-14) and the report (F-17).

## Blind check

`generation/blind.py`, v0.18, C-26.

- **Model:** the `blind` route ([models-and-costs.md](models-and-costs.md#routing-per-task)), from a family different from the generator's and the verifier's, temperature 0, reasoning effort `low` by default.
- **Input** (prompt `blind.md`): the stem, the type, the **shuffled** options and the passages the verifier saw (cited passages and top-3 evidence per option, merged in document order). Never the key or the explanation. The order is drawn from `random.Random(f"{seed}:blind:{slot.id}:{attempt}")`, so it is reproducible, and the position of the correct answer carries no signal.
- **Output** (`BlindSolution`): each option, judged defensible or not, with a rationale. Each displayed index must appear exactly once, otherwise the output is invalid.
- **Decision:** the question passes if no option outside the key is defensible. The solver not finding the correct answer does not reject it: that is the verifier's job. A defensible option outside the key rejects the attempt with `blind_defensible`; the solver's rationale feeds regeneration.
- **Call failures:** timeout (`timeout`) and provider error (`upstream_error`) count like the other provider failures (C-15); an unusable output gives `blind_output_invalid`. In all three cases the attempt is rejected and the history keeps the candidate, so that regeneration sees what was tried.
- **Bounds:** the call is bounded by `min(blind_timeout_s, remaining time)` and the node by the same `TimeoutPolicy` as the other LLM calls; it counts in the attempt budget and the slot's deadline, and its cost is tagged `task:blind`.
- **Report:** `GenerationReport.blind_check` counts the questions checked (`checked`), rejected (`rejected`) and the failed calls (`failed`); `models.blind` names the model.
- **Measured:** [`evals/results/UNDETERMINED.md`](../evals/results/UNDETERMINED.md) (choice of the rule) and [`evals/results/bench-v1/RULE_B.md`](../evals/results/bench-v1/RULE_B.md) (`dev` run of v0.18: first-pass rejection from 34 % to 21 %, cost per delivered question −$0.0006, 37 solver calls for 230 verifications, 1 refusal, no timeout).

## Duplicates

At acceptance, the collector compares the embedding of "stem + correct answers" with the questions already accepted. A cosine similarity ≥ 0.92 *(default choice, calibrated in iteration 1)* rejects the question with the reason `duplicate`, which triggers a regeneration.

**Best-effort check** (v0.37, C-44): the check's embeddings call has its own timeout, 10 s, or the time left before the deadline if shorter. If it expires or fails (provider error, credit limit), the question, already verified, is accepted without the check: the `duplicate_check_skipped` log names the slot and the error type, and the report carries the warning `duplicate_check_skipped`. A credit limit is still recorded, so that no attempt starts after it. Before, a stuck call was stopped only by the hard deadline's safety net, which cuts the whole graph and loses the report's detail, and an error rejected the question to start a paid generation again.

## Assembly

`assemble.py`.

- **Order:** accepted questions are sorted in document order (position of their first citation) and numbered `q-01`, `q-02`…
- **Multiple-answer notice** (F-37): for a `multiple` question, assembly adds to the stem a normalized notice in the quiz's language ("(plusieurs réponses possibles)" / "(select all that apply)"). The generator is told not to write it itself. It is deterministic, consistent from one question to the next, and keeps the verifier free of it *(C-11)*.
- **Coverage:** the report's coverage is computed according to the product's definition (formerly [product §10.1](product.md#101-definitions), [product.md](product.md)), with N = delivered questions and the offsets of **all** the citations of each question (v0.3; the first version looked only at the first citation). Question order always follows their first citation.
- **Report fields:** the report fills `first_pass_rejections` (initial slots whose first attempt failed), `models.embeddings` and `partial_reason`. Decision order of `partial_reason`: credit limit reached → `credit_limit_reached`; otherwise deadline expired, or remaining time below `min_attempt_s` → `deadline_exceeded`; otherwise `budget_exhausted`. It is set only if `delivered < requested`.
- **Credit limit:** `CreditLimitReached` is not retryable. The slot stops at once and the whole run stops starting attempts. Zero questions delivered → 503 `credit_limit_reached` (before the provider-majority rule); otherwise a partial quiz with the warning `credit_limit_reached`.
- **Option shuffle** (v0.10): the generator almost always puts the correct answer first (63 % of single-answer questions in position A in the versioned results). After verification, assembly therefore permutes the options of each question with `random.Random(f"{seed}:options:{slot.id}")`: the same seed and the same slot always give the same order, whatever the order of acceptance. `correct_indices` and each citation's `supports_options` are renumbered and re-sorted; the rest (stem, option text, explanation, citations) is unchanged. The verifier sees the options before the shuffle, which keeps evaluations comparable, and the explanation refers to options by their content, never by a letter, so the shuffle does not falsify it. Length bias is not corrected here, only measured in evaluations.

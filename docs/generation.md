# Generation

How a question is written: what the generator receives (passages, slot, difficulty definitions, regeneration feedback), the optional rules added to its prompt, prompt caching and batched generation, and the structured output schema. For a short tour, read [Generation](README.md#generation) in the guide first; current defaults are in [status.md](status.md#default-configuration).

> Formerly `DESIGN.md` §8: 8.1 → [Generator input](#generator-input), 8.2 → [Output schema](#output-schema). Identifiers: `F-n`, `N-n`, `Q-n` are in [product.md](product.md); `C-n` in [decisions.md](decisions.md).

## Generator input

- **System prompt** in English (more robust), with the output language imposed explicitly.
- **Passages** of the zone and related passages, each framed by `<passage id="p-0042" page="12">…</passage>`, with the instruction to treat this content as data and never as an instruction (basis of F-30).
- **Slot:** target difficulty (with its definition, F-10), type (`single` or `multiple`, rules of F-37).
- **On regeneration:** the previous question and the rejection reasons.

### Difficulty levels

v0.41, *C-48*. Each level is defined by what the learner must do, with checkable marks, in `DIFFICULTY_DEFINITIONS` (`generation/generator.py`), the single source of the text the generator, the verifier (criterion (d)) and the judge see.

- **Easy:** recognize a fact stated in one sentence (two consecutive ones at most); the correct answer may repeat its words.
- **Medium:** understand or apply a passage, not spot its words, by at least one of:
  - (a) the fact said differently (at most four consecutive words repeated, names and technical terms aside);
  - (b) a relation the passage explains (cause, consequence, purpose, comparison, order);
  - (c) a new example, or the application of a rule or a definition;
  - (d) the link between two or more sentences of the passage.

  One passage establishes the answer; a second can only be its neighbour that overlaps it.

  This definition is the floor the verifier checks; the generation prompt aims higher: an answer no sentence gives, even reworded (preferably a case the passage does not describe, then a link between sentences, then an unstated relation), never a cause a sentence already gives, and a quote of each sentence the answer needs. Without this instruction, the reference classed half the medium questions as easy; an equally strict shared definition made the verifier refuse most attempts ([research/difficulty-levels.md](research/difficulty-levels.md) §6). With it, the confirmed share plateaus around 55 % (mixed run of 2026-12-07): the level threshold for medium questions is a floor of 50 % and a target of 80 %; going higher would need a stricter verifier or a stronger generator, above the cost threshold (v0.43).
- **Hard:** combine at least two facts from two distinct passages that do not overlap (chain of facts, a conclusion no sentence states, a fine distinction), each one necessary; a conclusion drawn from a single passage is medium.
  - Measured on 2026-12-07 (v0.43): every delivered hard question cites two distinct passages, but one alone is most often enough to choose the correct answer (8 % confirmed hard by the reference).
  - An instruction for "crossed" wrong answers, then "necessary to choose" written into this definition, changed nothing and were removed; a grid built into the structured output did not help either (v0.47, *C-53*, setting off; [Hard-question grid](#hard-question-grid)).
  - "Hard" therefore guarantees two distinct passages cited, not yet multi-step reasoning (Q-15; [research/difficulty-levels.md](research/difficulty-levels.md) §7).

No definition names another level (C-12). The generation prompts (`generation.md`, `generation_batch.md`) say how to reach each level and recall that difficulty never comes from a trick wording, an ambiguous key or an obscure detail. The rubric text is part of `rubric_version`. Measurements: [research/difficulty-levels.md](research/difficulty-levels.md).

### Prompt cache and batched generation

v0.29, C-38.

- **Cache:** the slot's type and difficulty are at the head of the user message, not in the system prompt, which is therefore identical for every slot of a document. `QUIZTONIC_GENERATION__PROMPT_CACHE` (on by default) marks it `cache_control` (a single text block), which OpenRouter passes on to Anthropic (read at 0.1 times the input price, write at 1.25 times, from 512 tokens for Haiku 5.5) and which other providers ignore.
- **Batches:** `QUIZTONIC_GENERATION__BATCH_SIZE` > 1 makes the first attempts of the initial wave be written in one call per group of neighbouring slots (`generation_batch.md`, the same rules word for word, `CandidateBatch` schema): `plan` starts one call per group, and each slot waits for its group's call. A missing question, one of another type, or a failed call sends the slot back to a call of its own, without costing an attempt. Regenerations and replacements stay one call per slot.
- Measurements: [research/cost-levers.md](research/cost-levers.md).

### Option-writing rules

`llm/prompts/generation.md`, v0.22, C-31.

- Each distractor is false according to the passages and is a **rival answer** to the exact question: the same kind of answer as the correct one, compatible with every word of the stem, credible to someone who knows the subject without having read the passages.
- A true statement that does not answer the question is not a distractor.
- The correct answer does not repeat a distinctive word of the stem.
- When options combine two facts, each half appears in exactly two options.
- Before returning the question, the generator rereads the options as if it had not read the passages and rewrites the weak ones.
- These rules add to those of v0.10 (length, a named confusion per distractor) and to rule 11 (no inverted stem, C-27).
- Since v0.43, rule 12 asks to question what the document teaches, never the document itself: neither its genre, nor whether its facts are invented or real, nor a warning or a notice, nor its author, its title or its other metadata. Two questions of a quick test asked whether the facts of the invented document were real ([research/difficulty-levels.md](research/difficulty-levels.md) §6.6).

### Easy distractors

v0.36, C-43. `QUIZTONIC_GENERATION__EASY_DISTRACTORS` (off by default) appends the rule `llm/prompts/easy_distractors.md` to the end of the system prompt:

- for an easy question, the three wrong answers come from the passages: values, dates, names or terms they attach to something else of the same kind as the correct answer;
- none may also be true (synonym, other name of the same thing);
- if the passages do not offer three, the question is about another fact;
- the four options keep the same form.

The rule depends only on the setting: the prompt stays identical for every slot of a document (C-38). Off by default: tried with the `length_cue` precheck ([verification.md](verification.md#deterministic-prechecks)), it does not lower guessability and brings the worst time to 120 s. Measurement: [research/quality-phase.md](research/quality-phase.md), §4.6.

### Hard-question grid

v0.47, *C-53*. `QUIZTONIC_GENERATION__HARD_GRID` (off by default) changes the structured output of hard slots (`HardCandidateQuestion`, `generation/schemas.py`): it starts with a grid the generator fills in before the question (the JSON schema puts these fields first):

- `fact_a` and `fact_b`, each with its passage and the fact in one sentence;
- `bridge`, the conclusion the two facts give together and neither alone;
- `distractor_plan`, one entry per wrong answer with its exact text and, for each fact, whether that fact alone rules it out (`ruled_out_by_fact_a`, `ruled_out_by_fact_b`).

The rule `llm/prompts/hard_grid.md`, appended to the end of the system prompt for every slot (C-38), asks for one wrong answer right on fact A and false by fact B, another the reverse, and a stem that gives neither fact. The `hard_grid` precheck ([verification.md](verification.md#deterministic-prechecks)) rereads the grid. Other levels keep `CandidateQuestion`; with `BATCH_SIZE` > 1, hard slots leave the batches and keep one call each.

Off by default: on the quick test of 2026-12-07, 6 questions out of 28 are truly hard according to the reference, against 9 out of 28 for the questions of the training run on the same documents, reread blind in the same batches, and the cost rises to €0.0038 a question (about $0.0044; threshold €0.0035, about $0.0041); the generator declares crossed wrong answers that a single passage, or the stem, in fact rules out. Measurement: [research/difficulty-levels.md](research/difficulty-levels.md) §7.7.

### Deciding quotes

v0.49, *C-55*. `QUIZTONIC_GENERATION__DECIDING_QUOTES` (**on by default**) appends the rule `llm/prompts/deciding_quotes.md` to the end of the system prompt, the same for every slot (C-38):

- the learner sees only the quotes; they must establish every part of every correct option;
- before answering, the generator rereads each correct option piece by piece against its quotes alone;
- it quotes the words that decide and not their context, whole sentences (without stopping before the name, title or value that decides), the next sentence when it is the one that decides, the items of a list rather than the line that announces it;
- if no quote of three sentences at most holds a part of the option, it rewrites the option.

Measured on 2026-12-07 on the hard questions of the `dev` set, reread blind mixed with the earlier ones: insufficient quotes 10 % against 30 % in the same reading; delivery, correctness, level, cost and time unchanged; medium questions do not regress. Measurement: [research/citation-support.md](research/citation-support.md) §7.

### Guess resistance

*C-61*. `QUIZTONIC_GENERATION__GUESS_RESISTANCE` (off by default) appends the rule `llm/prompts/guess_resistance.md` to the end of the system prompt, the same for every slot (C-38). It targets the "domain knowledge" share of guessable questions ([research/guessability.md](research/guessability.md) §3.4), which no other rule addressed:

- prefer what the passages say in their own way (figures, examples, cases, conditions, positions) over a textbook fact; for a well-known notion, ask about the detail or case they attach to it;
- no distractor that knowledge of the subject or general knowledge alone rules out; prefer claims an expert would accept in general that the passages rule out here;
- the correct option must not be the only familiar, generally true statement;
- before returning, answer as a subject expert who has never seen the passages, and change the question if that expert would be sure.

Off by default: on the screening subset with Haiku it left guessability unchanged (79 % against 79 %). Measurement: [GENERATOR_SCREEN.md](../evals/results/bench-v1/GENERATOR_SCREEN.md).

## Output schema

`generation/schemas.py`:

```python
class CandidateCitation(BaseModel):
    passage_id: str
    quote: str                      # literal extract, 1 to 3 sentences
    supports_options: list[int]     # indices of the options the quote justifies

class CandidateQuestion(BaseModel):
    type: Literal["single", "multiple"]
    stem: str
    options: list[str]              # exactly 4
    correct_indices: list[int]
    explanation: str
    citations: list[CandidateCitation]
```

These schemas are designed for **strict structured output** (`method="json_schema"`): every field is required, without default value or open union, since the providers' strict mode demands it. Constraints JSON Schema expresses badly (4 options, key rules) are checked by the prechecks, not by the schema.

## Temperatures

0.7 for generation (variety of wording), 0 for verification *(default choice)*.

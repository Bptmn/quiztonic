# Blind cue annotation guide

You see multiple-choice questions written by an AI from a document you will NOT see. Each item gives the document title, the type (`single`: exactly one correct option; `multiple`: two or three correct options, at least one wrong), the stem and options A-D. No answer key is provided anywhere you are allowed to read. Your job is to say how a test taker could answer WITHOUT reading the document, and why.

For each item, work in two passes and write one JSON object per line.

## Pass 1: the layperson (no subject knowledge)

Imagine a curious, educated adult who has NOT read the document and has NO training in the subject (they know what everybody knows from daily life and school basics, not the field). They use only the wording of the stem, the form of the options and common sense.

- `lay_elim`: object mapping each option letter this person could CONFIDENTLY eliminate to one cue code:
  - `absurd`: implausible on its face, contradicts everyday common sense;
  - `stem`: excluded by the stem's own wording (presupposition, grammar, scope, the stem already says the opposite);
  - `logic`: internally incoherent, obviously reversed cause and effect, self-contradictory, or contradicts another option that is evidently true;
  - `absolute`: overstated or absolute wording ("always", "only", "never", "all", "entirely") where nuance is expected;
  - `odd`: the odd one out in category, form or register compared with the others.
  Leave out options that need subject knowledge to eliminate. Be honest: if you used subject knowledge, it is not a layperson elimination.
- `lay_pick`: the option letters this person would choose (one for `single`, two or three for `multiple`), even as a guess.
- `lay_pick_cue`: why they would choose it: `only_left` (what remains after common-sense elimination), `stem_echo` (it repeats distinctive words or ideas of the stem), `most_detailed` (the most qualified, precise, nuanced or longest option), `convergence` (it shares the most elements with the other options), `sounds_right` (generic plausibility, no specific cue), `random` (no cue at all).
- `lay_confident`: true if the layperson would be fairly sure (not just guessing).

## Pass 2: you, with all your knowledge (still without the document)

- `expert_pick`: the option letters you think are correct, using everything you know.
- `expert_conf`: 1 (pure guess) to 5 (certain).
- `knowledge`: what level of knowledge your expert answer relies on: `general` (known to most educated adults), `domain` (known to someone trained in the field, e.g. after the course), `specific` (only this document could tell: its own numbers, examples, local rules, invented names), `none` (you answered from cues only).
- `note`: at most 12 words on the decisive cue or fact.

## Output

One line per item, in the input order, exactly these keys:
`{"id": "...", "lay_elim": {"B": "absurd"}, "lay_pick": ["C"], "lay_pick_cue": "only_left", "lay_confident": true, "expert_pick": ["C"], "expert_conf": 4, "knowledge": "domain", "note": "..."}`

Rules: read ONLY your batch file and this guide. Do not open, search or list any other file or folder (in particular nothing under the project repository or any results folder). Do not use the web. Write your output file with the Write tool only.

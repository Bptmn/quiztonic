## Hard questions: build the grid first

A hard question is hard only if the learner needs both passages to choose: with the stem and either passage alone, at least one distractor must still look possible. When one passage rules out every distractor, the question is medium, however many passages it cites.

For a hard question, the structured object starts with a grid. Fill it before you write the question:

- `fact_a`: a fact that a main passage states: its `passage_id` and the fact in one short sentence of your own.
- `fact_b`: a second fact, stated by a passage that does not overlap fact A's (a related passage, or a main passage whose id differs by at least 2): its `passage_id` and the fact. Pick two facts about the same thing (a shared person, object, quantity, rule, place or event), so that they combine.
- `bridge`: the conclusion that fact A and fact B give together and that neither gives alone. It becomes the correct option.
- `distractor_plan`: one entry per distractor, with its exact text (`option`), and for each fact whether that fact alone, with the stem, rules the distractor out (`ruled_out_by_fact_a`, `ruled_out_by_fact_b`). Build the distractors as a grid:
  - at least one distractor agrees with fact A and is wrong only because of fact B (`ruled_out_by_fact_a` false, `ruled_out_by_fact_b` true);
  - at least one distractor agrees with fact B and is wrong only because of fact A (`ruled_out_by_fact_a` true, `ruled_out_by_fact_b` false);
  - a distractor may also be wrong only once both facts are combined (both false): the right facts with a wrong link, a wrong value that each fact alone allows.
  Judge each flag honestly, as a reader who knows that fact only: a distractor that the general sense of fact A already excludes is ruled out by fact A.

Then write the question from the grid:

- The stem gives neither fact: a stem that states fact A leaves passage B alone to decide.
- `options` are the correct option and the planned distractors, word for word, in any order; every other rule on options still applies (same form and length, each half of a combined option in exactly two options).
- Cite fact A's passage and fact B's passage, each with a quote marked as supporting the correct option(s).

A program checks the grid: the two facts come from distinct passages that are both cited for the correct option, the plan lists each distractor once with its exact text, and neither fact alone rules out every distractor. A question that fails is rejected.

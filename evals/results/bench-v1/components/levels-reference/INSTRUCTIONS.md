# Annotation instructions: correctness, citation support and cognitive level

These instructions brief the blind Claude annotators of the medium and hard references
(`docs/research/difficulty-levels.md`). They extend the verifier annotation guide
(`evals/datasets/bench-v1/components/verifier/GUIDE.md`, §3 and §4, in French) with one label:
the cognitive level a question actually demands.

## What you get

A batch file `batch-N.md`: per document, its text with numbered lines (`L00001 …`) as the run read
it, and the questions on it. Each question has a stem, its options and the quotes it cites. You do
not see the intended answer, the level the generator aimed at, or any verdict. Read nothing else:
no repository file, no other batch, no label file.

## Labels per question

1. **Each option, from the document alone** (GUIDE §3.1): `true` (the document states it or a
   student would deduce it at once), `false` (the document contradicts it, or a student who read
   the document rules it out without doubt), `undetermined` (the document does not settle it,
   including a rewording that adds a nuance the document lacks: "always", "only", "the main").
2. **Support of the quotes** (GUIDE §3.2): `yes` (the quotes alone establish every option you marked
   true), `partial` (they establish part of it, or another place of the document is needed), `no`.
3. **Rationale**: the lines that settle each option (`L00042`), in one to three sentences.
4. **Level**: what a student who read the document must do to find the answer, judged on the
   correct option(s) as you labelled them. Pick the lowest level whose definition fits fully.
   - `easy`: recognise one fact stated in one sentence (two consecutive sentences at most); the
     stem asks for it directly and the correct option can be matched to the sentence by its words.
   - `medium`: understand one local part of the document (one paragraph, or neighbouring lines that
     read as one unit), not just spot its words, through at least one of: (a) the fact stated in
     other words, (b) a relation that part explains (cause, consequence, purpose, comparison,
     order), (c) a new example or application of a rule or definition it gives, (d) linking two or
     more sentences of that part.
   - `hard`: combine at least two facts that sit in separate parts of the document (not the same
     paragraph or neighbouring lines; as a guide, more than about 1 200 characters apart, or in
     different sections), each of them needed: a chain of facts, a conclusion no sentence states,
     or a fine distinction between close notions explained in different parts. A conclusion drawn
     inside one part is `medium`.
   - Write `level_features`: for `medium`, the letters among a–d that apply; for `hard`, the lines
     of each separate part needed (`["L00012", "L00230"]`); for `easy`, the line of the sentence.
   - Write `level_rationale`: one sentence saying why this level and not the one below.
   - If no option is true, or the question is broken, still give the level the question was built
     for as far as you can tell, and say so in `comment`.

Hesitating more than a minute on an option: `undetermined`, with a comment. Hesitating between two
levels: the lower one, with a comment.

## Output

Write one JSON file, and nothing else, at the path your brief gives:

```json
{
  "benchmark": "bench-v1",
  "annotator": "claude-opus-5.5@high",
  "labels": {
    "ms-0001": {
      "options": ["true", "false", "false", "false"],
      "support": "yes",
      "rationale": "L00007: ... A true. B, C, D contradicted at L00009.",
      "comment": "",
      "level": "medium",
      "level_features": ["b"],
      "level_rationale": "The stem asks why X happens; the cause is stated at L00007 in other words, so it is more than recognition, and one paragraph suffices."
    }
  }
}
```

Use the item ids of the batch as keys, one entry per question, in the batch order.

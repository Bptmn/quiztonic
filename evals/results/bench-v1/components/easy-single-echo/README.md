# Does the echo between the stem and the correct answer explain guessability? (2026-12-04)

> **Status as of 2026-12-04:** current. Measurement for §4.7 of [quality-phase.md](../../../../../docs/research/quality-phase.md). Verdict: **no**. No setting was tried, as planned in that case. The causes were classified by two readings by Claude, with no check by a person.

**The question.** After the first lever (§4.6), the suspicion was that questions on invented facts were guessed through an echo of meaning: « blanche » ("white") calls up « cendre de lune » ("moon ash"). It was measured on the questions already recorded, with no run. These are the delivered questions of the three `easy-single` runs of the training split: `2026-12-04_dev-easy-single_f6d0da0a_nojudge_r1` and `_r2`, and the lever run `_e8401df7_nojudge`. The focus was the two documents with invented facts (`fiction-*`, 59 questions).

**The decision rule**, set before computing anything: the echo explains a large share of guessability if, on the invented-facts questions and for at least one of the two signals (closeness of meaning through the product's word vectors, or shared words), all three of the following conditions hold:

1. the correct answer is the option closest to the stem clearly more often than chance (lower bound of the interval above 25 %);
2. those questions are guessed at least 25 points more often than the others;
3. the echo accounts for at least half of the guessability above chance.

Otherwise, stop there and look for what explains it.

## What it says

**The echo does not explain guessability.** None of the three conditions is met.

| On the 59 invented-facts questions | Closeness of meaning | Shared words |
|---|---|---|
| The correct answer is the option closest to the stem | 11 of 59 (19 %, less than chance) | 1 of 59 |
| Guessed when it is / when it is not | 64 % / 52 % (gap within the noise) | 1 of 1 / 53 % |
| Share of guessability above chance explained by the echo | 25 % | 4 % |
| The test model picks the option closest to the stem | 19 % of the time | 2 % |

- **Guessability is not luck.** With a second option order (`--seed 1`), 29 questions out of 58 are guessed both times. Luck alone would give about 4. On the short general-knowledge texts, 103 of 106; on the real documents, 275 of 370.
- **Why these 29 questions are guessed.** Each question was read by two Claudes, each blind to the other, who classified the cue that did the work. They agree on 28 questions.

| Cue | Questions | Example |
|---|---|---|
| **The real world:** the correct answer is the only realistic one | 16 | a salinity close to that of sea water; copper that turns green in brackish water; an old clock now in a museum |
| **The form of the options** | 4 or 5 | « cendre de lune » is the only option that is an ash; the correct answer shares an element with each wrong answer |
| **An invented name that carries meaning** | 4 | a tiny island named « Ténu » ("tenuous"); a tin and lead alloy named « pewterine » (*pewter*); a first capital named « Port-Hélice » |
| **A question about the document itself** | 3 | « L'archipel et ses habitants sont-ils réels ? » ("Are the archipelago and its inhabitants real?") |
| **No visible cue** | 1 or 2 | |

- **The questions that are never guessed** ask for an arbitrary value of the document, with equally plausible wrong answers: a year among nearby years, a number among nearby numbers. The same fact can flip. « En quelle année le Conseil classe-t-il les lagunes en réserve ? » ("In what year does the Council make the lagoons a reserve?") is never guessed; « Que décide le Conseil en 1964 ? » ("What does the Council decide in 1964?") always is.
- **A free check on closeness of meaning would aim badly.** Rejecting a correct answer clearly closer to the stem than every wrong answer would hit 12 to 28 % of questions depending on the threshold, but only 1 or 2 of the 59 invented-facts questions. On real documents, the correct answer is more often the closest (42 %), and those questions are guessed more (90 % against 71 %). But that is general knowledge speaking: word vectors bring a known question close to its known answer.
- **Two minor form cues.**
  - When the options are numbers, the correct answer is in the middle of the values 32 times out of 47 (68 %, against 50 % by chance), because the wrong answers are chosen around it. The test model does not use it.
  - 6 questions out of 544 are about the licence or the fictional nature of an invented-facts document, whose text contains that statement.

## What would explain guessability, and what could be tried

- **The main cause is that invented documents follow the real world.** The correct answer is often the only realistic option there. The natural remedy would be equally realistic wrong answers. But the instruction has already asked for it twice, with no clear gain: the "rival answers" rule (+7 points, [PROMPT_A.md](../../PROMPT_A.md)), then the §4.6 lever.
- **The lever that would target the measurement directly:** a guessability test during generation. A small model answers each easy question without the document, like the answer test, for about €0.0001 (about $0.0001) per question. If it finds the correct answer both times, the question is rewritten with that feedback.
  - On invented facts, it would hit half the questions. On real documents, three quarters, because it is mostly general knowledge that makes them guessable.
  - It therefore joins the product decision the maintainer postponed: questions on what only the document says.
  - It would need a quick test then a run, about €0.35 (about $0.41) in all, and would add cost and delay.

## Files

| File | Content |
|---|---|
| `similarities.jsonl` | For each of the 544 questions, the closeness of meaning between the stem and each option (`text-embedding-3-small`, the product's model) and the number of shared words; $0.0007 |
| `answer-seed1/` | The answer test of the three runs with another option order (`quiztonic answer-check --seed 1`), $0.058; the first order is in the reports `2026-12-04_answer_openai-gpt-oss-120b_44cf8c2e`, `_4da7f586` and `_8adff551` of the parent folder |
| `cues.jsonl` | The 29 invented-facts questions guessed both times, with the cue retained by each reading (`cue`, `blind_cue`) |
| `analyze.txt` | The analysis output |

**How to redo it**, for free from these files: `PYTHONPATH=. uv run python docs/research/scripts/echo_stats.py analyze evals/results/bench-v1/components/easy-single-echo/similarities.jsonl <the six answer-test reports>`. The `similarities` command recomputes the first file for a fraction of a cent.

**Access check.** According to its log, the second reader read only its instruction and the 29 questions, without the document and without the first reading's labels, and wrote only its own file.

## Limits

- **Few questions:** 59 on invented facts, in only two documents. The detailed conclusions (numbers in the middle, names that carry meaning) remain indicative.
- **A single model guesses** (gpt-oss-120b, two option orders). Another model could use other cues.
- **The cue classification** is done by two Claudes, without the document or a person. It says what is plausible, not what the model actually used.
- **The echo signals are simple:** word vectors and shared words. A subtler echo, which a large model perceives, escapes them; but the classification shows it concerns only 4 questions out of 29.

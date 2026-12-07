# Why QuizTonic's questions can be guessed without reading the document

> **Status as of 2026-12-04:** up to date — the finding holds (4 questions in 5 can be guessed without the document); track A is in production ([C-31](../decisions.md), measured in [`PROMPT_A.md`](../../evals/results/bench-v1/PROMPT_A.md)) and track B is set aside. The two product decisions (questions on what only the document says, share of multiple-answer questions) remain to be made. Since then (2026-12-07), the first is decided: questions cover the document's important content and need not be unique to it (D15, [decisions.md](../decisions.md)); the second stays open.

| | |
|---|---|
| **Date** | 2026-12-03 and 2026-12-04 |
| **Basis** | PRD 0.16 (O1, F-13 c), DESIGN 0.17, benchmark `bench-v1` 1.2.0, reference configuration `4627ea8a` ([REFERENCE.md](../../evals/results/bench-v1/REFERENCE.md)) |
| **Scope** | Study only: no change to the product code. The measured variants live in `docs/research/prompts/` and `docs/research/scripts/` |
| **Cost** | ≈ $1.20 of OpenRouter credits (study budget cap $1.70), detail in appendix A; Claude's annotations consume no credits |

## 1. In brief

**The finding.**

- Without reading the document, a model finds the correct answer to about 8 questions in 10. This is the order of magnitude published for multiple-choice questions written by a model.
- Part of it comes from what the model already knows: a course mostly teaches known things, even when the document is recent.
- The other part comes from writing defects. Some distractors can be ruled out by plain common sense, most often because they do not really answer the question asked. Or the stem gives the answer away.
- On real documents, **one single-answer question in two can be solved with certainty by common sense alone**, without knowing anything about the subject.
- It is no longer the length of the options (already fixed), nor the verifier, which rather removes the worst questions, nor the age of the document.

**Two measured fixes.**

- **A, a rewritten instruction for the generator.** Distractors must be genuine rival answers to the exact question. Result: a third fewer "off-topic" distractors and 10 points fewer weak questions. Delivery, cost and time unchanged.
- **B, a reviewer that reads the question without the document, then a rewrite of the weak distractors.** A gain of the same order, but only on the two thirds of questions it flags, for +45% cost and 15 to 25 s more per affected question.
- **Neither lowers the score of the guessing model.** What remains guessable is domain knowledge, and only product decisions reduce it.

**Recommendation.**

- Adopt A, after realigning it on rule (b) and measuring it again once.
- Do not adopt B.
- Add guessability to the benchmark.

**To decide (maintainer).**

1. Have part of the questions bear on what only the document says (its figures, examples, cases), at the price of a quiz that checks reading more than concepts.
2. Offer by default a share of multiple-answer questions, which resist guessing much better.
3. Approve about $0.55 (one run) to $1.10 (two runs) to confirm the realigned A.

**Cost and scope.** The study cost about $1.20 of OpenRouter credits, out of $1.70 authorized. No change to the product code; the architecture is unchanged.

## 2. The problem and how we measure it

`quiztonic answer-check` gives a cheap model (`openai/gpt-oss-120b`, the verifier's) the stem and the four shuffled options, without the document, and counts the correct answers. Chance gives 25% for a single answer and about 10% for a multiple answer (10 possible sets of 2 or 3 correct options).

This score mixes two things:

- **the model's general knowledge**: it knows the French Revolution or photosynthesis. A student who has not read the course does not necessarily share it;
- **the defects of the questions**: a distractor ruled out by common sense, a stem that gives the answer away, a correct answer that stands out by its form.

The three courses with invented facts (`fiction-*`) isolate the second part, since nothing of their content exists elsewhere. To separate the two on the real documents, this study adds a **blind annotation by Claude** (§3.4).

## 3. Diagnosis

Sources: the delivered questions of the reference run `2026-12-03_full_4627ea8a_nojudge` (359 questions, 33 documents) and its answer check `components/2026-12-03_answer_openai-gpt-oss-120b_dcb2f3dd`, already paid for; the two `dev` runs of the same configuration; and new measurements (§3.3, §3.4, §5). Tables recomputed per question; scripts and data in appendix A.

### 3.1 Where the guessable questions are

Rate of correct answers without the document (`gpt-oss-120b`), 95% Wilson intervals (optimistic: they ignore the correlation between questions of the same document).

| Documents | Single answer | Multiple answer | All |
|---|---|---|---|
| Invented facts (3 `fiction` courses) | 50% (10/20) [30, 70] | 11% (1/9) | 38% (11/29) |
| Original courses on well-known subjects (`mini`, C0) | 93% (27/29) | 71% (5/7) | 89% |
| Real documents C1 (filed after June 2026) | 79% (44/56) | 65% (15/23) | 75% |
| Real documents C2 | 91% (67/74) | 74% (25/34) | 85% |
| Real documents C3 (widely reproduced online) | 85% (63/74) | 58% (19/33) | 77% |
| **All** | **83%** (211/253) | **61%** (65/106) | **77%** (276/359) |

- **A new document does not protect.** Documents filed after the models' training cutoff (C1) are guessed as much as old ones. The document is new, the facts it teaches are not: a 2026 finance handout teaches the finance the model already knows.
- **Multiple-answer questions resist much better.** On fiction, 1 in 9 is guessed, at chance level. A single correct combination out of ten breaks the elimination game.
- **The medium level is the most guessable** (84% excluding fiction, against 74% for easy and 80% for hard). The prompt often asks there for a cause or a consequence: distractors that do not answer the "why" rule themselves out (§3.4).
- **The type of document matters more than its date**: reports, slide decks, guides and handouts are guessed at 86-100%, theses, articles and history books at 60-63%. The former teach general concepts, the latter recount specific facts.
- **French and English are on a par** (76% and 80%), as are `dev` and `test` (77% and 77%).
- **Measurement noise is low**: the delivered questions of the two `dev` runs of the same configuration are guessed at 79% and 78% (components `…_084bec91` and `…_c3522c31`, $0.09), against 77% for the `dev` part of the reference run.
- **The gap between the 38% on fiction and the 56% measured on 2026-12-02 is noise.** Same configuration `4627ea8a`, but 29 questions on one side and 59 on the other (`fiction` suite, three runs): the intervals overlap. Pooling the two measurements: 59% of single answers (36/61) and 30% of multiple answers (8/27).

### 3.2 The form of the options: no longer the length

| Cue (single answer, 253 questions) | Frequency | Guessed when the cue is present | When it is absent |
|---|---|---|---|
| The correct answer is the longest option | 43% | 78% | 88% |
| The correct answer shares the most words with the stem | 13% | **97%** | 81% |
| The correct answer is the "central" option (most words in common with the others) | 14% | 89% | 83% |
| A distractor contains an absolute ("always", "only", "never"…) | 20% (all questions) | 86% | 75% |
| The correct answer contains a number | 19% | **66%** | 87% |

- **Length no longer helps.** The model picks the longest option in 41% of cases, about as often as it is the correct one (43%, ties included): fix bd371f3 neutralized this bias.
- **An echo of the stem is a strong but rare cue**: when the correct answer repeats the stem's words, it is guessed 97 times out of 100.
- **Absolutes remain** in a fifth of the questions, despite rule 7 of the prompt, which forbids them.
- **Numbers, dates and values specific to the document protect.** On fiction, every date or amount question resisted.

### 3.3 The verifier is not the cause

The reference's hypothesis (§3.1) was that the verifier, which requires the document to refute each distractor, pushes towards distractors that are easy to rule out. Test: we replay `answer-check` on the **373 candidates that the verifier or the checks refused** in the configuration's three runs (`docs/research/scripts/guess_pools.py`, $0.06).

| Candidates | Questions | Guessed without the document |
|---|---|---|
| Delivered (reference run) | 359 | 77% (single answer 83%) |
| Refused, all | 373 | **84%** (single answer 90%) |
| Refused only for an undeterminable option (rule (b) case) | 177 | 86% (single answer 89%) |
| Refused for difficulty | 92 | 79% |
| Refused on the key (disputed option) | 18 | 94% |
| Refused by a check (quote not found…) | 58 | 81% |

- **Refused candidates are guessed more than delivered ones.** The verifier's sorting slightly reduces guessability: it is born at generation.
- **A question redone after a refusal is not more guessable** than one accepted at the first try (79% against 76%).
- **Rule (b) would not worsen guessability**: the questions it would rescue are guessed like the others (89% against 86% for delivered single answers of real documents). This is not an argument for or against it.

### 3.4 The mechanisms: blind annotation

Six instances of Claude (Opus 5.5) each read a sixth of the 359 questions, **without the document or the key** (blind files, guide `GUIDE.md` in appendix B; 356 annotated, 3 missed). For each question, two passes:

1. **a lay reader** (educated adult, with no training in the subject): which options they rule out by common sense, the stem or the form alone, with a cue code; what they would choose, why, and whether they would be sure;
2. **Claude with all its knowledge**: its answer, its confidence, and the level of knowledge needed (general knowledge, domain knowledge, detail specific to the document, none).

We then cross this with the key and with `gpt-oss-120b`'s answer.

| Reader without the document | Fiction, single answer | `mini`, single answer | Real, single answer | Real, multiple answer |
|---|---|---|---|---|
| `gpt-oss-120b` (answer check) | 50% | 93% | 85% | 66% |
| Claude, all knowledge | **85%** | 100% | 96% | 97% |
| Claude as lay reader | 85% | 93% | 87% | 89% |
| Claude as lay reader, sure and right | 25% | 62% | **52%** | n/a |

- **A strong reader guesses almost everything, even on fiction**: 17 single answers out of 20 with no possible knowledge. `gpt-oss-120b` therefore underestimates form defects. A bias to keep in mind: Claude reads questions written by Claude Haiku, of the same family; it may recognize turns of phrase.
- **On real documents, one single-answer question in two is solved with certainty by common sense alone**, without knowing anything about the subject. This is the share that matters for the product: a student who has not read would find it too.
- **Weak distractors are frequent**: in 70% of real single answers, the lay reader rules out at least one distractor without knowledge, at least two in 50%, all three in 30%. `gpt-oss-120b`'s guessability rises with this number: 69% with no weak distractor, 81% with one, 94% with two or three.

**Why a distractor is ruled out** (441 eliminations by the lay reader, excluding fiction):

| Cue | Share | Typical example |
|---|---|---|
| The stem excludes it: it does not answer the question asked, or contradicts the stem's words | **40%** | For "Pourquoi la paroi a-t-elle dû être deux fois plus épaisse ?" (why did the wall have to be twice as thick?), three options talk about something other than strength |
| Inconsistent, cause and effect reversed | 21% | "Les ouvriers consacraient moins d'un quart de leur salaire au pain, ce qui limitait les révoltes" (workers spent less than a quarter of their wages on bread, which limited revolts), in the middle of a crisis |
| Absurd, contrary to common sense | 21% | "La Bastille est un palais royal ouvert aux visiteurs" (the Bastille is a royal palace open to visitors) |
| Absolute ("always", "only") | 12% | |
| Different from the others (category, register) | 6% | |

**What makes guessing possible**, among the 263 questions from real documents and `mini` that `gpt-oss-120b` gets right without the document (attribution from Claude's two passes):

| Mechanism | Share | Fixable? |
|---|---|---|
| **Elimination by common sense**: only one sensible option remains | **42%** | Yes: it is a writing defect of the distractors |
| **Domain knowledge**: the subject must be known, with no form cue | **35%** | Hardly: it is what the course teaches |
| **The stem gives the answer away** (words or ideas repeated) | **14%** | Yes |
| General knowledge | 3% | Hardly |
| Form of the correct answer (the most precise, the most "central") | 2% | Already almost solved |
| Other or uncertain | 5% | |

- **Common sense dominates at the medium level** (53% of guessed questions), **domain knowledge at the easy level** (46%). At the hard level, half and half.
- **On fiction, the cues are the same**, plus one: hard questions that combine two facts per option ("la verrine survit, et la récolte peut être interdite") give themselves away by **convergence**: the correct combination is the one whose each half recurs most often in the other options. The NBME guide describes exactly this defect (§4).
- **Cross-check with the cues measured automatically (§3.2)**: the echo of the stem and absolutes stand out too; length does not.

### 3.5 Summary of the diagnosis

1. **The main mechanism is elimination by common sense**, mostly because some distractors do not really answer the question asked. The generator does draw them from the passages (rule 7), but a concept from the document attached to another question remains an obvious distractor.
2. **The second is domain knowledge**, unavoidable as long as questions bear on what a course teaches. It is reduced only by asking about what only the document says (its figures, its examples, its positions), which is a product choice (§6).
3. **The stem that gives the answer away** comes next. **The length and precision of the correct answer** hardly play any more.
4. **The generator has read the passages**: it cannot judge by itself what a reader without the document would rule out. Fix bd371f3 already asked it to ("none may be eliminated by logic, common sense or its length alone") with no measurable effect on guessability. The verifier, which also reads the document, does not see it any better, although the PRD entrusts it with the plausibility of distractors (F-13 c).

## 4. What the research says

Review done on 2026-12-03 (web search, sources checked unless stated). Three lessons.

**1. Our figures are those of multiple-choice questions written by a model.**

- Karch et al. (2025, arXiv:2502.13691): multiple-choice questions generated by GPT-4o on little-known documents are solved at 70-73% without the text (about 83% on Wikipedia). Our 77-80% on real documents are of the same order.
- Carefully made human datasets also stay above chance without the text: OneStopQA 37%, RACE 47% (Berzak, Malmaud and Levy, ACL 2020, "STARC"); RACE++ 57%, ReClor 52% (Liusie, Raina and Gales, FEVER 2023). Our 38% on fiction is of this order.
- Models guess better than humans, and both go in the same direction (Berzak 2020; Liusie 2023; Säuberli and Clematide, READI 2024, where GPT-4 overestimates guessability). **An LLM blind reader gives an upper bound**, useful to rank and flag, not as a measure of what a student would guess.

**2. The defects are known and have a name.**

- Haladyna, Downing and Rodriguez (2002, *Applied Measurement in Education* 15(3)): rules 23 to 30, options similar in form and length, no cues (absolutes, words repeated from the stem, obviously right option, absurd options), plausible distractors drawn from learners' typical errors (secondary source).
- NBME (2016, *Constructing Written Test Questions*, 4th ed.): list of "testwiseness" flaws: grammatical cues, absolutes, correct answer longer or more complete, words repeated from the stem, **convergence**. Convergence appears when the author "starts from the correct answer and writes the distractors as permutations": this is exactly what a generator that writes the key first does, and what our two-fact hard questions show.
- Multiple-choice questions written by a model have more of these defects than human questions: more obviously wrong options (Doughty et al., ACE 2024, arXiv:2312.03173); more logical cues and words repeated from the stem (6 against 0 each), easier and less discriminating questions (Law et al., *BMC Medical Education* 2025). Models write valid distractors but poorly anticipate learners' real errors (Feng et al., Findings NAACL 2024).
- These defects can be detected automatically: the SAQUET toolkit (Moore et al., AIED 2024, arXiv:2405.20529) reaches 94% accuracy per criterion (longest option, convergence, repeated words, logical cues, absolutes, implausible distractors).

**3. What works to reduce them.**

- **Filtering with a blind reader** is standard practice for benchmarks: MMLU-Pro removes questions that more than 4 small models out of 8 solve (Wang et al. 2024, arXiv:2406.01574); MMMU-Pro excludes a question if at least 3 models out of 4 solve it without the image in more than 5 tries out of 10 (Yue et al., ACL 2025); STARC revises questions guessed by more than 60% of pilot readers. These filters **remove** questions from a pool; no published work measures the effect or the cost of a "refuse then regenerate" loop at generation.
- **Building distractors from error types anchored in the text**, independently of the key: misreading of the key passage, fact from another passage, plausible but unsupported statement (STARC); explicit errors or misconceptions (DiVERT, Fernandez et al., EMNLP 2024; Lee, Kim and Jo, ACL 2025). Keep at least one distractor close to the key: a rule that requires clearly refutable distractors trades plausibility for verifiability (Karch et al. 2025).
- **Deterministic checks of cues** before the verifier (length, repeated words, absolutes, convergence), since they are mechanical (Haladyna; NBME; SAQUET).
- **Three good options are better than a weak fourth**: going from 4-5 to 3 options changes difficulty and reliability little (Rodriguez, 2005, meta-analysis of 27 studies, secondary source); about half of distractors are chosen by almost no one (Tarrant, Ware and Mohammed, *BMC Medical Education* 2009).
- **The domain-knowledge share is removed only by asking about what only the document says** (Karch 2025; NBME's "cover the options" rule: the stem must be a real question about the content).

Sources not checked in full text: Haladyna 2002, Rodriguez 2005, Tarrant and Ware 2008 (secondary summaries). Full list in appendix C.

## 5. Tracks for a fix

Each track with its expected effect, its cost per question (reference: $0.0029 per delivered question) and its risk for delivery and the 120 s deadline (current p95: about 115 s per document). "Measured" refers to §5.2 (track A) or §5.3 (track B).

### 5.1 The tracks

| Track | What it is | Expected effect | Cost per question | Risk for delivery and time | Status |
|---|---|---|---|---|---|
| **A. "Rival answers" prompt** | Generator rules 2 and 7: each distractor answers the exact question, like the key, and respects every word of the stem; no echo of the stem in the key; balanced two-fact options; final review "without the passages" (`docs/research/prompts/generation_guess.md`) | Fewer distractors ruled out by common sense; little effect on guessability through knowledge. bd371f3, of the same nature, had changed nothing in guessability | 0 (measured: $0.0029 against $0.0028, within noise) | No extra call; delivery and first-try rejection stable | Measured (§5.2): a third fewer "off-topic" eliminations; guessability by a model unchanged |
| **B. Blind reader and distractor rewrite** | After acceptance, a model from another family reads the question without the document, says what it rules out and why; if the question is guessed by elimination, the generator rewrites only the weak distractors, then the verifier checks again | Measured: see §5.3 | +$0.0013 on average (+45%); $0.0016 per flagged question | +15 s median per flagged question (+25 s in the tail), in series; to be skipped near the deadline | Measured: modest effect, except for multiple answers |
| **C. Blind reader that refuses and regenerates** | Same reader; a guessed question is refused and the slot regenerated | Very low on real documents: 84% of refused candidates are already guessed (§3.3) and a redone question is not less guessable (79% against 76%). Out of 10 slots, 7 to 8 would be redone to come back to the same rate | +80% or more | High: one more full cycle for 3 slots out of 4, with a p95 already at 115 s | Set aside on the existing data |
| **D. Flag without fixing** | The same blind reader (one cheap call, in parallel with the verifier) rates each delivered question: guessed or not, and by which cue; the generation report gives the share of guessable questions and each question its indicator | None on the questions; makes quality visible for the integrator and for tracking | ≈ $0.0003 (+9%) | None if the call runs in parallel with the verifier and is never blocking (about 3 s, 6% of timeouts ignored) | Cost and latency measured (blind reader call, §5.3) |
| **E. Deterministic cue checks** | Before the verifier: key that repeats the stem's words, absolutes in the options, convergence of two-fact options | Targeted: these cues affect 38% of single answers, guessed at 91% against 79% for the others (§3.2, rough lexical measure) | 0 | Low, but one more refusal for an overly strict check; to be tuned as a signal rather than a refusal | Estimated offline |
| **F. Distractors drawn from the whole document** | Give the generator related passages for all difficulties (today only for hard, `generator.py`), so that it finds plausible confusions elsewhere in the document | Distractors closer to the key; effect on guessability unknown | Longer input (+10 to 20% of the generation cost) | Low | Not measured (code change) |
| **G. Ask about what only the document says** | Have a share of the questions bear on the figures, examples, cases and positions specific to the document rather than on the course's concepts | Strong on the "domain knowledge" share: questions with a number are guessed at 66% against 87%; on fiction, no date or amount question guessed | 0 | Low; but **changes what the quiz assesses**: reading the document rather than mastering the concepts | Product decision |
| **H. More multiple-answer questions** | The default share is 0 (F-37) | Strong per question: 11% guessed on fiction, 66% on real documents, against 50% and 85% for single answers | 0 | Low; the NBME advises against this format for reliability; it is the integrator's choice | Product decision |

### 5.2 Track A measured: "rival answers" prompt

**Protocol.**

- **The run**: one `dev` run (16 documents, 177 delivered questions) with `docs/research/prompts/generation_guess.md` in place of the generation prompt. It is launched by `bench_with_prompts.py`, under configuration `73ad1c02` (generation `d2bb335d2f7a`).
- **The reference**: the two `dev` runs of reference configuration `4627ea8a` (`_r1`, `_r2`).
- **What changes**: only the generation prompt. Between the runs' commits, the generation path code is identical; only the annotation tooling changed.
- **Three measurements**:
  - `quiztonic bench compare` for the product metrics;
  - the answer check with `gpt-oss-120b`;
  - Claude's blind annotation, with the questions of A and `_r1` shuffled without a mark (357 questions, 6 batches).

| Measure | Reference `4627ea8a` | Track A `73ad1c02` | Paired gap per document, 95% CI |
|---|---|---|---|
| Delivery | 97.7% | 96.7% | −1.0 pt [−6.7, +4.7], stable |
| Coverage | 88.5% | 90.9% | +2.4 pts [−2.9, +7.7], stable |
| First-try rejection | 34.2% | 36.3% | +2.1 pts [−6.4, +10.5], stable |
| Cost per delivered question | $0.0028 | $0.0029 | stable |
| Guessed by `gpt-oss-120b` | 79% and 78% | 82% | +1.5 pt [−6.5, +9.5] |
| Guessed, single answer | 84% and 85% | 88% | |
| Guessed, multiple answer | 68% and 59% | 67% | |
| Claude lay reader: distractors ruled out per question (`_r1` only) | 1.35 | 1.17 | **−0.19** [−0.37, −0.01] |
| Claude lay reader: at least two distractors ruled out | 48% | 38% | **−8 pts** [−16, −0.4] |
| Same measure, real documents, single answer | 54% | 39% | |
| Claude lay reader: sure and right | 58% | 49% | −10 pts [−21, +1] |
| Eliminations because the option does not answer the stem | 113 | 80 | |
| Claude with its knowledge: right | 95% | 97% | |

Latency drops by 21 s, but this is the order of the provider's known drift between two days (about 20 s): we do not count it as an effect.

**What it shows**

- **A does what it aims at.** Distractors that do not answer the question asked drop by a third. The share of questions with at least two weak distractors drops by 10 points, and by 15 points on real documents with a single answer.
- **The effect is the same size as track B's**, but on all questions, with no extra call, no cost and no delay.
- **As with B, guessability by a model does not move**: when common sense is no longer enough, domain knowledge takes over.
- **The product does not degrade**: delivery, coverage, rejections and cost stay within noise.
- **The annotation is reliable from one instance to the next.** The 121 questions of `_r1` annotated twice, by different instances (replay B, then this replay), give the same means: 1.55 and 1.56 distractors ruled out. Agreement is strong: kappa 0.73 on "at least two distractors ruled out" and 0.83 on "sure and right".

**Limits.**

- **A single run of A.** A second would have exceeded the study's budget cap (+$0.56). The per-document intervals barely exclude zero for Claude's first two measures.
- **A single annotator, Claude**, of the same family as the generator.
- **The prompt must be realigned.** It starts from the generation prompt from before rule (b) (PR #4, 854da76). Its rules 2 and 7 must be carried over to the current prompt, which is mechanical. In the generation prompt, rule (b) only adds a rule 11 (no inverted stem); its blind check is on the verifier's side. The realigned prompt will have a new hash and must be measured again.
- **On fiction, nothing improves** (19 and 20 questions only): distractors ruled out go from 0.79 to 1.00 per question.

### 5.3 Track B measured: blind reader and distractor rewrite

**Protocol**, without touching the product (`docs/research/scripts/guess_revise.py`), on the 180 delivered questions of the `dev` run `2026-12-03_dev_4627ea8a_nojudge_r1` (configuration `4627ea8a`):

1. **The blind reader** (`gpt-oss-120b`, the verifier's family, prompt `docs/research/prompts/guess_critic.md`) reads each question without the document. It answers and lists the options it rules out, with a cue code. 170 answers, 10 timeouts of 60 s exceeded (6%).
2. **Flagging**: the question is flagged if the reader finds the exact key and rules out at least one distractor, or if it names a form cue (echo of the stem, most precise option, convergence). 121 questions flagged, i.e. 67% of the delivered questions.
3. **Rewrite**: the generator (Claude Haiku 5.5, prompt `guess_revise.md`) receives the question, the key, the reader's criticisms, the cited passages and their neighbours. It rewrites only the weak distractors. The correct options are kept word for word (the script restored them twice).
4. **Measurement**, with the same tools on the originals and the rewrites:
   - the product's verifier (`replay-verifier`);
   - the answer check, with `gpt-oss-120b` and a second model, `deepseek-v4-flash`;
   - a second pass of the blind reader;
   - Claude's blind annotation from §3.4, originals and rewrites shuffled without a mark.

| Measure, on the 121 flagged questions | Originals | Rewritten |
|---|---|---|
| Accepted by the product's verifier | 87% (102/117) | 86% (103/120) |
| Guessed by `gpt-oss-120b`, single answer (93) | 98% | 97% |
| Guessed by `gpt-oss-120b`, multiple answer (28) | 86% | **75%** |
| Guessed by `deepseek-v4-flash`, all (114 read) | 98% | 95% |
| Claude lay reader: distractors ruled out per question | 1.55 | 1.35 |
| Claude lay reader: at least two distractors ruled out | 53% | **42%** |
| Claude lay reader: sure and right | 65% | **55%** |
| Claude with its knowledge: right | 100% | 100% |
| Blind reader, second pass (90 pairs read): distractors ruled out per question | 2.59 | 2.53 |
| Blind reader, second pass: of which "does not answer the stem" | 98 | 87 |
| Blind reader, second pass: question flagged again | 91% | 92% |

The flagged questions are those the reader guessed: their starting rate is therefore very high (95% for `gpt-oss-120b`). Both versions are measured by fresh calls, independent of the flagging, and the comparison is paired question by question.

**What it shows**

- **The rewrite slightly improves the distractors.** The lay reader rules out fewer by common sense: 39 questions improve, 22 degrade, 60 do not change. It is sure of itself in 10 points fewer cases. On the 9 fiction questions, the share with at least two weak distractors goes from 67% to 22%.
- **But guessability by a model barely moves for single answers** (−1 point). When a weak distractor disappears, domain knowledge is still enough: Claude with its knowledge still finds the key. This is the limit from §3.5: track B treats common sense, not knowledge.
- **For multiple answers, guessability drops clearly**: −11 points with `gpt-oss-120b`, −12 with `deepseek-v4-flash`. On 28 questions only.
- **The blind reader `gpt-oss-120b` barely sees the difference.** It still rules out two to three distractors per question, mostly through its knowledge ("general knowledge", 101 eliminations out of 233) and because a distractor does not answer the stem (98, then 87 after rewrite). It flags 92% of the rewrites again. Two consequences:
  - a "review, rewrite, review" loop would not converge: we would pay one more cycle without getting out of the flagging;
  - a model that knows a lot is a poor judge of common sense. It rules out through its knowledge what a student should learn from the course. Flagging must therefore count only common-sense and form cues, not "general knowledge". In this replay, it counted them. Without them, 92 questions out of 180 would have been flagged (51%) instead of 121, which brings the average extra cost down to about +$0.0011 per question (+37%).
- **The rewrite does not break the questions**: the verifier accepts the rewrites as often as the originals. There are slightly more refusals on the key (14 against 11): a rewrite that makes a distractor defensible is refused, and the original stays delivered.

**Cost and time**

- **Cost per flagged question**: rewrite $0.0011 and new verification $0.0005, i.e. $0.0016. The reader costs $0.0003 on every question. With 67% of questions flagged, this makes **+$0.0013 per delivered question, i.e. +45%** on $0.0029.
- **Time per flagged question, in series after acceptance**: reader 3 s, rewrite 8 s (12 s for the slowest 10%), new verification 4 s (9 s in the tail). This gives **about +15 s median and +25 s in the tail**. With a p95 already close to 115 s per document, the track is only tenable if it is skipped when the deadline approaches: the original is then delivered, with no loss.

## 6. Recommendation

**1. Adopt track A, after realignment and a confirmation measurement.**

- **The realignment**: carry rules 2 and 7 of `generation_guess.md` over to the current generation prompt, which contains rule 11 from rule (b).
- **The measurement**: one or two `dev` runs of the realigned prompt, with the answer check and the blind annotation shuffled with a reference. Cost: about $0.55 per run, answer check included.
- **The criteria, set in advance**:
  - delivery and first-try rejection stable (`bench compare`);
  - share of questions with at least two distractors that common sense rules out lower than the reference.
- **Why**: it is free in use, with no extra call or delay, and the gain on distractors equals that of track B.

**2. Do not adopt track B by default.**

- **The balance**: same gain as A on distractors, for +45% cost and 15 to 25 s more on the affected questions, with an already tight deadline.
- **A possible follow-up**: it can be reconsidered after A, as an optional "quality" mode, if distractors remain a problem. Its blind reader must then count only common-sense and form cues. B on top of A is not measured.
- **Track C** (refuse and regenerate) stays set aside.

**3. Measure guessability in the benchmark.** Today, no `bench compare` metric tracks it. The measurements of this study were put together by hand. Two measurements would be enough:

- **the answer check** on each `dev` run: about $0.045 per run. Read mostly on fiction and multiple answers, where it reflects defects rather than knowledge;
- **a rate of distractors that common sense rules out.** Claude's annotation is reliable (kappa 0.73 to 0.83 from one instance to the next) but done by hand. An automatic version would be the blind reader limited to common-sense cues. It remains to be validated against the roughly 950 questions already annotated by Claude in this study, versioned in `docs/research/results/guessability/`.

**4. Two product decisions for the maintainer.** These are the two strongest levers on what remains guessable, domain knowledge. But they change what the quiz assesses.

- **G, ask about what only the document says**: its figures, examples, cases and positions. Questions with a number are guessed at 66% against 87%; on fiction, no date or amount question was guessed. The quiz then checks that the document was read rather than that the concepts are mastered. Possible implementation: a share of the plan's slots, or a request option.
- **H, more multiple-answer questions**: they are guessed much less (66% against 85% on real documents, 11% against 50% on fiction). The default share is 0 (F-37). The NBME advises against this format for the reliability of the score, and the integrator can already set it. A non-zero default share is a product choice.

**5. Later, as a signal only.** The deterministic checks (track E: echo of the stem, absolutes, convergence) and flagging without fixing (track D) can feed the generation report. This is not a priority as long as A is not in place. Absolutes remain in 18% of the questions with or without A.

## Appendices

### A. Data and scripts

Files versioned with this study:

| File | Role |
|---|---|
| `docs/research/scripts/guess_pools.py` | Turns a run's refused candidates into a report readable by `answer-check` (§3.3), with each one's refusal category |
| `docs/research/scripts/guess_revise.py` | Replay of track B: blind reader, flagging, distractor rewrite; writes the originals and the rewrites as reports readable by `replay-verifier` and `answer-check` |
| `docs/research/scripts/bench_with_prompts.py` | Launches the CLI with a research prompt in place of the product prompt; the configuration hash follows the prompt actually used |
| `docs/research/prompts/guess_critic.md`, `guess_revise.md` | Prompts of the blind reader and of the rewrite (track B) |
| `docs/research/prompts/generation_guess.md` | Track A generation prompt (diff with `src/quiztonic/llm/prompts/generation.md`: rules 2 and 7) |
| `docs/research/results/guessability/rejected/` | Answer check on the refused candidates (§3.3) and each one's refusal category |
| `docs/research/results/guessability/revise_b/` | Replay B (§5.3): blind reader, originals and rewrites, verifier replay, answer checks (`gpt-oss-120b`, `deepseek-v4-flash`), second pass of the reader (`critic2/`) |
| `docs/research/results/guessability/cue_reference/`, `cue_revise_b/`, `cue_prompt_a/` | Claude's blind annotations: batches as read, labels (`*_labels.jsonl`) and keys (`keys.json`), for the reference run (§3.4), replay B and track A |
| `docs/research/results/guessability/compare_prompt_a_dev.md` | Output of `quiztonic bench compare` for track A |
| `evals/results/bench-v1/runs/2026-12-04_dev_73ad1c02_nojudge.*` | Track A `dev` run (added to `history.jsonl` and `HISTORY.md`) |
| `evals/results/bench-v1/components/2026-12-03_answer_openai-gpt-oss-120b_084bec91.*`, `…_c3522c31.*`, `2026-12-04_answer_openai-gpt-oss-120b_2924e276.*` | Answer check on the reference's two `dev` runs and on the track A run |

The tables come from small ad hoc analysis scripts, not versioned. All their inputs are versioned and are enough to recompute them: runs, answer checks, replays, labels and keys.

**Configuration of each figure.**

- **§3**: reference configuration `4627ea8a` (generation `2a1524afa9e1`).
- **§5.2**: track A runs under `73ad1c02` (generation `d2bb335d2f7a`, research prompt), compared with the two `4627ea8a` `dev` runs.
- **§5.3**: replay on the questions of the `4627ea8a` `dev` run `_r1`.
- The answer check, the blind reader and the rewrite do not enter the configuration hash.

**Spending**: about $1.20 of OpenRouter credits.

| Item | Cost |
|---|---|
| Track A `dev` run | $0.514 |
| Replay B: blind reader and rewrite (including one try cut by a network outage and one try stopped) | $0.23 |
| Replay B: verifier on originals and rewrites | $0.117 |
| Replay B: answer checks (two models) and second pass of the reader | $0.151 |
| Answer checks: reference `dev` runs, track A, refused candidates | $0.183 |

Claude's annotation consumes no credits.

### B. Blind annotation guide

The guide given to the Claude instances is copied in `docs/research/results/guessability/cue_guide.md`. Each instance read only its batch (stem, shuffled options, document title, type) and this guide, without the document, the key, or any file of the repository. For replay B, originals and rewrites were shuffled without a mark, and the same instance never saw both versions of a question.

Attribution of the mechanism (§3.4), in this order: the lay reader finds the key and is sure of it → elimination by common sense (or echo of the stem, or form, depending on the cue it names); otherwise Claude finds it with its knowledge → general knowledge or domain knowledge depending on the level it declares; otherwise other.

For track A, the questions of the track A run and those of `_r1` were shuffled the same way.

Limits: a single annotator (Claude), of the same family as the generator; no human check; one instance per batch of 60 questions. Stability from one instance to the next is good: on the 121 questions annotated twice, the means are identical, with a kappa of 0.73 on "at least two distractors ruled out" and of 0.83 on "sure and right".

### C. Sources

- Balepur, Ravichander, Rudinger (2024). *Artifacts or Abduction: How Do LLMs Answer Multiple-Choice Questions Without the Question?* ACL. doi:10.18653/v1/2024.acl-long.555
- Bandarkar et al. (2024). *The Belebele Benchmark.* ACL. https://aclanthology.org/2024.acl-long.44
- Berzak, Malmaud, Levy (2020). *STARC: Structured Annotations for Reading Comprehension.* ACL. https://aclanthology.org/2020.acl-main.507
- Doughty et al. (2024). *A Comparative Study of AI-Generated (GPT-4) and Human-crafted MCQs in Programming Education.* ACE. arXiv:2312.03173
- Feng et al. (2024). *Exploring Automated Distractor Generation for Math Multiple-choice Questions via Large Language Models.* Findings of NAACL. doi:10.18653/v1/2024.findings-naacl.193
- Fernandez et al. (2024). *DiVERT: Distractor Generation with Variational Errors Represented as Text.* EMNLP. https://aclanthology.org/2024.emnlp-main.512
- Haladyna, Downing, Rodriguez (2002). *A Review of Multiple-Choice Item-Writing Guidelines for Classroom Assessment.* Applied Measurement in Education 15(3):309-333. doi:10.1207/S15324818AME1503_5 (secondary source)
- Kaushik, Lipton (2018). *How Much Reading Does Reading Comprehension Require?* EMNLP. https://aclanthology.org/D18-1546
- Karch et al. (2025). arXiv:2502.13691 (multiple-choice questions generated by GPT-4o, answering without context)
- Law et al. (2025). *BMC Medical Education* 25:208. https://pmc.ncbi.nlm.nih.gov/articles/PMC11806894/
- Lee, Kim, Jo (2025). ACL. doi:10.18653/v1/2025.acl-long.1154
- Liusie, Raina, Gales (2023). *"World Knowledge" in Multiple Choice Reading Comprehension.* FEVER workshop. https://aclanthology.org/2023.fever-1.5
- Moore, Costello, Nguyen, Stamper (2024). *An Automatic Question Usability Evaluation Toolkit* (SAQUET). AIED. arXiv:2405.20529
- NBME (2016). *Constructing Written Test Questions for the Basic and Clinical Sciences*, 4th ed., Paniagua and Swygert (eds.)
- Rodriguez (2005). *Three Options Are Optimal for Multiple-Choice Items.* Educational Measurement: Issues and Practice 24(2):3-13. doi:10.1111/j.1745-3992.2005.00006.x (secondary source)
- Säuberli, Clematide (2024). READI@LREC-COLING. https://aclanthology.org/2024.readi-1.3
- Tarrant, Ware, Mohammed (2009). *An assessment of functioning and non-functioning distractors.* BMC Medical Education 9:40. doi:10.1186/1472-6920-9-40
- Wang et al. (2024). *MMLU-Pro.* arXiv:2406.01574
- Yue et al. (2025). *MMMU-Pro.* ACL. https://aclanthology.org/2025.acl-long.736

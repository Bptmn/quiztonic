# Project status

> Kept up to date by every pull request that changes a version, a default setting, a bench reference or a pending decision. Last updated: 2026-12-11.

## In short

- **The MVP shipped** on 2026-11-27. Iteration 1 is about the cost and quality of the questions, and the input formats.
- **Reference documents:** [product.md](product.md) (what and why), the design topic pages listed in [index.md](index.md) (how) and [decisions.md](decisions.md) (why each choice). The former PRD (last version 0.31) and DESIGN (last version 0.54) live on as labels in [history.md](history.md).
- **The quality bench's `dev` split has a recent reference** (2026-12-07, three runs of configuration `801e2fcf`): 99.8 % of questions delivered, $0.0020 per question, slowest quiz 81 s on average (95, 79 and 69 s), under the 90 s of requirement N-7. The deciding-quotes rule, switched on since and measured on hard and medium questions only, leaves this reference one change behind the code: redo it at the next milestone. The `test` split has no valid reference (see "Bench references").
- **The quality phase started with easy single-answer questions, and their baseline is measured** (2026-12-04, $0.62): 100 % delivered, 3 defects out of 182 according to a model-made reference, about $0.001 per question, 45 s at worst.
  - The weak point is guessability: 8 questions in 10 can be answered without reading the document.
  - On our own questions, the verifier keeps 99 % of good questions when its verdict on the correct answer is read, 92 % when all its reasons count.
  - A first lever on the wrong options brought nothing and stays off. On invented-fact documents, guessability comes mostly from documents that follow the real world, not from an echo between the stem and the answer; that work is paused.
  - Both indicators of the "easy" definition are measured. Anchoring (the correct answer's words appear in its quote) separates the difficulty levels and is in every run's report. Answering from the quoted sentence alone checks the quote, not the level, and stays an on-demand measurement ($0.56 for these four measurements). Details and thresholds: [quality-phase.md](research/quality-phase.md).
- **The three difficulty levels are defined, enforced and measured** (2026-12-07, $2.22): recognize a fact (easy), understand or apply a passage (medium), combine two distinct places in the document (hard).
  - On the final mixed run, 55 % of medium questions really are medium according to a model-made reference (floor 50 %, target 80 %).
  - **Hard means the correct answer cites two distinct passages (an enforced check); genuine multi-step reasoning is not reached yet (8 % of hard questions).** One place is usually enough to pick the correct answer, and three fixes changed nothing, the last being a grid of wrong options built by the generator (Q-15).
  - The quotes of hard questions did not prove the whole answer in 16 % of cases (7 % for medium). A generation rule, on by default since 2026-12-07, cuts that defect by two thirds on hard questions (from 30 % to 10 % in the same strict review), with no loss elsewhere, but the 3 % threshold is not met ([citation-support.md](research/citation-support.md) §7).
  - No question is about the document itself any more (rule 12, no paid measurement). Details: [difficulty-levels.md](research/difficulty-levels.md).
- **Against a plain model given the product's full rules** (2026-12-08, $12.78 in two passes; [PLAIN_LLM.md](../evals/results/bench-v1/PLAIN_LLM.md), C-59): the plain-model prompt is now assembled from the same rule files as QuizTonic's prompts, plus a self-review. QuizTonic's measured edge is reliability and coverage. Every delivered question passes the checks, against 64 to 91 % of the requested questions for a plain model (single long calls fail on the longest documents). Coverage is 94 % against 86 % for Opus, and the right answer is the longest option less often. It costs 12 times less than Opus alone. It is behind on guessability (84 % against 75 % for Opus), and judged correctness shows no gap.
- **A bigger generator does not make questions less guessable** (2026-12-08, screening subset, $1.68; [GENERATOR_SCREEN.md](../evals/results/bench-v1/GENERATOR_SCREEN.md), C-61): with Mistral Large 4, DeepSeek V4 Pro or a new prompt rule (off by default), 79 % of questions stay guessable from the options alone, as with Haiku. DeepSeek on hard questions only brings no gain either, at 4.4 times the cost. Haiku stays the generator; generator size is not the lever.
- **A question costs about $0.002** ($0.02 for a 10-question quiz). Caching the generation instructions, on by default, cut cost by about 15 % ([cost-levers.md](research/cost-levers.md)); the new levels raised it by 15 % again, as the generator quotes more ([difficulty-levels.md](research/difficulty-levels.md) §8).
- **Work in progress is not written here**: it would be stale within the hour. It lives in open pull requests (`gh pr list`) and `claude/*` branches.

## Versions

| Item | Version | Latest change |
|---|---|---|
| QuizTonic app (`pyproject.toml`) | 1.0.0 | First release (2026-12-11); its notes are in [CHANGELOG.md](../CHANGELOG.md) |
| Former PRD, now [product.md](product.md) | 0.31 (last, frozen) | Its history is in [history.md](history.md) |
| Former DESIGN, now the topic pages | 0.54 (last, frozen) | Its history is in [history.md](history.md) |
| Quality bench ([`evals/datasets/bench-v1/`](../evals/datasets/bench-v1/README.md)) | 1.2.1 | Docs translated to English, nothing a run measures changed (1.2.1). Frozen since 2026-12-03: 33 documents, `dev` and `test` splits; versions 1.1 and 1.2 add the verifier reference and the Belebele questions |

The detailed history is in [history.md](history.md), the bench's in its `CHANGELOG.md`. From now on, changes are recorded by pull requests.

## What is shipped

- **The MVP core** (P0 requirements): verified quizzes from text, Markdown or PDF. Each question cites its passage, a second model from another family verifies it, and a report gives cost, coverage and warnings. All of it through a REST API with client keys and normalized errors, in a Docker image. Review in [history.md](history.md#mvp-review-2026-11-27).
- **Since the MVP:**
  - blind check of the options the verifier cannot settle (DESIGN 0.18);
  - the `/app` web app, now a React app shipped prebuilt, so users still need uv only (C-67);
  - OCR of PDF pages without a usable text layer (F-35, DESIGN 0.27);
  - the frozen quality bench and the reading bench (F-38, DESIGN 0.28);
  - a cost report that flags an incomplete or estimated cost (F-26, review of 2026-12-04);
  - caching of the generation instructions, on by default, and optional batched generation of the first questions (DESIGN 0.29, C-38);
  - Markdown and text files as uploads, format recognized from content; a recognized but unread format gets a refusal that names it and lists the accepted formats (F-40, DESIGN 0.31);
  - request profiles for the quality bench: `--profile easy-single` asks for easy single-answer questions only, and the tooling refuses to compare or replay together runs of different profiles (DESIGN 0.32, C-39);
  - Word and PowerPoint files, read after archive checks against crafted files; a slide counts as a page and quotes give its number; a slide that shows only images is read by OCR (F-39, DESIGN 0.33);
  - PNG, JPEG and WebP images of text (a photo of course notes, a screenshot, a scanned page), read by OCR like a PDF page, about $0.0015 per image (F-36, DESIGN 0.34);
  - web pages by address: only the main text is kept and each quote gives the page's address; the server reads only public web pages, HTML, 5 MB and 10 seconds at most; pages built by JavaScript are not read; HTML pasted in the text field is converted the same way (F-6, DESIGN 0.35);
  - deadline and failure behaviour reviewed (review of 2026-12-04): no model call starts after the deadline, and an empty quiz at the deadline answers 422 instead of 503; a verified question is no longer lost when the duplicate check does not answer (warning `duplicate_check_skipped`); a typo in a nested setting (`QUIZTONIC_MODELS__GENERATON`) stops the startup instead of being ignored;
  - video subtitles (SRT, WebVTT), EPUB books, OpenDocument texts and presentations (ODT, ODP), with the same checks against crafted files as Word and PowerPoint; a subtitle quote gives the video timestamp, a book quote its chapter; an OpenDocument slide that shows only an image is skipped and reported, without OCR; a DRM-protected book is refused with a clear message (F-41, DESIGN 0.39);
  - three difficulty levels defined by what the learner must do: recognize a fact (easy), understand or apply a passage (medium), combine facts from two distinct passages (hard). A hard question that rests on one passage is refused before the verifier, at no cost; a document too short for two distinct passages gets medium questions instead of hard ones, with the warning `hard_as_medium`; bench profiles `medium-single` and `hard-single` (F-10, DESIGN 0.41);
  - three more protections against files built to tie up the server, with no effect on real files: a web page (address, pasted HTML or text file) with more than 50,000 tags, or tags nested too deeply, is refused before its text is extracted, which would have taken minutes or gigabytes; a Word or PowerPoint file can no longer make the server read more than 400,000 XML nodes, even by renaming its parts or declaring them as plain bytes; the page text of a PDF or a presentation is capped before cleaning, like the other formats (DESIGN 0.40);
  - review mode on the test page, on with `./start.sh --review`: the owner of the instance judges quizzes made from their own documents (a verdict on each option, perceived difficulty, defects, comments), and each review is saved on their machine only, in `.reviews/`, with a copy of the document; `quiztonic reviews summary` summarizes them, free and offline; the page also offers a difficulty choice (mixed, or all easy, medium or hard) (DESIGN 0.42, C-49);
  - repository publication: English front page, `SECURITY.md`, `CONTRIBUTING.md`, issue forms including a "Test feedback" form, a [tester guide](deployment.md) checked in a fresh clone with only an OpenRouter key; `quiztonic reviews summary --share` gives testers a summary of their reviews to send, without the text of their documents (DESIGN 0.51); the repository is public since 2026-12-09;
  - LangSmith traces without document text by default: steps, models, verdicts, codes, tokens and costs are kept, every text that may come from the document becomes its length (`QUIZTONIC_TRACE_CONTENT=masked`, `full` to debug on your own documents); with tracing on, a web-app review's figures (agreement, defect counts) are attached to the quiz's trace as feedback (F-31, DESIGN 0.52 and 0.53, C-57);
  - a screening subset of the quality bench: `make quality-screen` runs 6 of the 16 `dev` documents (about a third of the cost, [tiers](quality-bench.md#splits-and-tiers)) as a first filter for model swaps and big prompt changes, compared for free against a stored full `dev` run; a promoted idea then runs on full `dev`, where the response cache replays the 6 documents (C-60; [SCREEN.md](../evals/results/bench-v1/SCREEN.md)).
  - a whole-project review before publication (2026-12-08, no paid call; [project reviews](history.md#project-reviews)): documentation checked against the code, with tests for links and for the settings page; error messages masked in LangSmith traces like the rest of the document text; the deprecated command aliases removed; a quiz stops as soon as its client disconnects, instead of paying for model calls up to the deadline, and the client key is checked before the upload is read (C-62).
  - the quiz memory (F-42, C-66): every delivered quiz is kept in one SQLite file for the client key that made it, with routes to list, read, retake (attempts scored by the server) and delete it, and a "My quizzes" view on the test page; never the document, 90 days and 500 quizzes per key by default, can be turned off; `./start.sh` keeps them in `data/` of the main checkout, Docker in a volume ([api.md](api.md#quiz-memory)).
  - a shorter configuration (C-68): `.env` holds the secrets only, and `./start.sh` writes just the OpenRouter key there; every other setting keeps its default in the code, or is changed in an optional `quiztonic.toml`; `./start.sh` offers to tidy an older `.env` that repeated every default ([configuration.md](configuration.md#secrets-and-settings)).
  - a password for the web app on a server of one's own (C-69): with `QUIZTONIC_APP_PASSWORD` set, the web app opens on a sign-in screen and the browser stays signed in for 30 days, in a cookie the page cannot read; keys still work for integrators ([api.md](api.md#browser-sessions)).
  - the interface is "the app", at `/app` (C-71): `make start` opens it, the former `/demo` addresses answer 404 and the former `QUIZTONIC_DEMO*` settings are renamed `QUIZTONIC_APP__*` (`quiztonic config migrate` fixes an older `.env`); "demo" now means the planned public, read-only instance.
  - a public demo instance (C-72): the same image with `QUIZTONIC_DEMO=true`, open to anyone and read-only, holding ten real quizzes made by QuizTonic from Wikipedia articles, reset every night; it holds no secret and generates nothing ([deployment.md](deployment.md#a-demo-instance)).
- **Not yet:**
  - flashcards (F-29);
  - a shared instance that generates quizzes for several people (question Q-1): set aside for now, decided on 2026-12-07; testers run QuizTonic on their own machine with their own key. If one opens some day, it will need rate limiting, a quota per key and an egress firewall ([operations](operations.md#deploying-a-shared-instance-not-decided-yet));
  - asynchronous processing (Q-14, after v1).

## Default configuration

The configuration fingerprint of the current defaults is `f529e94b` (run `2026-12-07_dev_f529e94b_nojudge`). The default models, one per task (generation by Claude Haiku 5.5, verification by gpt-oss-120b from another family, blind check, OCR, embeddings, and the judge for measurements only), are listed in the [routing table](models-and-costs.md#routing-per-task), their single source.

Cost settings ([generation](generation.md#generator-input), C-38):

- **instruction cache** on (`QUIZTONIC_GENERATION__PROMPT_CACHE=true`): the long writing instructions, identical for every question of a document, are billed ten times cheaper by Anthropic from the second question on;
- **batched generation** optional and off (`QUIZTONIC_GENERATION__BATCH_SIZE=1`, one question per call). At 2, about 6 % cheaper again, a gain within measurement noise; at 4, too slow.

Faithfulness judged by the verifier on the quotes alone (`QUIZTONIC_GENERATION__QUOTE_FAITHFULNESS`, C-50): off, it fails the decision rule ([citation-support.md](research/citation-support.md)).

Quotes widened to whole sentences (`QUIZTONIC_GENERATION__QUOTE_EXTENSION=off`, C-51): off. Free, but they repair only 5 faulty quotes out of 28 on hard questions, the cautious `sentence_cut` variant included ([citation-support.md](research/citation-support.md) §6).

Deciding quotes (`QUIZTONIC_GENERATION__DECIDING_QUOTES=true`, C-55): **on**. The generator quotes the words that establish each part of the correct answer, in whole sentences. On the hard questions of `dev`, insufficient quotes drop to 10 % against 30 % in the same review, with no loss on delivery, correctness, level, cost or time; medium questions do not regress ([citation-support.md](research/citation-support.md) §7).

Hard-question grid (`QUIZTONIC_GENERATION__HARD_GRID=false`, C-53): off. On a quick test, 6 genuinely hard questions out of 28 against 9 without the grid, and $0.0044 per question for a threshold of $0.0041 ([difficulty-levels.md](research/difficulty-levels.md) §7.7).

Easy-question quality settings (C-43): off. Wrong options taken from the document (`QUIZTONIC_GENERATION__EASY_DISTRACTORS`) and a check on the length of the correct answer (`QUIZTONIC_GENERATION__KEY_LENGTH_CHECK`), tried together on 2026-12-04: guessability does not drop and the slowest quiz reaches 120 s ([quality-phase.md](research/quality-phase.md) §4.6).

Response-time settings ([architecture](architecture.md#concurrency-and-retries), C-52):

- **20 questions processed at once** (`QUIZTONIC_GENERATION__MAX_CONCURRENCY=20`): the whole first wave of the largest quiz starts at once. A `.env` copied from an older `.env.example` may still set 10, which overrides this default: `./start.sh` offers to tidy such a `.env` (`quiztonic config migrate`, C-68);
- **hedged verification calls**, on (`QUIZTONIC_GENERATION__VERIFICATION_HEDGE_S=20`, 0 turns it off): a verification that has not answered after 20 s is sent a second time. Over three runs the slowest quiz drops to 81 s on average, for less than 1 % more cost ([latency.md](research/latency.md) §5.4).

Guess-resistance rule (`QUIZTONIC_GENERATION__GUESS_RESISTANCE=false`, C-61): off. On the screening subset it left guessability unchanged, 79 % as without it ([GENERATOR_SCREEN.md](../evals/results/bench-v1/GENERATOR_SCREEN.md)).

Source: `src/quiztonic/config.py`, [models-and-costs.md](models-and-costs.md#routing-per-task) for the routing, and [configuration.md](configuration.md) for every setting.

## Bench references

| Bench tier | Reference run | Valid for the current code? |
|---|---|---|
| `smoke` | none | —; first quick `easy-single` test: `2026-12-04_smoke-easy-single_f6d0da0a_nojudge` (plumbing checked, not a reference) |
| `dev` | `2026-12-07_dev_801e2fcf_nojudge`, `-2` and `-3` (profile `mixed`, configuration `801e2fcf`: 20 questions at once, hedged verification; one generation-rule change behind the current defaults `f529e94b`) | **No, narrowly**: the deciding-quotes rule changed the generation instructions since (measured with the `hard-single` and `medium-single` profiles). Three samples, to be compared together (`quality compare` accepts them as a baseline). 544 questions out of 545, $0.0020 per question, slowest quiz 81 s on average. The previous reference, `2026-12-07_dev_47c6db2c_nojudge` (97 s), is history only |
| `dev`, subset `screen` | none needed: `2026-12-07_dev_f529e94b_nojudge` (the current default configuration), restricted to the six documents by `compare --subset screen` | **Yes**: same configuration as the current defaults. One sample; screening sees large effects only ([SCREEN.md](../evals/results/bench-v1/SCREEN.md)) |
| `dev`, profile `easy-single` | `2026-12-04_dev-easy-single_f6d0da0a_nojudge_r1` (second sample: `_r2`) | **No since 2026-12-07** (definitions changed); still the reference of the easy-question quality phase, annotated by models |
| `dev`, profile `medium-single` | `2026-12-07_dev-medium-single_44748ea0_nojudge` (model-made reference) | **No**: first medium-question instructions; the configuration of 2026-12-07 (`47c6db2c`) has only a quick test, `2026-12-07_smoke-medium-single_47c6db2c_nojudge`, and the 89 medium questions of the mixed run |
| `dev`, profile `hard-single` | `2026-12-07_dev-hard-single_fb1649a4_nojudge` (deciding quotes; reviewed blind together with the questions of `2026-12-07_dev-hard-single_47c6db2c_nojudge`, the former reference) | **Yes, except for time**: configuration `fb1649a4`, the default configuration minus hedged verification (C-54), on since, which only affects response time. 180 questions out of 182, $0.0037 per question, slowest quiz 117 s; insufficient quotes 10 % in the strict review (against 30 % for the former reference in the same review) |
| `test` | `2026-12-03_full_4627ea8a_nojudge` (a `full` run, which covers `dev` and `test`) | **No**: it predates OCR, which changed the text read from `hal-fr-graphes-connaissances` and `zenodo-en-model-cards` |

The earlier `dev` reference (`2026-12-04_dev_f6d0da0a_nojudge-3`) delivers 178 questions out of 182 (98 %), regenerates 23.5 % of questions after a first refusal, covers 92.5 % of the document and costs $0.0021 per delivered question; its slowest regular quiz touches the 2-minute deadline that day (summary at the top of the [report](../evals/results/bench-v1/runs/2026-12-04_dev_f6d0da0a_nojudge-3.md)). It is the first run of the current code that keeps its reading of each document, OCR included: replays (verifier, blind check, answer test) can use it, while they refuse `2026-12-04_dev_f6d0da0a_nojudge-2`. The latter remains a second sample of the same configuration on the same text: `quality compare` accepts both together as a baseline, which reduces noise.

Runs are listed in [`evals/results/bench-v1/HISTORY.md`](../evals/results/bench-v1/HISTORY.md); the procedure is in the `.claude/skills/benchmark` skill.

## Pending decisions

- **Decided on 2026-12-07 by the maintainer** (publication, [decisions.md](decisions.md)): publish this repository as is, history kept; `main` becomes the default branch; GitHub protections on right after; no hosted instance, testers use their own OpenRouter key; LangSmith in the EU region; all documentation in English.
- **Left to the maintainer on GitHub since the repository went public** (read with `gh` on 2026-12-09):
  - in *Settings → Advanced Security* (private vulnerability reporting is on): *Dependabot alerts* and *security updates*, *Secret Protection* with *Push protection*, *CodeQL* in default setup;
  - a branch ruleset on `main` and `development` (*Settings → Rules*): no deletion, no force push, a pull request with the `check`, `secrets` and `docker` checks green;
  - *Settings → General*: *Automatically delete head branches*; *About*: a description, topics and the site's address (`https://quiztonic.bvelabs.dev`);
  - the `bench-v1` release text still says `make bench-fetch`: replace it with `make quality-fetch`;
  - *Settings → Actions → General*: require approval for workflows of outside contributors.
- **Decided on 2026-12-07, delegated** (recorded in [difficulty-levels.md](research/difficulty-levels.md) §2): the definition of "easy" and its thresholds; the verifier threshold read on the correct answer alone; questions on the important content of the document, with no guessability test during generation (D15); the default settings of the F-41 formats confirmed; the three difficulty levels (Q-13 settled).
- **Decided on 2026-12-07, delegated:** the level threshold of medium questions becomes a blocking floor of 50 % and a target of 80 %; the tightened instructions stay the default; the slowest hard quiz is read against the 120 s deadline, the mixed profile keeping the 90 s of N-7 ([difficulty-levels.md](research/difficulty-levels.md) §5 and §6.6).
- **Level of hard questions** (Q-15; [difficulty-levels.md](research/difficulty-levels.md) §7.6 and §7.7): 80 % targeted, 8 % measured. Decided on 2026-12-07: delivered as they are, with this honest label (two distinct passages cited, not yet genuine multi-step reasoning). The generator-built grid of wrong options was tried on 2026-12-07 ($0.12): no effect, setting off. Remaining lead: have the verifier check each cell of the grid (a quick test, about $0.12). A stronger generator for hard questions was screened on 2026-12-08 (DeepSeek V4 Pro, $1.68 for the whole study): no gain (1 hard question in 43 needs both passages, against 0 in 68), 63 % delivered, 4.4 times the cost ([GENERATOR_SCREEN.md](../evals/results/bench-v1/GENERATOR_SCREEN.md)).
- **One generator per level** (Q-16): set aside while a strong model costs more than about $0.006 per question (Claude Sonnet 5.5: about $0.031 per medium question); to revisit if a cheaper strong model appears. Screened on 2026-12-08: neither DeepSeek V4 Pro nor Mistral Large 4 lowers guessability (79 % for all, Haiku included), and both fit the 60 s call limit only without thinking, which OpenRouter's catalog allows for DeepSeek alone ([GENERATOR_SCREEN.md](../evals/results/bench-v1/GENERATOR_SCREEN.md)).
- **Quotes that do not prove the whole answer:** 16 % of hard and 7 % of medium questions in the reference, for a 3 % threshold. **Decided on 2026-12-07, delegated:** the "quote the deciding words" generation rule is on by default; it brings hard questions from 30 % to 10 % in the same strict review, and medium questions do not regress ([citation-support.md](research/citation-support.md) §7). The 10 % is read on the reference's scale; the comparison within the same review decides (gap recorded). Two levers tried before stay off: the current verifier judging quotes alone, and mechanically widening each quote to its sentence. Reaching 3 % remains: replay the verifier on quotes alone with a stronger model (a few cents), or accept the residual defect and state it in the level's warning.
- **Slowest quiz of the mixed profile:** 81 s on average over three runs, for the 90 s of N-7 (97 s for the former reference). Decided on 2026-12-07, delegated, on a rule set in advance: hedged verification is on by default ([latency.md](research/latency.md) §5.4). One run in three still goes over 90 s (95 s), because of hard questions refused several times in a row.
- **Batched generation by default?** Left optional: the gain on top of the cache is not clear.
- **Later, decided on 2026-12-04:**
  - move the measurement commands out of the package into `evals/` (second step);
  - measure test coverage.
- **Open product questions:** the table in [product §12](product.md#12-open-questions), for example hosting (Q-1) or the default limits (Q-7).

## Where to find the rest

- The guide to the whole project: [docs/README.md](README.md); the agents' map: [docs/index.md](index.md).
- The project reviews and what they changed: [history.md](history.md#project-reviews).
- Measurements and their conclusions: [`evals/results/README.md`](../evals/results/README.md).

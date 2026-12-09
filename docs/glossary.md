# Glossary

QuizTonic's terms as the repository uses them, explained simply, in English as the code names them. When several names mean the same thing, they are given in parentheses. Each entry points to where the term is defined: a reference page in `docs/`, a design choice `C-n` or product decision `Dn` ([decisions](decisions.md)), or a requirement `F-n` / `N-n` of the [product reference](product.md). Guide section: [Glossary](README.md#glossary).

The [quality bench](quality-bench.md) page has its own short glossary of bench terms. To run the service, see [operations](operations.md).

## A

- **Actual spend:** what a run really paid OpenRouter, without the calls replayed by the response cache. A run's `--budget-usd` cap applies to it.
  *Where: [models and costs](models-and-costs.md), [quality bench](quality-bench.md), C-30.*
- **Answer key** (key, `correct_indices`): the list of the numbers of a question's correct options, a single one for a `single` question, at least two for a `multiple` question. A key is **exact** when the options true according to the document are exactly those of the key.
  *Where: [product](product.md), F-13; [verification](verification.md).*

## B

- **Batched generation** (`QUIZTONIC_GENERATION__BATCH_SIZE`): an option, off by default, that writes the first questions in groups of neighbouring slots, one call per group. Each question keeps its prechecks and its verification; regenerations and replacements stay one question per call.
  *Where: [generation](generation.md), C-38; [cost levers](research/cost-levers.md).*
- **Blind check** (blind solver, task `blind`, rule (b), `blind_check`): when the verifier confirms the key but cannot decide on a wrong option, a third model, from a third family, rereads the question and its passages without knowing the right answer. If it finds a defensible option outside the key, the attempt is rejected (code `blind_defensible`) and the question regenerated.
  *Where: [verification](verification.md), C-26; F-13, D7.*

## C

- **CER** (character error rate): the share of characters an OCR transcription gets wrong, compared with a transcription made by hand. Target of v1: 3 % at most on legible printed pages; the default OCR model is measured at 0.6 %.
  *Where: [product](product.md), N-2; [quality bench](quality-bench.md) (`ocr-check`), C-36.*
- **Client key** (API key): the secret an integrator sends in the `Authorization: Bearer …` header. QuizTonic keeps only its SHA-256 hash (`QUIZTONIC_API_KEY_HASHES`), from which the key cannot be recovered. Created with `uv run quiztonic hash-key`. Logs show only the first 8 characters of the hash, the key id.
  *Where: [API](api.md), [operations](operations.md); F-22, D6.*
- **Config hash** (`config_hash`, configuration hash): 8 characters computed from the models (except the OCR one) and the versions of the prompts and of the difficulty rubric, plus the reasoning settings when one of them is set. It appears in run names (`2026-12-04_dev_243cce92_nojudge`) and in the "Config" column of the history: two runs with the same hash have the same configuration.
  *Where: [quality bench](quality-bench.md); `evals/runner.py`.*
- **Coverage@N** (`coverage_at_n`): the document, or the targeted part, is cut into N equal parts, N being the number of questions delivered. Coverage is the share of these parts where at least one citation falls. Target of v1: at least 80 %.
  *Where: [product](product.md), F-8; [verification](verification.md).*

## D

- **Deadline** (`QUIZTONIC_GENERATION__DEADLINE_S`): the maximum duration of a request, 120 s by default, counted from its reception, reading the document and OCR included. When it is reached, the service delivers the questions already accepted (partial quiz, reason `deadline_exceeded`). It applies at three levels: no new attempt when time runs short, a timeout per step, and a safety net that cuts everything 5 s after the deadline.
  *Where: [architecture](architecture.md); F-16, N-8.*
- **Distractor:** a wrong option offered. The generation prompt asks for "rival answers": false according to the document, but credible to someone who has not read it.
  *Where: [generation](generation.md), C-31; [product](product.md) (distractor plausibility).*

## F

- **Fan-out and `Send`** (LangGraph): starting several copies of the same step in parallel. The graph sends one `Send("solve_slot", …)` per slot: each question is generated and verified on its own, and the next step (`replan`) waits for all of them to finish.
  *Where: [architecture](architecture.md).*
- **First-pass rejection** (first-attempt rejection; fields `first_pass_rejections` and `first_pass_rejection_rate`; "First-attempt rejection" column of the history): the share of questions whose first attempt fails. The report counts the starting slots, replacements excluded, whose first attempt is rejected, prechecks included; the product reference speaks of rejection by the verifier. It is an indicator without a target: close to 0 %, it would suggest a verifier too lax. A run varies by about 10 points, hence series of 3 runs.
  *Where: [product](product.md), F-17; [verification](verification.md), C-19.*

## G

- **Generation report** (`report`, `GenerationReport`): the part of each response that says how the quiz was made: questions requested and delivered, rejections by code, regenerations, replacements, coverage, cost per task, duration, models, warnings, pages read by OCR, `request_id` and `trace_id`.
  *Where: F-17; [API](api.md).*

## J

- **Judge** (evaluation judge): a model (default in the [routing table](models-and-costs.md#routing-per-task)) that grades delivered questions, for measurements only: the API never calls it. It runs only with `--judge`, since it costs about ten times the generation ([tiers](quality-bench.md#splits-and-tiers)). It is calibrated for the exact key and citation faithfulness; its other grades stay indicative.
  *Where: [product](product.md), N-3, D7; [quality bench](quality-bench.md), C-28, C-30.*

## K

- **Kappa** (Cohen's kappa): a measure of agreement between two annotators, which removes the share of agreement due to chance. It collapses when a category is rare, such as defective questions, hence Gwet's AC1, more stable, published beside it. Claude and Mistral have a kappa of 0.19 on the reference's defective questions.
  *Where: [quality bench](quality-bench.md) (components); [benchmark strategy](research/benchmark-strategy.md) §6.2.*

## M

- **Model catalog:** OpenRouter's public list of models, with their capabilities and prices. At startup, QuizTonic checks each configured model there: that it exists, that it returns a structured answer, that the OCR model reads images, that the requested reasoning effort exists. While this check fails, `/v1/ready` answers 503.
  *Where: [models and costs](models-and-costs.md); F-25.*
- **Model family:** a model's provider, read before the `/` of its id (`anthropic` for `anthropic/claude-haiku-5.5`). The verifier must come from another family than the generator, and the blind check from a family different from both: two models of the same family risk sharing the same blind spots. Otherwise the configuration is refused, unless `QUIZTONIC_ALLOW_SAME_FAMILY=true`.
  *Where: D7, F-25; [models and costs](models-and-costs.md).*

## O

- **OCR:** reading the text of an image with a vision model (default in the [routing table](models-and-costs.md#routing-per-task)). QuizTonic uses it for PDF pages without usable text: page by page, in parallel, 30 pages at most per request. `QUIZTONIC_OCR__ENABLED=false` turns it off.
  *Where: F-35, D13; [ingestion](ingestion.md), C-24, C-36.*

## P

- **Partial delivery:** a response with fewer questions than requested, because the attempt budget, the deadline or the OpenRouter credit ran out. The reason is in `report.partial_reason`: `budget_exhausted`, `deadline_exceeded` or `credit_limit_reached`.
  *Where: [product](product.md), F-16; [verification](verification.md).*
- **Passage:** a piece of the document, about 1,200 characters with 150 characters of overlap, located: page, start and end offsets, section, origin (`text_layer` or `ocr`). It never crosses a section, nor goes from a page read by OCR onto a page with a text layer. Citations name passages.
  *Where: [product](product.md), F-3; [ingestion](ingestion.md).*
- **Prechecks** (`precheck`): checks made by code, free, before calling the verifier: 4 distinct options, valid key, a stem that does not ask for the false option, citations found word for word and within the targeted part, each correct answer cited, right language. The first failure rejects the attempt with a code.
  *Where: [verification](verification.md), C-27; F-9.*
- **Product cost:** what a measurement would have cost without the response cache, hence what the product would pay: replayed calls count at their recorded cost. Quality-bench reports give it beside the actual spend.
  *Where: [models and costs](models-and-costs.md), [quality bench](quality-bench.md), C-30.*
- **Profile** (request profile, `--profile`): the kind of questions a quality-bench run asks for: `mixed` (the default mix of levels and types), or `easy-single`, `medium-single`, `hard-single` (one level, single-answer questions only). Runs of different profiles are never compared or replayed together.
  *Where: [quality bench](quality-bench.md#request-profiles-measuring-one-kind-of-question), C-39.*
- **Prompt cache** (`QUIZTONIC_GENERATION__PROMPT_CACHE`): not to be confused with the response cache. The writing instructions, identical for every question of a document, are marked so that the provider keeps them in memory; Anthropic then bills them ten times cheaper from the second question on. On by default, in the API as in measurements: about 15 % less on the cost per question.
  *Where: [generation](generation.md), C-38; [cost levers](research/cost-levers.md).*

## Q

- **Quality bench** (benchmark, `bench-v1`): a frozen set of 33 documents (`evals/datasets/bench-v1/`) on which QuizTonic generates quizzes to measure their quality. Every decision on a prompt, a model or a setting rests on it. Runs are paid; verifying, estimating and comparing are free. The folder keeps the name `bench-v1`.
  *Where: [quality bench](quality-bench.md), C-25, C-37; N-1, F-38.*
- **Quiz memory:** the delivered quizzes and their attempts, kept in one SQLite file per instance under the client key that made them, never with the document; 90 days and 500 quizzes per key by default.
  *Where: F-42; [api](api.md#quiz-memory), C-66.*

## R

- **Reading bench:** measures how QuizTonic reads files, that is the text it gets from them, with no model, no network and for free. It covers a corpus of files of every format (`make reading-fetch`, `make reading-check`) and the text of the quality-bench files (`make reading-bench-check`).
  *Where: [quality bench](quality-bench.md), C-37.*
- **Reading fingerprint** (text read, `pins.ingestion`): the fingerprint of the text QuizTonic got from each document of a run, with the OCR model when pages were read by vision. Two runs that did not read the same text are not compared: `quality compare` refuses when both runs have this fingerprint and it differs. Runs recorded before it lack it: against them, it only warns.
  *Where: [quality bench](quality-bench.md), C-34.*
- **Reference run** ("Ref."): a run marked as a comparison point (`quiztonic quality reference <run>`, "Ref." column of `HISTORY.md`). A change is compared with a reference of the same bench (same `bench-v<N>` folder) and the same tier; a reference that already exists for the same code is never re-run. The state of valid references is in [status](status.md).
  *Where: [quality bench](quality-bench.md); `AGENTS.md`.*
- **Regeneration:** a new attempt for the same question after a rejection, with the rejection code passed to the generator. Two at most per question by default (`QUIZTONIC_GENERATION__MAX_REGENERATIONS`); then the question is replaced.
  *Where: F-14; [architecture](architecture.md), [generation](generation.md).*
- **Replacement wave:** when slots have failed for good, the `replan` step starts at once a series of replacement slots, of the same difficulty and type, in the least covered zones, outside zones already failed. A wave starts only once the previous one is finished, and never after the deadline.
  *Where: F-15; [retrieval](retrieval.md), [architecture](architecture.md), C-8.*
- **Response cache:** a local file (`.cache/quiztonic/llm.sqlite`, in the main checkout) that keeps the answers of model calls already paid for by measurements, to replay them identically, with their original cost and duration. The API never uses it. `--no-cache` bypasses it.
  *Where: [models and costs](models-and-costs.md), [quality bench](quality-bench.md), C-30; [operations](operations.md).*
- **RFC 9457 problem** (Problem Details): the standard format of the API's error responses (`application/problem+json`): `type`, `title`, `status`, `detail`, `instance` (the request id) and a stable `code`, for example `credit_limit_reached`.
  *Where: [API](api.md); F-19.*
- **Run:** one execution of the quality bench on a tier, with a given configuration. It writes a report (JSON and Markdown) in `evals/results/bench-v1/runs/` and a line in `HISTORY.md`, with what is needed to reproduce it: bench version, text read, commit, models, prompts. `--repeat N` runs N in a row.
  *Where: [quality bench](quality-bench.md).*
- **Runtime context** (`GenerationContext`): what the generation graph receives beside its state: the document, the passage index, the options, the models, the attempt budget, the deadline, the collector of accepted questions and the settings. These objects cannot be saved as data, hence their separate place.
  *Where: [architecture](architecture.md).*

## S

- **Screening subset** (`screen`): 6 of the 16 `dev` documents, a cheap first filter for a model swap or a big prompt change, compared against a stored full `dev` run.
  *Where: [quality bench](quality-bench.md#screening-subset-stage-1-before-dev), C-60.*
- **Section:** a part of the document delimited by a Markdown heading (`#` to `######`). Plain text or a PDF forms a single section. It serves targeting (`focus.sections`), and a passage never crosses one.
  *Where: [ingestion](ingestion.md); F-3, F-11, Q-8.*
- **Sensitivity and specificity:** for the verifier or the judge, the share of defective questions it stops (sensitivity, target 0.80) and the share of good questions it lets through (specificity, target 0.90), measured against the annotation reference. Reports also write them TPR and TNR.
  *Where: [product](product.md), N-3.*
- **Slot:** one question to produce in the plan, with its zone, difficulty and type (`Slot`). A slot chains generation, prechecks, verification and regenerations; if it fails for good, a replacement slot takes its place.
  *Where: [retrieval](retrieval.md), [architecture](architecture.md), [verification](verification.md).*
- **Split** (`dev` split, `test` split): the division of the quality-bench documents into two sets. `dev`, the training set (16 documents), is used for tuning as much as needed. `test`, the exam set (17 documents), is read only at milestones, 3 times at most per bench version, with a written reason: otherwise QuizTonic would end up tuned for it.
  *Where: [quality bench](quality-bench.md), C-25; N-1.*
- **SSRF** (server-side request forgery): an address given by a client that makes the server read a machine on its own network (cloud metadata service, database, admin page). QuizTonic reads a web page only after checking that its address, and each redirect, leads to the public web, and connects to the very address it checked; an egress firewall will be added before the public opening.
  *Where: [ingestion](ingestion.md), C-42; F-6, N-14.*

## T

- **Text layer** (`text_layer`): the text a PDF holds as characters, readable without OCR. A scan has none; other PDFs draw their text as shapes, or have a damaged layer. These pages go through OCR. Each citation says where its text comes from: `text_layer` or `ocr`.
  *Where: [ingestion](ingestion.md); F-2, F-35.*
- **Tier** (`smoke`, `dev`, `test`, `full`): the size of a quality-bench run. `smoke`: 3 documents, to check that a change breaks nothing; `dev`: the 16 documents of the training set; `test`: the 17 of the exam set, at milestones only, with a written reason; `full`: all 33. Beware, "level" also names a question's difficulty (`easy`, `medium`, `hard`) and a document's contamination (C0 to C3).
  *Where: [quality bench](quality-bench.md); [`evals/datasets/bench-v1/README.md`](../evals/datasets/bench-v1/README.md) §4.*
- **ToUnicode:** a PDF font table that gives the character of each drawn glyph. Without it, the extracted text loses characters, for example accents, without warning. QuizTonic spots these pages ("damaged text layer") and has them read by OCR.
  *Where: [ingestion](ingestion.md), [development](development.md).*
- **Trace** (LangSmith): the record of a quiz in LangSmith, with each step and each model call, its cost and duration. One trace per quiz when `LANGSMITH_TRACING=true`; its id, the `trace_id`, is returned in the `X-Trace-ID` header.
  *Where: N-17, N-18; [operations](operations.md), C-29.*

## U

- **Undeterminable option** (`not_determinable`): an option the verifier can neither confirm nor rule out with the document. A wrong undeterminable option does not reject the question on its own: the question goes to the blind check. An undeterminable correct answer, however, fails the key.
  *Where: [verification](verification.md), C-26.*

## V

- **Verifier:** a model (default in the [routing table](models-and-costs.md#routing-per-task)), from another family than the generator, that rereads each candidate question. It returns a verdict per option (true, false, undeterminable) and per criterion (faithfulness, plausible distractors, difficulty, stem understandable on its own). The code, never the model, deduces whether the question is accepted.
  *Where: F-13, D7; [verification](verification.md), C-10.*

## W

- **Wilson interval:** a range that brackets the true value of a percentage measured on a sample. It is more reliable than the usual formula ("plus or minus 1.96 standard deviations") when the sample is small or the rate is close to 0 or 100 %. Quality-bench reports and the judge calibration use it.
  *Where: [quality bench](quality-bench.md), C-28; [benchmark strategy](research/benchmark-strategy.md).*

## Z

- **Zone** (`Zone`): one of the N contiguous parts, of the same size in characters, of the targeted part of the document, N being the number of questions requested. Each slot gets a zone: this is what guarantees that the questions cover the whole document. Not to be confused with the "focus" (`focus`), the part of the document the integrator chose.
  *Where: [retrieval](retrieval.md), C-5; F-8, Q-10.*

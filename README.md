<div align="center">

# QuizTonic

[![CI](https://github.com/Bptmn/quiztonic/actions/workflows/ci.yml/badge.svg)](https://github.com/Bptmn/quiztonic/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
![Python 3.14](https://img.shields.io/badge/python-3.14-blue.svg)

**Verified multiple-choice quizzes from your documents, each answer backed by a quote.**

A FastAPI + LangGraph service that turns a PDF, an office file, a book, subtitles, an image or a web page into a quiz whose every answer is quoted from the document and re-checked by a second model, for about two cents per ten questions.

[Website](https://bptmn.github.io/quiztonic/) · [Guide →](docs/README.md) · [Features](#-features) · [How it works](#-how-it-works) · [Architecture](#-architecture) · [Quality](#-how-quality-is-measured) · [Quick start](#-quick-start) · [Security](#-security) · [Documentation](#-documentation)

</div>

## ✨ Features

Unlike asking a chatbot for a quiz, QuizTonic proves each answer from the text, spreads the questions over the whole document, and tells you what each quiz cost.

- 📌 **Every answer is quoted**: the passage that proves it, word for word, located by page, slide, chapter or timestamp. A quote that is not in the document is rejected before anything else is paid for.
- 🔍 **A second opinion on every question**: a model from another vendor family re-checks each answer, and a third one, blind to the answer key, checks the options the verifier could not settle.
- 🗺️ **The whole document, not its first pages**: the document is split into as many zones as questions, so coverage is guaranteed by construction.
- 🎚️ **Three difficulty levels**: recognize a fact, understand or apply a passage, combine two distinct places in the document.
- 📄 **Many formats**: PDF (scans read by OCR), Word, PowerPoint, OpenDocument, EPUB, SRT and WebVTT subtitles, PNG, JPEG and WebP images, Markdown, plain text, a public web page. French and English documents.
- 💸 **About $0.02 for 10 questions**, with the cost of each quiz reported per task, in real provider dollars, never a silent zero.
- ⏱️ **Graceful limits**: a 120 s deadline yields a partial quiz with the questions already accepted; errors are RFC 9457 problems with stable codes.
- 🐳 **One container, your quizzes kept, never your documents**: each quiz is saved in one local SQLite file to review or retake later (90 days by default, deletable, can be turned off); your own OpenRouter key pays the model calls.

## 🧭 How it works

A quiz is a [LangGraph](https://github.com/langchain-ai/langgraph) workflow. The models never choose the steps, so every stage's cost and failure mode are known:

1. **Read** (`ingestion/`): the text layer of each page, OCR by a vision model for pages without one, then sections and passages of 1,200 characters with absolute offsets.
2. **Index** (`retrieval/`): an in-memory embeddings index of the passages, built for this request and thrown away after.
3. **Plan** (`planner.py`): N equal zones for N questions, deterministic and seeded.
4. **Solve each slot**, all in parallel (`solve_slot`):
   - **generate** a question with its quotes;
   - **precheck** in code: quotes exist verbatim, options are well formed, no reversed stem;
   - **verify** with a model from another family, option by option, then aggregate the verdicts in code;
   - **blind check** the options left undecided;
   - **accept**, unless it duplicates another question, or **regenerate** with the reasons of the refusal.
5. **Replan** (`replan`): replacement waves for the slots that failed, within a budget.
6. **Assemble**: the quiz and its generation report (cost per task, coverage, warnings).

## 🧱 Architecture

One API in one container, whose only state is the quiz memory, a SQLite file:

- **`api`**: FastAPI routes, client keys hashed with SHA-256, rate and size limits, RFC 9457 errors, and the `/demo` web app (React, shipped prebuilt) with a review mode that keeps reviews on your machine.
- **`service`**: `QuizService` chains ingestion, index and graph for one request.
- **`storage`**: the quiz memory, delivered quizzes and attempts in one SQLite file (Python's own `sqlite3`), per client key.
- **`generation`**: the LangGraph graph, prechecks, verifier, blind check, assembly.
- **`ingestion`**, **`retrieval`**, **`llm`**: one reader per format, the passage index, the model port and OpenRouter adapter with routing per task and cost tracking.

Layers are enforced by a test: `domain` depends on nothing, the core never imports the API. The measurement tooling (`evals/`) is left out of the Docker image.

| Part | Built with |
|---|---|
| Graph | Python 3.14, LangGraph 1.x, LangChain core, Pydantic |
| Models | OpenRouter, one model per task (generation, verification, blind check, OCR, embeddings); optional traces in LangSmith |
| Reading | pypdfium2, python-docx, python-pptx, trafilatura, py3langid, Pillow |
| Index | numpy (cosine similarity, per request) |
| API | FastAPI, uvicorn, structlog |
| Tooling | uv, ruff, mypy `--strict`, pytest (about 2,000 offline tests), Typer, Docker, gitleaks |

## 📏 How quality is measured

Quality is not asserted, it is measured, and the unflattering results are published too.

| Bench | What it measures | Cost |
|---|---|---|
| **Quality bench** ([`evals/datasets/bench-v1/`](evals/datasets/bench-v1/README.md)) | Generates quizzes on 33 frozen documents (75 % French, 2 to 86 pages: courses, theses, public reports, invented-fact fiction), with a `dev` split for tuning and a `test` split read at most 3 times per version. Files are pinned by SHA-256: changing one fails the tests. | under $0.10 (smoke) to about $0.45 (dev) per run ([tiers](docs/quality-bench.md#splits-and-tiers)) |
| **Screening subset** (`--subset screen`) | 6 of the 16 `dev` documents, chosen to cover lengths, languages and genres. A first filter for model swaps and big prompt changes: only a clear trend goes on to full `dev`, where the response cache replays the 6 documents already paid for. | about a third of a `dev` run |
| **Reading bench** ([`evals/datasets/corpus/`](evals/datasets/corpus/README.md)) | Reads files in every supported format, with no model, and flags any change in the extracted text. | free, offline |

Runs are compared with confidence intervals (`quiztonic quality compare`), a response cache replays model calls already paid for, and every conclusion lives in a dated report in [`evals/results/`](evals/results/README.md).

**Current `dev` reference** (2026-12-07, three runs of 16 documents; one generation-rule change behind the current defaults):

| Metric | Value |
|---|---|
| Questions delivered | 544 / 545 |
| Cost per delivered question | about $0.002 |
| Slowest quiz of a run | 81 s on average (target: 90 s) |

### QuizTonic against a single LLM call

The fair test: each plain model gets the whole document in one call, with **the product's own rules** (assembled from the same rule files as QuizTonic's prompts) plus a final self-review on the verifier's criteria. 16 documents, 182 questions requested, one run per system, 2026-12-08 ([PLAIN_LLM.md](evals/results/bench-v1/PLAIN_LLM.md)).

What the pipeline adds, even against Claude Opus 5.5 given the same rules:

- 🛡️ **Every question is usable: 182 out of 182.** The best plain model delivers 165 that pass the product's checks, Opus 160, and Haiku (QuizTonic's own generator, called once) 117. The rest have quotes that are not in the document, hard questions that rest on one passage, or never arrive: on long documents a single 20-question answer runs out of room, and the whole quiz is lost.
- 🗺️ **The whole document is covered: 94 %**, against 86 % for Opus and 76 to 80 % for the others. Each question gets its own part of the document; a single call lingers on some parts and skips others.
- 🎯 **Fewer giveaways:** the right answer is the longest option in 33 % of QuizTonic's questions, against 41 to 47 % for the plain models.
- ⚡ **Faster and within the 2-minute limit:** 43 s per quiz on average (59 s for the slowest 5 %), against 63 to 110 s alone, and up to 215 s for Opus.
- 💸 **12 times cheaper than Opus**: $0.0023 per question against $0.028.

| | QuizTonic | Opus 5.5 alone | Haiku 5.5 alone | GPT-6 Luna alone | Gemini 3.8 Flash alone |
|---|---|---|---|---|---|
| Questions that pass the product's checks | **182 / 182** | 160 | 117 | 165 | 157 |
| Document coverage | **94 %** | 86 % | 77 % | 80 % | 76 % |
| Right answer = longest option | **33 %** | 41 % | 44 % | 47 % | 41 % |
| Quotes found verbatim | **100 %** | 100 % | 99 % | 97.5 % | 94 % |
| Correct key (judge, 20 questions, ±15 pts) | 95 %¹ | 100 % | 95 % | 100 % | 95 % |
| Guessable from the options alone | 84 % | **75 %** | 84 % | 84 % | 76 % |
| Mean / slowest time per quiz | **43 s / 59 s** | 105 s / 215 s | 99 s / 140 s | 63 s / 93 s | 110 s / 181 s |
| Cost per delivered question | $0.0023 | $0.028 | $0.0013 | $0.0005 | $0.0060 |

Bold: the best value, when the gap is larger than the noise of one run (about ±6 points). QuizTonic: run of 2026-12-07 with the default settings. ¹ From the 2026-12-04 run, not re-judged.

What it does not show, measured too:
- **Correct answers:** with the full rules every model writes correct, well-cited questions; the judge on 20 questions sees no gap, so a gain from verification on correctness is **not proven**.
- **Plausible wrong answers:** a model that sees only the options guesses 84 % of QuizTonic's questions, against 75 % for Opus's. A gap a little beyond the noise of one test, and it does not come from the generator's size: inside the pipeline, Mistral Large 4 and DeepSeek V4 Pro leave guessability exactly where Haiku is (79 % on the screening documents, [GENERATOR_SCREEN.md](evals/results/bench-v1/GENERATOR_SCREEN.md)).

**Known weaknesses**, measured:

- **Hard questions** cite two distinct passages, as required, but only about 8 % need genuine multi-step reasoning.
- **Quotes do not fully prove the answer** in about 10 % of hard questions, down from 30 % with the current generation rule; the target is 3 %.
- **Questions are guessable**: about 8 in 10 can be answered from the options alone, mostly because on real-world documents the right answer is the only plausible one. Neither a bigger generator nor a prompt rule against it lowered that share (screened on 2026-12-08, 4 times the cost for no gain), so Haiku stays the generator.

Current figures and pending decisions: [docs/status.md](docs/status.md).

## 🚀 Quick start

**Not a developer?** The [tester guide](docs/tester-guide.md) walks you through it step by step, and explains how to send feedback without sharing your documents.

You need [uv](https://docs.astral.sh/uv/) (it installs Python 3.14 itself) or Docker, and an [OpenRouter](https://openrouter.ai/keys) key **with a credit limit**: every quiz is paid with it.

```bash
git clone https://github.com/Bptmn/quiztonic.git && cd quiztonic
./start.sh                   # asks for the OpenRouter key once, opens http://127.0.0.1:8000/demo
```

`./start.sh` (or `make demo`) offers to install uv if it is missing, asks for your OpenRouter key the first time and saves it in `.env`, checks it with OpenRouter (free), installs the dependencies, then starts the server with a client key that lives as long as it and opens the web app with that key already in it. No Node is needed: the app comes prebuilt. Pick a file (or paste text, or give a web address), choose the number of questions and the level, and make the quiz; it comes one card at a time, each answer with the quote that proves it. `./start.sh --review` adds a review mode to judge each question; reviews stay on your machine, in `.reviews/`, and with LangSmith tracing on only their figures (agreement, defect counts) are copied to the quiz trace. `--dev` reloads the server on every code change. That `.env` holds the key and nothing else: every other setting has a default, and the few you may want to change go in an optional `quiztonic.toml` ([configuration](docs/configuration.md#settings-file)).

With Docker, or to call the API directly:

```bash
docker compose run --rm api quiztonic hash-key   # prints a client key once, and its SHA-256
# put only the hash in .env: QUIZTONIC_API_KEY_HASHES=<hash>
docker compose up -d --build
curl -X POST http://localhost:8000/v1/quizzes/from-file \
  -H "Authorization: Bearer $KEY" \
  -F "file=@course.pdf;type=application/pdf" \
  -F 'options={"count": 5}'
```

On a server of your own, set `QUIZTONIC_APP_PASSWORD` instead (15 characters or more): the web app then opens with a sign-in screen and keeps the browser signed in for 30 days ([operations](docs/operations.md#a-password-for-the-web-app)).

The interactive API contract is served at `/docs`. A quiz takes tens of seconds and costs about $0.02 for 10 questions, plus about $0.0015 per page read by OCR.

## 🔒 Security

- **No document stored**: the quiz memory keeps each delivered quiz (with its quotes) and your scores in a local file, per client key, for 90 days by default; never the document, never a client key in clear (only SHA-256 hashes, in the environment).
- **Models asked to keep nothing**: every call goes through OpenRouter with `data_collection: deny`; `QUIZTONIC_OPENROUTER_ZDR=true` restricts to zero-retention providers. LangSmith tracing is off by default; when on, traces keep steps, models, verdicts, tokens and costs, and every text that may come from the document is replaced by its length (`QUIZTONIC_TRACE_CONTENT=masked`; `full` sends it whole, for debugging on your own documents).
- **Hostile files**: archive checks before any office or book parser, caps on pages, characters, XML nodes and HTML tags, DRM refused.
- **Web pages**: public addresses only (SSRF guard on every redirect), HTML only, 5 MB and 10 s at most, no cookies.
- **Document text is untrusted**: delimited as data in the prompts; logs never contain document content or keys, and tests check it.
- **Secrets out of the repository**: gitleaks in pre-commit and CI; spend capped by your OpenRouter key's credit limit.

Report a vulnerability privately: [SECURITY.md](SECURITY.md).

## 📚 Documentation

Start with the guide; the other pages are exhaustive on purpose, for the AI agents that work on the project.

| Doc | Contents |
|---|---|
| [`docs/README.md`](docs/README.md) | The guide: each part explained, with its choices |
| [`docs/index.md`](docs/index.md) | The agents' map: every page and the code's layout |
| [`docs/status.md`](docs/status.md) | Where the project stands: defaults, references, pending decisions |
| [`docs/decisions.md`](docs/decisions.md) | Each lasting choice and its reason |
| [`docs/tester-guide.md`](docs/tester-guide.md) | Trying QuizTonic as a non-developer |
| [`evals/results/`](evals/results/README.md) | Every measurement and its conclusion |
| [`CONTRIBUTING.md`](CONTRIBUTING.md) · [`AGENTS.md`](AGENTS.md) | Contributing, with or without a coding agent |

## 📝 License

Code: [MIT](LICENSE). Benchmark and corpus documents keep their own licences (CC0, CC BY, CC BY-SA for some data files, Licence Ouverte, public domain), with attribution in each dataset's `LICENSE.md`.

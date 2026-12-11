<div align="center">

# QuizTonic

[![CI](https://github.com/Bptmn/quiztonic/actions/workflows/ci.yml/badge.svg)](https://github.com/Bptmn/quiztonic/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
![Python 3.14](https://img.shields.io/badge/python-3.14-blue.svg)

**Verified multiple-choice quizzes from your documents, each answer backed by a quote.**

A FastAPI + LangGraph service that turns a PDF, an office file, a book, subtitles, an image or a web page into a quiz whose every answer is quoted from the document and re-checked by a second model, for about two cents per ten questions.

Try it without installing anything: the [live demo](https://demo.quiztonic.bvelabs.dev) holds ready-made quizzes to take, with nothing to sign up for.

**[Live demo →](https://demo.quiztonic.bvelabs.dev)** · [Website](https://quiztonic.bvelabs.dev) · [Guide →](docs/README.md) · [Features](#-features) · [How it works](#-how-it-works) · [Architecture](#-architecture) · [Quality](#-how-quality-is-measured) · [Quick start](#-quick-start) · [Security](#-security) · [Documentation](#-documentation) · [How this was built](#-how-this-was-built) · [Author](#-author)

</div>

![The web app on a real quiz: a document and its options, the quiz being made, a card answered right with the quote that proves it, one answered wrong, the score, My quizzes and the dark theme](site/demo.gif)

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

![The life of a quiz: read the document, index its passages, plan one zone per question, solve each question in parallel (write, precheck in code, verify with a model of another family, blind check, accept or rewrite), replace the failed ones, assemble the quiz and its report](docs/images/life-of-a-quiz.svg)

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

- **`api`**: FastAPI routes, client keys hashed with SHA-256, rate and size limits, RFC 9457 errors, and the `/app` web app (React, shipped prebuilt) with a review mode that keeps reviews on your machine.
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

Quality is measured, not asserted, and the unflattering results are published too.

- **Quality bench**: 33 frozen documents (mostly French, 2 to 86 pages), split into `dev` for tuning and `test` for milestones. About $0.45 a `dev` run ([details](evals/datasets/bench-v1/README.md), [costs](docs/quality-bench.md#splits-and-tiers)).
- **Screening subset**: 6 `dev` documents, a cheap first filter for model swaps and big prompt changes.
- **Reading bench**: every supported format read with no model, free, to catch any change in the extracted text ([corpus](evals/datasets/corpus/README.md)).

Runs are compared with confidence intervals, and every conclusion has a dated report in [`evals/results/`](evals/results/README.md). **The evaluation in two minutes: [EVALUATION.md](EVALUATION.md).**

### QuizTonic against a single LLM call

Each plain model gets the whole document in one call, with the product's own rules. Same 16 documents, 182 questions ([full report](evals/results/bench-v1/PLAIN_LLM.md)).

*Source: one run of QuizTonic's current default settings (2026-12-07) and one call per document for each plain model (2026-12-08). Other runs give other timings: [why](EVALUATION.md#why-you-may-see-other-numbers).*

| | QuizTonic | Opus 5.5 | Haiku 5.5 | GPT-6 Luna | Gemini 3.8 Flash |
|---|---|---|---|---|---|
| Usable questions | **182 / 182** | 160 | 117 | 165 | 157 |
| Document coverage | **94 %** | 86 % | 77 % | 80 % | 76 % |
| Right answer = longest option | **33 %** | 41 % | 44 % | 47 % | 41 % |
| Time per quiz, mean / 95th percentile | **43 s / 59 s** | 105 s / 215 s | 99 s / 140 s | 63 s / 93 s | 110 s / 181 s |
| Cost per question | $0.0023 | $0.028 | $0.0013 | $0.0005 | $0.0060 |

What the pipeline adds:

- 🛡️ **No lost questions**: a single call invents quotes, or runs out of room on long documents and loses the whole quiz.
- 🗺️ **Better coverage**: each question gets its own part of the document.
- 💸 **12× cheaper than Opus**, and always within the 2-minute limit.

What it does not prove:

- **Correctness**: with the same rules, every model writes correct answers; a judge sees no gap on 20 questions.
- **Plausible wrong options**: about 8 in 10 questions can be guessed from the options alone (75 % for Opus). A bigger generator did not help ([screening](evals/results/bench-v1/GENERATOR_SCREEN.md)).
- **Hard questions**: only about 8 % need real multi-step reasoning, and 10 % have quotes that do not fully prove the answer (target 3 %).

Current figures and pending decisions: [docs/status.md](docs/status.md).

## 🚀 Quick start

You need an [OpenRouter key](https://openrouter.ai/keys) **with a credit limit**: it pays for every quiz (about $0.02 for 10 questions). Not a developer? Follow the [install guide](docs/deployment.md#on-your-computer); for a server of your own, its [server part](docs/deployment.md#on-a-server).

```bash
git clone https://github.com/Bptmn/quiztonic.git && cd quiztonic
./start.sh
```

`./start.sh`:

1. installs [uv](https://docs.astral.sh/uv/) if needed (uv installs Python 3.14 itself);
2. asks for your OpenRouter key once and saves it in `.env`, the only thing it holds (other settings have defaults; change them in an optional `quiztonic.toml`, see [configuration](docs/configuration.md#settings-file));
3. starts the server and opens the web app at `http://127.0.0.1:8000/app`, ready to use.

Options: `--review` to judge each question (reviews stay on your machine), `--dev` to reload on code changes.

**With Docker or the API**: create a client key, start the container, then call `/v1/quizzes/…`. Step-by-step guide: [docs/operations.md](docs/operations.md#1-starting). The interactive API contract is served at `/docs`.

**On a server of your own**: set `QUIZTONIC_APP_PASSWORD` (15 characters or more) and the web app opens with a sign-in screen, then keeps the browser signed in for 30 days ([operations](docs/operations.md#a-password-for-the-web-app)).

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
| [`docs/deployment.md`](docs/deployment.md) | Installing QuizTonic: on your computer as a non-developer, or on a server |
| [`EVALUATION.md`](EVALUATION.md) | How quality is measured and what it shows, in two minutes |
| [`evals/results/`](evals/results/README.md) | Every measurement and its conclusion |
| [`CONTRIBUTING.md`](CONTRIBUTING.md) · [`AGENTS.md`](AGENTS.md) | Contributing, with or without a coding agent |

## 🤖 How this was built

QuizTonic went from first commit to public demo in about two weeks, built by one engineer with [Claude Code](https://claude.com/claude-code) working as a team of coding agents. Most commits are co-authored by Claude, and each task ran on its own `claude/…` branch; that is why `AGENTS.md`, `CLAUDE.md` and `.claude/` sit at the root.

The speed comes from the agents; the trust comes from the rules around them:

- **Written rules**: every agent reads [`AGENTS.md`](AGENTS.md), the architecture, the commands and the mistakes not to repeat.
- **CI on every change**: lint, `mypy --strict`, tests, gitleaks and a Docker build before anything merges.
- **About 2,000 offline tests** with scripted models, so they run in seconds and cost nothing.
- **A frozen benchmark**: quality changes are measured on fixed documents, never judged by eye.

Baptiste designed the architecture and the evaluation, reviewed the work and made every decision, each recorded with its reason in [`docs/decisions.md`](docs/decisions.md).

## 📝 License

Code: [MIT](LICENSE). Benchmark and corpus documents keep their own licences (CC0, CC BY, CC BY-SA for some data files, Licence Ouverte, public domain), with attribution in each dataset's `LICENSE.md`.

## 👋 Author

**Baptiste Veyrard**, freelance AI engineer: LLM agents and workflows, from the first prototype to production.

Available for freelance LLM and automation projects: [contact me on LinkedIn](https://www.linkedin.com/in/baptiste-veyrard-6315a5a0/) · [GitHub](https://github.com/Bptmn)

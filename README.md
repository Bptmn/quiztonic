# QuizTonic

[![CI](https://github.com/Bptmn/quiztonic/actions/workflows/ci.yml/badge.svg)](https://github.com/Bptmn/quiztonic/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
![Python 3.14](https://img.shields.io/badge/python-3.14-blue.svg)

**Verified multiple-choice quizzes from your documents.** QuizTonic is a FastAPI + LangGraph service that turns a PDF, a Word or PowerPoint file, an EPUB, subtitles, an image, Markdown or a web page into a multiple-choice quiz where:

- **every question cites the passage that proves its answer**, quoted word for word and located by page, slide, chapter or timestamp;
- **a second model, from another vendor family, re-checks every answer** before delivery, and a third one, blind to the answer key, checks the options the verifier could not settle;
- **every response reports what it cost**, in real provider dollars per task, along with document coverage and any warnings.

Quality is not asserted, it is measured: a frozen benchmark of 33 documents, a reading benchmark across formats, and a comparison with a single well-prompted LLM call, published with its unflattering parts.

> Documentation is in French (product spec, design, measurement reports). Code, comments, tests and commit messages are in English. [Version française du README](README.fr.md).

## How it works

```mermaid
flowchart LR
    A[Document<br/>PDF · DOCX · PPTX · ODT · EPUB<br/>SRT/VTT · image · Markdown · URL] --> B[Ingestion<br/>text layer, OCR for scans,<br/>sections, passages]
    B --> C[Passage index<br/>embeddings, per request]
    C --> D[Planner<br/>N equal zones<br/>for N questions]
    D --> E1[solve slot 1]
    D --> E2[solve slot …]
    D --> E3[solve slot N]
    subgraph slot [one LangGraph subgraph per question]
        direction TB
        G[Generate<br/>with quotes] --> P[Deterministic prechecks<br/>quotes exist, options, format]
        P --> V[Verify<br/>model from another family]
        V --> X[Blind check<br/>of undecided options]
        X --> Y{accept?<br/>not a duplicate}
        Y -- no --> G
    end
    E1 & E2 & E3 --> R[Replan<br/>replace failed slots]
    R --> Q[Quiz + generation report<br/>cost per task, coverage, warnings]
```

- **Coverage by construction.** The planner splits the document into as many zones as questions, so the quiz covers the whole document and does not dwell on the first pages.
- **Citations resolve to offsets.** Passages keep absolute offsets in the extracted text; a quote that does not exist in the document is rejected by a deterministic check, before verification is paid for.
- **Independent second opinion.** Generation and verification must come from different model families (the server refuses to start otherwise), routed through OpenRouter.
- **Graceful limits.** A 120 s deadline yields a partial quiz with the questions already accepted; errors are RFC 9457 problems with stable codes.
- **Observed.** One LangSmith trace per quiz when tracing is on; structured logs that never contain document text or keys (tests check it).

Architecture details: [DESIGN.md](DESIGN.md) (French), §3 for the request flow and §22 for the design decisions with their rejected alternatives.

## How quality is measured

| Bench | What it measures | Cost |
|---|---|---|
| **Quality bench** ([`evals/datasets/bench-v1/`](evals/datasets/bench-v1/README.md)) | Generates quizzes on 33 frozen documents (75 % French, 2 to 86 pages, courses, theses, public reports, invented-fact fiction), with a `dev` split for tuning and a `test` split read at most 3 times per version. Files are pinned by SHA-256: changing one fails the tests. | ≈ $0.08 (smoke) to $0.55 (dev) per run |
| **Reading bench** ([`evals/datasets/corpus/`](evals/datasets/corpus/README.md)) | Reads files in every supported format, with no model, and flags any change in the extracted text. | free, offline |

Runs are compared with confidence intervals (`quiztonic quality compare`), a response cache replays already-paid model calls, and every conclusion lives in a dated report: [`evals/results/`](evals/results/README.md).

### Results, honestly

Current `dev` reference (2026-12-07, default configuration, three runs of 16 documents each):

| Metric | Value |
|---|---|
| Questions delivered | 544 / 545 |
| Cost per delivered question | ≈ $0.002 (≈ $0.02 for a 10-question quiz) |
| Slowest quiz of a run | 81 s on average over the three runs (95, 79, 69 s; target: 90 s) |

Against **a single LLM call** given the whole document and the same rules ([PLAIN_LLM.md](evals/results/bench-v1/PLAIN_LLM.md), 2026-12-04):

| | QuizTonic | Claude Haiku 5.5 alone | GPT-6 Luna alone | Gemini 3.8 Flash alone |
|---|---|---|---|---|
| Correct key (judge, 20 questions, ±15 pts) | 95 % | 100 % | 100 % | 95 % |
| Quotes found verbatim | 100 % | 99.6 % | 99.0 % | 93.8 % |
| Document coverage | **88 %** | 74 % | 84 % | 72 % |
| Correct answer in first position (chance: 25 %) | 14 % | 39 % | 87 % | 24 % |
| Cost per question | $0.0025 | $0.0007 | $0.0003 | $0.0048 |

What this says: on this benchmark, a good small model with good instructions already writes correct, well-cited questions, for 3 to 8 times less. QuizTonic's measured edge is coverage, guaranteed quotes, no position bias, and resilience to a weaker model. Whether verification makes answers more correct is **not yet proven** at this sample size.

Known weaknesses, measured and documented:

- **Hard questions** cite two distinct passages, as required, but only about 8 % need genuine multi-step reasoning ([DIFFICULTY_LEVELS.md](docs/research/DIFFICULTY_LEVELS.md)).
- **Citations do not fully prove the answer** in 16 % of hard and 7 % of medium questions ([CITATION_SUPPORT.md](docs/research/CITATION_SUPPORT.md)); two fixes were tried and left off because they failed a pre-registered decision rule.
- **Easy questions are guessable**: about 8 in 10 can be answered from the options alone ([QUALITY_PHASE.md](docs/research/QUALITY_PHASE.md)).

Current numbers and pending decisions: [docs/STATUS.md](docs/STATUS.md).

## Quickstart

**Trying QuizTonic for the first time, not a developer?** Follow the step-by-step tester guide: [English](docs/TESTER.en.md) · [français](docs/TESTER.md). It also explains how to send feedback without sharing your documents.

Requirements: [uv](https://docs.astral.sh/uv/) (it installs Python 3.14 itself) or Docker, and an [OpenRouter](https://openrouter.ai/keys) key **with a credit limit**: every quiz is paid with it. No other key is needed.

```bash
git clone https://github.com/Bptmn/quiztonic.git && cd quiztonic
cp .env.example .env         # then set OPENROUTER_API_KEY, nothing else
make demo                    # throwaway client key, opens http://127.0.0.1:8000/demo
```

`make demo` generates a client key that only lives as long as the server, opens the test page and streams readable logs. Paste the key, pick a file (or paste text, or give a web page address), choose the number of questions and the difficulty, and generate. The page's review mode lets you judge each question; reviews stay on your machine, in `.reviews/`; with LangSmith tracing on, only their figures (agreement, defect counts) are copied to the quiz trace.

With Docker, or to call the API directly:

```bash
docker compose run --rm api quiztonic hash-key   # prints a client key once, and its SHA-256
# put only the hash in .env: QUIZTONIC_API_KEY_HASHES=<hash>
docker compose up -d --build
curl http://localhost:8000/v1/ready

curl -X POST http://localhost:8000/v1/quizzes/from-file \
  -H "Authorization: Bearer $KEY" \
  -F "file=@course.pdf;type=application/pdf" \
  -F 'options={"count": 5}'
```

The interactive API contract is served at `/docs`. A quiz takes tens of seconds and costs about $0.02 for 10 questions, plus about $0.0015 per page read by OCR.

## Where your documents go

QuizTonic stores nothing: no document, no quiz, no key in clear. Document content does go to third parties:

- **OpenRouter** and the providers of the configured models, with the `data_collection: deny` policy by default (providers that retain or train on data are excluded); `QUIZTONIC_OPENROUTER_ZDR=true` restricts to zero-retention providers;
- **LangSmith**, only when `LANGSMITH_TRACING=true` (off in `.env.example`): by default the traces keep steps, models, verdicts, codes, tokens and costs, and every text that may come from the document becomes its length (`QUIZTONIC_TRACE_CONTENT=masked`); `full` sends prompts and model answers whole, for debugging on your own documents;
- **the website** of a page you ask it to read, fetched once by the server, without cookies.

## Development

```bash
make install                 # dependencies + pre-commit hooks (ruff, gitleaks)
make lint typecheck test     # ruff, shellcheck, mypy --strict, ~2,000 offline tests
```

Tests never call the network: scripted models, deterministic fake embeddings, mocked HTTP. CI runs the same checks plus gitleaks over the pull request's history and a Docker build-and-healthcheck. Measurement commands that spend real credits (`make quality-*`) are listed in [CLAUDE.md](CLAUDE.md) with their cost. See [CONTRIBUTING.md](CONTRIBUTING.md) before opening a pull request, and [SECURITY.md](SECURITY.md) to report a vulnerability.

This project is developed with [Claude Code](https://claude.com/claude-code) as a pair programmer: [CLAUDE.md](CLAUDE.md) holds the working rules the agent follows (cost estimates before paid runs, frozen benchmark, recurring mistakes), and commits carry a `Co-Authored-By` line.

## Documentation (French)

| Document | Content |
|---|---|
| [docs/README.md](docs/README.md) | Index of all documents |
| [PRD.md](PRD.md) | Product requirements and decisions |
| [DESIGN.md](DESIGN.md) | Architecture and design choices |
| [docs/STATUS.md](docs/STATUS.md) | Where the project stands |
| [docs/BENCHMARK.md](docs/BENCHMARK.md) | The quality bench, explained |
| [docs/EXPLOITATION.md](docs/EXPLOITATION.md) | Running the service: keys, spend cap, traces, logs, limits |

## License

Code: [MIT](LICENSE). Benchmark and corpus documents keep their own licences (CC0, CC BY, CC BY-SA for some data files, Licence Ouverte, public domain), with attribution in each dataset's `LICENSE.md`.

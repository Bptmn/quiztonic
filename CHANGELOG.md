# Changelog

Releases of the QuizTonic app, newest first. The version follows [Semantic Versioning](https://semver.org/); the public API contract is the OpenAPI document served at `/docs`. The design history before 1.0.0 is in [docs/history.md](docs/history.md), the benchmark's own versions in its [changelog](evals/datasets/bench-v1/CHANGELOG.md).

## 1.0.0 — 2026-12-11

The first release of the app: QuizTonic turns a document into a multiple-choice quiz whose every answer is quoted from the document and re-checked by a second model.

- **Formats:** PDF (pages without text read by OCR), Word, PowerPoint, OpenDocument text and presentations, EPUB, SRT and WebVTT subtitles, PNG, JPEG and WebP images, Markdown, plain text and public web pages, in French and English.
- **Verification:** each quote must exist word for word in the document; a model from another vendor family re-checks every answer, and a third one, blind to the answer key, checks the options left undecided. Three difficulty levels; the questions are spread over the whole document.
- **Report:** each quiz comes with its cost per task, its coverage and its warnings; a deadline yields a partial quiz rather than nothing.
- **Web app** at `/app`: make a quiz, take it, see the quote behind each answer, and find past quizzes in "My quizzes" (kept in one local SQLite file, never the document). `make start` opens it ready to use.
- **API:** REST routes with hashed client keys, size and rate limits and RFC 9457 errors, in one Docker image.
- **Live demo:** [demo.quiztonic.bvelabs.dev](https://demo.quiztonic.bvelabs.dev), ready-made quizzes to take, read-only.
- **Evaluation:** a frozen benchmark of 33 documents and a comparison with plain models given the same rules, summarized in [EVALUATION.md](EVALUATION.md).

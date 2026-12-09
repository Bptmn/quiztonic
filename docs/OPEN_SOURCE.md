# Making QuizTonic public and getting it tried

> **Status as of 2026-12-07:** decisions taken by the maintainer on 2026-12-07; the publication PR is ready (English home page, `SECURITY.md`, `CONTRIBUTING.md`, issue forms, tester guide), and a PR merges `feat/mvp` into `main`. Left to the maintainer: merge, change the default branch, make the repository public and turn on the GitHub settings (section 6). No hosted instance: testers run QuizTonic on their own machine.

Two goals: (1) make the `Bptmn/quiztonic` repository public as an open-source project; (2) have a few people close to the maintainer try QuizTonic. "Not perfect" is enough: this document separates what blocks from what is a plus.

## In short

**What was checked.**

- **The history can be published as it is.** gitleaks scanned the whole history, all branches included (about 310 commits): no leak. The 23 alerts from the default rules are question fingerprints in the measurement reports, already exempted. No personal email address (only GitHub's `noreply` address), no `/Users/…` path. The `.reviews/` folder, which holds the maintainer's personal documents, was never committed, nor was `launch.json`. The 50 pull requests contain no key and no personal data.
- **The licences are in order.** Code under MIT. No GPL or AGPL dependency. Each quality-bench document has its licence and attribution, and the downloaded files are backed up in a GitHub release.
- **The first impression is fixed by the publication PR:** English home page with a diagram, measurements and weak points, badges, `SECURITY.md`, `CONTRIBUTING.md`, issue and PR forms.
- **Trials need no server.** A tester clones the repository, puts **their own** OpenRouter key in `.env` and runs `make demo` (or Docker). Checked in a fresh clone on 2026-12-07: no other key is needed, review mode works, and a 3-question quiz cost $0.005 (less than €0.01) in 20 s.
- **Tester feedback does not contain their documents.** `uv run quiztonic reviews summary --share` prints figures only (agreement with the answers, perceived difficulty, defects ticked, cost, file types), to paste into the "Test feedback" form.

**Decisions taken by the maintainer (2026-12-07).**

1. **Publish this repository as it is**, history kept (section 1).
2. **`main` becomes the default branch.** The `feat/mvp` → `main` PR merges without conflict and without rewriting history: the resulting tree is identical to `feat/mvp` (section 4).
3. **GitHub settings turned on right after publication**, by the maintainer (exact list, section 6); the maintainer changes the visibility.
4. **No hosted instance.** Testers use their own OpenRouter key. Rate limiting, per-key quota and deployment move to "later, if an instance opens" (section 5).
5. **LangSmith in the EU region.** Trace masking and collecting tester feedback in LangSmith belong to another session; testers keep `LANGSMITH_TRACING=false`, the value in `.env.example`.

## 1. Secrets, personal data and history

| Check | Result |
|---|---|
| gitleaks 8.30.0, repository configuration, `--log-opts=--all` | 0 leaks (308 non-merge commits, 47 MB of diffs) |
| gitleaks, default rules only | 23 `generic-api-key` alerts, all 16-hex-character fingerprints in `evals/benchmark/*.json` and `evals/results/bench-v1/components/*.json`: the exception in `.gitleaks.toml` is justified |
| Authors and committers | `184835227+Bptmn@users.noreply.github.com`, `noreply@github.com`, Dependabot: no personal address |
| Email addresses in the content | `noreply@anthropic.com` (`Co-Authored-By` lines), `info@creativecommons.org` (licence texts), examples (`user@exemple.org`) and a public ANSSI address in a bench document |
| Local paths (`/Users/…`, `~/…`) | none |
| Name | The maintainer's full name in `LICENSE` and `pyproject.toml` (normal for a copyright line); the maintainer's first name in `CLAUDE.md` and working documents |
| `.reviews/`, `.env`, `.claude/launch.json`, `.cache/` | never committed |
| Files removed from the history | old `mini`, `fiction` and `long` suites (copies in bench-v1), old modules, `HUMAN_SPOTCHECK.md` and `labels-human-spotcheck.json` (5 labels of bench questions, nothing personal) |
| Pull requests and issues (50 PRs, 0 issues) | no key, no personal address, no local path |

**The `.claude/` folder.**

| File | Committed? | What to do |
|---|---|---|
| `.claude/settings.json` | yes | Keep. It forbids Claude's tools from reading or editing `.env`, which shows a good practice. |
| `.claude/skills/benchmark/SKILL.md` | yes | Keep. It is the quality-bench procedure, useful to any contributor working with Claude Code. |
| `.claude/launch.json` | no (excluded by `.git/info/exclude`, specific to the maintainer's machine) | Keep locally. **Done:** added to `.gitignore`, with `.claude/settings.local.json` and `.claude/worktrees/`, so a fresh clone cannot commit it by mistake. It holds the fingerprint of a demo key, not the key itself. |

`CLAUDE.md` can stay public. It shows a way of working with an agent: rules, announced costs, recurring mistakes. For an AI engineering project, that is rather an asset. The English README says so in one line.

**Publish as it is, or create a fresh repository?** Recommendation: **publish as it is.**

- *For publishing as it is:* the history is clean. The 380 commits and the 50 pull requests, with their descriptions, show a measured project that evolves, exactly what the project wants to show. The `bench-v1` release (41 MB of bench documents) stays in place. Nothing needs rewriting.
- *For a fresh repository:* only a tidier showcase (a single commit). But the pull requests would be lost, the release would have to be copied, and the work that gives the project its value would be hidden.
- *What will become visible:* the French PR descriptions, the `Co-Authored-By: Claude` lines, the working branches (to clean up, section 6), the measurement reports with their dollar costs. None of this is a problem.

## 2. Licences

- **Code:** MIT (`LICENSE`, `pyproject.toml`), copyright the maintainer 2026. Nothing to change.
- **Dependencies** (locked environment, 102 packages, development tools included): MIT, BSD, Apache-2.0, ISC, PSF. Three packages are under MPL-2.0: `certifi`, `pathspec` (development tool) and part of `orjson`. This weak copyleft applies to the files themselves, and has no effect as long as they are not modified. `pypdfium2` bundles PDFium (BSD-3 and Apache-2.0). **No GPL or AGPL.** Dependabot already reminds to check the licence of any new package.
- **Docker image:** the `python:3.14-slim` base contains Debian packages, some under GPL. That is normal for an image, and concerns the repository only if the image is published (GHCR, for example). The licence notices then stay in the image.
- **Quality-bench data:** [`evals/datasets/bench-v1/LICENSE.md`](../evals/datasets/bench-v1/LICENSE.md) gives, for each document, the author, title, source, licence and modifications (CC0, public domain, CC BY, Licence Ouverte 1.0 and 2.0, CC BY-SA for a few data files). The manifest repeats each licence. The reading-bench corpus ([`evals/datasets/corpus/LICENSE.md`](../evals/datasets/corpus/LICENSE.md)), the PDF fixtures and the research fixtures have their own `LICENSE.md`. All these licences allow redistribution.
- **`bench-v1` release:** the 41 MB archive, which holds the PDFs from HAL, DUMAS, Zenodo, data.gouv.fr, etc., will become public with the repository. Its `LICENSE.md` is at the top of the archive, which is enough to redistribute it. A small fix, to make on GitHub: the release description still cites `make bench-fetch`, the old name, instead of `make quality-fetch`.
- **Reading-bench corpus:** its files are downloaded from their original addresses, with a fingerprint check, and no backup copy. The day a site removes a file, that file will be missing. A "corpus" release modelled on `bench-v1` would settle this. It is a plus.

## 3. First impression

A recruiter spends less than a minute on the home page. Before the publication PR, they found an 18 KB French README that started with the quick start.

| Point | Finding | Proposal, and what is done |
|---|---|---|
| README | In French, no diagram or figures at the top | English home page: what it is, diagram, how quality is measured, an honest table of results (weak points included), start with `make demo`, links to the French documentation. **Done:** [`README.md`](../README.md); the French README becomes `README.fr.md` (dropped since), linked from the English page. |
| Documentation | In French (PRD, DESIGN, reports) | Keep it in French, and say so clearly in the English README. Translating DESIGN (280 KB) is not worth it. **Superseded:** the whole documentation was translated to English and split into topic pages (see [`index.md`](index.md)); PRD.md and DESIGN.md no longer exist. |
| Badges | None | **Done:** CI badge, MIT licence, Python 3.14. |
| `SECURITY.md` | Missing | Short file: report a vulnerability through GitHub's private reporting (section 4), not a public issue; supported versions: the default branch. **Done:** [`SECURITY.md`](../SECURITY.md). |
| `CONTRIBUTING.md` | Missing | Commands (`make install`, `make lint typecheck test`), languages (code in English, docs in French at the time; everything is in English since the migration), licence policy for dependencies and documents, no paid command without one's own key. **Done:** [`CONTRIBUTING.md`](../CONTRIBUTING.md). |
| Code of conduct | Missing | Optional, not done: a link to the Contributor Covenant 2.1 would be enough. |
| Issue and PR templates | Missing | A bug template (version, `request_id`, without the document), a request template, a PR template (boxes: lint, typecheck, tests, DESIGN updated). **Done**, plus a bilingual "Test feedback" form (`.github/ISSUE_TEMPLATE/`). |
| Repository description and topics | Empty | To set on GitHub (section 6). Description: *Verified multiple-choice quizzes from documents: cited passages, cross-family verification, measured on a frozen benchmark.* Topics: `llm`, `rag`, `langgraph`, `fastapi`, `quiz-generation`, `evaluation`, `benchmark`, `openrouter`, `langsmith`, `python`. |
| Default branch | `feat/mvp`; `main` frozen on 4 December, 119 commits behind | Decision 2: PR from `feat/mvp` to `main` as a merge commit, then `main` as default (section 4). |
| Branches | ~50 remote branches, almost all already merged | To do (section 6): delete the merged branches. Keep `claude/bench-v1-human-spotcheck`, not merged, or delete it knowingly. Turn on automatic deletion after merge. |
| `docs/superpowers/` | Generated work plans, already delivered | Keep them: the index marks them as archives. |

## 4. CI and GitHub settings

**CI today** (`.github/workflows/ci.yml`): lint, strict mypy, about 2,000 offline tests, gitleaks over the PR's whole history, build and start of the Docker image. Actions are pinned by commit hash, permissions are read-only, and Dependabot (actions, uv, Docker) waits one week before proposing a version. That is already at the level of a serious public project.

**What the publication PR changes:** CI triggers (`pull_request`, `push` on `main` and, during the transition, `feat/mvp`, plus `workflow_dispatch` to re-run by hand; PRs from a fork run without secrets, and the CI uses none); `.gitignore`; the files of section 3. Dependabot targets the default branch, whichever it is.

**`feat/mvp` → `main`.** `main` contains the history of `feat/mvp` up to 4 December, plus a *squash* merge commit that changes no file. A trial merge (`git merge-tree`) passes without conflict, and the resulting tree is exactly that of `feat/mvp`. A `feat/mvp` → `main` PR, merged with **"Create a merge commit"**, is therefore enough: no history rewrite, no force-push. Do not merge it as *squash* or *rebase*, which would recreate the gap. After the default branch changes, sessions will open their PRs against `main`, and `CLAUDE.md` and the agent memory will have to say so (`feat/mvp` can be deleted once the open PRs are rebased).

**GitHub settings to turn on right after going public** (decision 3; none is done; most are not available on a private repository with a free account; order and clicks in section 6):

| Setting | Effect |
|---|---|
| Rule on the default branch (*ruleset*) | PR required; `check`, `secrets` and `docker` checks green; branch up to date; force-push and deletion forbidden. The maintainer as *bypass*, for emergencies. |
| *Secret scanning* + *push protection* | GitHub blocks a `git push` that contains a known key (OpenRouter, LangSmith, etc.), on top of gitleaks. |
| Dependabot alerts + security updates | Version updates are already configured; this adds alerts for known vulnerabilities and their automatic fix. |
| CodeQL, default setup (Python and Actions) | Security analysis of the code on every PR, free on a public repository. |
| *Private vulnerability reporting* | Lets someone report a vulnerability privately; `SECURITY.md` points to it. |
| Actions: approval of external PR workflows | Require the maintainer's approval for every outside contributor, not only the first: a fork cannot run a modified workflow without the maintainer. |
| Actions: read-only default token | Already the case in the workflow; to set at repository level too. |
| Automatic deletion of merged branches | Stops them piling up again. |
| Wiki and Projects | Turn them off if unused. |
| Description, topics, social preview image | Section 3. |

**After going public:** under the project rules, Claude no longer pushes directly. Everything goes through a PR with green CI.

## 5. Trials by people close to the maintainer

**Decision 4: no hosted instance.** Each tester runs QuizTonic on their computer with their own OpenRouter key. Their documents pass through no server of the maintainer's, and each pays for their own quizzes (about €0.02, about $0.023, for 10 questions).

**The guide:** [`tester-guide.md`](tester-guide.md) (in English since the documentation moved to English; the French copies are removed), for a non-developer: create an OpenRouter key with a limit, install uv, clone, paste the key into `.env`, `make demo`; or Docker; make a quiz; review; send feedback; common problems.

**Checked in a fresh clone on 2026-12-07** (`git clone` of the publication branch into a temporary folder, OpenRouter key passed alone, with no other variable):

| Path | Result |
|---|---|
| Docker: `docker compose run --rm api quiztonic hash-key`, fingerprint pasted into `.env`, `docker compose up -d --build` | Image built, `/v1/ready` 200 (OpenRouter catalog validated), without key: 401, with the key: 422 on an empty request (free check), `/demo` served. Here, a fingerprint must be pasted into `.env` on top of the OpenRouter key. |
| `make demo` | Dependencies installed, throwaway client key created and accepted, server ready in 8 s, review mode active in the clone's `.reviews/`. A 3-question quiz on a short text: 3 delivered, $0.005 (less than €0.01), 20 s, no LangSmith trace. Review saved from the page. |
| `uv run quiztonic reviews summary --share` | Aggregates in Markdown, with no text, file name or path; the clone's `git status` stays clean (`.reviews/` and `.env` ignored). |

**Tester feedback, without their documents.** The review mode of `./start.sh --review` records judgements on the tester's machine. `quiztonic reviews summary --share` (new) prints the summary: number of quizzes, agreement with the announced answers, announced versus perceived difficulty, defects ticked, versions, models, file types, median cost and duration. It prints no stem, option, quote, file name or path; comments only with `--comments`. The tester pastes it into the public "Test feedback" form (bilingual, with a checkbox: "I pasted no document content"), or sends it directly to the maintainer. With Docker there is no review mode: the form is filled in by hand.

**Known limits of the trial:** the test page is in French; on Windows, WSL or Docker is needed; the Docker path requires copying a fingerprint into `.env`.

### Later, if an instance opens

None of this is to do while testers use their own key. If a shared instance opens one day ([Q-1](product.md), [N-25](product.md)), here is what is needed first.

| # | Requirement | Why | How | Who | Effort |
|---|---|---|---|---|---|
| H1 | **Rate and concurrency limit** ([F-23](product.md)) | Without it, a key can start as many quizzes as it wants: only the credit limit stops the spending. | Code: 10 requests per minute and 2 concurrent quizzes per key, 4 in total (product reference values); 429 with `Retry-After`; in-memory counters, single instance. | Claude (dedicated session) | ½ day |
| H2 | **Per-key quota** ([N-25](product.md), "low-quota demo keys") | Cap each tester, for example 30 quizzes a day, so a single one does not drain the budget. | Code: one daily counter per key, in memory (reset on restart, acceptable for a few testers); 429 `quota_exceeded`. Can go in the same PR as H1. | Claude | 2 h |
| H3 | **Egress firewall, or web pages turned off** ([ingestion.md](ingestion.md)) | The code checks are a first line of defence. On a shared server, the container sees the other services on the same Docker network. | To start, `QUIZTONIC_WEB__ENABLED=false`. Later, `DOCKER-USER` (iptables) rules on the container's subnet: refuse private ranges, loopback, link-local and 169.254.169.254, and allow only ports 80 and 443 outbound. | The maintainer (server), with instructions from Claude | 0 (off) or 1 h |
| H4 | **Dedicated OpenRouter key with a cap** | Keep the instance's spending apart from the measurements'. | New key on openrouter.ai, a limit of €10 (about $12) a month for example, monthly reset if the account offers it. | The maintainer | 5 min |
| H5 | **One client key per tester** | Be able to cut off one person and read their usage. | `uv run quiztonic hash-key` once per tester; the key is sent over a private channel; changing the list requires a restart. | The maintainer | 10 min |
| H6 | **HTTPS and proxy timeouts** | The key travels in the `Authorization` header. A quiz can last up to 120 s. | Traefik (Dokploy) with a Let's Encrypt certificate. **Caution:** if the domain goes through Cloudflare's proxy, it cuts at 100 s. Then a DNS-only subdomain is needed, or a deadline lowered to 90 s. | The maintainer | 30 min |
| H7 | **Review mode off** | It copies each uploaded document to the server's disk ([C-49](decisions.md)), acceptable on the maintainer's machine, not on a shared instance. | Do not set `QUIZTONIC_DEMO__REVIEW_DIR` (off by default; only `./start.sh --review` sets it). | The maintainer | 0 |
| H8 | **LangSmith traces** | A trace holds the prompts, hence excerpts of the testers' documents, kept 14 days, and the maintainer can read them. | `LANGSMITH_TRACING=false` on the instance. If the LangSmith session proposes collecting feedback, explicit consent in the page and the input masking planned by [F-31](product.md) will be needed. | LangSmith session | — |
| H9 | **Note to testers** | They must know where their documents go. | A few lines in the invitation message, or at the top of `/demo`: documents sent to OpenRouter then to the model providers (no retention or training, by policy); QuizTonic keeps the quizzes (with their quotes) and scores on the machine that runs it, never the documents; no confidential documents or other people's personal data; whom to write to to have something removed. | Claude (text), the maintainer (sending) | 30 min |
| H10 | **Container limits and logs** | On a shared server, a large document must not starve the neighbours. | 2 GB memory limit and 1 to 2 CPUs; Docker log rotation (`max-size`, `max-file`). | The maintainer | 15 min |

**Later, if the trial widens:** HTTP security headers set by the proxy (CSP, HSTS, `X-Content-Type-Options`), `uvicorn --proxy-headers` for the real client address in the logs, restricting OpenRouter to providers with zero retention (`QUIZTONIC_OPENROUTER_ZDR=true`, to test with the default models), a tester feedback page without a copy of the document.

#### Minimal deployment considered

```text
tester's browser ── HTTPS ──▶ Traefik (Let's Encrypt) ──▶ quiztonic:8000 container
                                                            │  Docker network of its own
                                                            │  2 GB, 1-2 CPU, no root rights
                                                            └─▶ egress: OpenRouter only at first
                                                                (web pages off)
```

- **Variables:** `OPENROUTER_API_KEY` (the dedicated key from H4); `QUIZTONIC_API_KEY_HASHES` (one fingerprint per tester); `QUIZTONIC_WEB__ENABLED=false`; `LANGSMITH_TRACING=false`; `QUIZTONIC_DEMO_ENABLED=true` (testers use `/demo`); `QUIZTONIC_LOG_FORMAT=json`.
- **Check after deployment:** `/v1/ready` answers 200; a request without a key gets 401; a submitted URL gets 422 `url_not_allowed`; a test quiz succeeds and its cost appears in the report.

| Option | Cost | For | Against |
|---|---|---|---|
| **The existing Dokploy server** (simplest) | €0 extra | Already in place, Traefik and certificates are managed, deployment from the GitHub repository | Shared host: the egress firewall (H3) and resource limits (H10) matter more |
| Small dedicated VPS (Hetzner, OVH, Scaleway…) | ~€5 (about $6) a month | Full isolation, firewall simple to set up | One more server to keep up to date |
| Managed service (Fly.io, Render, Railway, Cloud Run…) | €0 to €10 (up to about $12) a month | No server to manage | Maximum request duration to check for each (120 s; [Q-1](product.md)), and egress firewall often impossible: web pages to leave off |

## 6. Action list

### What the maintainer clicks, in order

| # | Where | What |
|---|---|---|
| 1 | Publication PR | Merge into `feat/mvp`, as usual. |
| 2 | `feat/mvp` → `main` PR | Merge with **"Create a merge commit"** (not *squash*, not *rebase*). |
| 3 | *Settings → General → Default branch* | Choose `main`. |
| 4 | Branches | Delete the remote branches already merged (~50). A Claude session can do it with the maintainer's agreement. `claude/bench-v1-human-spotcheck` is not merged: keep it or delete it knowingly. Keep `feat/mvp` while PRs target it. |
| 5 | Repository home page, *About* gear | Description: *Verified multiple-choice quizzes from documents: cited passages, cross-family verification, measured on a frozen benchmark.* Topics: `llm`, `rag`, `langgraph`, `fastapi`, `quiz-generation`, `evaluation`, `benchmark`, `openrouter`, `langsmith`, `python`. |
| 6 | *Settings → General* | *Features*: untick *Wiki* and *Projects*. *Pull Requests*: keep *Allow merge commits*; tick *Automatically delete head branches*. |
| 7 | *Issues → Labels → New label* | Create the `feedback` label, set by the "Test feedback" form (`bug` and `enhancement` already exist). |
| 8 | *Releases → bench-v1 → Edit* | Replace `make bench-fetch` with `make quality-fetch` in the description. |
| 9 | *Settings → General → Danger Zone → Change visibility* | **Public.** |
| 10 | *Settings → Rules → Rulesets → New branch ruleset* | Name `main`; *Enforcement*: *Active*; *Bypass list*: *Repository admin*; *Target*: *Include default branch*; tick *Restrict deletions*, *Block force pushes*, *Require a pull request before merging* (0 approvals required: the maintainer works alone), *Require status checks to pass* with `check`, `secrets` and `docker`, and *Require branches to be up to date*. |
| 11 | *Settings → Advanced Security* (or *Code security*) | Turn on *Private vulnerability reporting*, *Dependency graph*, *Dependabot alerts*, *Dependabot security updates*, *Secret Protection* with *Push protection*, and *CodeQL analysis* in *Default* setup (Python and GitHub Actions). |
| 12 | *Settings → Actions → General* | *Approval for running fork pull request workflows*: *Require approval for all external contributors*. *Workflow permissions*: *Read repository contents and packages permissions*, and leave PR creation by Actions unticked. |
| 13 | *Settings → Pages* | *Source*: *GitHub Actions*. Then *Actions → Pages → Run workflow* publishes the landing page (C-65) at <https://bptmn.github.io/quiztonic/>; put that address in the *About* gear's *Website* field. |
| 14 | A small test PR | Check that the rule does require the three checks. |
| 15 | Message to testers | Send them the link to the [tester guide](tester-guide.md). |

### Next (Claude sessions)

| Prio | Action | Who | Effort |
|---|---|---|---|
| 🟡 | Say in `CLAUDE.md` and the agent memory that PRs now target `main`; remove `feat/mvp` from the CI triggers once the branch is deleted | C, with the maintainer's agreement | 15 min |
| 🟡 | Read the first test feedback and draw fixes from it | C | — |
| 🟢 | Test page in English (French only today) | C | 2 h |
| 🟢 | Review mode and `reviews summary` in the Docker path (volume for `.reviews/`) | C | 1 h |
| 🟢 | Backup release for the reading-bench corpus | C | 1 h |
| 🟢 | Code of conduct, social preview image, `CITATION.cff` | C | 30 min |
| ⚪ | Hosted instance: section 5, "Later, if an instance opens" | — | — |

## Sources of this audit

- gitleaks run on 2026-12-07 with the pre-commit hook binary (v8.30.0), once with `.gitleaks.toml`, once with the default rules only, on `--all`.
- Search through all diffs of the history (`git log --all -p`): email addresses, local paths, names; list of every path ever committed.
- Licences read from the metadata of the installed packages (`uv sync --locked`).
- GitHub settings read with `gh api`, read-only. Branch protection answers "public repository or GitHub Pro required".
- Dokploy server: project list read read-only, changing nothing.
- Fresh clone of the publication branch, on 2026-12-07: Docker and `make demo` paths, one paid quiz ($0.005), review and `reviews summary --share` (section 5).

# Installing QuizTonic: on your computer or on a server

Two ways to run QuizTonic, both with **your own OpenRouter key**:

- **[On your computer](#on-your-computer)**, to try it: no developer skills needed, 10 minutes the first time. Your documents never go through a server of the project's author.
- **[On a server](#on-a-server)**, to reach it from anywhere at an address of your own, behind HTTPS and a password: Docker Compose behind a reverse proxy, about 30 minutes.

## On your computer

This part is for you if someone asked you to try QuizTonic and you are not necessarily a developer.

### What you need

- **A computer running macOS or Linux.** On Windows, use WSL (Linux inside Windows), or take the Docker path below.
- **An OpenRouter key**, with a little credit:
  1. create an account on [openrouter.ai](https://openrouter.ai) and add credit: **$5 is plenty**;
  2. create a key at [openrouter.ai/keys](https://openrouter.ai/keys) and **give it a limit**, for example $2: it can never spend more;
  3. keep the key (it starts with `sk-or-`): it is **the only one** to put in the configuration.
- **What it costs**: about **$0.02 for a 10-question quiz** from a text or a PDF, plus about $0.05 if the PDF has 30 scanned pages to read. $2 is about a hundred quizzes.

### Install and start

#### Recommended: `./start.sh`

1. **Download QuizTonic**, in a terminal:

   ```bash
   git clone https://github.com/Bptmn/quiztonic.git
   cd quiztonic
   ```

2. **Start**:

   ```bash
   ./start.sh
   ```

   The script explains each step as it goes:
   - if **uv** (the tool that installs Python and the dependencies) is missing, it offers to install it: press Enter;
   - it asks for your **OpenRouter key** the first time: paste it and press Enter (it stays hidden, and is saved in the `.env` file, on your computer only; that file holds nothing else). It then checks with OpenRouter that the key works, for free;
   - it installs QuizTonic (a minute or two the first time), starts it and **opens QuizTonic in your browser, ready to use**: there is nothing to copy or paste.

3. **To stop**: `Ctrl+C` in the terminal. Next time, `./start.sh` again: it no longer asks anything.

To give feedback on the questions, start with `./start.sh --review` instead ([Give your feedback](#give-your-feedback)).

#### Other path: Docker

If you already have [Docker Desktop](https://www.docker.com/products/docker-desktop/):

1. Download QuizTonic (step 1 above), copy `.env.example` to `.env` and paste your OpenRouter key after `OPENROUTER_API_KEY=`.
   That is the only line to fill in now.
2. Create a client key:

   ```bash
   docker compose run --rm api quiztonic hash-key
   ```

   The command prints a key (`qt_…`) and its hash (64 characters). **Keep the key** for the web app, and paste **the hash** into `.env`, after `QUIZTONIC_API_KEY_HASHES=` (remove the `#` at the start of that line).
3. Start, then open <http://localhost:8000/app>:

   ```bash
   docker compose up -d --build
   ```

4. To stop: `docker compose down`.

The review mode (below) only exists on the `./start.sh --review` path. With Docker, give your opinion directly in the feedback form.

### Make a quiz

The quiz follows the language of your document (French or English).

1. Pick a document under **A file**: PDF, Word, PowerPoint, OpenDocument, EPUB, subtitles, image of text, Markdown or text. The **Some text** tab takes a pasted text (500 characters at least), **A web page** an address.
2. Choose the number of questions, the level (**A mix**, **Easy**, **Medium** or **Hard**) and the language.
3. Click **Make my quiz**. (With `./start.sh` there is no key to paste; with Docker, paste yours under **Client key**, a box that opens by itself while it is empty.) It takes 30 seconds to 2 minutes; **Cancel** stops the generation and its cost.
4. The quiz comes one card at a time. Answer, then click **Check**: the card shows the right answers; **See the quotes** opens the passage of the document that proves them, and the explanation. At the end, the results page gives the score by level, your answers with their quotes, and what the quiz cost.

**Use documents you know well** (a course, an article, a manual): that is how you will see whether the questions are right and worth asking. Avoid confidential documents or documents with other people's personal data: their text goes to OpenRouter and to the model providers (with no retention or reuse, by configuration).

### Give your feedback

Start with `./start.sh --review` to put the page in **review mode**: once you have checked a card, its quotes are open and you can say under each answer whether it is true, false or undeterminable, whether the question felt easy, medium or hard, and tick its defects (ambiguous, trivial detail, the quote does not prove the answer…). At the bottom of the results page, click **Save review**.

Your reviews stay **on your computer**, in the project's `.reviews/` folder, with a copy of your documents. **Nothing is sent.**

Once you have reviewed a few quizzes:

1. In a **second terminal**, in the `quiztonic` folder, run:

   ```bash
   uv run quiztonic reviews summary --share
   ```

   It prints a summary: number of quizzes, agreement with the stated answers, felt difficulty, ticked defects, cost and duration, file types. It **prints none of your documents' text, no question and no file name**. Add `--comments` to include your comments, and read them before sending: they must not copy your documents.

2. Open the **[test feedback](https://github.com/Bptmn/quiztonic/issues/new?template=test_feedback.yml)** form (free GitHub account needed). Paste the summary and add your impressions. The form is public: **never** put a document, an excerpt or a screenshot showing its content in it.

   Without a GitHub account, or if you prefer to stay private, send the same summary directly to the person who invited you.

The most useful questions: were the questions right? worth asking? does the quoted passage prove the answer? does the difficulty match? what bothered you?

### Troubleshooting

| Message | What to do |
|---|---|
| `uv not found` or `The installation of uv failed.` | Run the install command the message shows, then `./start.sh` again. |
| `uv was installed, but cannot be found` | Open a new terminal, then `./start.sh` again. |
| `Port 8000 is already in use.` | Run `./start.sh --port 8001`, or follow the suggestion shown. |
| `… the OpenRouter catalog check fails …` | Check your connection. If it is fine, the terminal shows the reason. |
| "The OpenRouter credit limit was reached" | Your OpenRouter key's limit is reached: raise it on openrouter.ai. |
| "This session has ended" | QuizTonic was stopped or restarted since the page opened: run `./start.sh` again, it opens a new page. |
| The quiz fails with a 401 error (Docker) | The pasted client key is wrong: take the one `docker compose run --rm api quiztonic hash-key` printed, and check that its hash is in `.env` without a `#` in front. |

To report a bug, use the [bug report form](https://github.com/Bptmn/quiztonic/issues/new?template=bug_report.yml), without attaching any document. The `request_id` shown under an error helps a lot.

## On a server

This part is for running your own instance: one person, you, reaching QuizTonic at an address such as `https://quiz.example.org/app`, signed in with a password. It assumes a Linux server with Docker and a reverse proxy that serves HTTPS (Traefik, Caddy or nginx; Dokploy and Coolify include Traefik). Each setting is described in [configuration.md](configuration.md); the day-to-day running, in [operations.md](operations.md).

### 1. What you need

- **A server** with Docker and Docker Compose, about 1 GB of free memory, and outbound access to `openrouter.ai`.
- **A domain name of its own** for QuizTonic, such as `quiz.example.org`, with a DNS `A` record pointing at the server. Serve it **at the root of that domain**: the web app is built for `/app/` and does not work under a sub-path such as `example.org/quiztonic/`.
- **A dedicated OpenRouter key with a credit limit** (step 2 of [What you need](#what-you-need) above). It is the only protection of the bill: once the limit is reached, quizzes stop with a clear message ([operations.md](operations.md#3-openrouter-key-and-spend-cap)).
- **Not through Cloudflare's proxy** (orange cloud), which cuts requests at 100 seconds while a quiz can take up to 120: use a "DNS only" record ([operations.md](operations.md#9-updates-backup-and-deployment), H6).

### 2. Get the code

```bash
git clone https://github.com/Bptmn/quiztonic.git
cd quiztonic
```

`main` is the release branch. The image is built on the server from the repository's `Dockerfile` (a non-root user, no build tools in the final image).

### 3. Secrets in `.env`

`.env` holds **secrets only**. Create it on the server, readable by you only, and type the values there yourself:

```bash
cp .env.example .env
chmod 600 .env
```

| Variable | Required | What to put |
|---|---|---|
| `OPENROUTER_API_KEY` | yes | The dedicated key, with its credit limit |
| `QUIZTONIC_APP_PASSWORD` | yes, on a server | A password of **at least 15 characters** (a passphrase or the output of a password manager). The web app opens on a sign-in screen and keeps you signed in 30 days ([api.md](api.md#browser-sessions)) |
| `QUIZTONIC_API_KEY_HASHES` | only if a program calls the API | The hash printed by `docker compose run --rm api quiztonic hash-key`; keep the printed key for that program ([operations.md](operations.md#2-client-keys)) |

Leave the `LANGSMITH_*` lines out: a trace holds excerpts of your documents.

### 4. Other settings: optional `quiztonic.toml`

Every other setting has a sensible default. To change one (models, number of questions, quiz memory retention…), write it in a `quiztonic.toml` next to `compose.yaml`, then uncomment its line under `volumes:` in `compose.yaml`, which mounts it read-only ([configuration.md](configuration.md#settings-file)). Without the file, leave that line commented.

### 5. The quiz memory volume

Delivered quizzes and scores are kept in one SQLite file, `/app/data/quiztonic.sqlite`, in the `quiztonic-data` Docker volume that `compose.yaml` declares. It survives restarts, rebuilds and updates; `docker compose down -v` deletes it. It never holds your documents, only the quizzes with their quotes ([operations.md](operations.md#quiz-memory)).

### 6. Start

```bash
docker compose up -d --build
curl http://127.0.0.1:8000/v1/health   # {"status":"ok",…} as soon as the process runs
curl http://127.0.0.1:8000/v1/ready    # {"status":"ready"} once OpenRouter confirms the models
```

`compose.yaml` opens port 8000 **on the server itself only** (`127.0.0.1`; `QUIZTONIC_ADDRESS` in `.env` changes it, [configuration.md](configuration.md#variables)), runs the container with a read-only file system, no Linux capability and no way to gain privileges. Do not change the port to `0.0.0.0`: the proxy is the only way in. If `/v1/ready` answers 503, the reason is in the logs (`docker compose logs api`, event `catalog_check_failed`; [operations.md](operations.md#v1health-and-v1ready)). Startup stops, with the reason in the logs, if the OpenRouter key is missing or the password is shorter than 15 characters.

### 7. HTTPS through the reverse proxy

The proxy receives `https://quiz.example.org`, holds the certificate, and forwards to `127.0.0.1:8000` (or to the `api` service on a shared Docker network). Three things matter:

- **It must send `X-Forwarded-Proto: https`.** QuizTonic then marks the session cookie `Secure`, so the browser never sends it over plain HTTP. Traefik and Caddy send it by default; nginx needs it written.
- **Let requests last at least 130 seconds**: a quiz can take up to 120.
- **Accept large uploads**: files up to 20 MB by default ([operations.md](operations.md#7-limits)); nginx's default of 1 MB is too small.

Caddy, the shortest (`/etc/caddy/Caddyfile`):

```caddyfile
quiz.example.org {
    reverse_proxy 127.0.0.1:8000
}
```

nginx (with a certificate from certbot):

```nginx
server {
    listen 443 ssl;
    server_name quiz.example.org;
    # ssl_certificate and ssl_certificate_key: written by certbot
    client_max_body_size 25m;   # files up to 20 MB by default
    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_read_timeout 180s;
        proxy_send_timeout 180s;
    }
}
```

### 8. Check, then make one test quiz

1. `https://quiz.example.org/v1/health` and `https://quiz.example.org/v1/ready` answer from outside.
2. `https://quiz.example.org/app` shows the sign-in screen; sign in with the password.
3. In the browser's developer tools, the session cookie is marked `Secure` and `HttpOnly`.
4. Make one short quiz from a document you know (about $0.02): its cost shows on the results page.

### 9. Back up the quiz memory

Copy the SQLite file with SQLite's online backup, which gives a consistent copy while the server runs; the command for the container is in [operations.md](operations.md#quiz-memory). Run it from a nightly `cron` job and keep the copies off the server. Keep a copy of `.env` and `quiztonic.toml` in your password manager or another safe place: the repository never holds them.

### 10. Update

```bash
git pull
docker compose up -d --build
curl https://quiz.example.org/v1/ready
```

The image is rebuilt, the volume stays, and a newer QuizTonic migrates the quiz memory at startup. If you have set settings in `.env` from an older `.env.example`, `docker compose run --rm api quiztonic config check` lists those that repeat an old default ([operations.md](operations.md#updating)).

### 11. Safety checklist

- **Credit limit** on the OpenRouter key: set (step 1).
- **Review mode off**: never set `QUIZTONIC_APP__REVIEW_DIR` on a server; it copies each uploaded document to disk.
- **LangSmith off**: no `LANGSMITH_*` variable.
- **Egress firewall** (recommended): QuizTonic can read a web page from its address. The code refuses private, loopback and link-local addresses, but on a server that runs other services, a firewall is the real guarantee. Allow the container out to ports 80 and 443 only, and refuse private ranges (`10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`), loopback and `169.254.0.0/16`, the cloud metadata address included (`DOCKER-USER` iptables rules; [operations.md](operations.md#9-updates-backup-and-deployment), H3). If you cannot, turn the "A web page" source off with `enabled = false` under `[web]` in `quiztonic.toml` ([configuration.md](configuration.md#variables), `QUIZTONIC_WEB__ENABLED`).
- **A forgotten or seen password**: change `QUIZTONIC_APP_PASSWORD` and restart; every open session ends.

### With Dokploy

Dokploy runs the same `compose.yaml` and puts Traefik in front, which sends `X-Forwarded-Proto` and sets no response timeout.

1. **Create a Compose service** from the GitHub repository, branch `main`, and set **Compose Path** to `./compose.yaml` (Dokploy's default, `./docker-compose.yml`, does not exist and the deployment stops at "Compose file not found").
2. **Environment** tab: type `OPENROUTER_API_KEY` and `QUIZTONIC_APP_PASSWORD` there; Dokploy writes them to the `.env` that `compose.yaml` reads, with `QUIZTONIC_ADDRESS=127.0.0.1:`. That last line lets Docker pick a free port on the server: `compose.yaml` otherwise takes `127.0.0.1:8000`, and a second instance on the same server (a demo) would stop with "Bind for 127.0.0.1:8000 failed: port is already allocated". Traefik does not use that port: it tells instances apart by their domain and reaches each container on its own port 8000, the one the Domains tab names.
3. **Domains** tab: your host, service `api`, port `8000`, path `/`, HTTPS on with a Let's Encrypt certificate.
4. **Deploy**, then run the checks of step 8. With "Autodeploy" on, each push to `main` redeploys: that is the update. The `quiztonic-data` volume is kept across deployments.
5. **Backups**: run the command of step 9 on the server with `docker exec <app name>-api-1 …` in place of `docker compose exec api …`; the app name (such as `quiztonic-app-abc123`) is shown in the service's General tab, and the volume is `<app name>_quiztonic-data`.
6. The first minute after the first deployment, the domain may answer with Traefik's own certificate and a 404, until Let's Encrypt issues the real one.

## A demo instance

A demo instance is the same image with `QUIZTONIC_DEMO=true`: a public showcase where anyone browses and retakes real quizzes, with no key, no password and no model call (C-72). The project's own runs at <https://demo.quiztonic.bvelabs.dev>.

**What a visitor gets:**

- **The quizzes:** the files in [`src/quiztonic/api/demo_quizzes/`](../src/quiztonic/api/demo_quizzes/LICENSE.md), ten quizzes made once by QuizTonic itself from Wikipedia articles, five in French and five in English, each mixing the three levels. Their licence and sources are in that folder's `LICENSE.md`.
- **Curated by hand:** after generation, questions that could be answered from the options alone, that rest on a doubtful fact or that repeat another were removed (6 to 9 questions remain per quiz), the best are first, and a few got a light edit the cited quote still supports. Each file's `curation` entry lists what was removed or edited and why, the original question count, and the generated id of each question; the report counts the kept questions only ("8 of 8"), while its coverage, cost and time are those of the generation. The demo lists the quizzes in file-name order, so the `NN-` prefix sets the library order, strongest first.
- **A sample quiz first:** "My quizzes" opens with a "Try a sample quiz" button on the first quiz of the list, and after each answer the quote that proves it is shown open.
- **Retaking:** a visitor's rounds and scores stay in their own browser (`localStorage`), never on the server, so no visitor sees another's (C-75). "My quizzes" shows facts about the quizzes (how many, how many questions, what each cost to make) and the visitor's own rounds.
- **Refused, with a dialog that explains why and links to this guide:** making a quiz (it would cost money). Deleting is not offered. The API refuses generation, deletion and recording an attempt with 403 `demo_read_only` ([api.md](api.md#a-demo-instance)), so a script gets no further than the page.
- **A banner** on every screen says it is a demo, that scores stay in the browser and the quizzes reset every night, and links here.
- **The reset:** at every start and every night at 03:00 UTC, the memory is emptied and the demo quizzes are written again, dated from the reset. A task inside the API does it; there is no cron.

**What it refuses to start with:**

- any secret: `OPENROUTER_API_KEY`, `QUIZTONIC_API_KEY_HASHES`, `QUIZTONIC_APP_PASSWORD`, `LANGSMITH_API_KEY` or `LANGCHAIN_API_KEY`. A demo is open to anyone; a secret set by mistake would be exposed, so it stops instead;
- a value of `QUIZTONIC_DEMO` other than `true` or `false`;
- a quiz memory that holds quizzes but is not a demo memory: the demo marks its file before writing to it, and refuses one without the mark, so it never wipes a real memory it was pointed at by mistake. Give it its own volume;
- the memory or the web app turned off, or review mode on.

**Update a quiz or add one** (paid, about $0.04 a quiz, untraced): add its article to `ARTICLES` in [`scripts/make_demo_quizzes.py`](../scripts/make_demo_quizzes.py), run `uv run --env-file .env python scripts/make_demo_quizzes.py <slug>`, curate the new file as above, and open a pull request with it and the regenerated `LICENSE.md`. The script leaves out the article's reference sections (notes, bibliography, external links, "popular culture" lists) with the `focus` option, and checks every quote against the text QuizTonic read. Use openly licensed sources only (AGENTS.md, "Eval and test documents").

### With Dokploy

The demo follows `main` like the private instance: a second application from the same repository, with its own volume and domain, and no secret.

1. **Create a second Compose service** in the same project, from the same GitHub repository, branch `main`, **Compose Path** `./compose.yaml`, with "Autodeploy" on.
2. **Environment** tab: two lines, `QUIZTONIC_DEMO=true` and `QUIZTONIC_ADDRESS=127.0.0.1:`, and nothing else. Leave out the OpenRouter key and the password.
3. **Domains** tab: `demo.quiztonic.bvelabs.dev` (an `A` record to the server first), service `api`, port `8000`, path `/`, HTTPS on with Let's Encrypt.
4. **Deploy**, then check: `https://<demo host>/v1/ready` answers `{"status":"ready"}`, `/app` opens on the ten quizzes with the banner, and making a quiz shows the dialog.

The volume is separate because Dokploy prefixes it with the application's name (`<demo app name>_quiztonic-data`). If the demo ever starts on a volume that holds real quizzes, it stops with "not a demo memory" in its logs and changes nothing.

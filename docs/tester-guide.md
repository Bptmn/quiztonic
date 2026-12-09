# Trying QuizTonic: tester guide

This guide is for you if someone asked you to try QuizTonic and you are not necessarily a developer. Allow 15 minutes the first time. QuizTonic runs **on your computer**, with **your own OpenRouter key**: your documents never go through a server of the project's author.

## What you need

- **A computer running macOS or Linux.** On Windows, use WSL (Linux inside Windows), or take the Docker path below.
- **An OpenRouter key**, with a little credit:
  1. create an account on [openrouter.ai](https://openrouter.ai) and add credit: **$5 is plenty**;
  2. create a key at [openrouter.ai/keys](https://openrouter.ai/keys) and **give it a limit**, for example $2: it can never spend more;
  3. keep the key (it starts with `sk-or-`): it is **the only one** to put in the configuration.
- **What it costs**: about **$0.02 for a 10-question quiz** from a text or a PDF, plus about $0.05 if the PDF has 30 scanned pages to read. $2 is about a hundred quizzes.

## Install and start

### Recommended: `make demo`

1. **Install uv**, the tool that installs Python and the dependencies. In a terminal:

   ```bash
   curl -LsSf https://astral.sh/uv/install.sh | sh
   ```

   Close the terminal and open a new one.

2. **Download QuizTonic**:

   ```bash
   git clone https://github.com/Bptmn/quiztonic.git
   cd quiztonic
   ```

3. **Add your key**: copy the configuration template, open `.env` in a text editor and paste your key after `OPENROUTER_API_KEY=`. **Change nothing else.**

   ```bash
   cp .env.example .env
   open -e .env        # macOS; on Linux: nano .env
   ```

4. **Start**:

   ```bash
   make demo
   ```

   The first time, installing takes a minute or two. Then the terminal shows "QuizTonic is ready!" with a **client key** (it starts with `qt_`, and on macOS it is already copied to the clipboard). The test page opens in your browser.

5. **To stop**: `Ctrl+C` in the terminal. The client key then stops working; a new one is made at the next `make demo`.

### Other path: Docker

If you already have [Docker Desktop](https://www.docker.com/products/docker-desktop/):

1. Steps 2 and 3 above (download, then copy `.env.example` to `.env` and paste the OpenRouter key into it).
2. Create a client key:

   ```bash
   docker compose run --rm api quiztonic hash-key
   ```

   The command prints a key (`qt_…`) and its hash (64 characters). **Keep the key** for the test page, and paste **the hash** into `.env`, after `QUIZTONIC_API_KEY_HASHES=`.
3. Start, then open <http://localhost:8000/demo>:

   ```bash
   docker compose up -d --build
   ```

4. To stop: `docker compose down`.

The review mode (below) only exists on the `make demo` path. With Docker, give your opinion directly in the feedback form.

## Make a quiz

The quiz follows the language of your document (French or English).

1. Pick a document under **A file**: PDF, Word, PowerPoint, OpenDocument, EPUB, subtitles, image of text, Markdown or text. The **Some text** tab takes a pasted text (500 characters at least), **A web page** an address.
2. Choose the number of questions, the level (**A mix**, **Warm-up**, **Solid** or **Tough**) and the language.
3. Paste the **client key** (`qt_…`) under **Client key** (the box opens by itself while it is empty), then click **Make my quiz**. It takes 30 seconds to 2 minutes; **Cancel** stops the generation and its cost.
4. The quiz comes one card at a time. Answer, then click **Check**: the card shows the right answers, the passage of the document that proves them, and the explanation. At the end, the results page gives the score by level, your answers with their quotes, and what the quiz cost.

**Use documents you know well** (a course, an article, a manual): that is how you will see whether the questions are right and worth asking. Avoid confidential documents or documents with other people's personal data: their text goes to OpenRouter and to the model providers (with no retention or reuse, by configuration).

## Give your feedback

With `make demo`, the page is in **review mode**: once you have checked a card, you can say under each answer whether it is true, false or undeterminable, whether the question felt easy, medium or hard, and tick its defects (ambiguous, trivial detail, the quote does not prove the answer…). At the bottom of the results page, click **Save review**.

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

## Troubleshooting

| Message | What to do |
|---|---|
| `uv not found.` | Redo step 1, then open a new terminal. |
| `The .env file was not found.` | Run `cp .env.example .env` in the `quiztonic` folder. |
| `Port 8000 is already in use.` | Run `make demo PORT=8001`, or follow the suggestion shown. |
| `… the OpenRouter catalog check fails …` | Check your connection. If it is fine, the terminal shows the reason. |
| The quiz fails with `credit_limit_reached` | Your OpenRouter key's limit is reached: raise it on openrouter.ai. |
| The quiz fails with a 401 error | The pasted client key is wrong: take the one the terminal shows (it changes at every `make demo`). |

To report a bug, use the [bug report form](https://github.com/Bptmn/quiztonic/issues/new?template=bug_report.yml), without attaching any document. The `request_id` shown under an error helps a lot.

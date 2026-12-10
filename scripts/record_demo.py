# /// script
# requires-python = ">=3.12"
# dependencies = ["playwright>=1.50", "pillow>=11"]
# ///
"""Record the web app's demo GIF (site/demo.gif, shown in README.md and on the landing page).

A slideshow of sharp still frames, as IndiJobHunter's: choosing a document and the options, the
generation under way, a card answered right with its quote, a card answered wrong, the score, My
quizzes and the dark theme. Nine frames of 2.8 s, a loop of about 25 s, 1024 x 640.

    uv run scripts/record_demo.py [--env-file PATH] [--keep-frames DIR]

What it does, with nothing of the developer's own state:

- a quiz memory in a temporary folder, filled with the ten committed demo quizzes and a few
  rounds played on them (``--seed``, run in the project's environment);
- a fresh client key, as ``start.sh`` makes, and a server on a free local port, the OpenRouter
  key read from ``.env`` by uv (this script never reads it); untraced, no instance password;
- one real quiz generated from a CC0 bench document (mini-en-plate-tectonics, 5 questions):
  paid, about $0.02;
- Google Chrome already on the machine, driven headless by Playwright (``--chromium`` takes
  Playwright's own Chromium, after ``uv run --with playwright playwright install chromium``).

Playwright (Apache-2.0) and Pillow (HPND) are this script's own dependencies, declared above for
``uv run``: they are not project dependencies and never reach the Docker image.
"""

import argparse
import asyncio
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
DOCUMENT = ROOT / "evals/datasets/bench-v1/documents/mini-en-plate-tectonics/plate_tectonics.md"
OUTPUT = ROOT / "site/demo.gif"
WIDTH, HEIGHT = 1024, 640
FRAME_MS = 2800
QUESTIONS = 5


def seed(memory: Path) -> None:
    """Fill a new quiz memory with the demo quizzes and a few rounds played (project env)."""
    from quiztonic.api.demo import load_demo_quizzes
    from quiztonic.domain.memory import AnswerIn, AttemptIn
    from quiztonic.storage.quizzes import QuizStore

    async def fill() -> None:
        store = QuizStore(memory, shared=True)
        store.open()
        quizzes = load_demo_quizzes()
        ids = []
        for quiz in reversed(quizzes):  # newest first in the list: the first file last
            ids.append(
                await store.save(
                    quiz.result, owner="demo", title=quiz.title, source_kind=quiz.source_kind
                )
            )
        # Rounds on three quizzes, right on most questions, so the numbers are not all zero.
        for quiz, quiz_id, misses in zip(reversed(quizzes), ids, (1, 3, 0), strict=False):
            answers = []
            for n, question in enumerate(quiz.result.quiz.questions):
                chosen = list(question.correct_indices)
                if n < misses:
                    chosen = [next(i for i in range(4) if i not in question.correct_indices)]
                answers.append(AnswerIn(question_id=question.id, chosen=chosen))
            await store.add_attempt(quiz_id, AttemptIn(answers=answers), owner="demo")

    asyncio.run(fill())


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def client_key() -> tuple[str, str]:
    lines = subprocess.run(
        ["uv", "run", "--quiet", "quiztonic", "hash-key", "--plain"],  # noqa: S607
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.splitlines()
    return lines[0], lines[1]


def start_server(env_file: Path, memory: Path, key_hash: str, port: int, log: Path) -> Any:
    env = {
        **os.environ,
        "QUIZTONIC_API_KEY_HASHES": key_hash,
        "QUIZTONIC_APP_PASSWORD": "",
        "QUIZTONIC_APP__ENABLED": "true",
        "QUIZTONIC_APP__REVIEW_DIR": "",
        "QUIZTONIC_MEMORY__PATH": str(memory),
        "QUIZTONIC_MEMORY__ENABLED": "true",
        "QUIZTONIC_MEMORY__SCOPE": "instance",
        "QUIZTONIC_DEMO": "false",
        "QUIZTONIC_CONFIG_FILE": "",
        "LANGSMITH_TRACING": "false",
    }
    command = ["uv", "run", "--quiet", "--env-file", str(env_file)]
    command += ["uvicorn", "quiztonic.api.app:create_app", "--factory"]
    command += ["--host", "127.0.0.1", "--port", str(port), "--no-access-log"]
    with log.open("w") as out:
        # Fixed argv, no shell; uv found on PATH, as by the Makefile.
        server = subprocess.Popen(command, cwd=ROOT, env=env, stdout=out, stderr=out)  # noqa: S603
    deadline = time.monotonic() + 60
    while time.monotonic() < deadline:
        if server.poll() is not None:
            sys.exit(f"The server stopped; its log: {log}")
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=1):
                return server
        except OSError:
            time.sleep(0.5)
    server.terminate()
    sys.exit(f"The server did not start in 60 s; its log: {log}")


async def record(base: str, key: str, frames: Path, chromium: bool) -> list[Path]:
    from playwright.async_api import async_playwright

    shots: list[Path] = []

    async def shot(page: Any, name: str) -> None:
        await page.wait_for_timeout(400)  # let transitions settle
        path = frames / f"{len(shots) + 1:02d}-{name}.png"
        await page.screenshot(path=str(path))
        shots.append(path)
        print(f"frame {path.name}")

    async def scroll_to(page: Any, selector: str, margin: int = 24) -> None:
        await page.locator(selector).first.evaluate(
            "(el, m) => window.scrollTo(0, window.scrollY + el.getBoundingClientRect().top - m)",
            margin,
        )

    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch(
            channel=None if chromium else "chrome", args=["--hide-scrollbars"]
        )
        context = await browser.new_context(
            viewport={"width": WIDTH, "height": HEIGHT},
            device_scale_factor=2,
            color_scheme="light",
            reduced_motion="reduce",
            locale="en-GB",
        )
        page = await context.new_page()
        await page.clock.install()
        await page.goto(f"{base}/app#key={key}")
        await page.get_by_role("heading", name="What are we revising").wait_for()

        # 1. The document and the options.
        await page.set_input_files("#file", str(frames / "plate-tectonics.md"))
        await page.locator("label.chip", has_text=f"{QUESTIONS}").first.click()
        await scroll_to(page, ".step h2")
        await shot(page, "setup")

        # 2-3. The generation under way. The waiting screen's steps follow its own clock (5 s,
        # 25 s), not the server: the page's clock is moved forward so both frames are taken
        # whatever the generation's real duration; the generation itself runs for real.
        async with page.expect_response(
            lambda r: r.url.endswith("/v1/quizzes/from-file"), timeout=300_000
        ) as created:
            await page.get_by_role("button", name="Make my quiz").click()
            await page.locator(".wait").wait_for()
            await page.clock.run_for(9_000)
            await shot(page, "writing")
            await page.clock.run_for(22_000)
            await shot(page, "checking")
        response = await created.value
        if not response.ok:
            sys.exit(f"Generation failed: {response.status} {await response.text()}")
        questions = (await response.json())["quiz"]["questions"]
        card = page.locator("article.card")
        await card.wait_for()

        async def answer(right: bool) -> None:
            current = await card.get_attribute("data-id")
            correct = next(q for q in questions if q["id"] == current)["correct_indices"]
            pick = correct if right else [next(i for i in range(4) if i not in correct)]
            for i in pick:
                await card.locator(".opt").nth(i).click()
            await page.get_by_role("button", name="Check").click()

        # 4. A card as it opens.
        await page.evaluate("window.scrollTo(0, 0)")
        await shot(page, "card")

        # 5. Answered right, with the quote that proves it.
        await answer(right=True)
        await card.locator("summary", has_text="See the quotes").click()
        await scroll_to(page, "article.card .card-tags")
        await shot(page, "right-with-quote")

        # 6. The next card, answered wrong: the right answer shows.
        await page.get_by_role("button", name="Next card").click()
        await answer(right=False)
        await page.evaluate("window.scrollTo(0, 0)")
        await shot(page, "wrong")

        # The rest, right; then the score.
        for _ in range(len(questions) - 2):
            await page.get_by_role("button", name="Next card").click()
            await answer(right=True)
        await page.get_by_role("button", name="See my results").click()
        await page.locator(".results h1").wait_for()
        await page.evaluate("window.scrollTo(0, 0)")
        await shot(page, "score")

        # 8. My quizzes: the numbers, the filters, the language tags.
        await page.get_by_role("link", name="My quizzes").click()
        await page.get_by_role("heading", name="My quizzes").wait_for()
        await page.wait_for_timeout(800)
        # Past the title, to the counters: the head's bottom at the top of the frame.
        await page.locator(".library-head").evaluate(
            "el => window.scrollTo(0, window.scrollY + el.getBoundingClientRect().bottom + 12)"
        )
        await shot(page, "my-quizzes")

        # 9. Settings, in the dark theme.
        await page.locator("a[href='/app/settings']").click()
        await page.locator("label.theme-dark").click()
        await page.evaluate("window.scrollTo(0, 0)")
        await shot(page, "dark-theme")
        await browser.close()
    return shots


def assemble(shots: list[Path], output: Path) -> None:
    from PIL import Image

    frames = []
    for path in shots:
        with Image.open(path) as image:
            frame = image.convert("RGB").resize((WIDTH, HEIGHT), Image.Resampling.LANCZOS)
        frames.append(frame.quantize(colors=256, dither=Image.Dither.NONE))
    frames[0].save(
        output,
        save_all=True,
        append_images=frames[1:],
        duration=FRAME_MS,
        loop=0,
        optimize=True,
        disposal=1,
    )
    print(f"{output.relative_to(ROOT)}: {len(frames)} frames, {output.stat().st_size // 1024} KB")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--env-file", type=Path, default=ROOT / ".env")
    parser.add_argument("--keep-frames", type=Path, help="copy the PNG frames to this folder")
    parser.add_argument("--chromium", action="store_true", help="Playwright's Chromium")
    parser.add_argument("--seed", type=Path, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.seed:
        seed(args.seed)
        return
    if not args.env_file.is_file():
        sys.exit(f"No {args.env_file}: it must hold OPENROUTER_API_KEY (--env-file PATH)")

    with tempfile.TemporaryDirectory(prefix="quiztonic-demo-") as folder:
        work = Path(folder)
        memory = work / "quiztonic.sqlite"
        shutil.copy(DOCUMENT, work / "plate-tectonics.md")
        # The project's environment, not this script's: inline metadata is read by `uv run x.py`
        # only, not by `uv run python x.py`.
        subprocess.run(  # noqa: S603 - fixed argv, no shell
            ["uv", "run", "--quiet", "python", __file__, "--seed", str(memory)],  # noqa: S607
            cwd=ROOT,
            check=True,
            env={**os.environ, "QUIZTONIC_LOG_FORMAT": "json"},
            stdout=subprocess.DEVNULL,
        )
        key, key_hash = client_key()
        port = free_port()
        server = start_server(args.env_file, memory, key_hash, port, work / "server.log")
        try:
            shots = asyncio.run(record(f"http://127.0.0.1:{port}", key, work, args.chromium))
        except BaseException:
            print((work / "server.log").read_text()[-3000:], file=sys.stderr)
            raise
        finally:
            server.terminate()
            server.wait(timeout=20)
        assemble(shots, OUTPUT)
        if args.keep_frames:
            args.keep_frames.mkdir(parents=True, exist_ok=True)
            for path in shots:
                shutil.copy(path, args.keep_frames / path.name)
            print(json.dumps({"frames": str(args.keep_frames)}))


if __name__ == "__main__":
    main()

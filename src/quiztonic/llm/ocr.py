"""OCR of page images by a vision model, pages in parallel under one time budget (F-35).

Each page is one call with a strict schema (``PageTranscription``): a small header (whether
the page holds text, how far it is turned) before the text. A transcription is rejected when
it is suspect (``rejection``): cut or broken output, no text where the page audit saw some, or
a repetition loop. A page then gets one, and only one, second call within the budget: on the
image turned upright when the model said the page was turned, else at a slightly higher
temperature, which breaks most loops. A page with no usable answer after that, or still
running when the budget runs out, is reported as failed and adds no text: the request goes on
with the other pages. Only a credit limit stops the whole OCR, as it stops the whole request
elsewhere (DESIGN C-13). Network retries (5xx, connection errors) happen inside the client;
the second call also covers a rate limit (429) or a provider error, never another 4xx.
"""

import asyncio
import base64
import re
import time
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Literal

import structlog
from langchain_core.callbacks import BaseCallbackHandler
from langchain_core.messages import BaseMessage, HumanMessage
from pydantic import BaseModel, Field

from quiztonic.domain.document import OcrTranscripts
from quiztonic.domain.errors import CreditLimitReached, QuizTonicError, UpstreamUnavailable
from quiztonic.llm.port import ModelOutputError, VisionModel
from quiztonic.llm.prompts import render
from quiztonic.png import rotate_png

logger = structlog.get_logger("quiztonic.ocr")

OCR_TEMPERATURE = 0.0  # a transcription, not a creation (PRD D13)
# The second call of a rejected page: a little randomness breaks a repetition loop, while
# staying a transcription (olmOCR raises it step by step up to 1.0 over 8 tries).
RETRY_TEMPERATURE = 0.3
OCR_TASK_TAG = "task:ocr"
# A line repeated more than this many times in a row, or a group of characters starting with
# a letter repeated 20 times in a row, is a repetition loop, not a page.
MAX_REPEATED_LINES = 5
_REPEATED_RUN = re.compile(r"([^\W\d_][^\n]{0,30}?)\1{19,}")

Rotation = Literal[0, 90, 180, 270]


class PageTranscription(BaseModel):
    """What the vision model returns for one page: a header, then the text."""

    has_text: bool = Field(description="False when the page holds no readable text.")
    rotation: Rotation = Field(
        description="Degrees, clockwise, by which the image must turn for its text to read "
        "upright: 0 for an upright page."
    )
    text: str = Field(description="The text of the page, transcribed exactly; empty if none.")


def has_repetition_loop(text: str) -> bool:
    """The same line many times in a row, or a short group of characters 20 times in a row."""
    previous, run = None, 0
    for line in text.splitlines():
        line = line.strip()
        run = run + 1 if line and line == previous else 1
        previous = line
        if line and run > MAX_REPEATED_LINES:
            return True
    return _REPEATED_RUN.search(text) is not None


def rejection(result: PageTranscription, *, text_expected: bool) -> str | None:
    """Why a transcription cannot be used, or ``None``.

    An answer without text is a page without text (a photo, a blank page), unless the page
    audit saw text on it (``text_expected``): then the model missed it.
    """
    if not result.has_text or not result.text.strip():
        return "no_text_found" if text_expected else None
    if has_repetition_loop(result.text):
        return "repetition_loop"
    return None


def _retryable(exc: Exception) -> bool:
    """A failure a second call may fix: bad output, or a transient provider failure."""
    if isinstance(exc, ModelOutputError):
        return True
    return isinstance(exc, UpstreamUnavailable) and exc.transient


def _failure_code(exc: Exception) -> str:
    return exc.code if isinstance(exc, QuizTonicError) else type(exc).__name__


def ocr_messages(image_png: bytes) -> list[BaseMessage]:
    """The OCR prompt (``prompts/ocr.md``) with the page attached to the user message."""
    system, user = render("ocr")
    data_url = "data:image/png;base64," + base64.b64encode(image_png).decode("ascii")
    return [
        system,
        HumanMessage(
            content=[
                {"type": "text", "text": str(user.content)},
                {"type": "image_url", "image_url": {"url": data_url}},
            ]
        ),
    ]


@dataclass(frozen=True)
class OcrRun:
    """The transcripts of an OCR phase and how long it took (for logs and traces)."""

    transcripts: OcrTranscripts
    elapsed_s: float


async def transcribe_pages(
    model: VisionModel,
    images: Mapping[int, bytes],
    *,
    budget_s: float,
    max_concurrency: int,
    callbacks: Sequence[BaseCallbackHandler] = (),
    expect_text: frozenset[int] = frozenset(),
) -> OcrRun:
    """Transcribe each page image (keyed by page number) within ``budget_s`` seconds in all.

    ``expect_text`` holds the pages on which the page audit saw text (``rejection``). Raises
    ``CreditLimitReached`` as soon as one call hits the credit limit; any other failure only
    marks its page as failed.
    """
    started = time.monotonic()
    loop = asyncio.get_running_loop()
    stop_at = loop.time() + budget_s
    semaphore = asyncio.Semaphore(max_concurrency)
    results: dict[int, PageTranscription] = {}
    failed: set[int] = set()
    retried = 0

    async def call(number: int, image: bytes, temperature: float) -> PageTranscription:
        remaining = stop_at - loop.time()
        if remaining <= 0:
            raise TimeoutError
        return await model.ainvoke(
            ocr_messages(image),
            PageTranscription,
            timeout_s=remaining,
            tags=[OCR_TASK_TAG, f"page:{number}"],
            callbacks=callbacks,
            temperature=temperature,
        )

    async def attempt(
        number: int, image: bytes, temperature: float
    ) -> tuple[PageTranscription | None, str | None, bool]:
        """One call: the answer, why it cannot be used, and whether a second call may help."""
        try:
            result = await call(number, image, temperature)
        except CreditLimitReached:
            raise
        except TimeoutError:
            return None, "TimeoutError", False  # the budget is spent: no time for another call
        except (QuizTonicError, ModelOutputError) as exc:
            return None, _failure_code(exc), _retryable(exc)
        problem = rejection(result, text_expected=number in expect_text)
        return result, problem, problem is not None

    async def transcribe(number: int, image: bytes) -> None:
        nonlocal retried
        async with semaphore:
            first, problem, retry = await attempt(number, image, OCR_TEMPERATURE)
            # A page the model reads turned gets a second look upright, unless it is empty.
            turned = (
                first is not None
                and first.rotation != 0
                and (first.has_text or problem is not None)
            )
            if first is not None and problem is None and not turned:
                results[number] = first
                return
            if not (retry or turned):
                failed.add(number)
                logger.warning(
                    "ocr_page_failed", page=number, model_id=model.model_id, code=problem
                )
                return
            retried += 1
            if turned and first is not None:
                image = rotate_png(image, first.rotation)
            # A bad answer is asked again a little hotter; a call the provider lost, as it was.
            hotter = problem is not None and problem != UpstreamUnavailable.code
            second, second_problem, _ = await attempt(
                number, image, RETRY_TEMPERATURE if hotter else OCR_TEMPERATURE
            )
            # The upright image wins when its reading is usable and now upright; else a usable
            # first reading stays.
            if (
                second is not None
                and second_problem is None
                and (second.rotation == 0 or problem is not None)
            ):
                results[number] = second
            elif first is not None and problem is None:
                results[number] = first
            else:
                failed.add(number)
                logger.warning(
                    "ocr_page_failed",
                    page=number,
                    model_id=model.model_id,
                    code=second_problem or problem,
                    first_code=problem,
                )

    try:
        async with asyncio.timeout(budget_s):
            async with asyncio.TaskGroup() as group:
                for number, image in images.items():
                    group.create_task(transcribe(number, image))
    except TimeoutError:
        logger.warning("ocr_budget_exhausted", budget_s=budget_s, done=len(results))
    except ExceptionGroup as group_error:
        # The task group cancels the other pages as soon as one call hits the credit limit (or
        # a programming error escapes): raise that exception itself, not the group.
        credit_limit = group_error.subgroup(CreditLimitReached)
        if credit_limit is not None:
            raise credit_limit.exceptions[0] from None
        raise group_error.exceptions[0] from group_error

    if retried:
        logger.info("ocr_pages_retried", pages=retried)
    texts = {
        number: result.text
        for number, result in results.items()
        if result.has_text and result.text.strip()
    }
    empty = frozenset(results) - frozenset(texts)
    # A page neither answered nor failed was still running when the budget ran out.
    failed |= set(images) - set(results)
    return OcrRun(
        transcripts=OcrTranscripts(texts=texts, empty=empty, failed=frozenset(failed)),
        elapsed_s=time.monotonic() - started,
    )

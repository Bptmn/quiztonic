"""OCR of page images by a vision model, pages in parallel under one time budget (F-35).

Each page is one call with a strict schema (``PageTranscription``). A page whose call fails,
returns unusable output or is still running when the budget runs out is reported as failed:
the request goes on with the other pages. Only a credit limit stops the whole OCR, as it stops
the whole request elsewhere (DESIGN C-13).
"""

import asyncio
import base64
import time
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

import structlog
from langchain_core.callbacks import BaseCallbackHandler
from langchain_core.messages import BaseMessage, HumanMessage
from pydantic import BaseModel, Field

from quiztonic.domain.document import OcrTranscripts
from quiztonic.domain.errors import CreditLimitReached, QuizTonicError
from quiztonic.llm.port import ModelOutputError, VisionModel
from quiztonic.llm.prompts import render

logger = structlog.get_logger("quiztonic.ocr")

OCR_TEMPERATURE = 0.0  # a transcription, not a creation (PRD D13)
OCR_TASK_TAG = "task:ocr"


class PageTranscription(BaseModel):
    """What the vision model returns for one page."""

    text: str = Field(description="The text of the page, transcribed exactly; empty if none.")
    has_text: bool = Field(description="False when the page holds no readable text.")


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
    transcripts: OcrTranscripts
    elapsed_s: float


async def transcribe_pages(
    model: VisionModel,
    images: Mapping[int, bytes],
    *,
    budget_s: float,
    max_concurrency: int,
    callbacks: Sequence[BaseCallbackHandler] = (),
) -> OcrRun:
    """Transcribe each page image (keyed by page number) within ``budget_s`` seconds in all.

    Raises ``CreditLimitReached`` as soon as one call hits the credit limit; any other failure
    only marks its page as failed.
    """
    started = time.monotonic()
    loop = asyncio.get_running_loop()
    stop_at = loop.time() + budget_s
    semaphore = asyncio.Semaphore(max_concurrency)
    results: dict[int, PageTranscription] = {}
    failed: set[int] = set()

    async def transcribe(number: int, image: bytes) -> None:
        async with semaphore:
            remaining = stop_at - loop.time()
            if remaining <= 0:
                failed.add(number)
                return
            try:
                results[number] = await model.ainvoke(
                    ocr_messages(image),
                    PageTranscription,
                    timeout_s=remaining,
                    tags=[OCR_TASK_TAG, f"page:{number}"],
                    callbacks=callbacks,
                )
            except CreditLimitReached:
                raise
            except (QuizTonicError, ModelOutputError, TimeoutError) as exc:
                failed.add(number)
                code = exc.code if isinstance(exc, QuizTonicError) else type(exc).__name__
                logger.warning("ocr_page_failed", page=number, model_id=model.model_id, code=code)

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

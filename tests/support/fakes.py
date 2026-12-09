"""Test doubles shared across test modules."""

import asyncio
import hashlib
import math
import re
from collections.abc import Callable, Sequence
from typing import Self

from langchain_core.callbacks import BaseCallbackHandler
from langchain_core.embeddings import Embeddings
from langchain_core.messages import BaseMessage
from pydantic import BaseModel

from quiztonic.domain.options import QuestionType
from quiztonic.generation.schemas import CandidateCitation, CandidateQuestion
from quiztonic.llm.costs import CostTracker
from quiztonic.llm.ocr import PageTranscription
from quiztonic.llm.port import StructuredModel, VisionModel
from quiztonic.retrieval.embeddings import TrackableEmbeddings

DIMENSIONS = 64
_WORD = re.compile(r"\w+", re.UNICODE)
_PASSAGE_BLOCK = re.compile(r'<passage id="([^"]+)"[^>]*>(.*?)</passage>', re.DOTALL)
_FIRST_SENTENCE = re.compile(r".+?[.!?](?=\s|$)", re.DOTALL)
_QUESTION_TYPE = re.compile(r"Question type: (single|multiple)")
_HARD_TARGET = re.compile(r"Target difficulty: hard\b")
_SLOT_TAG = re.compile(r"slot:s-(\d+)")
# Stems with (almost) disjoint vocabularies, so two variants never look like duplicates.
_STEMS = (
    "Quelle affirmation est exacte ?",
    "Parmi ces propositions, laquelle reste vraie ?",
    "Que peut-on soutenir avec certitude ici ?",
    "Quel énoncé correspond aux faits décrits ?",
    "Laquelle de ces phrases figure réellement dans le cours ?",
    "Quelle proposition le cours confirme-t-il clairement ?",
    "Selon vous, quelle idée mérite d'être retenue ?",
    "Quelle option traduit fidèlement la réalité étudiée ?",
)
_DISTRACTORS = (
    "Une hypothèse jamais vérifiée",
    "Une rumeur sans fondement réel",
    "Une légende populaire ancienne",
)


class FakeEmbeddings(Embeddings):
    """Deterministic hashed bag-of-words embeddings (64 dims, L2-normalized, async only)."""

    def with_tracker(self, tracker: CostTracker | None) -> Self:
        return self

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        raise NotImplementedError("async only")

    def embed_query(self, text: str) -> list[float]:
        raise NotImplementedError("async only")

    async def aembed_documents(self, texts: list[str]) -> list[list[float]]:
        return [self._vector(text) for text in texts]

    async def aembed_query(self, text: str) -> list[float]:
        return self._vector(text)

    @staticmethod
    def _vector(text: str) -> list[float]:
        vector = [0.0] * DIMENSIONS
        for word in _WORD.findall(text.lower()):
            digest = hashlib.sha256(word.encode()).digest()
            vector[int.from_bytes(digest[:4], "big") % DIMENSIONS] += 1.0
        norm = math.sqrt(sum(v * v for v in vector))
        if norm == 0.0:
            return vector
        return [v / norm for v in vector]


Script = Callable[[type[BaseModel], Sequence[BaseMessage], Sequence[str]], BaseModel | Exception]


class ScriptedStructuredModel:
    """``StructuredModel`` double: the script returns or raises whatever it decides."""

    def __init__(self, model_id: str, script: Script) -> None:
        self.model_id = model_id
        self._script = script
        self.calls: list[tuple[str, list[str]]] = []

    async def ainvoke[T: BaseModel](
        self,
        messages: Sequence[BaseMessage],
        schema: type[T],
        *,
        timeout_s: float,
        tags: Sequence[str],
    ) -> T:
        self.calls.append((schema.__name__, list(tags)))
        outcome = self._script(schema, messages, tags)
        if isinstance(outcome, Exception):
            raise outcome
        assert isinstance(outcome, schema)
        return outcome


def prompt_passages(messages: Sequence[BaseMessage]) -> list[tuple[str, str]]:
    """Return the ``(passage_id, text)`` of every ``<passage>`` block of the user message."""
    return _PASSAGE_BLOCK.findall(str(messages[-1].content))


def requested_type(messages: Sequence[BaseMessage]) -> QuestionType:
    """Return the question type requested by a generation prompt."""
    match = _QUESTION_TYPE.search(" ".join(str(message.content) for message in messages))
    assert match is not None, "not a generation prompt"
    return "multiple" if match.group(1) == "multiple" else "single"


def slot_number(tags: Sequence[str]) -> int:
    """Return ``n`` from the ``slot:s-0n`` tag of a model call."""
    for tag in tags:
        if match := _SLOT_TAG.fullmatch(tag):
            return int(match.group(1))
    raise AssertionError(f"no slot tag in {list(tags)}")


def candidate_from_prompt(
    messages: Sequence[BaseMessage], *, type: QuestionType, n_correct: int, variant: int = 0
) -> CandidateQuestion:
    """Build a valid candidate quoting the first sentence of the prompt's first passage.

    Correct options are 5-word slices of that sentence; ``variant`` picks the stem, so two
    variants on the same passage are not near-duplicates. For a hard target, the first sentence
    of the prompt's next passage is cited too, so the answer rests on two passages
    (C-48); the fixtures' passages are separate sections, which never overlap.
    """
    passages = prompt_passages(messages)
    passage_id, text = passages[0]
    quote = _first_sentence(text)
    words = quote.rstrip(".!?").split()
    correct = [" ".join(words[k * 5 : (k + 1) * 5]) for k in range(n_correct)]
    indices = list(range(n_correct))
    citations = [CandidateCitation(passage_id=passage_id, quote=quote, supports_options=indices)]
    if _HARD_TARGET.search(str(messages[-1].content)):
        citations += [
            CandidateCitation(
                passage_id=pid, quote=_first_sentence(other), supports_options=indices
            )
            for pid, other in passages[1:]
            if pid != passage_id
        ][:1]
    return CandidateQuestion(
        type=type,
        stem=_STEMS[variant % len(_STEMS)],
        options=correct + list(_DISTRACTORS[: 4 - n_correct]),
        correct_indices=indices,
        explanation=quote,
        citations=citations,
    )


def _first_sentence(text: str) -> str:
    body = " ".join(
        line.strip()
        for line in text.splitlines()
        if line.strip() and not line.lstrip().startswith("#")
    )
    match = _FIRST_SENTENCE.match(body)
    return match.group(0) if match else body


_PAGE_TAG = re.compile(r"page:(\d+)")
VisionScript = Callable[[int], PageTranscription | Exception]


def page_tag(tags: Sequence[str]) -> int:
    """Return ``n`` from the ``page:n`` tag of an OCR call."""
    for tag in tags:
        if match := _PAGE_TAG.fullmatch(tag):
            return int(match.group(1))
    raise AssertionError(f"no page tag in {list(tags)}")


def transcribe(texts: dict[int, str]) -> VisionScript:
    """A vision script that reads ``texts[page]``, and no text on any other page."""

    def script(page: int) -> PageTranscription:
        text = texts.get(page, "")
        return PageTranscription(has_text=bool(text), rotation=0, text=text)

    return script


class ScriptedVisionModel:
    """``VisionModel`` double: the script decides each page's transcription from its number.

    Like the OpenRouter adapter, a call is bounded by ``timeout_s`` (``delay_s`` simulates a
    slow page) and reports its cost to the ``CostTracker`` passed as a callback. ``interrupted``
    lists the pages whose call was cut (timeout or cancellation) before its delay ended, so a test
    proves that nothing waited for a slow page without measuring wall-clock time.
    """

    def __init__(
        self,
        model_id: str,
        script: VisionScript,
        *,
        delay_s: Callable[[int], float] = lambda page: 0.0,
        cost_usd: float = 0.0005,
    ) -> None:
        self.model_id = model_id
        self._script = script
        self._delay_s = delay_s
        self._cost_usd = cost_usd
        self.calls: list[int] = []
        self.temperatures: list[float | None] = []
        self.messages: list[Sequence[BaseMessage]] = []
        self.tags: list[list[str]] = []
        self.running = 0
        self.max_running = 0
        self.interrupted: list[int] = []

    async def ainvoke[T: BaseModel](
        self,
        messages: Sequence[BaseMessage],
        schema: type[T],
        *,
        timeout_s: float,
        tags: Sequence[str],
        callbacks: Sequence[BaseCallbackHandler] = (),
        temperature: float | None = None,
    ) -> T:
        page = page_tag(tags)
        self.calls.append(page)
        self.temperatures.append(temperature)
        self.messages.append(messages)
        self.tags.append(list(tags))
        self.running += 1
        self.max_running = max(self.max_running, self.running)
        try:
            async with asyncio.timeout(timeout_s):
                await asyncio.sleep(self._delay_s(page))
        except TimeoutError, asyncio.CancelledError:
            self.interrupted.append(page)
            raise
        finally:
            self.running -= 1
        outcome = self._script(page)
        if isinstance(outcome, Exception):
            raise outcome
        for callback in callbacks:
            if isinstance(callback, CostTracker):
                callback.record("ocr", self._cost_usd, 1500, 300)
        assert isinstance(outcome, schema)
        return outcome


def _conformance(
    model: ScriptedStructuredModel, vision: ScriptedVisionModel, embeddings: FakeEmbeddings
) -> tuple[StructuredModel, VisionModel, TrackableEmbeddings]:
    """Never called: mypy (``make typecheck``) checks that each fake still matches its port,
    and the subclasses in tests/support/service.py match through their overrides."""
    return model, vision, embeddings

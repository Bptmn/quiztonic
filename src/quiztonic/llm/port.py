"""Model-access port: what the generation graph needs from an LLM, independent of the vendor.

``llm.openrouter`` implements it for real; tests pass scripted fakes with the same shape.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol, TypeVar

from langchain_core.callbacks import BaseCallbackHandler
from langchain_core.messages import BaseMessage
from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)


class ModelOutputError(Exception):
    """The model answered but its output did not parse into the requested schema."""


class StructuredModel(Protocol):
    """A chat model that returns instances of a Pydantic schema."""

    model_id: str

    async def ainvoke(
        self,
        messages: Sequence[BaseMessage],
        schema: type[T],
        *,
        timeout_s: float,
        tags: Sequence[str],
    ) -> T:
        """Return the parsed answer; ``tags`` carry ``task:*`` for cost accounting.

        Raises ``ModelOutputError`` for a cut-off or unparsable answer, ``TimeoutError`` past
        ``timeout_s``, and a domain error (``UpstreamUnavailable``, ``CreditLimitReached``) for
        a provider failure.
        """
        ...


class VisionModel(Protocol):
    """A ``StructuredModel`` that reads images, called outside the graph (OCR, F-35).

    The OCR runs before the graph, so the request's ``CostTracker`` comes as a callback;
    ``temperature`` overrides the task's own for one call (the OCR's single retry).
    """

    model_id: str

    async def ainvoke(
        self,
        messages: Sequence[BaseMessage],
        schema: type[T],
        *,
        timeout_s: float,
        tags: Sequence[str],
        callbacks: Sequence[BaseCallbackHandler] = (),
        temperature: float | None = None,
    ) -> T: ...


@dataclass(frozen=True)
class ModelSet:
    """One model per task, routed by ``QUIZTONIC_MODELS__<TASK>``
    (docs/models-and-costs.md#routing-per-task)."""

    generation: StructuredModel
    verification: StructuredModel
    judge: StructuredModel
    blind: StructuredModel  # blind check of undetermined options (docs/verification.md#blind-check)
    ocr: VisionModel | None = None  # OCR of pages without usable text (docs/ingestion.md#pdf)

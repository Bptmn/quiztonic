"""Model-access port: what the generation graph needs from an LLM, independent of the vendor."""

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
    ) -> T: ...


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
    generation: StructuredModel
    verification: StructuredModel
    judge: StructuredModel
    blind: StructuredModel  # blind check of undetermined options (DESIGN section 9.3)
    ocr: VisionModel | None = None  # OCR of PDF pages without usable text (DESIGN section 4.2)

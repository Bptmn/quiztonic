"""Model-access port: what the generation graph needs from an LLM, independent of the vendor."""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol, TypeVar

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


@dataclass(frozen=True)
class ModelSet:
    generation: StructuredModel
    verification: StructuredModel
    judge: StructuredModel
    blind: StructuredModel  # blind check of undetermined options (DESIGN section 9.3)

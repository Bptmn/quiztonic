"""Base class of the immutable domain models."""

from pydantic import BaseModel, ConfigDict


class FrozenModel(BaseModel):
    """Immutable domain value: a quiz, a document or a report never changes once built."""

    model_config = ConfigDict(frozen=True)

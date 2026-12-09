"""Quiz options and the distribution resolution rule."""

import math
from collections.abc import Mapping
from typing import Literal, Self, get_args

from pydantic import BaseModel, ConfigDict, Field, model_validator

Difficulty = Literal["easy", "medium", "hard"]
QuestionType = Literal["single", "multiple"]

# The levels in increasing order, the single list every layer reads.
DIFFICULTIES: tuple[Difficulty, ...] = get_args(Difficulty)
_QUESTION_TYPES: tuple[QuestionType, ...] = ("single", "multiple")
_SUM_TOLERANCE = 1e-6


def resolve_distribution[K: str](dist: Mapping[K, float], count: int) -> dict[K, int]:
    """Turn absolute counts or proportions into integer counts summing to ``count``.

    Integer values that already sum to ``count`` are kept. Otherwise the values must be
    proportions summing to 1 and are split by largest remainder (ties broken by key order).
    """
    if any(value < 0 for value in dist.values()):
        raise ValueError("distribution values must not be negative")
    if all(float(v).is_integer() for v in dist.values()) and sum(dist.values()) == count:
        return {key: int(value) for key, value in dist.items()}
    if abs(sum(dist.values()) - 1) > _SUM_TOLERANCE:
        raise ValueError(f"distribution must sum to {count} (counts) or 1 (proportions)")
    items = list(dist.items())
    result = {key: math.floor(value * count) for key, value in items}
    remainders = sorted(
        ((value * count - result[key], index, key) for index, (key, value) in enumerate(items)),
        key=lambda item: (-item[0], item[1]),
    )
    for _, _, key in remainders[: count - sum(result.values())]:
        result[key] += 1
    return result


class PageRange(BaseModel):
    model_config = ConfigDict(frozen=True, populate_by_name=True, extra="forbid")

    from_: int = Field(alias="from", ge=1)
    to: int

    @model_validator(mode="after")
    def _check_bounds(self) -> Self:
        if self.to < self.from_:
            raise ValueError("'to' must be greater than or equal to 'from'")
        return self


class Focus(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    pages: PageRange | None = None
    sections: list[str] | None = Field(default=None, min_length=1)

    @model_validator(mode="after")
    def _exactly_one(self) -> Self:
        if (self.pages is None) == (self.sections is None):
            raise ValueError("focus requires exactly one of 'pages' or 'sections'")
        return self


class QuizOptions(BaseModel):
    # Unknown fields are rejected (N-14): a misspelt option must not be silently ignored.
    model_config = ConfigDict(frozen=True, extra="forbid")

    count: int = Field(default=10, ge=1, le=20)
    difficulty: dict[Difficulty, float] = {"easy": 0.3, "medium": 0.5, "hard": 0.2}
    types: dict[QuestionType, float] = {"single": 1.0}
    focus: Focus | None = None
    language: Literal["fr", "en"] | None = None
    seed: int | None = None

    @model_validator(mode="after")
    def _check_distributions(self) -> Self:
        resolve_distribution(self.difficulty, self.count)
        resolve_distribution(self.types, self.count)
        return self

    def difficulty_counts(self) -> dict[Difficulty, int]:
        resolved = resolve_distribution(self.difficulty, self.count)
        return {key: resolved.get(key, 0) for key in DIFFICULTIES}

    def type_counts(self) -> dict[QuestionType, int]:
        resolved = resolve_distribution(self.types, self.count)
        return {key: resolved.get(key, 0) for key in _QUESTION_TYPES}

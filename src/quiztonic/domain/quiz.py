"""Quiz content: questions and their citations."""

from typing import Literal

from pydantic import BaseModel, ConfigDict

from quiztonic.domain.document import TextOrigin
from quiztonic.domain.options import Difficulty, QuestionType


class _Frozen(BaseModel):
    model_config = ConfigDict(frozen=True)


class Citation(_Frozen):
    passage_id: str
    page: int | None
    char_start: int
    char_end: int
    quote: str
    origin: TextOrigin
    supports_options: list[int]


class Question(_Frozen):
    id: str
    type: QuestionType
    difficulty: Difficulty
    stem: str
    options: list[str]
    correct_indices: list[int]
    explanation: str
    citations: list[Citation]


class Quiz(_Frozen):
    language: Literal["fr", "en"]
    questions: list[Question]

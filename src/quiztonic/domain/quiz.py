"""Quiz content: questions and their citations."""

from typing import Literal

from quiztonic.domain.base import FrozenModel
from quiztonic.domain.document import TextOrigin
from quiztonic.domain.options import Difficulty, QuestionType


class Citation(FrozenModel):
    passage_id: str
    page: int | None
    char_start: int
    char_end: int
    quote: str
    origin: TextOrigin
    supports_options: list[int]
    # The address of the web page the quote comes from (F-6); None for any other source.
    url: str | None = None


class Question(FrozenModel):
    id: str
    type: QuestionType
    difficulty: Difficulty
    stem: str
    options: list[str]
    correct_indices: list[int]
    explanation: str
    citations: list[Citation]


class Quiz(FrozenModel):
    language: Literal["fr", "en"]
    questions: list[Question]

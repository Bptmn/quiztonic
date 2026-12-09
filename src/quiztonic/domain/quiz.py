"""Quiz content: questions and their citations.

These models are part of the API response: they carry comments, not docstrings, because a
docstring would become a schema description and change the published OpenAPI contract.
"""

from typing import Literal

from quiztonic.domain.base import FrozenModel
from quiztonic.domain.document import TextOrigin
from quiztonic.domain.options import Difficulty, QuestionType

# Every delivered question has exactly this many options (enforced by generation/checks.py).
OPTION_COUNT = 4


# The quote that justifies one or more options (F-9, F-12). ``char_start`` and ``char_end`` are
# absolute, end-exclusive offsets in ``Document.text``, and ``quote`` is exactly that span;
# ``supports_options`` lists the indices of the options the quote bears on: a correct option it
# proves, or a distractor it rules out. A comment, not a docstring: a docstring would become the
# schema description in the public OpenAPI contract.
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
    # Where the quote starts in the video, as HH:MM:SS.mmm, for a subtitle file; the title of
    # the chapter it is in, for an EPUB book (F-41). None for any other source.
    timestamp: str | None = None
    chapter: str | None = None


# A verified multiple-choice question; ``correct_indices`` index into ``options``.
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

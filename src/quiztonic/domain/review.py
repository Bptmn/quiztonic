"""The owner's review of a generated quiz, saved by the demo's review mode (DESIGN C-new).

The demo page sends a ``ReviewSubmission``: the API response it received, the options it
requested, and the reviewer's verdict on every option, felt difficulty, defect tags and
comments. The server stores it as a ``ReviewRecord``, with a copy of the source and what it
knows of its own build. ``quiztonic reviews summary`` reads the records back.

Reviews hold the reviewer's own documents: they stay on the machine that made them, in a
folder git and Docker ignore, and never go into the benchmark or a versioned report.
"""

from datetime import datetime
from typing import Any, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from quiztonic.domain.options import Difficulty, QuizOptions
from quiztonic.domain.report import QuizResult

REVIEW_SCHEMA_VERSION: Literal[1] = 1

# The reviewer's verdict on one option: correct, incorrect, or not decidable from the document.
Verdict = Literal["correct", "incorrect", "undeterminable"]
VERDICTS: tuple[Verdict, ...] = ("correct", "incorrect", "undeterminable")

QuestionTag = Literal[
    "about_document_itself",  # title, author, genre, metadata
    "trivial_detail",  # no real subject, a detail without interest
    "ambiguous",
    "several_correct",
    "citation_does_not_prove",
    "badly_worded",
    "wrong_language",
    "guessable_without_text",
]
QUESTION_TAGS: tuple[QuestionTag, ...] = (
    "about_document_itself",
    "trivial_detail",
    "ambiguous",
    "several_correct",
    "citation_does_not_prove",
    "badly_worded",
    "wrong_language",
    "guessable_without_text",
)

QuizTag = Literal["repetitive", "incomplete_coverage", "too_easy_overall", "too_hard_overall"]
QUIZ_TAGS: tuple[QuizTag, ...] = (
    "repetitive",
    "incomplete_coverage",
    "too_easy_overall",
    "too_hard_overall",
)

SourceKind = Literal["file", "markdown", "url"]

_MAX_COMMENT_CHARS = 5000


class _ReviewModel(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class QuestionReview(_ReviewModel):
    question_id: str
    # The reviewer left the question out: it counts in no agreement or level figure.
    skipped: bool = False
    # One verdict per option, in the order of ``Question.options``.
    verdicts: list[Verdict]
    felt_difficulty: Difficulty | None = None
    tags: list[QuestionTag] = Field(default_factory=list)
    comment: str = Field(default="", max_length=_MAX_COMMENT_CHARS)

    @model_validator(mode="after")
    def _unique_tags(self) -> Self:
        if len(set(self.tags)) != len(self.tags):
            raise ValueError("a question tag is given twice")
        return self


class QuizReview(_ReviewModel):
    questions: list[QuestionReview]
    tags: list[QuizTag] = Field(default_factory=list)
    comment: str = Field(default="", max_length=_MAX_COMMENT_CHARS)

    @model_validator(mode="after")
    def _unique_tags(self) -> Self:
        if len(set(self.tags)) != len(self.tags):
            raise ValueError("a quiz tag is given twice")
        return self


class ReviewSubmission(_ReviewModel):
    """What the demo page sends: the source bytes, when there are any, come as a file part."""

    source_kind: SourceKind
    url: str | None = Field(default=None, max_length=2048)
    options: QuizOptions
    result: QuizResult
    review: QuizReview

    @model_validator(mode="after")
    def _consistent(self) -> Self:
        if (self.source_kind == "url") != (self.url is not None):
            raise ValueError("url is required for a web page source, and only for it")
        questions = self.result.quiz.questions
        reviews = self.review.questions
        if [q.id for q in questions] != [r.question_id for r in reviews]:
            raise ValueError("the review must cover every question of the quiz, in order")
        for question, review in zip(questions, reviews, strict=True):
            if len(review.verdicts) != len(question.options):
                raise ValueError(f"question {question.id}: one verdict per option is expected")
        return self


class StoredSource(_ReviewModel):
    kind: SourceKind
    # The name the browser gave the uploaded file, and its copy next to the record.
    filename: str | None = None
    stored_as: str | None = None
    sha256: str | None = None
    size_bytes: int | None = None
    url: str | None = None


class ServerInfo(_ReviewModel):
    version: str
    commit: str | None = None
    commit_dirty: bool | None = None
    # Non-secret settings that shape a quiz: models, reasoning efforts, generation, OCR.
    settings: dict[str, Any] = Field(default_factory=dict)


class ReviewRecord(_ReviewModel):
    schema_version: Literal[1] = REVIEW_SCHEMA_VERSION
    review_id: str
    saved_at: datetime
    source: StoredSource
    options: QuizOptions
    result: QuizResult
    review: QuizReview
    server: ServerInfo

"""Stored quizzes and the learner's attempts at them (docs/api.md#quiz-memory, C-66).

Each generated quiz is kept with the client key that made it, so that the key's owner can find
it again, review it and retake it. What is kept is the API response (the quiz, its quotes and
its report) and a few columns to list it, never the document itself: the quotes are the only
document text a stored quiz holds.

These models are part of the API response, where a class docstring is published as the schema
description: changing one changes the OpenAPI contract, so explanations here are comments.
"""

from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

from quiztonic.domain.base import FrozenModel
from quiztonic.domain.quiz import OPTION_COUNT, Quiz
from quiztonic.domain.report import QuizResult

SourceKind = Literal["text", "markdown", "url", "file"]
TITLE_MAX_CHARS = 120
# Bounds on what a client may send: a quiz has 20 questions at most (QuizOptions.count), with
# slack for a question answered again, and a question exactly OPTION_COUNT options.
MAX_ANSWERS = 50
OptionIndex = Annotated[int, Field(ge=0, le=OPTION_COUNT - 1)]


class AnswerIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    question_id: str = Field(max_length=64)
    # Indices of the options the learner ticked; empty when the answer was only shown.
    chosen: list[OptionIndex] = Field(default_factory=list, max_length=OPTION_COUNT)


class AttemptIn(BaseModel):
    """The learner's answers to a stored quiz; the server scores them against the key."""

    model_config = ConfigDict(extra="forbid")

    answers: list[AnswerIn] = Field(max_length=MAX_ANSWERS)


# One answer as scored by the server: ``correct`` when the ticked options are exactly the right
# ones.
class ScoredAnswer(FrozenModel):
    question_id: str
    chosen: list[int]
    correct: bool


# One go at a stored quiz: ``score`` right answers out of ``total`` questions of the quiz
# (unanswered questions count as wrong).
class Attempt(FrozenModel):
    id: str
    created_at: datetime
    score: int
    total: int
    answers: list[ScoredAnswer]


# One line of the list of stored quizzes. ``title`` is the file name, the page address, or the
# first line of a pasted text, cut at 120 characters.
class QuizSummary(FrozenModel):
    id: str
    created_at: datetime
    title: str
    source_kind: SourceKind
    language: Literal["fr", "en"]
    question_count: int
    cost_usd: float
    attempt_count: int
    last_score: int | None
    best_score: int | None


# A page of the list, newest first; ``next_cursor`` goes in ``cursor`` for the next page, null
# on the last one. ``retention_days``: how long the server keeps a quiz, null for until deleted.
class QuizPage(FrozenModel):
    items: list[QuizSummary]
    next_cursor: str | None
    retention_days: int | None


# A stored quiz in full: its summary, the API response it was delivered with, and its attempts,
# newest first.
class StoredQuiz(FrozenModel):
    summary: QuizSummary
    result: QuizResult
    attempts: list[Attempt]


# The response of the quiz generation endpoints: the quiz and its report, plus the id it is
# stored under, null when the server keeps no quizzes or could not store this one.
class QuizResponse(QuizResult):
    id: str | None = None


class UnknownQuestion(ValueError):
    """An answer names a question the quiz does not have."""


def score_attempt(quiz: Quiz, attempt: AttemptIn) -> tuple[int, list[ScoredAnswer]]:
    """The number of right answers and each answer scored. Raises ``UnknownQuestion`` for an
    answer to a question the quiz does not have; a question answered twice keeps its last
    answer."""
    by_id = {question.id: question for question in quiz.questions}
    latest: dict[str, AnswerIn] = {}
    for answer in attempt.answers:
        if answer.question_id not in by_id:
            raise UnknownQuestion(answer.question_id)
        latest[answer.question_id] = answer
    scored = [
        ScoredAnswer(
            question_id=question_id,
            chosen=sorted(set(answer.chosen)),
            correct=set(answer.chosen) == set(by_id[question_id].correct_indices),
        )
        for question_id, answer in latest.items()
    ]
    return sum(answer.correct for answer in scored), scored


def title_of(label: str) -> str:
    """The title a stored quiz is listed under: the first non-blank line of its label (a file
    name, a page address or a pasted text), without Markdown heading marks, cut at 120
    characters."""
    title = next((line.strip(" #\t") for line in label.splitlines() if line.strip(" #\t")), "")
    title = " ".join(title.split())
    if len(title) > TITLE_MAX_CHARS:
        title = title[: TITLE_MAX_CHARS - 1].rstrip() + "…"
    return title or "Untitled"

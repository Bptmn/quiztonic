"""The owner's review of a generated quiz, saved by the demo's review mode (DESIGN C-49).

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


def review_scores(submission: ReviewSubmission) -> dict[str, float]:
    """Aggregate figures of one review, safe to send as feedback on the quiz's trace.

    Numbers only, never a comment or a word of the document. Agreement compares each option's
    verdict with the answer the quiz claims, as ``quiztonic reviews summary`` does; skipped
    questions count nowhere. Empty when every question was skipped.
    """
    reviewed = [
        (question, review)
        for question, review in zip(
            submission.result.quiz.questions, submission.review.questions, strict=True
        )
        if not review.skipped
    ]
    if not reviewed:
        return {}
    options = agreed = answers_false = distractors_true = undeterminable = 0
    fully_agreed = felt = felt_matches = tags = 0
    for question, review in reviewed:
        correct = set(question.correct_indices)
        question_agrees = True
        for index, verdict in enumerate(review.verdicts):
            options += 1
            if verdict == "undeterminable":
                undeterminable += 1
                question_agrees = False
            elif (verdict == "correct") == (index in correct):
                agreed += 1
            else:
                question_agrees = False
                if index in correct:
                    answers_false += 1
                else:
                    distractors_true += 1
        fully_agreed += question_agrees
        if review.felt_difficulty is not None:
            felt += 1
            felt_matches += review.felt_difficulty == question.difficulty
        tags += len(review.tags)
    scores = {
        "review_questions": float(len(reviewed)),
        "review_question_agreement": fully_agreed / len(reviewed),
        "review_option_agreement": agreed / options,
        "review_answer_judged_false": float(answers_false),
        "review_distractor_judged_true": float(distractors_true),
        "review_undeterminable": float(undeterminable),
        "review_question_tags": float(tags),
        "review_quiz_tags": float(len(submission.review.tags)),
    }
    if felt:
        scores["review_level_match"] = felt_matches / felt
    return scores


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

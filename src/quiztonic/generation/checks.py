"""Deterministic prechecks on candidate questions, with citation resolution."""

from dataclasses import dataclass
from typing import Literal

from quiztonic.domain.document import Document
from quiztonic.domain.quiz import Citation
from quiztonic.generation.planner import Slot
from quiztonic.generation.schemas import CandidateQuestion
from quiztonic.ingestion.language import detect_fr_en
from quiztonic.ingestion.normalize import find_quote

FailureCode = Literal[
    "options_invalid",
    "key_invalid",
    "citation_not_found",
    "citation_out_of_focus",
    "answer_unsupported",
    "wrong_language",
    "faithfulness",
    "key_exact",
    "distractors_plausible",
    "difficulty_matches",
    "self_contained",
    "verifier_output_invalid",
    "generator_output_invalid",
    "timeout",
    "upstream_error",
    "duplicate",
]

_OPTION_COUNT = 4


@dataclass(frozen=True)
class Failure:
    code: FailureCode
    detail: str


@dataclass(frozen=True)
class AttemptRecord:
    """One generation attempt of a slot: its candidate and why it failed.

    ``candidate`` is ``None`` when the model call itself failed.
    """

    attempt: int
    candidate: CandidateQuestion | None
    failures: tuple[Failure, ...]


@dataclass(frozen=True)
class Outcome:
    accepted: bool
    failures: list[Failure]


def _normalized(option: str) -> str:
    return " ".join(option.split()).casefold()


def _check_options(candidate: CandidateQuestion) -> Failure | None:
    options = candidate.options
    if len(options) != _OPTION_COUNT:
        return Failure("options_invalid", f"expected {_OPTION_COUNT} options, got {len(options)}")
    for index, option in enumerate(options):
        if not option.strip():
            return Failure("options_invalid", f"option {index} is empty")
    seen: dict[str, int] = {}
    for index, option in enumerate(options):
        key = _normalized(option)
        if key in seen:
            return Failure("options_invalid", f"options {seen[key]} and {index} are identical")
        seen[key] = index
    return None


def _check_key(candidate: CandidateQuestion, slot: Slot) -> Failure | None:
    if candidate.type != slot.type:
        return Failure("key_invalid", f"type {candidate.type!r} does not match slot {slot.type!r}")
    correct = candidate.correct_indices
    if len(set(correct)) != len(correct):
        return Failure("key_invalid", "correct_indices contains duplicates")
    for index in correct:
        if not 0 <= index < _OPTION_COUNT:
            return Failure("key_invalid", f"correct index {index} is out of range")
    if candidate.type == "single":
        if len(correct) != 1:
            return Failure(
                "key_invalid", f"single question needs 1 correct index, got {len(correct)}"
            )
    else:
        if len(correct) < 2:
            return Failure("key_invalid", "multiple question needs at least 2 correct indices")
        if len(correct) >= _OPTION_COUNT:
            return Failure("key_invalid", "multiple question needs at least 1 incorrect option")
    for number, citation in enumerate(candidate.citations):
        for index in citation.supports_options:
            if not 0 <= index < _OPTION_COUNT:
                return Failure(
                    "key_invalid", f"citation {number} supports out-of-range option {index}"
                )
    return None


def precheck(
    candidate: CandidateQuestion,
    *,
    slot: Slot,
    document: Document,
    allowed_ids: set[str],
    focus_ids: set[str],
    language: Literal["fr", "en"] | None,
) -> list[Citation] | Failure:
    """Run the deterministic checks; return the resolved citations or the first failure."""
    failure = _check_options(candidate) or _check_key(candidate, slot)
    if failure is not None:
        return failure
    if not candidate.citations:
        return Failure("answer_unsupported", "no citation provided")

    resolved: list[Citation] = []
    for candidate_citation in candidate.citations:
        pid = candidate_citation.passage_id
        if pid not in allowed_ids:
            return Failure("citation_not_found", f"passage {pid} is not available")
        try:
            passage = document.passage(pid)
        except KeyError:
            return Failure("citation_not_found", f"passage {pid} does not exist")
        found = find_quote(document.passage_text(pid), candidate_citation.quote)
        if found is None:
            return Failure("citation_not_found", f"quote not found in passage {pid}")
        char_start = passage.start + found[0]
        char_end = passage.start + found[1]
        resolved.append(
            Citation(
                passage_id=pid,
                page=document.page_at(char_start),
                char_start=char_start,
                char_end=char_end,
                quote=document.text[char_start:char_end],
                origin=passage.origin,
                supports_options=list(candidate_citation.supports_options),
            )
        )

    for citation in resolved:
        if citation.passage_id not in focus_ids:
            return Failure(
                "citation_out_of_focus", f"passage {citation.passage_id} is out of focus"
            )

    supported = {index for citation in resolved for index in citation.supports_options}
    for index in candidate.correct_indices:
        if index not in supported:
            return Failure(
                "answer_unsupported", f"correct option {index} has no supporting citation"
            )

    if language is not None:
        text = candidate.stem + " " + " ".join(candidate.options)
        if detect_fr_en(text) != language:
            return Failure("wrong_language", f"question text is not in {language}")
    return resolved

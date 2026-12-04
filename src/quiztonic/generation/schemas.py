"""Structured-output schemas of the generator, verifier and blind solver (all fields required)."""

from typing import Literal

from pydantic import BaseModel


class CandidateCitation(BaseModel):
    passage_id: str
    quote: str
    supports_options: list[int]


class CandidateQuestion(BaseModel):
    type: Literal["single", "multiple"]
    stem: str
    options: list[str]
    correct_indices: list[int]
    explanation: str
    citations: list[CandidateCitation]


class CandidateBatch(BaseModel):
    """Batch generation (DESIGN C-37): one question per slot of the request, in slot order."""

    questions: list[CandidateQuestion]


class OptionVerdict(BaseModel):
    index: int
    status: Literal["correct", "incorrect", "not_determinable"]
    evidence_passage_ids: list[str]
    rationale: str


class CriterionVerdict(BaseModel):
    passed: bool
    rationale: str


class Verification(BaseModel):
    options: list[OptionVerdict]
    faithfulness: CriterionVerdict
    distractors_plausible: CriterionVerdict
    difficulty_matches: CriterionVerdict
    self_contained: CriterionVerdict


class BlindOption(BaseModel):
    index: int
    defensible: bool
    rationale: str


class BlindSolution(BaseModel):
    """The blind solver's judgement of every option, indexed as shown (shuffled)."""

    options: list[BlindOption]

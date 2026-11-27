"""Structured-output schemas for the generator and the verifier (strict: all fields required)."""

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

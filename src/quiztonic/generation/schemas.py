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


class GridFact(BaseModel):
    passage_id: str
    fact: str


class PlannedDistractor(BaseModel):
    option: str
    ruled_out_by_fact_a: bool
    ruled_out_by_fact_b: bool


class _HardGrid(BaseModel):
    """The plan of a hard question, filled before the question itself (DESIGN C-new)."""

    fact_a: GridFact
    fact_b: GridFact
    bridge: str
    distractor_plan: list[PlannedDistractor]


class HardCandidateQuestion(CandidateQuestion, _HardGrid):
    """A hard candidate that starts with its grid (setting ``hard_grid``, DESIGN C-new).

    The base order puts the grid's fields first in the JSON schema, so the model plans the two
    facts, their combination and each distractor's role before it writes the question. It is a
    ``CandidateQuestion``: everything after the grid precheck reads it as one.
    """


class CandidateBatch(BaseModel):
    """Batch generation (DESIGN C-38): one question per slot of the request, in slot order."""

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

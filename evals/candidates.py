"""Model candidates: replace one task's model (and reasoning effort) in the settings.

Used by the commands that re-run one stage with another model: ``replay-verifier``,
``answer-check`` and the quality bench's ``belebele`` and ``annotate-llm``. To compare models on
whole quizzes, run the quality bench once per configuration and compare the runs
(``quiztonic quality run`` then ``quiztonic quality compare``, DESIGN C-25).
"""

from typing import Literal

from pydantic import BaseModel, ConfigDict

from quiztonic.config import ReasoningEffort, Settings

CandidateTask = Literal["generation", "verification"]


class Candidate(BaseModel):
    """One model, with an optional reasoning effort, for a pipeline task."""

    model_config = ConfigDict(extra="forbid")

    model: str
    reasoning: ReasoningEffort | None = None

    @property
    def label(self) -> str:
        return self.model if self.reasoning is None else f"{self.model}@{self.reasoning}"


def apply_candidate(settings: Settings, task: CandidateTask, candidate: Candidate) -> Settings:
    """Copy ``settings`` with the task's model and reasoning effort replaced by the candidate's."""
    return settings.model_copy(
        update={
            "models": settings.models.model_copy(update={task: candidate.model}),
            "reasoning": settings.reasoning.model_copy(update={task: candidate.reasoning}),
        }
    )

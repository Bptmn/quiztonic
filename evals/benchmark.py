"""Model benchmark: candidate lists and per-task configuration overrides."""

import tomllib
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict

from quiztonic.config import ReasoningEffort, Settings, model_family

BenchmarkTask = Literal["generation", "verification"]


class Candidate(BaseModel):
    """One model (and optional reasoning effort) to benchmark for a task."""

    model_config = ConfigDict(extra="forbid")

    model: str
    reasoning: ReasoningEffort | None = None

    @property
    def label(self) -> str:
        return self.model if self.reasoning is None else f"{self.model}@{self.reasoning}"


def load_candidates(path: Path, task: BenchmarkTask) -> list[Candidate]:
    """Read the ``[[<task>]]`` tables of a TOML file; a missing table yields no candidate."""
    with path.open("rb") as handle:
        data = tomllib.load(handle)
    candidates = [Candidate.model_validate(row) for row in data.get(task, [])]
    seen: set[str] = set()
    for candidate in candidates:
        if candidate.label in seen:
            raise ValueError(f"duplicate {task} candidate {candidate.label!r} in {path}")
        seen.add(candidate.label)
    return candidates


def apply_candidate(settings: Settings, task: BenchmarkTask, candidate: Candidate) -> Settings:
    """Copy ``settings`` with the task's model and reasoning effort replaced by the candidate's."""
    return settings.model_copy(
        update={
            "models": settings.models.model_copy(update={task: candidate.model}),
            "reasoning": settings.reasoning.model_copy(update={task: candidate.reasoning}),
        }
    )


def candidate_exclusion(
    settings: Settings, task: BenchmarkTask, candidate: Candidate
) -> str | None:
    """Return the reason (in French) the candidate cannot run, or ``None`` when it can."""
    overridden = apply_candidate(settings, task, candidate)
    family = model_family(candidate.model)
    if family == model_family(settings.models.judge):
        return f"même famille que le juge ({family}) : le juge ne doit pas noter son propre modèle"
    generator = model_family(overridden.models.generation)
    verifier = model_family(overridden.models.verification)
    if generator == verifier and not settings.allow_same_family:
        return (
            f"la génération et la vérification partageraient la même famille ({generator}) : "
            "la règle de familles distinctes l'interdit"
        )
    return None

import pytest
from pydantic import ValidationError

from evals.candidates import Candidate, apply_candidate
from quiztonic.config import Settings


@pytest.fixture
def settings() -> Settings:
    return Settings(_env_file=None, openrouter_api_key="sk-or-test", api_key_hashes=["0" * 64])


def test_candidate_label_names_the_effort() -> None:
    assert Candidate(model="a/x").label == "a/x"
    assert Candidate(model="a/x", reasoning="low").label == "a/x@low"


def test_candidate_rejects_unknown_fields() -> None:
    with pytest.raises(ValidationError):
        Candidate.model_validate({"model": "a/x", "temperature": 0.2})


def test_apply_candidate_overrides_model_and_clears_inherited_effort() -> None:
    settings = Settings(
        _env_file=None,
        api_key_hashes=[],
        openrouter_api_key="k",
        reasoning={"generation": "high"},  # type: ignore[arg-type]
    )
    out = apply_candidate(settings, "generation", Candidate(model="deepseek/m"))
    assert out.models.generation == "deepseek/m" and out.reasoning.generation is None
    assert settings.models.generation == "anthropic/claude-haiku-5.5"
    assert settings.reasoning.generation == "high"


def test_apply_candidate_sets_the_candidate_effort(settings: Settings) -> None:
    out = apply_candidate(settings, "verification", Candidate(model="b/y", reasoning="low"))
    assert out.models.verification == "b/y" and out.reasoning.verification == "low"

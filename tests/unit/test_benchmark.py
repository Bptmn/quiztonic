from pathlib import Path

import pytest
from pydantic import ValidationError

from evals.benchmark import Candidate, apply_candidate, candidate_exclusion, load_candidates
from quiztonic.config import Settings


@pytest.fixture
def settings() -> Settings:
    return Settings(_env_file=None, openrouter_api_key="sk-or-test", api_key_hashes=["0" * 64])


def test_load_candidates_reads_the_task_table(tmp_path: Path) -> None:
    path = tmp_path / "c.toml"
    path.write_text(
        '[[generation]]\nmodel = "a/x"\n'
        '[[generation]]\nmodel = "a/x"\nreasoning = "low"\n'
        '[[verification]]\nmodel = "b/y"\n'
    )
    assert [c.label for c in load_candidates(path, "generation")] == ["a/x", "a/x@low"]
    assert [c.label for c in load_candidates(path, "verification")] == ["b/y"]


def test_load_candidates_returns_empty_for_a_missing_task(tmp_path: Path) -> None:
    path = tmp_path / "c.toml"
    path.write_text('[[generation]]\nmodel = "a/x"\n')
    assert load_candidates(path, "verification") == []


def test_load_candidates_rejects_unknown_keys(tmp_path: Path) -> None:
    path = tmp_path / "c.toml"
    path.write_text('[[generation]]\nmodel = "a/x"\ntemperature = 0.2\n')
    with pytest.raises(ValidationError):
        load_candidates(path, "generation")


def test_load_candidates_rejects_duplicate_labels(tmp_path: Path) -> None:
    path = tmp_path / "c.toml"
    path.write_text('[[generation]]\nmodel = "a/x"\n[[generation]]\nmodel = "a/x"\n')
    with pytest.raises(ValueError, match="a/x"):
        load_candidates(path, "generation")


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


def test_candidate_exclusion_family_rules(settings: Settings) -> None:
    assert candidate_exclusion(settings, "generation", Candidate(model="openai/z")) is not None
    assert candidate_exclusion(settings, "generation", Candidate(model="google/g")) is not None
    assert candidate_exclusion(settings, "verification", Candidate(model="anthropic/h")) is not None
    assert candidate_exclusion(settings, "verification", Candidate(model="google/h")) is not None
    assert candidate_exclusion(settings, "generation", Candidate(model="deepseek/m")) is None


def test_candidate_exclusion_honours_allow_same_family() -> None:
    settings = Settings(
        _env_file=None,
        openrouter_api_key="k",
        api_key_hashes=["0" * 64],
        allow_same_family=True,
    )
    assert candidate_exclusion(settings, "generation", Candidate(model="openai/z")) is None

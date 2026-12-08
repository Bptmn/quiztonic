"""Shared rule fragments (C-59): one source for the product prompts and the plain-LLM baseline."""

import hashlib
from importlib import resources

import pytest

from quiztonic.config import GenerationSettings
from quiztonic.generation.generator import system_rule_names, system_sections
from quiztonic.llm.prompts import expand, fragment, prompt_text, prompt_version

# SHA-256 of each prompt's assembled text when the rules moved into fragments (2026-12-08).
# Moving text between a prompt and its fragments must not change what a model reads, nor the
# prompt versions that runs, traces and ``config_hash`` record. A real change to a rule moves
# a pin: update it in the same commit as the rule, never to make a refactor pass.
ASSEMBLED_SHA256 = {
    "generation": "7ab801fb12295891b6cb76afeb9f787b3147eed30abd7175aadf7a0467a568c4",
    "generation_batch": "da2792a72a08778beccca0453bdbbe258244683fe7d727ca8bba777dfa8891ef",
    "verification": "d24dc2fa7f027861864e562f26ef6c26c18dc6985a9bc313ddd01365f8e616b2",
}


def _fragments(folder: str) -> list[str]:
    root = resources.files("quiztonic.llm") / "prompts" / folder
    return sorted(f"{folder}/{p.name.removesuffix('.md')}" for p in root.iterdir())


RULES = _fragments("rules")
VERIFY = _fragments("verify")


@pytest.mark.parametrize("name", sorted(ASSEMBLED_SHA256))
def test_assembled_prompt_is_byte_identical_to_the_text_before_the_split(name: str) -> None:
    text = prompt_text(name)
    assert hashlib.sha256(text.encode("utf-8")).hexdigest() == ASSEMBLED_SHA256[name]
    assert prompt_version(name) == ASSEMBLED_SHA256[name][:12]
    assert "@include" not in text


def test_the_fragment_folders_hold_the_expected_rules() -> None:
    assert RULES == [
        "rules/citations",
        "rules/difficulty",
        "rules/distractors",
        "rules/explanation",
        "rules/hard",
        "rules/options",
        "rules/positive_stem",
        "rules/stem",
        "rules/subject",
        "rules/support",
    ]
    assert VERIFY == ["verify/distractors", "verify/faithfulness", "verify/self_contained"]


@pytest.mark.parametrize("name", ["generation", "generation_batch"])
def test_generation_prompts_take_every_rule_from_the_fragments(name: str) -> None:
    raw = (resources.files("quiztonic.llm") / "prompts" / f"{name}.md").read_text("utf-8")
    for rule in RULES:
        assert raw.count(f"@include {rule}\n") == 1
        assert expand(f"@include {rule}") in prompt_text(name)
    # No copy of a rule outside the fragments: rule 7's opening only lives in its fragment.
    assert "Distractors (incorrect options) must be clearly wrong" not in raw


def test_verification_prompt_takes_its_shared_criteria_from_the_fragments() -> None:
    raw = (resources.files("quiztonic.llm") / "prompts" / "verification.md").read_text("utf-8")
    for criterion in VERIFY:
        assert raw.count(f"@include {criterion}\n") == 1


def test_an_include_is_a_whole_line_and_keeps_the_text_around_it() -> None:
    stem = expand("@include rules/stem")
    assert expand("before\n@include rules/stem\nafter") == f"before\n{stem}\nafter"
    assert expand("say @include rules/stem") == "say @include rules/stem"
    assert stem.startswith("1. The stem must be understandable without the document.")
    assert not stem.endswith("\n")


def test_system_sections_follow_the_settings() -> None:
    assert system_rule_names(GenerationSettings()) == ["deciding_quotes"]
    every = GenerationSettings(
        easy_distractors=True, hard_grid=True, deciding_quotes=True, guess_resistance=True
    )
    assert system_rule_names(every) == [
        "easy_distractors",
        "hard_grid",
        "deciding_quotes",
        "guess_resistance",
    ]
    assert system_sections(GenerationSettings(deciding_quotes=False)) == []
    assert system_sections(GenerationSettings()) == [fragment("deciding_quotes")]


# --- the plain-LLM baseline prompt ---------------------------------------------------------


def test_plain_prompt_holds_every_product_rule_fragment() -> None:
    from evals.bench import baseline as bl

    text = bl.prompt_text()
    missing = [name for name in [*RULES, *VERIFY] if expand(f"@include {name}") not in text]
    assert missing == []
    assert "@include" not in text and bl.PRODUCT_SECTIONS not in text


def test_plain_prompt_holds_the_rules_the_product_settings_append() -> None:
    from evals.bench import baseline as bl

    defaults = bl.prompt_text()
    for section in system_sections(GenerationSettings()):
        assert section in defaults
    assert fragment("deciding_quotes") in defaults  # C-55, on by default
    assert fragment("easy_distractors") not in defaults  # C-43, off by default
    with_easy = bl.prompt_text(GenerationSettings(easy_distractors=True))
    assert fragment("easy_distractors") in with_easy
    assert fragment("guess_resistance") not in defaults  # C-61, off by default
    with_guess = bl.prompt_text(GenerationSettings(guess_resistance=True))
    assert fragment("guess_resistance") in with_guess
    with pytest.raises(ValueError, match="hard grid"):
        bl.prompt_text(GenerationSettings(hard_grid=True))


def test_plain_prompt_version_tracks_the_assembled_text(monkeypatch: pytest.MonkeyPatch) -> None:
    from evals.bench import baseline as bl

    before = bl.prompt_version()
    assert before == hashlib.sha256(bl.prompt_text().encode("utf-8")).hexdigest()[:12]
    monkeypatch.setattr(bl, "product_sections", lambda settings=None: "another rule")
    assert bl.prompt_version() != before

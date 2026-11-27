import pytest

from quiztonic.llm.prompts import prompt_version, render

GENERATION_VARS = {
    "language": "fr",
    "question_type": "single",
    "difficulty": "easy",
    "difficulty_definition": "recall of one explicit fact",
    "passages": '<passage id="p-0001" page="1">x</passage>',
    "related_passages": "",
    "previous_attempt": "",
    "failures": "",
}
VERIFICATION_VARS = {
    "question": "Q?",
    "cited_passages": '<passage id="p-0001" page="1">x</passage>',
    "evidence": '<passage id="p-0002" page="2">y</passage>',
    "difficulty": "easy",
    "difficulty_definition": "recall of one explicit fact",
}


def test_render_substitutes_and_versions() -> None:
    msgs = render("generation", **GENERATION_VARS)
    assert msgs[0].type == "system" and msgs[1].type == "human"
    assert 'id="p-0001"' in str(msgs[1].content)
    assert len(prompt_version("generation")) == 12


@pytest.mark.parametrize("name", ["verification", "judge"])
def test_render_verification_and_judge(name: str) -> None:
    msgs = render(name, **VERIFICATION_VARS)  # type: ignore[arg-type]
    assert "p-0002" in str(msgs[1].content)
    assert "Q?" in str(msgs[1].content)
    assert len(prompt_version(name)) == 12


@pytest.mark.parametrize("name", ["generation", "verification", "judge"])
def test_system_part_treats_passages_as_data(name: str) -> None:
    vars_ = GENERATION_VARS if name == "generation" else VERIFICATION_VARS
    system = str(render(name, **vars_)[0].content)  # type: ignore[arg-type]
    assert "<passage>" in system and "never" in system.lower()


def test_missing_variable_raises_key_error() -> None:
    with pytest.raises(KeyError):
        render("generation", language="fr")


def test_generation_prompt_carries_the_rules() -> None:
    text = str(render("generation", **GENERATION_VARS)[0].content)
    for needle in (
        "verbatim",
        "all of the above",
        "none of the above",
        "at least 2",
        "according to",
    ):
        assert needle in text

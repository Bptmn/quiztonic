import pytest

from quiztonic.generation.generator import (
    DIFFICULTY_DEFINITIONS,
    DIFFICULTY_RUBRIC,
    rubric_version,
    target_definition,
)
from quiztonic.generation.schemas import (
    CandidateQuestion,
    HardCandidateQuestion,
    PlannedDistractor,
)
from quiztonic.llm.prompts import (
    fragment,
    prompt_text,
    prompt_version,
    render,
    with_cache_breakpoint,
    with_system_section,
    with_user_section,
)

GENERATION_VARS = {
    "language": "fr",
    "question_type": "single",
    "difficulty": "easy",
    "difficulty_definition": "recall of one explicit fact",
    "difficulty_rubric": DIFFICULTY_RUBRIC,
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


def test_generation_prompt_forbids_questions_about_the_document_itself() -> None:
    # Two smoke questions asked whether the invented document's facts were real
    # (docs/research/difficulty-levels.md §6.6); the batch prompt keeps the rules word for word.
    text = str(render("generation", **GENERATION_VARS)[0].content)
    assert "never about the document itself" in text
    assert "whether its facts are invented or real" in text


def test_difficulty_rubric_lists_every_level_from_the_definitions() -> None:
    lines = DIFFICULTY_RUBRIC.splitlines()
    assert lines == [f"- {level}: {text}" for level, text in DIFFICULTY_DEFINITIONS.items()]
    assert [line.split(":")[0] for line in lines] == ["- easy", "- medium", "- hard"]


@pytest.mark.parametrize("name", ["generation", "verification", "judge"])
def test_no_prompt_keeps_its_own_copy_of_a_difficulty_definition(name: str) -> None:
    # Single source of truth: the definitions only reach the prompts through DIFFICULTY_*.
    template = prompt_text(name)
    for definition in DIFFICULTY_DEFINITIONS.values():
        assert definition not in template
    assert "$difficulty_definition" in template


def test_generator_sees_the_whole_rubric() -> None:
    system = str(render("generation", **GENERATION_VARS)[0].content)
    assert DIFFICULTY_RUBRIC in system


@pytest.mark.parametrize("name", ["verification", "judge"])
def test_verifier_and_judge_check_only_the_target_definition(name: str) -> None:
    # Shown every level, the verifier classified paraphrased medium questions as easy (12b).
    template = prompt_text(name)
    assert "$difficulty_rubric" not in template
    system = str(render(name, **VERIFICATION_VARS)[0].content)  # type: ignore[arg-type]
    assert "(easy: recall of one explicit fact)" in system


def test_levels_are_defined_by_what_the_learner_does() -> None:
    # C-48 (docs/research/difficulty-levels.md): revised Bloom and Webb's DOK 1 to 3,
    # each level with features the prechecks and the report can check.
    easy, medium, hard = (DIFFICULTY_DEFINITIONS[d] for d in ("easy", "medium", "hard"))
    assert easy.startswith("recognition of one fact that the passages state explicitly in one")
    assert "two consecutive sentences at most" in easy and "reuse the sentence's words" in easy
    assert medium.startswith("comprehension or application of one passage")
    for feature in (
        "at most four consecutive words",
        "cause, consequence, purpose, comparison or order",
        "a new example or application",
        "linking two or more sentences",
        "One passage establishes the answer",
        "overlapping neighbour",
    ):
        assert feature in medium
    assert hard.startswith("analysis across passages")
    assert "at least two distinct, non-overlapping passages" in hard
    assert "each of these passages is needed" in hard
    assert "inside a single passage does not qualify" in hard
    assert "never restates a single sentence" in hard


def test_no_definition_names_another_level() -> None:
    # Shown another level's name, the verifier checked one level against the other.
    for definition in DIFFICULTY_DEFINITIONS.values():
        for level in ("easy", "medium", "hard"):
            assert level not in definition


def test_generation_prompt_carries_the_distractor_and_hard_question_rules() -> None:
    text = str(render("generation", **GENERATION_VARS)[0].content)
    for needle in (
        "mutually exclusive",
        "the passages do not settle",
        "ruled out by the stem's wording",
        "the explanation",
        "at least two facts that sit in at least two distinct passages that do not overlap",
        "a conclusion drawn inside one passage is not hard",
        "near-miss conclusions",
    ):
        assert needle in text


def test_generation_prompt_asks_for_rival_answers() -> None:
    # Guessability study (docs/research/guessability.md, option A): distractors that do not answer
    # the stem were the main common-sense cue; rule 11 (no inverted stem) stays alongside.
    text = str(render("generation", **GENERATION_VARS)[0].content)
    for needle in (
        "a rival answer to the exact question asked",
        "fits every word and presupposition of the stem",
        "A true statement that does not answer the question is not a distractor",
        "as if you had never seen the passages",
        "must not repeat a distinctive word or phrase of the stem",
        "each half appears in exactly two options",
        "Never write an inverted stem",
    ):
        assert needle in text


@pytest.mark.parametrize("name", ["verification", "judge"])
def test_verifier_and_judge_share_the_prd_criteria_c_and_d(name: str) -> None:
    text = str(render(name, **VERIFICATION_VARS)[0].content)  # type: ignore[arg-type]
    # (c) keeps the F-13 wording; the carve-out is not absolute (ruling R26).
    assert (
        "the incorrect options are of the same nature as the correct answers, neither absurd "
        "nor trivially false" in text
    )
    assert (
        "Being contradicted by the passages is required of a distractor and is not by itself a "
        "reason to fail (c)" in text
    )
    assert "never fail (c)" not in text
    # (d) is conformity to the target definition, not a floor.
    assert "no simpler and no more demanding than that definition" in text
    assert "not from the length or the framing of the stem" in text


def test_generation_prompt_says_how_to_reach_each_level() -> None:
    text = str(render("generation", **GENERATION_VARS)[0].content)
    guidance = text.split("How to reach each level:")[1].split("## Rules")[0]
    for level in ("easy", "medium", "hard"):
        assert f"- {level}:" in guidance
    assert "in your own words" in guidance
    assert "never from trick wording, an ambiguous key or obscure trivia" in text
    assert "no other passage except its overlapping neighbour" in guidance
    # The verifier checks the definition; the generator aims higher than its floor: a reworded
    # stated fact or a stated cause read as easy to the reference
    # (docs/research/difficulty-levels.md §6.4).
    assert "no single sentence of the passages answers, even in other words" in guidance
    assert (
        "Do not ask back a cause, a consequence or a fact that one sentence already gives"
        in guidance
    )
    assert "Cite every sentence the answer needs" in guidance
    assert "or equivalents in $language" not in text and "or equivalents in fr" in text


def test_target_definition_adds_the_multiple_note_to_easy_only() -> None:
    easy = DIFFICULTY_DEFINITIONS["easy"]
    assert target_definition("easy", "single") == easy
    assert target_definition("easy", "multiple") == (
        f"{easy}; for a multiple question, one explicit fact per correct option"
    )
    for level in ("medium", "hard"):
        for question_type in ("single", "multiple"):
            assert target_definition(level, question_type) == DIFFICULTY_DEFINITIONS[level]  # type: ignore[arg-type]


@pytest.mark.parametrize("name", ["verification", "judge"])
def test_verifier_and_judge_templates_never_mention_another_level(name: str) -> None:
    # Any mention of "easy" or "recall" made the verifier check medium questions against easy.
    template = prompt_text(name)
    assert "easy" not in template and "recall" not in template


def test_generator_knows_how_an_easy_multiple_question_looks() -> None:
    text = str(render("generation", **GENERATION_VARS)[0].content)
    easy = text.split("How to reach each level:")[1].split("- medium:")[0]
    assert "one stated fact per correct option" in easy


def test_rubric_version_covers_the_definitions_and_the_easy_multiple_note(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import quiztonic.generation.generator as generator

    before = rubric_version()
    assert len(before) == 12 and int(before, 16) >= 0
    monkeypatch.setitem(generator.DIFFICULTY_DEFINITIONS, "medium", "something else")
    after_definition = rubric_version()
    monkeypatch.setattr(generator, "EASY_MULTIPLE_NOTE", "another note")
    assert len({before, after_definition, rubric_version()}) == 3


def test_generation_prompt_forbids_option_numbers_in_explanations() -> None:
    # Integrators render options in their own order and format (letters, shuffled lists).
    template = prompt_text("generation")
    assert "never by a number, index or letter" in template


def test_generation_system_part_is_the_same_for_every_slot() -> None:
    # C-38: the slot's type and difficulty go to the user part, so the system part can
    # be cached once per document language.
    other = {
        **GENERATION_VARS,
        "question_type": "multiple",
        "difficulty": "hard",
        "difficulty_definition": "inference across passages",
    }
    first = render("generation", **GENERATION_VARS)
    second = render("generation", **other)
    assert first[0].content == second[0].content
    assert "Question type: multiple" in str(second[1].content)


def _rules(name: str) -> str:
    text = prompt_text(name)
    return text.split("## Rules\n", 1)[1].split("\nReturn only the structured object", 1)[0]


def test_batch_prompt_keeps_the_generation_rules_word_for_word() -> None:
    assert _rules("generation_batch") == _rules("generation")
    msgs = render(
        "generation_batch",
        language="fr",
        difficulty_rubric="- easy: x",
        slots="## Slot 1",
        count="1",
    )
    assert "## Slot 1" in str(msgs[1].content)


def test_cache_breakpoint_wraps_the_system_text_unchanged() -> None:
    msgs = render("generation", **GENERATION_VARS)
    marked = with_cache_breakpoint(msgs)
    block = marked[0].content[0]
    assert isinstance(block, dict)
    assert block == {
        "type": "text",
        "text": msgs[0].content,
        "cache_control": {"type": "ephemeral"},
    }
    assert marked[1] is msgs[1]


def test_easy_distractor_fragment_follows_the_easy_definition() -> None:
    # docs/research/quality-phase.md section 2.3: distractors of the same kind, taken from the
    # document.
    text = fragment("easy_distractors")
    assert text.startswith("## Distractors of easy questions")
    assert "---USER---" not in text and "$" not in text
    for needle in ("from the passages", "attach to something else", "same kind", "length"):
        assert needle in text
    assert len(prompt_version("easy_distractors")) == 12


def test_guess_resistance_fragment_targets_what_only_the_passages_settle() -> None:
    # evals/results/bench-v1/GENERATOR_SCREEN.md: the domain-knowledge share of guessable
    # questions (docs/research/guessability.md, section 3.4) had no rule.
    text = fragment("guess_resistance")
    assert text.startswith("## Questions that only the passages answer")
    assert "---USER---" not in text and "$" not in text
    for needle in ("has not read these passages", "general knowledge", "textbook answer"):
        assert needle in text
    assert len(prompt_version("guess_resistance")) == 12


def test_system_section_is_appended_to_the_system_text_only() -> None:
    msgs = render("generation", **GENERATION_VARS)
    extended = with_system_section(msgs, "## Extra")
    assert extended[0].content == f"{msgs[0].content}\n\n## Extra"
    assert extended[1] is msgs[1]
    with pytest.raises(TypeError):
        with_system_section(with_cache_breakpoint(msgs), "## Extra")


def test_user_section_is_appended_to_the_user_text_only() -> None:
    msgs = render("generation", **GENERATION_VARS)
    extended = with_user_section(msgs, "Extra")
    assert extended[-1].content == f"{msgs[-1].content}\n\nExtra"
    assert extended[0] is msgs[0]
    with pytest.raises(TypeError):
        with_user_section([msgs[0]], "Extra")


def test_verification_quotes_fragment_judges_the_quotes_alone() -> None:
    text = fragment("verification_quotes")
    assert text.startswith("## Faithfulness is judged on the quotes alone")
    assert "---USER---" not in text and "$" not in text
    for needle in (
        "Quotes shown to the learner",
        "faithfulness (a)",
        "missing element",
        "another passage",
    ):
        assert needle in text
    assert len(prompt_version("verification_quotes")) == 12


def test_hard_grid_fragment_names_every_grid_field_and_the_crossed_cases() -> None:
    text = fragment("hard_grid")
    assert text.startswith("## Hard questions: build the grid first")
    for field in HardCandidateQuestion.model_fields:
        if field not in CandidateQuestion.model_fields:
            assert f"`{field}`" in text
    for flag in PlannedDistractor.model_fields:
        assert f"`{flag}`" in text
    assert "wrong only because of fact B" in text and "wrong only because of fact A" in text
    assert "The stem gives neither fact" in text
    assert len(prompt_version("hard_grid")) == 12


def test_deciding_quotes_fragment_asks_for_the_deciding_whole_sentences() -> None:
    text = fragment("deciding_quotes")
    assert text.startswith("## Quotes that prove the whole answer")
    for needle in (
        "The learner sees your quotes, never the passages around them.",
        "Quote whole sentences",
        "next sentence or line",
        "announces a list with a colon",
        "at most three sentences",
    ):
        assert needle in text
    assert len(prompt_version("deciding_quotes")) == 12

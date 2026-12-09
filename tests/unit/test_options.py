import pytest
from pydantic import ValidationError

from quiztonic.domain.options import Focus, PageRange, QuizOptions, resolve_distribution


def test_counts_kept_when_they_sum_to_count() -> None:
    dist = {"easy": 3, "medium": 5, "hard": 2}
    assert resolve_distribution(dist, 10) == {"easy": 3, "medium": 5, "hard": 2}


def test_proportions_use_largest_remainder() -> None:
    dist = {"easy": 0.3, "medium": 0.5, "hard": 0.2}
    assert resolve_distribution(dist, 7) == {"easy": 2, "medium": 4, "hard": 1}
    assert sum(resolve_distribution({"single": 1 / 3, "multiple": 2 / 3}, 10).values()) == 10


@pytest.mark.parametrize(
    "dist", [{"easy": 3, "hard": 3}, {"easy": 0.5, "hard": 0.3}, {"easy": -1, "hard": 11}]
)
def test_inconsistent_distribution_rejected(dist: dict[str, float]) -> None:
    with pytest.raises(ValueError, match="distribution"):
        resolve_distribution(dist, 10)


def test_quiz_options_defaults_resolve_to_count() -> None:
    options = QuizOptions()
    assert options.count == 10
    assert options.difficulty_counts() == {"easy": 3, "medium": 5, "hard": 2}
    assert options.type_counts() == {"single": 10, "multiple": 0}


def test_quiz_options_fills_missing_keys_with_zero() -> None:
    options = QuizOptions(count=4, types={"multiple": 1.0})
    assert options.type_counts() == {"single": 0, "multiple": 4}


def test_quiz_options_validates_distributions_against_count() -> None:
    with pytest.raises(ValidationError):
        QuizOptions(count=10, difficulty={"easy": 3, "hard": 3})


@pytest.mark.parametrize("count", [0, 21])
def test_quiz_options_count_bounds(count: int) -> None:
    with pytest.raises(ValidationError):
        QuizOptions(count=count)


def test_focus_requires_exactly_one_criterion() -> None:
    with pytest.raises(ValidationError):
        Focus()
    with pytest.raises(ValidationError):
        Focus(pages={"from": 1, "to": 2}, sections=["A"])  # type: ignore[arg-type]


def test_page_range_rejects_inverted_bounds() -> None:
    with pytest.raises(ValidationError):
        PageRange.model_validate({"from": 5, "to": 2})


def test_page_range_accepts_alias_and_field_name() -> None:
    assert PageRange.model_validate({"from": 1, "to": 2}) == PageRange(from_=1, to=2)


def test_quiz_options_parses_request_body() -> None:
    options = QuizOptions.model_validate(
        {"count": 5, "focus": {"pages": {"from": 2, "to": 4}}, "language": "fr", "seed": 7}
    )
    assert options.focus is not None
    assert options.focus.pages == PageRange(from_=2, to=4)


@pytest.mark.parametrize(
    ("model", "data"),
    [
        (QuizOptions, {"count": 3, "difficulty_level": "hard"}),
        (Focus, {"sections": ["A"], "chapters": ["B"]}),
        (PageRange, {"from": 1, "to": 2, "step": 1}),
    ],
)
def test_unknown_option_fields_are_rejected(model: type, data: dict[str, object]) -> None:
    with pytest.raises(ValidationError) as info:
        model.model_validate(data)
    assert [e["type"] for e in info.value.errors()] == ["extra_forbidden"]

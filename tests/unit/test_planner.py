import random
from collections import Counter

import pytest

from quiztonic.domain.document import Document, DocumentStats, Page, Passage, Section
from quiztonic.domain.errors import FocusEmpty
from quiztonic.domain.options import Focus, PageRange
from quiztonic.generation.planner import (
    Zone,
    build_zones,
    coverage_at_n,
    distinct_passage_count,
    focus_passages,
    multiple_counts,
    overlapping_neighbours,
    passages_overlap,
    pick_replacement_zone,
    plan_slots,
    plannable_difficulty_counts,
    slot_id,
    zone_context,
)


def make_rng(seed: int) -> random.Random:
    return random.Random(seed)  # noqa: S311 - deterministic test RNG


def passages_of_lengths(lengths: list[int]) -> list[Passage]:
    passages: list[Passage] = []
    offset = 0
    for index, length in enumerate(lengths, start=1):
        passages.append(
            Passage(
                id=f"p-{index:04d}",
                start=offset,
                end=offset + length,
                page_start=None,
                page_end=None,
                section_id="s-001",
                origin="text_layer",
            )
        )
        offset += length
    return passages


def make_zones(count: int) -> list[Zone]:
    return [Zone(id=i, passage_ids=[f"p-{i}"], start=i * 10, end=i * 10 + 10) for i in range(count)]


def make_document() -> Document:
    text = "x" * 400
    return Document(
        text=text,
        source_type="pdf",
        pages=[
            Page(number=n, start=(n - 1) * 100, end=n * 100, origin="text_layer")
            for n in (1, 2, 3, 4)
        ],
        sections=[
            Section(id="s-001", title="Intro", level=1, start=0, end=100),
            Section(id="s-002", title="Phase  Claire", level=1, start=100, end=200),
            Section(id="s-003", title=None, level=1, start=200, end=400),
        ],
        passages=[
            Passage(
                id="p-0001",
                start=0,
                end=100,
                page_start=1,
                page_end=1,
                section_id="s-001",
                origin="text_layer",
            ),
            Passage(
                id="p-0002",
                start=100,
                end=200,
                page_start=2,
                page_end=2,
                section_id="s-002",
                origin="text_layer",
            ),
            Passage(
                id="p-0003",
                start=200,
                end=300,
                page_start=3,
                page_end=3,
                section_id="s-003",
                origin="text_layer",
            ),
            Passage(
                id="p-0004",
                start=300,
                end=400,
                page_start=3,
                page_end=4,
                section_id="s-003",
                origin="text_layer",
            ),
        ],
        language="fr",
        fingerprint="f",
        stats=DocumentStats(pages=4, chars=400, skipped_pages=[]),
    )


def test_zones_are_contiguous_balanced_and_non_empty():
    zones = build_zones(passages_of_lengths([1000] * 12), 4)
    assert [len(z.passage_ids) for z in zones] == [3, 3, 3, 3]
    assert [z.id for z in zones] == [0, 1, 2, 3]
    assert (zones[0].start, zones[0].end, zones[1].start) == (0, 3000, 3000)


def test_zones_never_empty_with_skewed_weights():
    passages = passages_of_lengths([10_000, 1, 1, 1, 10_000])
    zones = build_zones(passages, 4)
    assert len(zones) == 4
    flat = [pid for z in zones for pid in z.passage_ids]
    assert flat == [p.id for p in passages]
    assert all(z.passage_ids for z in zones)


def test_zones_empty_input():
    assert build_zones([], 3) == []


def test_fewer_passages_than_questions():
    zones = build_zones(passages_of_lengths([800, 900]), 10)
    assert len(zones) == 2
    slots = plan_slots(zones, {"easy": 4, "medium": 4, "hard": 2}, {"single": 10}, make_rng(0))
    assert len(slots) == 10
    assert {s.zone_id for s in slots} == {0, 1}
    assert [s.id for s in slots] == [f"s-{i:02d}" for i in range(1, 11)]


def test_plan_respects_counts_and_is_seeded():
    zones = make_zones(4)
    a = plan_slots(
        zones, {"easy": 3, "medium": 5, "hard": 2}, {"single": 7, "multiple": 3}, make_rng(42)
    )
    b = plan_slots(
        zones, {"easy": 3, "medium": 5, "hard": 2}, {"single": 7, "multiple": 3}, make_rng(42)
    )
    assert a == b
    assert Counter(s.difficulty for s in a) == {"easy": 3, "medium": 5, "hard": 2}
    assert Counter(s.type for s in a) == {"single": 7, "multiple": 3}
    assert [s.zone_id for s in a] == [i % 4 for i in range(10)]
    assert all(s.replacement_of is None for s in a)


def test_plan_gives_no_multiple_to_easy_and_most_to_hard():
    zones = make_zones(4)
    for seed in range(20):
        slots = plan_slots(
            zones, {"easy": 3, "medium": 5, "hard": 2}, {"single": 7, "multiple": 3}, make_rng(seed)
        )
        multiple = Counter(s.difficulty for s in slots if s.type == "multiple")
        assert multiple == {"hard": 1, "medium": 2}


@pytest.mark.parametrize(
    ("counts", "multiple", "expected"),
    [
        # The web app's default: 10 questions, a third multiple.
        ({"easy": 3, "medium": 5, "hard": 2}, 3, {"easy": 0, "medium": 2, "hard": 1}),
        # A hard preset asks half multiple, a medium preset a third.
        ({"easy": 0, "medium": 0, "hard": 10}, 5, {"easy": 0, "medium": 0, "hard": 5}),
        ({"easy": 0, "medium": 9, "hard": 0}, 3, {"easy": 0, "medium": 3, "hard": 0}),
        # A tie goes to hard; above the targets the surplus keeps the same proportions.
        ({"easy": 2, "medium": 3, "hard": 2}, 1, {"easy": 0, "medium": 0, "hard": 1}),
        ({"easy": 2, "medium": 6, "hard": 4}, 7, {"easy": 0, "medium": 3, "hard": 4}),
        # Easy only when every medium and hard slot is already multiple.
        ({"easy": 3, "medium": 2, "hard": 1}, 4, {"easy": 1, "medium": 2, "hard": 1}),
        ({"easy": 4, "medium": 0, "hard": 0}, 4, {"easy": 4, "medium": 0, "hard": 0}),
        ({"easy": 3, "medium": 5, "hard": 2}, 0, {"easy": 0, "medium": 0, "hard": 0}),
    ],
)
def test_multiple_counts(counts, multiple, expected):
    assert multiple_counts(counts, multiple) == expected


def test_multiple_counts_rejects_more_than_slots():
    with pytest.raises(ValueError, match="between 0"):
        multiple_counts({"easy": 1, "medium": 1, "hard": 0}, 3)


def test_plan_rejects_unequal_counts():
    with pytest.raises(ValueError, match="same total"):
        plan_slots(make_zones(2), {"easy": 3}, {"single": 2}, make_rng(0))


def test_slot_id_format():
    assert slot_id(1) == "s-01"
    assert slot_id(20) == "s-20"


def test_focus_none_returns_all():
    document = make_document()
    assert focus_passages(document, None) == document.passages


def test_focus_pages_and_sections():
    document = make_document()
    only_page_2 = focus_passages(document, Focus(pages=PageRange(from_=2, to=2)))
    assert [p.id for p in only_page_2] == ["p-0002"]
    overlap = focus_passages(document, Focus(pages=PageRange(from_=4, to=9)))
    assert [p.id for p in overlap] == ["p-0004"]
    by_title = focus_passages(document, Focus(sections=["phase claire", "nope"]))
    assert [p.id for p in by_title] == ["p-0002"]
    with pytest.raises(FocusEmpty):
        focus_passages(document, Focus(pages=PageRange(from_=10, to=12)))
    with pytest.raises(FocusEmpty, match="nope"):
        focus_passages(document, Focus(sections=["nope"]))


def test_focus_pages_on_document_without_pages():
    document = make_document().model_copy(update={"pages": []})
    with pytest.raises(FocusEmpty):
        focus_passages(document, Focus(pages=PageRange(from_=1, to=2)))


def test_untitled_sections_never_match():
    with pytest.raises(FocusEmpty):
        focus_passages(make_document(), Focus(sections=[""]))


def test_zone_context_returns_all_when_small():
    document = make_document()
    zone = Zone(id=0, passage_ids=["p-0001", "p-0002"], start=0, end=200)
    assert [p.id for p in zone_context(document, zone, make_rng(0))] == ["p-0001", "p-0002"]


def test_zone_context_window_is_contiguous_maximal_and_seeded():
    document = make_document()
    zone = Zone(id=0, passage_ids=[p.id for p in document.passages], start=0, end=400)
    seen = set()
    for seed in range(30):
        window = zone_context(document, zone, make_rng(seed), max_chars=250)
        assert zone_context(document, zone, make_rng(seed), max_chars=250) == window
        ids = tuple(p.id for p in window)
        assert len(ids) == 2
        seen.add(ids)
    assert len(seen) > 1
    assert seen <= {("p-0001", "p-0002"), ("p-0002", "p-0003"), ("p-0003", "p-0004")}


def test_zone_context_oversized_single_passage_still_returned():
    document = make_document()
    zone = Zone(id=0, passage_ids=["p-0001"], start=0, end=100)
    assert [p.id for p in zone_context(document, zone, make_rng(0), max_chars=10)] == ["p-0001"]


def test_replacement_zone_prefers_far_uncovered():
    zones_10 = make_zones(10)
    assert pick_replacement_zone(zones_10, {0: 1, 1: 1, 2: 1}, failed_zones=set()) == 9
    assert (
        pick_replacement_zone(zones_10, dict.fromkeys(range(10), 1) | {3: 0}, failed_zones=set())
        == 3
    )


def test_replacement_zone_skips_failed_zones():
    zones_4 = make_zones(4)
    assert pick_replacement_zone(zones_4, {1: 1, 2: 1, 3: 1}, failed_zones={0}) == 1
    assert pick_replacement_zone(zones_4, {}, failed_zones={0, 1, 2, 3}) == 0
    assert pick_replacement_zone(zones_4, {}, failed_zones={0}) == 1


def test_coverage_at_n():
    assert coverage_at_n((0, 1000), [10, 120, 950], 10) == pytest.approx(0.3)
    assert coverage_at_n((0, 1000), [], 0) == 0.0


def test_coverage_at_n_edges():
    assert coverage_at_n((0, 1000), [1000, -1, 5000], 10) == 0.0
    assert coverage_at_n((0, 1000), [999], 10) == pytest.approx(0.1)
    assert coverage_at_n((100, 100), [100], 5) == 0.0
    assert coverage_at_n((100, 200), [100, 199], 2) == 1.0


def test_coverage_at_n_uses_exact_bucket_boundaries():
    # 8 * 14 // 18 == 6 and 9 * 14 // 18 == 7: two distinct zones. Float bucketing puts offset 9
    # in zone 6 (9 / (18 / 14) == 6.999999999999999) and would count only one.
    assert coverage_at_n((0, 18), [8, 9], 14) == pytest.approx(2 / 14)


# --- distinct passages and the short-document rule (C-48) ------------------------------


def overlapping(lengths: list[int], overlap: int) -> list[Passage]:
    """Passages of one section whose neighbours share ``overlap`` characters (§4.4)."""
    passages = passages_of_lengths(lengths)
    return [
        p.model_copy(update={"start": p.start - overlap * index}) if index else p
        for index, p in enumerate(passages)
    ]


def test_distinct_passage_count_counts_overlapping_neighbours_once():
    assert distinct_passage_count([]) == 0
    assert distinct_passage_count(passages_of_lengths([100])) == 1
    assert distinct_passage_count(passages_of_lengths([100, 100])) == 2
    two = overlapping([100, 100], 20)
    assert passages_overlap(two[0], two[1])
    assert distinct_passage_count(two) == 1
    # p-0001 and p-0003 never touch: three overlapping neighbours still give two.
    assert distinct_passage_count(overlapping([100, 100, 100], 20)) == 2


def test_overlapping_neighbours_of_a_zone():
    document = make_document()
    passages = overlapping([100, 100, 100, 100], 20)
    document = document.model_copy(update={"passages": passages})
    assert overlapping_neighbours(document, ["p-0002"]) == {"p-0001", "p-0003"}
    assert overlapping_neighbours(document, ["p-0002", "p-0003"]) == {"p-0001", "p-0004"}
    assert overlapping_neighbours(make_document(), ["p-0002"]) == set()


def test_hard_becomes_medium_without_two_distinct_passages():
    counts = {"easy": 1, "medium": 2, "hard": 3}
    planned, downgraded = plannable_difficulty_counts(counts, passages_of_lengths([100]))
    assert (planned, downgraded) == ({"easy": 1, "medium": 5, "hard": 0}, True)
    planned, downgraded = plannable_difficulty_counts(counts, overlapping([100, 100], 20))
    assert downgraded and planned["hard"] == 0
    assert plannable_difficulty_counts(counts, passages_of_lengths([100, 100])) == (counts, False)
    no_hard = {"easy": 1, "medium": 2, "hard": 0}
    assert plannable_difficulty_counts(no_hard, passages_of_lengths([100])) == (no_hard, False)

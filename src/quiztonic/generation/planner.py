"""Deterministic coverage planner: focus, zones, slots, zone context and Coverage@N
(docs/retrieval.md#coverage-plan).

Coverage is planned, not retrieved: the focus passages are cut into one contiguous zone per
question, and every slot is pinned to a zone. Given the same seed, the plan is the same.
"""

import math
import random
from collections.abc import Mapping, Sequence

from pydantic import BaseModel, ConfigDict

from quiztonic.domain.document import Document, Passage
from quiztonic.domain.errors import FocusEmpty
from quiztonic.domain.options import DIFFICULTIES, Difficulty, Focus, QuestionType

# docs/retrieval.md#coverage-plan: 6 000 estimated tokens of 4 characters.
ZONE_CONTEXT_MAX_CHARS = 24_000
# C-new: the share of multiple-answer questions each level aims at. A multiple question is
# scored all or nothing and is much harder to guess, so it goes to hard questions first, then to
# medium ones, and to easy ones only when the request leaves no other slot.
MULTIPLE_TARGETS: dict[Difficulty, float] = {"easy": 0.0, "medium": 1 / 3, "hard": 1 / 2}


class Zone(BaseModel):
    """A contiguous run of focus passages; ``start`` and ``end`` are offsets in the text."""

    model_config = ConfigDict(frozen=True)

    id: int
    passage_ids: list[str]
    start: int
    end: int


class Slot(BaseModel):
    """One question to write: its zone, difficulty and type; ``replacement_of`` names the
    failed slot a replacement stands in for."""

    model_config = ConfigDict(frozen=True)

    id: str
    zone_id: int
    difficulty: Difficulty
    type: QuestionType
    replacement_of: str | None = None


def slot_id(n: int) -> str:
    """Return the slot identifier for the 1-based position ``n`` (``s-01``, ``s-02``, ...)."""
    return f"s-{n:02d}"


def _normalize_title(title: str) -> str:
    return " ".join(title.split()).casefold()


def focus_passages(document: Document, focus: Focus | None) -> list[Passage]:
    """Return the passages selected by ``focus`` (all of them when there is no focus)."""
    if focus is None:
        return list(document.passages)
    if focus.pages is not None:
        if not document.pages:
            raise FocusEmpty("page focus requires a document with pages")
        low, high = focus.pages.from_, focus.pages.to
        selected = [
            p
            for p in document.passages
            if p.page_start is not None
            and p.page_start <= high
            and (p.page_end if p.page_end is not None else p.page_start) >= low
        ]
        if not selected:
            raise FocusEmpty(f"no passage found on pages {low}-{high}")
        return selected
    requested = focus.sections or []
    wanted = {_normalize_title(title) for title in requested}
    section_ids = {
        s.id
        for s in document.sections
        if s.title is not None and _normalize_title(s.title) in wanted
    }
    selected = [p for p in document.passages if p.section_id in section_ids]
    if not selected:
        raise FocusEmpty(f"no section matches: {', '.join(requested)}")
    return selected


def build_zones(passages: Sequence[Passage], n: int) -> list[Zone]:
    """Split ``passages`` into ``min(n, len(passages))`` contiguous, non-empty zones.

    Each passage goes to the zone containing its midpoint on the cumulative character axis, so
    zones carry roughly equal character weight.
    """
    count = len(passages)
    zone_count = min(n, count)
    if zone_count <= 0:
        return []
    total = sum(p.end - p.start for p in passages)
    assigned: list[int] = []
    cumulative = 0
    for index, passage in enumerate(passages):
        weight = passage.end - passage.start
        if total > 0:
            midpoint = cumulative + weight / 2
            zone = min(zone_count - 1, math.floor(midpoint / total * zone_count))
        else:
            zone = min(zone_count - 1, index * zone_count // count)
        assigned.append(zone)
        cumulative += weight
    # Rebalance so that no zone is empty: leave room for the zones still to come, then never
    # skip a zone. Both bounds are monotonic, so order and contiguity are preserved.
    for index in range(count):
        assigned[index] = max(assigned[index], zone_count - (count - index))
    assigned[0] = 0
    for index in range(1, count):
        assigned[index] = min(assigned[index], assigned[index - 1] + 1)
    zones: list[Zone] = []
    for zone_id in range(zone_count):
        members = [p for p, zone in zip(passages, assigned, strict=True) if zone == zone_id]
        zones.append(
            Zone(
                id=zone_id,
                passage_ids=[p.id for p in members],
                start=members[0].start,
                end=members[-1].end,
            )
        )
    return zones


def multiple_counts(
    difficulty_counts: Mapping[Difficulty, int], multiple: int
) -> dict[Difficulty, int]:
    """How many of each level's slots get the ``multiple`` type (C-new).

    The total is the requested one; only its spread over the levels is chosen here. Each
    multiple goes to the level furthest below its target share (``MULTIPLE_TARGETS``), hard
    before medium on a tie, while that level has a free slot. Easy gets one only when every
    medium and hard slot is already multiple.
    """
    counts = {d: difficulty_counts.get(d, 0) for d in DIFFICULTIES}
    if not 0 <= multiple <= sum(counts.values()):
        raise ValueError("multiple must be between 0 and the number of slots")
    assigned: dict[Difficulty, int] = dict.fromkeys(DIFFICULTIES, 0)
    preference: tuple[Difficulty, ...] = ("hard", "medium")
    for _ in range(multiple):
        open_levels = [d for d in preference if assigned[d] < counts[d]]
        if open_levels:
            level = min(
                open_levels,
                key=lambda d: (
                    assigned[d] / (counts[d] * MULTIPLE_TARGETS[d]),
                    preference.index(d),
                ),
            )
        else:
            level = "easy"
        assigned[level] += 1
    return assigned


def plan_slots(
    zones: Sequence[Zone],
    difficulty_counts: Mapping[Difficulty, int],
    type_counts: Mapping[QuestionType, int],
    rng: random.Random,
) -> list[Slot]:
    """Shuffle the difficulties, give each level its share of ``multiple`` questions
    (``multiple_counts``, the slots picked at random within the level), and deal the slots over
    the zones in turn (slot ``i`` goes to zone ``i mod len(zones)``)."""
    if sum(difficulty_counts.values()) != sum(type_counts.values()):
        raise ValueError("difficulty and type counts must sum to the same total")
    difficulties = [d for d in DIFFICULTIES for _ in range(difficulty_counts.get(d, 0))]
    if difficulties and not zones:
        raise ValueError("cannot plan slots without zones")
    rng.shuffle(difficulties)
    per_level = multiple_counts(difficulty_counts, type_counts.get("multiple", 0))
    types: list[QuestionType] = ["single"] * len(difficulties)
    for level in DIFFICULTIES:
        positions = [i for i, d in enumerate(difficulties) if d == level]
        for index in rng.sample(positions, per_level[level]):
            types[index] = "multiple"
    return [
        Slot(
            id=slot_id(index + 1),
            zone_id=zones[index % len(zones)].id,
            difficulty=difficulty,
            type=question_type,
        )
        for index, (difficulty, question_type) in enumerate(zip(difficulties, types, strict=True))
    ]


def passages_overlap(a: Passage, b: Passage) -> bool:
    """Whether two passages share characters (neighbours of one section overlap,
    docs/ingestion.md#sections-and-passages)."""
    return a.start < b.end and b.start < a.end


def distinct_passage_count(passages: Sequence[Passage]) -> int:
    """The largest number of ``passages`` that pairwise do not overlap.

    Overlapping neighbours count once: a hard question needs facts from at least two distinct
    passages (C-48). Greedy by end offset, which is optimal for intervals.
    """
    count = 0
    last_end: int | None = None
    for passage in sorted(passages, key=lambda p: (p.end, p.start)):
        if last_end is None or passage.start >= last_end:
            count += 1
            last_end = passage.end
    return count


def overlapping_neighbours(document: Document, passage_ids: Sequence[str]) -> set[str]:
    """Passages outside ``passage_ids`` that overlap one of them."""
    wanted = set(passage_ids)
    members = [document.passage(pid) for pid in wanted]
    return {
        other.id
        for other in document.passages
        if other.id not in wanted and any(passages_overlap(other, p) for p in members)
    }


def plannable_difficulty_counts(
    counts: Mapping[Difficulty, int], passages: Sequence[Passage]
) -> tuple[dict[Difficulty, int], bool]:
    """``counts`` with hard turned into medium when ``passages`` hold no two distinct passages.

    A hard question combines facts from at least two non-overlapping passages; a document (or a
    focus) without them cannot give one, so its hard slots are planned as medium (warning
    ``hard_as_medium``). The second value says whether that happened.
    """
    planned: dict[Difficulty, int] = {d: counts.get(d, 0) for d in DIFFICULTIES}
    if planned["hard"] == 0 or distinct_passage_count(passages) >= 2:
        return planned, False
    planned["medium"] += planned["hard"]
    planned["hard"] = 0
    return planned, True


def zone_context(
    document: Document, zone: Zone, rng: random.Random, max_chars: int = ZONE_CONTEXT_MAX_CHARS
) -> list[Passage]:
    """Return the zone's passages, or a longest contiguous window of them within ``max_chars``.

    A single passage larger than ``max_chars`` is still returned on its own.
    """
    passages = [document.passage(pid) for pid in zone.passage_ids]
    sizes = [p.end - p.start for p in passages]
    if sum(sizes) <= max_chars:
        return passages
    first = rng.randrange(len(passages))
    last = first + 1
    used = sizes[first]
    while last < len(passages) and used + sizes[last] <= max_chars:
        used += sizes[last]
        last += 1
    while first > 0 and used + sizes[first - 1] <= max_chars:
        first -= 1
        used += sizes[first]
    return passages[first:last]


def pick_replacement_zone(
    zones: Sequence[Zone],
    accepted_per_zone: Mapping[int, int],
    failed_zones: set[int],
) -> int:
    """Choose the zone that should receive a replacement slot.

    A zone where a slot already failed is avoided while another one is open. Among open zones
    without an accepted question, the one farthest from every covered zone wins (the lowest id
    when none is covered yet, or on a tie); when every open zone is covered, the least covered
    one does.
    """
    if not zones:
        raise ValueError("no zones to choose from")
    ids = sorted(z.id for z in zones)
    covered = [i for i in ids if accepted_per_zone.get(i, 0) > 0]
    open_ids = [i for i in ids if i not in failed_zones]
    uncovered = [i for i in open_ids if accepted_per_zone.get(i, 0) == 0]
    if uncovered:
        if not covered:
            return uncovered[0]
        return max(uncovered, key=lambda i: (min(abs(i - c) for c in covered), -i))
    pool = open_ids or ids
    return min(pool, key=lambda i: (accepted_per_zone.get(i, 0), i))


def coverage_at_n(span: tuple[int, int], cited_offsets: Sequence[int], n: int) -> float:
    """Return the fraction of the ``n`` equal zones of ``span`` hit by at least one offset."""
    start, end = span
    if n <= 0 or end <= start:
        return 0.0
    hit = {
        min(n - 1, (offset - start) * n // (end - start))
        for offset in cited_offsets
        if start <= offset < end
    }
    return len(hit) / n


__all__ = [
    "Slot",
    "Zone",
    "build_zones",
    "coverage_at_n",
    "distinct_passage_count",
    "focus_passages",
    "multiple_counts",
    "overlapping_neighbours",
    "passages_overlap",
    "pick_replacement_zone",
    "plan_slots",
    "plannable_difficulty_counts",
    "slot_id",
    "zone_context",
]

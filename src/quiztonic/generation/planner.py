"""Deterministic coverage planner: focus, zones, slots, zone context and Coverage@N."""

import math
import random
from collections.abc import Mapping, Sequence

from pydantic import BaseModel, ConfigDict

from quiztonic.domain.document import Document, Passage
from quiztonic.domain.errors import FocusEmpty
from quiztonic.domain.options import Difficulty, Focus, QuestionType

_DIFFICULTY_ORDER: tuple[Difficulty, ...] = ("easy", "medium", "hard")
_TYPE_ORDER: tuple[QuestionType, ...] = ("single", "multiple")


class Zone(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: int
    passage_ids: list[str]
    start: int
    end: int


class Slot(BaseModel):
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


def plan_slots(
    zones: Sequence[Zone],
    difficulty_counts: Mapping[Difficulty, int],
    type_counts: Mapping[QuestionType, int],
    rng: random.Random,
) -> list[Slot]:
    """Shuffle difficulties and types independently, pair them, and spread slots over zones."""
    if sum(difficulty_counts.values()) != sum(type_counts.values()):
        raise ValueError("difficulty and type counts must sum to the same total")
    difficulties = [d for d in _DIFFICULTY_ORDER for _ in range(difficulty_counts.get(d, 0))]
    types = [t for t in _TYPE_ORDER for _ in range(type_counts.get(t, 0))]
    if difficulties and not zones:
        raise ValueError("cannot plan slots without zones")
    rng.shuffle(difficulties)
    rng.shuffle(types)
    return [
        Slot(
            id=slot_id(index + 1),
            zone_id=zones[index % len(zones)].id,
            difficulty=difficulty,
            type=question_type,
        )
        for index, (difficulty, question_type) in enumerate(zip(difficulties, types, strict=True))
    ]


def zone_context(
    document: Document, zone: Zone, rng: random.Random, max_chars: int = 24_000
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

    When no zone is covered yet, the smallest open uncovered zone id is returned.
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
    "focus_passages",
    "pick_replacement_zone",
    "plan_slots",
    "slot_id",
    "zone_context",
]

"""Generator call: zone context (plus related passages for hard slots) to a candidate question.

Also the single source of the difficulty definitions (F-10) that the generation,
verification and judge prompts render.
"""

import hashlib
import json
import random
from collections.abc import Sequence
from typing import Literal

from langchain_core.messages import BaseMessage

from quiztonic.config import GenerationSettings
from quiztonic.domain.document import Document
from quiztonic.domain.options import Difficulty, QuestionType
from quiztonic.generation.checks import Failure
from quiztonic.generation.planner import Slot, overlapping_neighbours, zone_context
from quiztonic.generation.runtime import GenerationContext
from quiztonic.generation.schemas import CandidateBatch, CandidateQuestion, HardCandidateQuestion
from quiztonic.llm.prompts import fragment, render, with_cache_breakpoint, with_system_section

# Passages retrieved near the zone's centroid for a hard slot, the material of its second fact.
RELATED_PASSAGES_K = 3
# docs/retrieval.md#coverage-plan: 6 000 estimated tokens of 4 characters.
ZONE_CONTEXT_MAX_CHARS = 24_000

# F-10 definitions (C-48, docs/research/difficulty-levels.md): what the learner must
# do (revised Bloom, Webb's depth of knowledge 1 to 3), with features the prechecks and the
# report can check. The single source of the difficulty rubric: the generation prompt renders
# all of them (DIFFICULTY_RUBRIC), the verification and judge prompts the target level's text
# only. No definition names another level: when one did, the verifier judged questions against
# the level it named.
DIFFICULTY_DEFINITIONS: dict[Difficulty, str] = {
    "easy": (
        "recognition of one fact that the passages state explicitly in one sentence (two "
        "consecutive sentences at most): the stem asks for that fact directly and the correct "
        "option may reuse the sentence's words; no rephrasing, no second fact and no conclusion "
        "is needed"
    ),
    "medium": (
        "comprehension or application of one passage: the learner must understand the passage, "
        "not spot its words, through at least one of (a) the fact stated in other words (the "
        "stem and the correct option copy at most four consecutive words of the passage, names "
        "and technical terms aside), (b) a relation the passage explains (cause, consequence, "
        "purpose, comparison or order), (c) a new example or application of a rule or "
        "definition the passage gives, (d) linking two or more sentences of the passage. One "
        "passage establishes the answer; a second cited passage may only be its overlapping "
        "neighbour"
    ),
    "hard": (
        "analysis across passages: the learner must combine at least two facts that sit in at "
        "least two distinct, non-overlapping passages, as a chain of facts, a conclusion that "
        "no sentence states, or a fine distinction between close notions explained in "
        "different passages; each of these passages is needed. A conclusion drawn inside a "
        "single passage does not qualify, and the correct option never restates a single "
        "sentence"
    ),
}
DIFFICULTY_RUBRIC = "\n".join(
    f"- {level}: {definition}" for level, definition in DIFFICULTY_DEFINITIONS.items()
)
EASY_MULTIPLE_NOTE = "for a multiple question, one explicit fact per correct option"

SystemRule = Literal["easy_distractors", "hard_grid", "deciding_quotes", "guess_resistance"]


def target_definition(difficulty: Difficulty, question_type: QuestionType) -> str:
    """Definition of the target level, as the generator, the verifier and the judge see it.

    An easy ``multiple`` question has at least two correct options (F-37), hence one fact per
    correct option. The note is shown for that case only: any mention of the easy level in the
    verifier's prompt made it check medium questions against easy.
    """
    definition = DIFFICULTY_DEFINITIONS[difficulty]
    if difficulty == "easy" and question_type == "multiple":
        return f"{definition}; {EASY_MULTIPLE_NOTE}"
    return definition


def rubric_version() -> str:
    """First 12 hex characters of the SHA-256 of the difficulty texts injected into prompts.

    The definitions and the easy multiple note live here, outside the prompt templates hashed by
    ``prompt_version``: reports, the evaluation config hash and trace metadata carry this too.
    """
    payload = json.dumps(
        {"definitions": DIFFICULTY_DEFINITIONS, "easy_multiple_note": EASY_MULTIPLE_NOTE},
        sort_keys=True,
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:12]


def format_passage(document: Document, passage_id: str) -> str:
    """Wrap a passage for a prompt: ``<passage id="p-0007" page="3">text</passage>``.

    The ``page`` attribute is omitted when the passage has no page (text and Markdown).
    """
    passage = document.passage(passage_id)
    page = f' page="{passage.page_start}"' if passage.page_start is not None else ""
    return f'<passage id="{passage.id}"{page}>{document.passage_text(passage.id)}</passage>'


def _format_failures(failures: Sequence[Failure]) -> str:
    return "\n".join(f"- {failure.code}: {failure.detail}" for failure in failures)


def _slot_passages(ctx: GenerationContext, slot: Slot) -> tuple[str, str]:
    """Main passages (the zone window) and related passages (hard slots) of ``slot``."""
    zone = next(z for z in ctx.zones if z.id == slot.zone_id)
    # Per-slot RNG derived from the seed: the window does not depend on the order of the calls.
    window_rng = random.Random(f"{ctx.options.seed}:{slot.id}")  # noqa: S311 - not crypto
    passages = zone_context(ctx.document, zone, window_rng, max_chars=ZONE_CONTEXT_MAX_CHARS)
    related_ids: list[str] = []
    if slot.difficulty == "hard":
        # A related passage does not overlap the zone when the focus allows it: with a main
        # passage, it gives the hard question the two distinct passages its precheck asks for
        # (C-48). A tiny focus may hold only the zone's neighbours: they still serve.
        centroid = ctx.index.centroid(zone.passage_ids)
        zone_ids = set(zone.passage_ids)
        neighbours = overlapping_neighbours(ctx.document, zone.passage_ids)
        hits = ctx.index.search(
            centroid, k=RELATED_PASSAGES_K, allowed=ctx.focus_ids, exclude=zone_ids | neighbours
        ) or ctx.index.search(
            centroid, k=RELATED_PASSAGES_K, allowed=ctx.focus_ids, exclude=zone_ids
        )
        related_ids = [passage_id for passage_id, _ in hits]
    return (
        "\n\n".join(format_passage(ctx.document, p.id) for p in passages),
        "\n\n".join(format_passage(ctx.document, pid) for pid in related_ids),
    )


def _cacheable(ctx: GenerationContext, messages: list[BaseMessage]) -> list[BaseMessage]:
    """Apply the system-prompt settings: the easy-distractor rule, the hard grid, the
    deciding-quotes rule, the guess-resistance rule, then the cache breakpoint.

    All of them depend on the settings only, so the system prompt stays the same for every slot
    of a document and the provider's prompt cache can serve it (C-38).
    """
    for section in system_sections(ctx.settings):
        messages = with_system_section(messages, section)
    return with_cache_breakpoint(messages) if ctx.settings.prompt_cache else messages


def system_rule_names(settings: GenerationSettings) -> list[SystemRule]:
    """The rule fragments the settings append to the generation system prompt, in order.

    The plain-model baseline appends the same ones (C-59), so a setting turned on reaches both.
    """
    names: list[SystemRule] = []
    if settings.easy_distractors:  # C-43
        names.append("easy_distractors")
    if settings.hard_grid:  # C-53: same text for every slot, hard or not
        names.append("hard_grid")
    if settings.deciding_quotes:  # C-55: same text for every slot
        names.append("deciding_quotes")
    if settings.guess_resistance:  # C-61: same text for every slot
        names.append("guess_resistance")
    return names


def system_sections(settings: GenerationSettings) -> list[str]:
    """The text of :func:`system_rule_names`."""
    return [fragment(name) for name in system_rule_names(settings)]


async def generate_candidate(
    ctx: GenerationContext,
    slot: Slot,
    *,
    previous: CandidateQuestion | None,
    failures: Sequence[Failure],
) -> CandidateQuestion:
    """Ask the generation model for one candidate question for ``slot``.

    Raises whatever the model raises (``ModelOutputError``, ``TimeoutError``, domain upstream
    errors): the graph turns them into failed attempts.
    """
    passages, related = _slot_passages(ctx, slot)
    messages = render(
        "generation",
        language=ctx.language,
        question_type=slot.type,
        difficulty=slot.difficulty,
        difficulty_definition=target_definition(slot.difficulty, slot.type),
        difficulty_rubric=DIFFICULTY_RUBRIC,
        passages=passages,
        related_passages=related,
        previous_attempt=previous.model_dump_json(indent=2) if previous is not None else "",
        failures=_format_failures(failures),
    )
    schema: type[CandidateQuestion] = (
        HardCandidateQuestion
        if ctx.settings.hard_grid and slot.difficulty == "hard"
        else CandidateQuestion
    )
    return await ctx.models.generation.ainvoke(
        _cacheable(ctx, messages),
        schema,
        timeout_s=min(ctx.settings.llm_timeout_s, ctx.deadline.remaining()),
        tags=["task:generation", f"slot:{slot.id}"],
    )


def batch_groups(slots: Sequence[Slot], size: int) -> list[list[Slot]]:
    """Groups of at most ``size`` slots, neighbouring zones together (C-38).

    Slots are taken in zone order, so one call reads a contiguous stretch of the document.
    """
    ordered = sorted(slots, key=lambda slot: (slot.zone_id, slot.id))
    return [ordered[i : i + size] for i in range(0, len(ordered), size)]


def _format_slot(number: int, ctx: GenerationContext, slot: Slot) -> str:
    passages, related = _slot_passages(ctx, slot)
    definition = target_definition(slot.difficulty, slot.type)
    return (
        f"## Slot {number}\n\n"
        f"Question type: {slot.type}.\n"
        f"Target difficulty: {slot.difficulty} ({definition}).\n\n"
        f"Main passages:\n\n{passages}\n\n"
        f"Related passages (context):\n\n{related}"
    )


async def generate_batch(
    ctx: GenerationContext, slots: Sequence[Slot]
) -> dict[str, CandidateQuestion]:
    """First candidates of ``slots`` in one call: slot id -> candidate (C-38).

    A question whose type does not match its slot, and every slot past the end of a short
    answer, is left out: that slot falls back to a call of its own. Raises like
    ``generate_candidate``.
    """
    messages = render(
        "generation_batch",
        language=ctx.language,
        difficulty_rubric=DIFFICULTY_RUBRIC,
        slots="\n\n".join(_format_slot(n, ctx, slot) for n, slot in enumerate(slots, start=1)),
        count=str(len(slots)),
    )
    batch = await ctx.models.generation.ainvoke(
        _cacheable(ctx, messages),
        CandidateBatch,
        timeout_s=min(ctx.settings.llm_timeout_s, ctx.deadline.remaining()),
        tags=["task:generation", "batch", *(f"slot:{slot.id}" for slot in slots)],
    )
    return {
        slot.id: question
        for slot, question in zip(slots, batch.questions, strict=False)
        if question.type == slot.type
    }

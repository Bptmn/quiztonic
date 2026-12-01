"""Generator call: zone context (plus related passages for hard slots) to a candidate question."""

import hashlib
import json
import random
from collections.abc import Sequence

from quiztonic.domain.document import Document
from quiztonic.domain.options import Difficulty, QuestionType
from quiztonic.generation.checks import AttemptRecord
from quiztonic.generation.planner import Slot, zone_context
from quiztonic.generation.runtime import GenerationContext
from quiztonic.generation.schemas import CandidateQuestion
from quiztonic.llm.prompts import render

RELATED_PASSAGES_K = 3
ZONE_CONTEXT_MAX_CHARS = 24_000  # DESIGN section 6: 6 000 estimated tokens of 4 characters

# PRD F-10 definitions (easy and medium verbatim, hard made operational), the single source of
# the difficulty rubric: the generation prompt renders all of them (DIFFICULTY_RUBRIC), the
# verification and judge prompts the target level's text only.
DIFFICULTY_DEFINITIONS: dict[Difficulty, str] = {
    "easy": "recall of one explicit fact stated in a single passage",
    "medium": "comprehension or application (rephrasing, an example)",
    "hard": (
        "inference or synthesis across several passages, or a fine distinction between close "
        "notions: answering needs facts from at least two different passages combined, or a "
        "conclusion that follows from the passages without being stated, or a precise contrast "
        "between close notions that the passages explain separately. A question whose correct "
        "option restates a single sentence is not hard, whatever the framing of the stem"
    ),
}
DIFFICULTY_RUBRIC = "\n".join(
    f"- {level}: {definition}" for level, definition in DIFFICULTY_DEFINITIONS.items()
)
EASY_MULTIPLE_NOTE = "for a multiple question, one explicit fact per correct option"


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


def _format_history(history: Sequence[AttemptRecord]) -> str:
    """One block per rejected attempt, oldest first; failed model calls are left out."""
    blocks = [
        "\n".join(
            [f"Attempt {record.attempt}:"]
            + [f"- {failure.code}: {failure.detail}" for failure in record.failures]
        )
        for record in history
        if record.candidate is not None
    ]
    return "\n".join(blocks)


async def generate_candidate(
    ctx: GenerationContext,
    slot: Slot,
    *,
    previous: CandidateQuestion | None,
    history: Sequence[AttemptRecord],
) -> CandidateQuestion:
    """Ask the generation model for one candidate question for ``slot``.

    Raises whatever the model raises (``ModelOutputError``, ``TimeoutError``, domain upstream
    errors): the graph turns them into failed attempts.
    """
    zone = next(z for z in ctx.zones if z.id == slot.zone_id)
    # Per-slot RNG derived from the seed: the window does not depend on the order of the calls.
    window_rng = random.Random(f"{ctx.options.seed}:{slot.id}")  # noqa: S311 - not crypto
    passages = zone_context(ctx.document, zone, window_rng, max_chars=ZONE_CONTEXT_MAX_CHARS)
    related_ids: list[str] = []
    if slot.difficulty == "hard":
        hits = ctx.index.search(
            ctx.index.centroid(zone.passage_ids),
            k=RELATED_PASSAGES_K,
            allowed=ctx.focus_ids,
            exclude=set(zone.passage_ids),
        )
        related_ids = [passage_id for passage_id, _ in hits]
    messages = render(
        "generation",
        language=ctx.language,
        question_type=slot.type,
        difficulty=slot.difficulty,
        difficulty_definition=target_definition(slot.difficulty, slot.type),
        difficulty_rubric=DIFFICULTY_RUBRIC,
        passages="\n\n".join(format_passage(ctx.document, p.id) for p in passages),
        related_passages="\n\n".join(format_passage(ctx.document, pid) for pid in related_ids),
        previous_attempt=previous.model_dump_json(indent=2) if previous is not None else "",
        failures=_format_history(history),
    )
    return await ctx.models.generation.ainvoke(
        messages,
        CandidateQuestion,
        timeout_s=min(ctx.settings.llm_timeout_s, ctx.deadline.remaining()),
        tags=["task:generation", f"slot:{slot.id}"],
    )

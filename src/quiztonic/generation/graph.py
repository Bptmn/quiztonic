"""LangGraph generation pipeline (docs/architecture.md#the-graph).

Parent graph: ``plan`` fans out one ``Send("solve_slot")`` per slot; ``replan`` runs once the
whole wave is done and either fans out replacements for the slots that failed or ends with
``finalize``. ``solve_slot`` is a compiled subgraph used as a node (steps in ``nodes.py``):

    START -(can_retry)-> generate -> precheck -> verify [-> blind_check] -> accept -> END

A step that fails sends the slot back to generation with feedback on what failed, until its
regenerations, the attempt budget or the time run out (``give_up``). ``blind_check`` runs only
when the verifier confirmed the key but left a distractor undetermined (rule (b),
docs/verification.md#blind-check).

``plan`` and ``replan`` use the run context (RNG, budget, deadline, collector) and are async so
that LangGraph runs them on the event loop; ``dispatch`` and ``finalize`` only use the state.
"""

import asyncio
import operator
from typing import Annotated, Literal, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.runtime import Runtime
from langgraph.types import Send, TimeoutPolicy

from quiztonic.config import GenerationSettings
from quiztonic.domain.document import Passage
from quiztonic.generation.generator import batch_groups, generate_batch
from quiztonic.generation.nodes import (
    SlotState,
    accept,
    after_verify,
    blind_check,
    can_retry,
    generate,
    give_up,
    on_node_timeout,
    proceed_or_retry,
    run_prechecks,
    verify,
)
from quiztonic.generation.planner import (
    Slot,
    pick_replacement_zone,
    plan_slots,
    plannable_difficulty_counts,
    slot_id,
)
from quiztonic.generation.runtime import GenerationContext, SlotResult
from quiztonic.generation.schemas import CandidateQuestion

# Backstop margin of the LLM nodes' run timeout over the adapter's own call timeout.
NODE_TIMEOUT_MARGIN_S = 15.0


def focus_passage_list(ctx: GenerationContext) -> list[Passage]:
    """The focus passages, in document order."""
    return [p for p in ctx.document.passages if p.id in ctx.focus_ids]


class QuizState(TypedDict, total=False):
    """Parent-graph state: the current wave's slots and every slot result so far."""

    slots_pending: list[Slot]
    results: Annotated[list[SlotResult], operator.add]
    wave: int


async def plan(state: QuizState, runtime: Runtime[GenerationContext]) -> QuizState:
    """Plan the initial wave: one slot per question, spread over the coverage zones."""
    ctx = runtime.context
    # Hard slots become medium when the focus holds no two distinct passages (C-48); the
    # service adds the matching warning.
    difficulty_counts, _ = plannable_difficulty_counts(
        ctx.options.difficulty_counts(), focus_passage_list(ctx)
    )
    slots = plan_slots(ctx.zones, difficulty_counts, ctx.options.type_counts(), ctx.rng)
    if ctx.settings.batch_size > 1:
        start_batches(ctx, slots)
    return {"slots_pending": slots, "wave": 0}


def _consume_error(task: asyncio.Task[dict[str, CandidateQuestion]]) -> None:
    # A batch nobody awaited (deadline, budget) must not log "exception never retrieved".
    if not task.cancelled():
        task.exception()


def start_batches(ctx: GenerationContext, slots: list[Slot]) -> None:
    """Start one batch call per group of slots; each slot awaits its group's task (C-38)."""
    if ctx.settings.hard_grid:  # a hard slot's grid schema is not the batch's: own call
        slots = [slot for slot in slots if slot.difficulty != "hard"]
    for group in batch_groups(slots, ctx.settings.batch_size):
        task = asyncio.create_task(generate_batch(ctx, group))
        task.add_done_callback(_consume_error)
        for slot in group:
            ctx.first_candidates[slot.id] = task


def dispatch(state: QuizState) -> list[Send] | Literal["finalize"]:
    """Fan the pending slots out to ``solve_slot``, in parallel, or end when there are none."""
    slots = state.get("slots_pending", [])
    if not slots:
        return "finalize"
    inputs: list[SlotState] = [
        {
            "slot": slot,
            "attempt": 0,
            "candidate": None,
            "citations": None,
            "failures": [],
            "feedback": [],
            "upstream_errors": 0,
        }
        for slot in slots
    ]
    return [Send("solve_slot", slot_input) for slot_input in inputs]


async def replan(state: QuizState, runtime: Runtime[GenerationContext]) -> QuizState:
    """Plan a wave of replacements for the slots of the wave that failed definitively.

    The wave holds at most one slot per attempt left in the budget: a replacement that could not
    start would only inflate ``report.replacements``. The first failed slots, in slot order, are
    the ones replaced.
    """
    ctx = runtime.context
    results = state.get("results", [])
    wave = {slot.id for slot in state.get("slots_pending", [])}
    # A slot that never got an attempt (no budget or time left) is not replaced.
    failed = sorted(
        (r for r in results if r.slot.id in wave and r.status == "failed" and r.attempts > 0),
        key=lambda r: r.slot.id,
    )[: max(ctx.budget.remaining, 0)]
    next_wave = state.get("wave", 0) + 1
    if (
        not failed
        or ctx.credit_limit_error is not None
        or ctx.deadline.expired()
        or ctx.deadline.remaining() < ctx.settings.min_attempt_s
    ):
        return {"slots_pending": [], "wave": next_wave}
    failed_zones = {r.slot.zone_id for r in results if r.status == "failed"}
    coverage = ctx.collector.accepted_per_zone()
    replacements: list[Slot] = []
    for number, result in enumerate(failed, start=len(results) + 1):
        zone_id = pick_replacement_zone(ctx.zones, coverage, failed_zones)
        # Count the planned replacement, so that one wave spreads over several zones.
        coverage[zone_id] = coverage.get(zone_id, 0) + 1
        replacements.append(
            Slot(
                id=slot_id(number),
                zone_id=zone_id,
                difficulty=result.slot.difficulty,
                type=result.slot.type,
                replacement_of=result.slot.id,
            )
        )
    return {"slots_pending": replacements, "wave": next_wave}


def finalize(state: QuizState) -> QuizState:
    """End of the graph; the quiz is assembled by the caller from the run context."""
    return {}


def build_graph(
    settings: GenerationSettings,
) -> CompiledStateGraph[QuizState, GenerationContext, QuizState, QuizState]:
    """Compile the parent graph, with ``solve_slot`` as a subgraph node.

    The model-calling nodes get a run timeout a little above the adapter's own call timeout: a
    backstop that turns a hung node into a failed attempt (``on_node_timeout``).
    """
    llm_timeout = TimeoutPolicy(run_timeout=settings.llm_timeout_s + NODE_TIMEOUT_MARGIN_S)
    blind_timeout = TimeoutPolicy(run_timeout=settings.blind_timeout_s + NODE_TIMEOUT_MARGIN_S)

    slot = StateGraph(SlotState, context_schema=GenerationContext)
    slot.add_node("generate", generate, timeout=llm_timeout, error_handler=on_node_timeout)
    slot.add_node("precheck", run_prechecks)
    slot.add_node("verify", verify, timeout=llm_timeout, error_handler=on_node_timeout)
    slot.add_node("blind_check", blind_check, timeout=blind_timeout, error_handler=on_node_timeout)
    slot.add_node("accept", accept)
    slot.add_node("give_up", give_up)
    retry: list[str] = ["generate", "give_up"]
    slot.add_conditional_edges(START, can_retry, retry)
    slot.add_conditional_edges("generate", proceed_or_retry("precheck"), ["precheck", *retry])
    slot.add_conditional_edges("precheck", proceed_or_retry("verify"), ["verify", *retry])
    slot.add_conditional_edges("verify", after_verify, ["blind_check", "accept", *retry])
    slot.add_conditional_edges("blind_check", proceed_or_retry("accept"), ["accept", *retry])
    slot.add_conditional_edges("accept", proceed_or_retry(END), [END, *retry])
    slot.add_edge("give_up", END)

    quiz = StateGraph(QuizState, context_schema=GenerationContext)
    quiz.add_node("plan", plan)
    quiz.add_node("solve_slot", slot.compile(name="solve_slot"))
    quiz.add_node("replan", replan)
    quiz.add_node("finalize", finalize)
    quiz.add_edge(START, "plan")
    quiz.add_conditional_edges("plan", dispatch, ["solve_slot", "finalize"])
    quiz.add_edge("solve_slot", "replan")
    quiz.add_conditional_edges("replan", dispatch, ["solve_slot", "finalize"])
    quiz.add_edge("finalize", END)
    return quiz.compile(name="quiz_graph")

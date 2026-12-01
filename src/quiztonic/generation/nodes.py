"""Steps of the ``solve_slot`` subgraph and its ``can_retry`` router (DESIGN section 7.1).

Every step that fails routes through ``can_retry`` (-> ``generate`` or ``give_up``). Expected
model failures are caught inside the nodes; a node-level ``NodeTimeoutError`` (the backstop
over the adapter's own timeout) is raised by LangGraph outside the node, so ``on_node_timeout``
(a node error handler) records it as a ``timeout`` failure instead of failing the run.

Routers and nodes that touch the run context's shared objects (budget, deadline, collector,
credit limit) are ``async``: LangGraph runs sync callables in a thread pool, async ones on the
event loop. ``run_prechecks`` and ``give_up`` only read immutable data and stay sync.
"""

import operator
from collections.abc import Awaitable, Callable
from typing import Annotated, Literal, TypedDict

import structlog
from langgraph.errors import NodeError, NodeTimeoutError
from langgraph.runtime import Runtime
from langgraph.types import Command

from quiztonic.domain.errors import CreditLimitReached, QuizTonicError
from quiztonic.domain.quiz import Citation
from quiztonic.generation.checks import AttemptRecord, Failure, FailureCode, precheck
from quiztonic.generation.generator import generate_candidate
from quiztonic.generation.planner import Slot
from quiztonic.generation.runtime import GenerationContext, SlotResult
from quiztonic.generation.schemas import CandidateQuestion
from quiztonic.generation.verifier import aggregate, verify_candidate
from quiztonic.llm.port import ModelOutputError

SlotRoute = Literal["generate", "give_up"]
_MODEL_ERRORS = (ModelOutputError, TimeoutError, QuizTonicError)

logger = structlog.get_logger("quiztonic.generation")


class SlotState(TypedDict, total=False):
    slot: Slot
    attempt: int  # generation attempts started so far
    candidate: CandidateQuestion | None  # latest candidate, shown back on regeneration
    citations: list[Citation] | None  # citations resolved by the prechecks
    failures: list[Failure]  # every failure of every attempt, in order
    history: list[AttemptRecord]  # every failed attempt with its candidate, in order
    feedback: list[Failure]  # failures of the latest attempt, fed to the next generation
    upstream_errors: int  # upstream errors and model-call timeouts
    step_ok: bool  # outcome of the latest step, drives routing
    results: Annotated[list[SlotResult], operator.add]


def _retry_route(attempt: int, ctx: GenerationContext) -> SlotRoute:
    if ctx.credit_limit_error is not None:
        return "give_up"
    if attempt > ctx.settings.max_regenerations:
        return "give_up"
    if ctx.deadline.remaining() < ctx.settings.min_attempt_s:
        return "give_up"
    # Acquired last, so that a retry denied for another reason does not consume budget.
    if not ctx.budget.try_acquire():
        return "give_up"
    return "generate"


async def can_retry(state: SlotState, runtime: Runtime[GenerationContext]) -> SlotRoute:
    """Start another generation attempt if attempts, time and global budget allow it.

    Nothing starts once a credit limit was hit anywhere in the run.
    """
    return _retry_route(state["attempt"], runtime.context)


def proceed_or_retry(
    next_step: str,
) -> Callable[[SlotState, Runtime[GenerationContext]], Awaitable[str]]:
    """Router after a step: ``next_step`` if the step succeeded, else ``can_retry``."""

    async def route(state: SlotState, runtime: Runtime[GenerationContext]) -> str:
        return next_step if state.get("step_ok") else await can_retry(state, runtime)

    return route


def _rejected(state: SlotState, failures: list[Failure]) -> SlotState:
    """The candidate itself was rejected: keep it and feed the reasons to the next attempt."""
    return {
        "failures": [*state.get("failures", []), *failures],
        "history": [
            *state.get("history", []),
            AttemptRecord(state["attempt"], state.get("candidate"), tuple(failures)),
        ],
        "feedback": failures,
        "step_ok": False,
    }


def _call_failed(state: SlotState, failure: Failure, *, attempt: int, upstream: bool) -> SlotState:
    """A model call failed: nothing was judged, so the next attempt starts afresh."""
    return {
        "candidate": None,
        "citations": None,
        "failures": [*state.get("failures", []), failure],
        "history": [*state.get("history", []), AttemptRecord(attempt, None, (failure,))],
        "feedback": [],
        "upstream_errors": state.get("upstream_errors", 0) + int(upstream),
        "step_ok": False,
    }


def _upstream_failed(
    state: SlotState, ctx: GenerationContext, error: QuizTonicError, *, attempt: int
) -> SlotState:
    if isinstance(error, CreditLimitReached):
        ctx.record_credit_limit(error)
    failure = Failure("upstream_error", error.detail)
    return _call_failed(state, failure, attempt=attempt, upstream=True)


def _model_call_failed(
    state: SlotState,
    ctx: GenerationContext,
    exc: ModelOutputError | TimeoutError | QuizTonicError,
    invalid_output: FailureCode,
    *,
    attempt: int,
) -> SlotState:
    if isinstance(exc, ModelOutputError):
        failure = Failure(invalid_output, str(exc))
        return _call_failed(state, failure, attempt=attempt, upstream=False)
    if isinstance(exc, TimeoutError):  # counted as a provider failure for the 422/503 choice
        failure = Failure("timeout", "the model call timed out")
        return _call_failed(state, failure, attempt=attempt, upstream=True)
    return _upstream_failed(state, ctx, exc, attempt=attempt)


def _candidate(state: SlotState) -> CandidateQuestion:
    candidate = state.get("candidate")
    if candidate is None:
        raise RuntimeError("slot step reached without a candidate")
    return candidate


def _citations(state: SlotState) -> list[Citation]:
    citations = state.get("citations")
    if citations is None:
        raise RuntimeError("slot step reached without resolved citations")
    return citations


async def generate(state: SlotState, runtime: Runtime[GenerationContext]) -> SlotState:
    attempt = state["attempt"] + 1
    try:
        candidate = await generate_candidate(
            runtime.context,
            state["slot"],
            previous=state.get("candidate"),
            failures=state.get("feedback", []),
        )
    except _MODEL_ERRORS as exc:
        failed = _model_call_failed(
            state, runtime.context, exc, "generator_output_invalid", attempt=attempt
        )
        return {**failed, "attempt": attempt}
    return {"attempt": attempt, "candidate": candidate, "citations": None, "step_ok": True}


def run_prechecks(state: SlotState, runtime: Runtime[GenerationContext]) -> SlotState:
    ctx = runtime.context
    outcome = precheck(
        _candidate(state),
        slot=state["slot"],
        document=ctx.document,
        allowed_ids={passage.id for passage in ctx.document.passages},
        focus_ids=ctx.focus_ids,
        language=ctx.language if ctx.check_language else None,
    )
    if isinstance(outcome, Failure):
        return _rejected(state, [outcome])
    return {"citations": outcome, "step_ok": True}


async def verify(state: SlotState, runtime: Runtime[GenerationContext]) -> SlotState:
    candidate = _candidate(state)
    try:
        verification = await verify_candidate(
            runtime.context, candidate, _citations(state), slot=state["slot"]
        )
    except _MODEL_ERRORS as exc:
        return _model_call_failed(
            state, runtime.context, exc, "verifier_output_invalid", attempt=state["attempt"]
        )
    outcome = aggregate(candidate, verification)
    if not outcome.accepted:
        return _rejected(state, outcome.failures)
    return {"step_ok": True}


def _result(state: SlotState, status: Literal["accepted", "failed"]) -> SlotResult:
    result = SlotResult(
        slot=state["slot"],
        status=status,
        attempts=state["attempt"],
        failures=[failure.code for failure in state.get("failures", [])],
        upstream_errors=state.get("upstream_errors", 0),
        history=state.get("history", []),
    )
    # One line per slot so a run can be diagnosed without a trace; codes only, never content.
    logger.info(
        "slot_finished",
        slot_id=result.slot.id,
        zone_id=result.slot.zone_id,
        difficulty=result.slot.difficulty,
        type=result.slot.type,
        replacement_of=result.slot.replacement_of,
        status=result.status,
        attempts=result.attempts,
        failures=result.failures,
        upstream_errors=result.upstream_errors,
    )
    return result


async def accept(state: SlotState, runtime: Runtime[GenerationContext]) -> SlotState:
    try:
        accepted = await runtime.context.collector.try_accept(
            state["slot"], _candidate(state), _citations(state)
        )
    except QuizTonicError as exc:  # the duplicate check calls the embeddings provider
        return _upstream_failed(state, runtime.context, exc, attempt=state["attempt"])
    if not accepted:
        duplicate = Failure("duplicate", "too similar to a question already accepted")
        return _rejected(state, [duplicate])
    return {"step_ok": True, "results": [_result(state, "accepted")]}


def give_up(state: SlotState) -> SlotState:
    return {"results": [_result(state, "failed")]}


async def on_node_timeout(
    state: SlotState, error: NodeError, runtime: Runtime[GenerationContext]
) -> Command[SlotRoute]:
    """Record a node-level timeout as a failed attempt; any other error still fails the run."""
    if not isinstance(error.error, NodeTimeoutError):
        raise error.error
    failure = Failure("timeout", f"node {error.node!r} exceeded its run timeout")
    # The timed-out node's own writes are discarded: count the generation attempt here.
    attempt = state["attempt"] + 1 if error.node == "generate" else state["attempt"]
    update = _call_failed(state, failure, attempt=attempt, upstream=True)
    update["attempt"] = attempt
    return Command(update=update, goto=_retry_route(attempt, runtime.context))

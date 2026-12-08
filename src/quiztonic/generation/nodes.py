"""Steps of the ``solve_slot`` subgraph and its routers (docs/architecture.md#structure).

Every step that fails routes through ``can_retry`` (-> ``generate`` or ``give_up``). Expected
model failures are caught inside the nodes; a node-level ``NodeTimeoutError`` (the backstop
over the adapter's own timeout) is raised by LangGraph outside the node, so ``on_node_timeout``
(a node error handler) records it as a ``timeout`` failure instead of failing the run.

No model call is sent once the deadline has passed, and a call that the deadline cut short is
a ``timeout`` failure that does not count against the provider
(docs/architecture.md#three-level-deadline): only the provider's own failures can turn a quiz
without questions into a 503.

Routers and nodes that touch the run context's shared objects (budget, deadline, collector,
credit limit) are ``async``: LangGraph runs sync callables in a thread pool, async ones on the
event loop. ``run_prechecks`` and ``give_up`` only read immutable data and stay sync.
"""

import asyncio
import operator
import time
from collections.abc import Awaitable, Callable
from typing import Annotated, Literal, TypedDict

import structlog
from langgraph.errors import NodeError, NodeTimeoutError
from langgraph.runtime import Runtime
from langgraph.types import Command

from quiztonic.domain.errors import CreditLimitReached, QuizTonicError
from quiztonic.domain.quiz import Citation
from quiztonic.generation.blind import blind_check as run_blind_check
from quiztonic.generation.checks import AttemptRecord, Failure, FailureCode, precheck
from quiztonic.generation.generator import generate_candidate
from quiztonic.generation.grid import hard_grid
from quiztonic.generation.planner import Slot
from quiztonic.generation.runtime import GenerationContext, SlotResult
from quiztonic.generation.schemas import CandidateQuestion
from quiztonic.generation.verifier import aggregate, evidence_passage_ids, verify_candidate
from quiztonic.llm.port import ModelOutputError

SlotRoute = Literal["generate", "give_up"]
VerifiedRoute = Literal["blind_check", "accept", "generate", "give_up"]
_MODEL_ERRORS = (ModelOutputError, TimeoutError, QuizTonicError)

logger = structlog.get_logger("quiztonic.generation")


class SlotState(TypedDict, total=False):
    """State of one ``solve_slot`` run; ``results`` is merged into the parent graph's state."""

    slot: Slot
    attempt: int  # generation attempts started so far
    candidate: CandidateQuestion | None  # latest candidate, shown back on regeneration
    citations: list[Citation] | None  # citations resolved by the prechecks
    evidence_ids: list[str]  # evidence passages the verifier saw, shown to the blind solver
    undetermined: list[int]  # distractors the verifier left undetermined: blind check pending
    failures: list[Failure]  # every failure of every attempt, in order
    history: list[AttemptRecord]  # every failed attempt with its candidate, in order
    feedback: list[Failure]  # failures of the latest attempt, fed to the next generation
    upstream_errors: int  # upstream errors and model-call timeouts
    blind_checks: int  # candidates sent to the blind solver
    blind_failures: int  # blind calls that failed, timed out or returned unusable output
    step_ok: bool  # outcome of the latest step, drives routing
    results: Annotated[list[SlotResult], operator.add]


def _retry_route(attempt: int, ctx: GenerationContext) -> SlotRoute:
    if ctx.credit_limit_error is not None:
        return "give_up"
    if attempt > ctx.settings.max_regenerations:
        return "give_up"
    if ctx.deadline.expired() or ctx.deadline.remaining() < ctx.settings.min_attempt_s:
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


async def after_verify(state: SlotState, runtime: Runtime[GenerationContext]) -> VerifiedRoute:
    """Router after ``verify``: the blind check when a distractor stayed undetermined."""
    if not state.get("step_ok"):
        return await can_retry(state, runtime)
    return "blind_check" if state.get("undetermined") else "accept"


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
    if isinstance(exc, TimeoutError):
        # A call's timeout is the smaller of its own and the time left: once the deadline has
        # passed, the deadline cut it, not the provider (422/503 choice,
        # docs/architecture.md#three-level-deadline).
        if ctx.deadline.expired():
            failure = Failure("timeout", "the model call was cut short by the deadline")
            return _call_failed(state, failure, attempt=attempt, upstream=False)
        failure = Failure("timeout", "the model call timed out")
        return _call_failed(state, failure, attempt=attempt, upstream=True)
    return _upstream_failed(state, ctx, exc, attempt=attempt)


def _past_deadline(
    state: SlotState, *, attempt: int, candidate: CandidateQuestion | None
) -> SlotState:
    """The deadline passed before the step's model call: it is not sent
    (docs/architecture.md#three-level-deadline).

    Nothing was judged and no provider failed; the candidate, if any, is kept in the history.
    """
    failure = Failure("timeout", "the deadline passed before the model call was sent")
    failed = _call_failed(state, failure, attempt=attempt, upstream=False)
    failed["history"] = [*state.get("history", []), AttemptRecord(attempt, candidate, (failure,))]
    return failed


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


async def _batched_candidate(state: SlotState, ctx: GenerationContext) -> CandidateQuestion | None:
    """The slot's first candidate from its group's batch call, or None (C-38).

    Any failure of the batch call leaves the slot to a call of its own: the batch is an
    optimisation, never a new way to fail. ``shield`` keeps one slot's node timeout from
    cancelling the call its neighbours share.
    """
    task = ctx.first_candidates.get(state["slot"].id)
    if task is None or state["attempt"] != 0:
        return None
    try:
        candidates = await asyncio.shield(task)
    except _MODEL_ERRORS as exc:
        logger.warning("batch_generation_failed", slot=state["slot"].id, error=type(exc).__name__)
        return None
    return candidates.get(state["slot"].id)


async def generate(state: SlotState, runtime: Runtime[GenerationContext]) -> SlotState:
    """Write a candidate: the batch's for a first attempt, else one call that sees the previous
    candidate and why it failed."""
    attempt = state["attempt"] + 1
    try:
        candidate = await _batched_candidate(state, runtime.context)
        if candidate is None:
            if runtime.context.deadline.expired():  # possible with min_attempt_s at 0
                return {
                    **_past_deadline(state, attempt=attempt, candidate=None),
                    "attempt": attempt,
                }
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
    """Free deterministic checks (``checks.precheck``), which also resolve the citations."""
    ctx = runtime.context
    outcome = precheck(
        _candidate(state),
        slot=state["slot"],
        document=ctx.document,
        allowed_ids={passage.id for passage in ctx.document.passages},
        focus_ids=ctx.focus_ids,
        language=ctx.language if ctx.check_language else None,
        key_length_check=ctx.settings.key_length_check,
        quote_extension=ctx.settings.quote_extension,
    )
    if isinstance(outcome, Failure):
        return _rejected(state, [outcome])
    if ctx.settings.hard_grid and state["slot"].difficulty == "hard":  # C-53
        failure = hard_grid(_candidate(state), ctx.document, outcome)
        if failure is not None:
            return _rejected(state, [failure])
    return {"citations": outcome, "step_ok": True}


async def verify(state: SlotState, runtime: Runtime[GenerationContext]) -> SlotState:
    """Have the verifier judge every option against the cited and retrieved passages."""
    ctx = runtime.context
    candidate = _candidate(state)
    if ctx.deadline.expired():
        return _past_deadline(state, attempt=state["attempt"], candidate=candidate)
    try:
        # The evidence embeddings call has no timeout of its own: the deadline bounds it.
        async with asyncio.timeout(ctx.deadline.remaining()):
            evidence_ids = await evidence_passage_ids(
                ctx.index, ctx.document, candidate.stem, candidate.options
            )
        verification = await verify_candidate(
            ctx, candidate, _citations(state), slot=state["slot"], evidence_ids=evidence_ids
        )
    except _MODEL_ERRORS as exc:
        return _model_call_failed(
            state, ctx, exc, "verifier_output_invalid", attempt=state["attempt"]
        )
    outcome = aggregate(candidate, verification)
    if not outcome.accepted:
        return _rejected(state, outcome.failures)
    return {
        "step_ok": True,
        "evidence_ids": evidence_ids,
        "undetermined": list(outcome.undetermined),
    }


def _blind_counts(state: SlotState, *, failed: bool) -> SlotState:
    return {
        "blind_checks": state.get("blind_checks", 0) + 1,
        "blind_failures": state.get("blind_failures", 0) + int(failed),
    }


async def blind_check(state: SlotState, runtime: Runtime[GenerationContext]) -> SlotState:
    """Rule (b): reject when the blind solver finds an option outside the key defensible.

    A failed, timed-out or unusable blind call rejects the question too, like any model call
    of the attempt: nothing confirms the undetermined distractor is wrong. Its candidate is
    still kept in the slot history.
    """
    ctx = runtime.context
    candidate = _candidate(state)
    if ctx.deadline.expired():
        return _past_deadline(state, attempt=state["attempt"], candidate=candidate)
    started = time.monotonic()
    try:
        verdict = await run_blind_check(
            ctx,
            candidate,
            _citations(state),
            state.get("evidence_ids", []),
            slot=state["slot"],
            attempt=state["attempt"],
        )
    except _MODEL_ERRORS as exc:
        failed = _model_call_failed(
            state, ctx, exc, "blind_output_invalid", attempt=state["attempt"]
        )
        record = failed["history"][-1]
        failed["history"] = [
            *failed["history"][:-1],
            AttemptRecord(record.attempt, candidate, record.failures),
        ]
        _log_blind(state, started, outcome=record.failures[0].code)
        return {**failed, **_blind_counts(state, failed=True)}
    outside = [i for i in verdict.defensible if i not in candidate.correct_indices]
    _log_blind(state, started, outcome="rejected" if outside else "accepted")
    if outside:
        reasons = " ".join(f"Option {i}: {verdict.rationales[i]}" for i in outside)
        failure = Failure(
            "blind_defensible", f"defensible options outside the key {outside}. {reasons}"
        )
        return {**_rejected(state, [failure]), **_blind_counts(state, failed=False)}
    return {"step_ok": True, **_blind_counts(state, failed=False)}


def _log_blind(state: SlotState, started: float, *, outcome: str) -> None:
    """One line per blind call, to measure its latency and outcome; never any content."""
    logger.info(
        "blind_checked",
        slot_id=state["slot"].id,
        attempt=state["attempt"],
        undetermined=state.get("undetermined", []),
        outcome=outcome,
        elapsed_ms=round((time.monotonic() - started) * 1000),
    )


def _result(state: SlotState, status: Literal["accepted", "failed"]) -> SlotResult:
    result = SlotResult(
        slot=state["slot"],
        status=status,
        attempts=state["attempt"],
        failures=[failure.code for failure in state.get("failures", [])],
        upstream_errors=state.get("upstream_errors", 0),
        blind_checks=state.get("blind_checks", 0),
        blind_failures=state.get("blind_failures", 0),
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
        blind_checks=result.blind_checks,
    )
    return result


async def accept(state: SlotState, runtime: Runtime[GenerationContext]) -> SlotState:
    """Record the verified question, unless it duplicates one already accepted
    (docs/verification.md#duplicates).

    The duplicate check is best effort: when its embeddings call times out or fails, the
    question is accepted unchecked and the report warns (``duplicate_check_skipped``), rather
    than throwing away a verified question to guard against a rare near-duplicate. A credit
    limit is still recorded, so that no attempt starts after it.
    """
    ctx = runtime.context
    slot, candidate, citations = state["slot"], _candidate(state), _citations(state)
    try:
        accepted = await ctx.collector.try_accept(
            slot, candidate, citations, remaining_s=ctx.deadline.remaining()
        )
    except (TimeoutError, QuizTonicError) as exc:
        if isinstance(exc, CreditLimitReached):
            ctx.record_credit_limit(exc)
        logger.warning("duplicate_check_skipped", slot_id=slot.id, error=type(exc).__name__)
        await ctx.collector.accept_unchecked(slot, candidate, citations)
        accepted = True
    if not accepted:
        duplicate = Failure("duplicate", "too similar to a question already accepted")
        return _rejected(state, [duplicate])
    return {"step_ok": True, "results": [_result(state, "accepted")]}


def give_up(state: SlotState) -> SlotState:
    """End the slot without a question; ``replan`` may plan a replacement."""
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
    if error.node == "blind_check":
        update.update(_blind_counts(state, failed=True))
    return Command(update=update, goto=_retry_route(attempt, runtime.context))

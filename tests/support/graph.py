"""Graph test harness: scripted generators, verifiers and blind solvers, and ``GraphRunner``.

A script is a ``tests.support.fakes.Script``: it returns or raises the model's answer from the
requested schema, the prompt and the call's tags.
"""

import math
import random
import re
from collections.abc import Callable, Sequence
from typing import Any, cast

from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage
from langchain_core.runnables import RunnableConfig
from pydantic import BaseModel

from quiztonic.config import GenerationSettings
from quiztonic.domain.document import Document
from quiztonic.domain.options import QuestionType, QuizOptions
from quiztonic.domain.report import CostBreakdown, QuizResult
from quiztonic.generation.assemble import assemble
from quiztonic.generation.graph import build_graph
from quiztonic.generation.planner import build_zones, focus_passages
from quiztonic.generation.runtime import (
    AttemptBudget,
    Deadline,
    GenerationContext,
    ResultCollector,
    SlotResult,
)
from quiztonic.generation.schemas import (
    BlindOption,
    BlindSolution,
    CandidateBatch,
    CandidateQuestion,
    CriterionVerdict,
    OptionVerdict,
    Verification,
)
from quiztonic.llm.port import ModelOutputError, ModelSet, StructuredModel
from quiztonic.retrieval.index import PassageIndex
from tests.support.course import FakeClock
from tests.support.fakes import (
    FakeEmbeddings,
    Script,
    ScriptedStructuredModel,
    candidate_from_prompt,
    prompt_passages,
    requested_type,
    slot_number,
)

Outcome = BaseModel | Exception

# --- scripted generators -------------------------------------------------------------------


def valid(
    messages: Sequence[BaseMessage], tags: Sequence[str], variant: int | None = None
) -> CandidateQuestion:
    question_type: QuestionType = requested_type(messages)
    return candidate_from_prompt(
        messages,
        type=question_type,
        n_correct=2 if question_type == "multiple" else 1,
        variant=slot_number(tags) if variant is None else variant,
    )


def always_valid(
    schema: type[BaseModel], messages: Sequence[BaseMessage], tags: Sequence[str]
) -> Outcome:
    return valid(messages, tags)


def always_invalid_quote(
    schema: type[BaseModel], messages: Sequence[BaseMessage], tags: Sequence[str]
) -> Outcome:
    candidate = valid(messages, tags)
    citation = candidate.citations[0].model_copy(update={"quote": "Cette phrase n'existe pas."})
    return candidate.model_copy(update={"citations": [citation]})


def valid_except_in(passage_ids: set[str]) -> Script:
    """Invalid quote whenever the prompt's first main passage is one of ``passage_ids``."""

    def script(
        schema: type[BaseModel], messages: Sequence[BaseMessage], tags: Sequence[str]
    ) -> Outcome:
        if prompt_passages(messages)[0][0] in passage_ids:
            return always_invalid_quote(schema, messages, tags)
        return always_valid(schema, messages, tags)

    return script


def valid_only_for_slots(slot_ids: set[str]) -> Script:
    def script(
        schema: type[BaseModel], messages: Sequence[BaseMessage], tags: Sequence[str]
    ) -> Outcome:
        if f"s-{slot_number(tags):02d}" in slot_ids:
            return always_valid(schema, messages, tags)
        return always_invalid_quote(schema, messages, tags)

    return script


def valid_but_clock_jumps(clock: FakeClock, seconds: float) -> Script:
    def script(
        schema: type[BaseModel], messages: Sequence[BaseMessage], tags: Sequence[str]
    ) -> Outcome:
        clock.advance(seconds)
        return always_valid(schema, messages, tags)

    return script


def raise_(exc: Exception) -> Script:
    return lambda schema, messages, tags: exc


def same_question_every_time() -> Script:
    first: list[CandidateQuestion] = []

    def script(
        schema: type[BaseModel], messages: Sequence[BaseMessage], tags: Sequence[str]
    ) -> Outcome:
        if not first:
            first.append(valid(messages, tags, variant=0))
        return first[0]

    return script


def first_call_per_slot(first: Callable[[int], Outcome], then: Script) -> Script:
    """Return ``first(slot_number)`` on a slot's first call, then defer to ``then``."""
    seen: set[int] = set()

    def script(
        schema: type[BaseModel], messages: Sequence[BaseMessage], tags: Sequence[str]
    ) -> Outcome:
        number = slot_number(tags)
        if number not in seen:
            seen.add(number)
            return first(number)
        return then(schema, messages, tags)

    return script


def recording(script: Script, into: dict[int, list[Sequence[BaseMessage]]]) -> Script:
    def wrapper(
        schema: type[BaseModel], messages: Sequence[BaseMessage], tags: Sequence[str]
    ) -> Outcome:
        into[slot_number(tags)].append(messages)
        return script(schema, messages, tags)

    return wrapper


_PREVIOUS = "Previous attempt (empty on the first attempt):"
_REASONS = "Reasons the previous attempt was rejected (empty on the first attempt):"


def regeneration_input(messages: Sequence[BaseMessage]) -> str:
    """Return the previous attempt and rejection reasons of a generation prompt, stripped."""
    tail = str(messages[-1].content).split(_PREVIOUS)[1].split("Write the question now")[0]
    previous, reasons = tail.split(_REASONS)
    return (previous.strip() + "\n" + reasons.strip()).strip()


# --- scripted verifiers --------------------------------------------------------------------

_DECLARED_KEY = re.compile(r"Correct indices: \[([\d, ]*)\]")


def declared_key(messages: Sequence[BaseMessage]) -> set[int]:
    match = _DECLARED_KEY.search(str(messages[-1].content))
    assert match is not None, "the verification prompt must state the declared key"
    return {int(part) for part in match.group(1).split(",") if part.strip()}


def verdict(messages: Sequence[BaseMessage], failing: Sequence[str] = ()) -> Verification:
    key = declared_key(messages)

    def criterion(name: str) -> CriterionVerdict:
        return CriterionVerdict(passed=name not in failing, rationale=f"{name} rationale")

    return Verification(
        options=[
            OptionVerdict(
                index=i,
                status="correct" if i in key else "incorrect",
                evidence_passage_ids=[],
                rationale="checked",
            )
            for i in range(4)
        ],
        faithfulness=criterion("faithfulness"),
        distractors_plausible=criterion("distractors_plausible"),
        difficulty_matches=criterion("difficulty_matches"),
        self_contained=criterion("self_contained"),
    )


def always_pass(
    schema: type[BaseModel], messages: Sequence[BaseMessage], tags: Sequence[str]
) -> Outcome:
    return verdict(messages)


def blind_solution(defensible: Sequence[int] = ()) -> BlindSolution:
    """The blind solver's answer, by shown index (the options it sees are shuffled)."""
    return BlindSolution(
        options=[
            BlindOption(index=i, defensible=i in defensible, rationale=f"shown option {i}")
            for i in range(4)
        ]
    )


def blind_none_defensible(
    schema: type[BaseModel], messages: Sequence[BaseMessage], tags: Sequence[str]
) -> Outcome:
    return blind_solution()


def always_fail(
    schema: type[BaseModel], messages: Sequence[BaseMessage], tags: Sequence[str]
) -> Outcome:
    return verdict(messages, failing=("faithfulness",))


def fail_first_time_per_slot() -> Script:
    seen: set[int] = set()

    def script(
        schema: type[BaseModel], messages: Sequence[BaseMessage], tags: Sequence[str]
    ) -> Outcome:
        number = slot_number(tags)
        if number not in seen:
            seen.add(number)
            return verdict(messages, failing=("distractors_plausible",))
        return verdict(messages)

    return script


# --- brief scenarios -----------------------------------------------------------------------


def undetermined_distractor(
    schema: type[BaseModel], messages: Sequence[BaseMessage], tags: Sequence[str]
) -> Outcome:
    """The key is confirmed, but the last distractor stays undetermined."""
    passed = verdict(messages)
    last = passed.options[3].model_copy(update={"status": "not_determinable"})
    return passed.model_copy(update={"options": [*passed.options[:3], last]})


# --- batch generation (C-38) ----------------------------------------------------------------

_SLOT_HEADER = re.compile(r"^## Slot \d+$", re.MULTILINE)
_TYPE = re.compile(r"Question type: (single|multiple)")


def _slot_messages(messages: Sequence[BaseMessage]) -> list[list[BaseMessage]]:
    """One pseudo prompt per slot of a batch request, for ``candidate_from_prompt``."""
    sections = _SLOT_HEADER.split(str(messages[-1].content))[1:]
    return [[HumanMessage(section)] for section in sections]


def _batch_question(section: list[BaseMessage], variant: int) -> CandidateQuestion:
    match = _TYPE.search(str(section[0].content))
    assert match is not None
    multiple = match.group(1) == "multiple"
    return candidate_from_prompt(
        section,
        type="multiple" if multiple else "single",
        n_correct=2 if multiple else 1,
        variant=variant,
    )


def batching(*, drop_last: bool = False, fail: bool = False) -> Script:
    """Answer batch calls with one valid question per slot, single calls as ``always_valid``."""

    def script(
        schema: type[BaseModel], messages: Sequence[BaseMessage], tags: Sequence[str]
    ) -> BaseModel | Exception:
        if schema is not CandidateBatch:
            return always_valid(schema, messages, tags)
        if fail:
            return ModelOutputError("unparsable batch")
        sections = _slot_messages(messages)
        numbers = [int(tag.split("-")[1]) for tag in tags if tag.startswith("slot:")]
        questions = [_batch_question(s, n) for s, n in zip(sections, numbers, strict=True)]
        return CandidateBatch(questions=questions[:-1] if drop_last else questions)

    return script


def system_text(messages: Sequence[BaseMessage]) -> str:
    system = messages[0]
    assert isinstance(system, SystemMessage)
    if isinstance(system.content, str):
        return system.content
    block = system.content[0]
    assert isinstance(block, dict)
    return str(block["text"])


# --- runner ---------------------------------------------------------------------------------


def _model(model_id: str, model: Script | StructuredModel) -> StructuredModel:
    """Wrap a script in a ``ScriptedStructuredModel``; pass a ready model through."""
    if hasattr(model, "ainvoke"):
        return cast("StructuredModel", model)
    return ScriptedStructuredModel(model_id, model)


class GraphRunner:
    """Runs the graph the way ``QuizService`` will, then assembles the result.

    The context of the last run stays available on ``ctx`` for assertions.
    """

    def __init__(self, document: Document) -> None:
        self._document = document
        self.ctx: GenerationContext | None = None
        self.results: list[SlotResult] = []

    async def context(
        self,
        *,
        gen: Script | StructuredModel,
        ver: Script | StructuredModel,
        blind: Script | StructuredModel | None = None,
        doc: Document | None = None,
        clock: FakeClock | None = None,
        **overrides: Any,
    ) -> GenerationContext:
        document = doc or self._document
        check_language = bool(overrides.pop("check_language", True))
        setting_names = GenerationSettings.model_fields.keys()
        settings = GenerationSettings(
            **{key: overrides.pop(key) for key in list(overrides) if key in setting_names}
        )
        options = QuizOptions.model_validate({"seed": 7, **overrides})
        index = await PassageIndex.build(document, FakeEmbeddings())
        focus = focus_passages(document, options.focus)
        verifier = _model("test/verifier", ver)
        return GenerationContext(
            document=document,
            index=index,
            options=options,
            language="fr",
            check_language=check_language,
            focus_ids={p.id for p in focus},
            zones=build_zones(focus, options.count),
            models=ModelSet(
                generation=_model("test/generator", gen),
                verification=verifier,
                judge=verifier,
                blind=_model("test/blind", blind or blind_none_defensible),
            ),
            embeddings_model_id="test/embeddings",
            budget=AttemptBudget(math.ceil(settings.attempt_budget_factor * options.count)),
            deadline=Deadline(settings.deadline_s, clock=clock or FakeClock()),
            collector=ResultCollector(index),
            settings=settings,
            rng=random.Random(options.seed),  # noqa: S311 - deterministic test RNG
        )

    async def __call__(
        self,
        *,
        gen: Script | StructuredModel,
        ver: Script | StructuredModel,
        blind: Script | StructuredModel | None = None,
        max_concurrency: int | None = None,
        **kwargs: Any,
    ) -> QuizResult:
        ctx = await self.context(gen=gen, ver=ver, blind=blind, **kwargs)
        self.ctx = ctx
        graph = build_graph(ctx.settings)
        config: RunnableConfig = {
            "max_concurrency": max_concurrency or ctx.settings.max_concurrency
        }
        state = await graph.ainvoke({}, config, context=ctx)
        self.results = list(state["results"])
        return finish(ctx, self.results)


def finish(ctx: GenerationContext, results: list[SlotResult]) -> QuizResult:
    return assemble(
        ctx,
        results,
        cost=CostBreakdown(total_usd=0.0, complete=True, by_task={}),
        latency_ms=1234,
        request_id="req-test",
        trace_id="trace-test",
        warnings=["sample_warning"],
    )

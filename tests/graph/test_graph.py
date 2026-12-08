import asyncio
import re
from collections import defaultdict
from collections.abc import Callable, Sequence

import pytest
import structlog
from langchain_core.messages import BaseMessage, HumanMessage
from langchain_core.runnables import RunnableConfig
from pydantic import BaseModel, SecretStr

from quiztonic.domain.document import Document
from quiztonic.domain.errors import CreditLimitReached, NoValidQuestion, UpstreamUnavailable
from quiztonic.domain.options import QuestionType
from quiztonic.generation import generator as generator_module
from quiztonic.generation import graph as graph_module
from quiztonic.generation.graph import build_graph
from quiztonic.generation.planner import build_zones, overlapping_neighbours
from quiztonic.generation.runtime import AttemptBudget
from quiztonic.generation.schemas import (
    BlindOption,
    BlindSolution,
    CandidateQuestion,
    CriterionVerdict,
    OptionVerdict,
    Verification,
)
from quiztonic.llm.openrouter import OpenRouterStructuredModel
from quiztonic.llm.port import ModelOutputError
from tests.graph.conftest import (
    SECTIONS,
    FakeClock,
    GraphRunner,
    finish,
    ingest_markdown,
    markdown_course,
)
from tests.support.fakes import (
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


async def test_all_accepted_first_try(run: GraphRunner) -> None:
    r = await run(gen=always_valid, ver=always_pass, count=4)
    assert r.report.delivered == 4 and r.report.attempts == 4 and r.report.regenerations == 0
    assert all(q.citations for q in r.quiz.questions)
    assert r.report.first_pass_rejections == 0 and r.report.replacements == 0
    assert r.report.rejections == {} and r.report.partial_reason is None


async def test_regeneration_after_failed_verification(run: GraphRunner) -> None:
    r = await run(gen=always_valid, ver=fail_first_time_per_slot(), count=3)
    assert r.report.delivered == 3 and r.report.regenerations == 3
    assert r.report.rejections["distractors_plausible"] == 3
    assert r.report.first_pass_rejections == 3 and r.report.attempts == 6


async def test_definitive_failure_triggers_replacement_in_other_zone(
    run: GraphRunner, document: Document
) -> None:
    zone_0 = set(build_zones(document.passages, 4)[0].passage_ids)
    r = await run(gen=valid_except_in(zone_0), ver=always_pass, count=4, attempt_budget_factor=3.0)
    assert r.report.replacements == 1 and r.report.delivered == 4
    failed = next(res for res in run.results if res.status == "failed")
    replacement = next(res for res in run.results if res.slot.replacement_of is not None)
    assert failed.slot.id == "s-01" and failed.slot.zone_id == 0 and failed.attempts == 3
    assert replacement.slot.id == "s-05" and replacement.slot.replacement_of == "s-01"
    assert replacement.slot.zone_id != 0
    assert (replacement.slot.difficulty, replacement.slot.type) == (
        failed.slot.difficulty,
        failed.slot.type,
    )
    assert r.report.first_pass_rejections == 1 and r.report.attempts == 7
    assert r.report.rejections == {"citation_not_found": 3}


async def test_replacements_of_one_wave_spread_over_zones(
    run: GraphRunner, document: Document
) -> None:
    zones = build_zones(document.passages, 4)
    failing = set(zones[0].passage_ids) | set(zones[1].passage_ids)
    r = await run(gen=valid_except_in(failing), ver=always_pass, count=4, attempt_budget_factor=3.0)
    assert r.report.delivered == 4 and r.report.replacements == 2
    replaced = {res.slot.replacement_of: res.slot for res in run.results if res.slot.replacement_of}
    assert set(replaced) == {"s-01", "s-02"}
    assert {slot.zone_id for slot in replaced.values()} == {2, 3}


async def test_never_valid_candidate_raises_no_valid_question(run: GraphRunner) -> None:
    with pytest.raises(NoValidQuestion):
        await run(gen=always_invalid_quote, ver=always_pass, count=4)
    assert run.ctx is not None and run.ctx.budget.used == 8
    verifier = run.ctx.models.verification
    assert isinstance(verifier, ScriptedStructuredModel) and verifier.calls == []


async def test_budget_exhausted_gives_partial_quiz(run: GraphRunner) -> None:
    # budget = 2 x 4 = 8: s-01 and s-02 succeed at once, s-03 and s-04 use 3 attempts each.
    r = await run(gen=valid_only_for_slots({"s-01", "s-02"}), ver=always_pass, count=4)
    assert r.report.delivered == 2 and r.report.partial_reason == "budget_exhausted"
    assert r.report.attempts == 8 and r.report.replacements == 0


async def test_deadline_stops_new_attempts(run: GraphRunner, clock: FakeClock) -> None:
    # One slot at a time: the first generation jumps past the deadline, so no other slot starts
    # and its own verification is not sent either (docs/architecture.md#three-level-deadline).
    with pytest.raises(NoValidQuestion, match="deadline"):
        await run(
            gen=valid_but_clock_jumps(clock, 200),
            ver=always_pass,
            count=4,
            clock=clock,
            max_concurrency=1,
        )
    assert run.ctx is not None and run.ctx.budget.used == 1
    verifier = run.ctx.models.verification
    assert isinstance(verifier, ScriptedStructuredModel) and verifier.calls == []


async def test_upstream_errors_map_to_503(run: GraphRunner) -> None:
    with pytest.raises(UpstreamUnavailable):
        await run(gen=raise_(UpstreamUnavailable("down")), ver=always_pass, count=2)
    assert sum(res.upstream_errors for res in run.results) == 4


async def test_no_valid_question_maps_to_422(run: GraphRunner) -> None:
    with pytest.raises(NoValidQuestion):
        await run(gen=always_valid, ver=always_fail, count=2)


async def test_multiple_question_gets_suffix_and_order_follows_document(run: GraphRunner) -> None:
    r = await run(gen=always_valid, ver=always_pass, count=3, types={"multiple": 3})
    assert all(q.stem.endswith("(plusieurs réponses possibles)") for q in r.quiz.questions)
    starts = [q.citations[0].char_start for q in r.quiz.questions]
    assert starts == sorted(starts)
    assert [q.id for q in r.quiz.questions] == ["q-01", "q-02", "q-03"]
    assert all(q.type == "multiple" and len(q.correct_indices) == 2 for q in r.quiz.questions)


async def test_short_document_many_questions_deduplicates(
    run: GraphRunner, two_passage_doc: Document
) -> None:
    prompts: dict[int, list[Sequence[BaseMessage]]] = defaultdict(list)
    gen = recording(same_question_every_time(), prompts)
    r = await run(doc=two_passage_doc, gen=gen, ver=always_pass, count=5)
    assert r.report.delivered == 1 and r.report.rejections["duplicate"] >= 1
    assert r.report.partial_reason == "budget_exhausted" and r.report.attempts == 10
    retried = next(calls for calls in prompts.values() if len(calls) > 1)
    assert "duplicate" in str(retried[1][-1].content)


# --- report and assembly -------------------------------------------------------------------


async def test_coverage_counts_every_citation_of_a_question(
    run: GraphRunner, document: Document
) -> None:
    await run(gen=always_valid, ver=always_pass, count=2)
    ctx = run.ctx
    assert ctx is not None and len(ctx.collector.accepted) == 2
    first, last = document.passages[0], document.passages[-1]
    for accepted in ctx.collector.accepted:  # both questions start in the first zone
        accepted.citations[:] = [
            accepted.citations[0].model_copy(update={"char_start": first.start})
        ]
    second = ctx.collector.accepted[1]  # ... but one also cites a passage in the last zone
    second.citations.append(second.citations[0].model_copy(update={"char_start": last.start}))
    assert finish(ctx, []).report.coverage == 1.0


async def test_report_describes_a_full_quiz(run: GraphRunner, document: Document) -> None:
    r = await run(gen=always_valid, ver=always_pass, count=4)
    report = r.report
    assert run.ctx is not None
    assert report.requested == 4 and report.by_difficulty == run.ctx.options.difficulty_counts()
    assert report.by_type == {"single": 4, "multiple": 0}
    assert report.coverage == 1.0
    assert report.models == {
        "generation": "test/generator",
        "verification": "test/verifier",
        "blind": "test/blind",
        "embeddings": "test/embeddings",
    }
    assert report.seed == 7 and report.warnings == ["sample_warning"]
    assert (report.request_id, report.trace_id, report.latency_ms) == (
        "req-test",
        "trace-test",
        1234,
    )
    assert report.cost.complete and report.cost.total_usd == 0.0
    assert r.quiz.language == "fr"
    for question in r.quiz.questions:
        citation = question.citations[0]
        assert document.text[citation.char_start : citation.char_end] == citation.quote
        assert not question.stem.endswith(")")
        # Options are shuffled at assembly: the key follows the content, not a fixed position.
        assert len(question.correct_indices) == 1
        assert question.options[question.correct_indices[0]] in citation.quote
        assert citation.supports_options == question.correct_indices


async def test_english_quiz_gets_english_multiple_suffix(run: GraphRunner) -> None:
    await run(gen=always_valid, ver=always_pass, count=2, types={"multiple": 2})
    assert run.ctx is not None
    run.ctx.language = "en"
    r = finish(run.ctx, run.results)
    assert all(q.stem.endswith(" (select all that apply)") for q in r.quiz.questions)
    assert r.quiz.language == "en"


async def test_complete_quiz_has_no_partial_reason_even_after_the_deadline(
    run: GraphRunner, clock: FakeClock
) -> None:
    await run(gen=always_valid, ver=always_pass, count=2, clock=clock)
    clock.advance(500)
    assert run.ctx is not None
    assert finish(run.ctx, run.results).report.partial_reason is None


async def test_hard_timeout_assembles_from_collector(run: GraphRunner, clock: FakeClock) -> None:
    await run(gen=valid_only_for_slots({"s-01"}), ver=always_pass, count=2, clock=clock)
    clock.advance(500)
    assert run.ctx is not None
    r = finish(run.ctx, [])
    assert r.report.delivered == 1 and r.report.partial_reason == "deadline_exceeded"
    assert r.report.attempts == run.ctx.budget.used
    assert r.report.regenerations == 0 and r.report.rejections == {}


async def test_hard_timeout_without_any_question_is_no_valid_question(
    run: GraphRunner, clock: FakeClock
) -> None:
    ctx = await run.context(gen=always_valid, ver=always_pass, count=2, clock=clock)
    clock.advance(500)
    with pytest.raises(NoValidQuestion):
        finish(ctx, [])


# --- slot pipeline details -----------------------------------------------------------------


async def test_model_calls_carry_task_and_slot_tags(run: GraphRunner) -> None:
    # The models are only reachable through runtime.context: these calls also prove that the
    # context reaches the nodes of the solve_slot subgraph.
    await run(gen=always_valid, ver=always_pass, count=2)
    assert run.ctx is not None
    generator, verifier = run.ctx.models.generation, run.ctx.models.verification
    assert isinstance(generator, ScriptedStructuredModel)
    assert isinstance(verifier, ScriptedStructuredModel)
    assert sorted(generator.calls) == [
        ("CandidateQuestion", ["task:generation", "slot:s-01"]),
        ("CandidateQuestion", ["task:generation", "slot:s-02"]),
    ]
    assert sorted(verifier.calls) == [
        ("Verification", ["task:verification", "slot:s-01"]),
        ("Verification", ["task:verification", "slot:s-02"]),
    ]


async def test_regeneration_prompt_carries_previous_attempt_and_reasons(run: GraphRunner) -> None:
    prompts: dict[int, list[Sequence[BaseMessage]]] = defaultdict(list)
    await run(gen=recording(always_valid, prompts), ver=fail_first_time_per_slot(), count=2)
    first, second = prompts[1]
    assert regeneration_input(first) == ""
    retry = regeneration_input(second)
    assert valid(first, ["slot:s-01"]).stem in retry
    assert "- distractors_plausible: distractors_plausible rationale" in retry


async def test_generator_gets_the_rubric_and_verifier_the_target_definition(
    run: GraphRunner,
) -> None:
    from quiztonic.generation.generator import DIFFICULTY_RUBRIC, target_definition

    generated: dict[int, list[Sequence[BaseMessage]]] = defaultdict(list)
    verified: dict[int, list[Sequence[BaseMessage]]] = defaultdict(list)
    await run(gen=recording(always_valid, generated), ver=recording(always_pass, verified), count=4)
    for result in run.results:
        number = int(result.slot.id.removeprefix("s-"))
        definition = target_definition(result.slot.difficulty, result.slot.type)
        generation, verification = generated[number][0], verified[number][0]
        assert DIFFICULTY_RUBRIC in generation[0].text
        assert DIFFICULTY_RUBRIC not in str(verification[0].content)
        for messages in (generation, verification):
            text = "".join(str(message.content) for message in messages)
            assert f"{result.slot.difficulty} ({definition})" in text


async def test_hard_slot_gets_related_passages_from_other_zones(run: GraphRunner) -> None:
    prompts: dict[int, list[Sequence[BaseMessage]]] = defaultdict(list)
    await run(gen=recording(always_valid, prompts), ver=always_pass, count=4)
    assert run.ctx is not None
    zones = {zone.id: set(zone.passage_ids) for zone in run.ctx.zones}
    assert any(result.slot.difficulty == "hard" for result in run.results)
    for result in run.results:
        messages = prompts[int(result.slot.id.removeprefix("s-"))][0]
        user = str(messages[-1].content)
        related = user.split("Related passages (context):")[1].split("Previous attempt")[0]
        related_ids = {pid for pid, _ in prompt_passages([HumanMessage(related)])}
        if result.slot.difficulty == "hard":
            assert len(related_ids) == 3
            assert not related_ids & zones[result.slot.zone_id]
            assert related_ids <= run.ctx.focus_ids
        else:
            assert related_ids == set()


async def test_related_passages_never_overlap_the_zone(run: GraphRunner) -> None:
    # C-48: with a main passage, a related passage gives a hard question the two
    # distinct passages its precheck asks for, so it is never the zone's overlapping neighbour.
    body = " ".join(text for _, text in SECTIONS)
    document = ingest_markdown(markdown_course([("Cours", body)]))  # neighbours overlap
    prompts: dict[int, list[Sequence[BaseMessage]]] = defaultdict(list)
    await run(
        gen=recording(always_valid, prompts),
        ver=always_pass,
        doc=document,
        count=4,
        difficulty={"hard": 1.0},
    )
    assert run.ctx is not None
    zones = {zone.id: zone.passage_ids for zone in run.ctx.zones}
    for result in run.results:
        user = str(prompts[int(result.slot.id.removeprefix("s-"))][0][-1].content)
        related = user.split("Related passages (context):")[1].split("Previous attempt")[0]
        related_ids = {pid for pid, _ in prompt_passages([HumanMessage(related)])}
        neighbours = overlapping_neighbours(document, zones[result.slot.zone_id])
        assert related_ids and not related_ids & neighbours


async def test_slot_without_budget_makes_no_model_call(run: GraphRunner) -> None:
    r = await run(gen=always_valid, ver=always_pass, count=4, attempt_budget_factor=0.5)
    assert r.report.delivered == 2 and r.report.attempts == 2
    assert r.report.partial_reason == "budget_exhausted"
    assert run.ctx is not None
    generator = run.ctx.models.generation
    assert isinstance(generator, ScriptedStructuredModel) and len(generator.calls) == 2
    assert sorted(res.attempts for res in run.results if res.status == "failed") == [0, 0]


async def test_retry_needs_min_attempt_time(run: GraphRunner, clock: FakeClock) -> None:
    def failing_late(
        schema: type[BaseModel], messages: Sequence[BaseMessage], tags: Sequence[str]
    ) -> Outcome:
        clock.advance(110)  # deadline 120 s: 10 s left, below min_attempt_s = 15 s
        return verdict(messages, failing=("self_contained",))

    with pytest.raises(NoValidQuestion):
        await run(gen=always_valid, ver=failing_late, count=1, clock=clock)
    assert run.results[0].attempts == 1 and run.results[0].failures == ["self_contained"]


async def test_generation_errors_are_recorded_and_retried(run: GraphRunner) -> None:
    errors: dict[int, Exception] = {
        1: TimeoutError(),
        2: ModelOutputError("bad output"),
        3: UpstreamUnavailable("Model x returned HTTP 503."),
    }
    gen = first_call_per_slot(lambda n: errors[n], always_valid)
    r = await run(gen=gen, ver=always_pass, count=3)
    assert r.report.delivered == 3 and r.report.attempts == 6 and r.report.regenerations == 3
    assert r.report.rejections == {
        "timeout": 1,
        "generator_output_invalid": 1,
        "upstream_error": 1,
    }
    upstream = {res.slot.id: res.upstream_errors for res in run.results}
    # Timeouts count with upstream errors for the 422-vs-503 decision (R21).
    assert upstream == {"s-01": 1, "s-02": 0, "s-03": 1}


async def test_rejected_attempt_is_kept_in_slot_history(run: GraphRunner) -> None:
    seen: list[int] = []

    def ver(
        schema: type[BaseModel], messages: Sequence[BaseMessage], tags: Sequence[str]
    ) -> Outcome:
        seen.append(1)
        return verdict(messages, failing=("difficulty_matches",) if len(seen) == 1 else ())

    await run(gen=always_valid, ver=ver, count=1)
    history = run.results[0].history
    assert len(history) == 1
    assert history[0].attempt == 1 and history[0].candidate is not None
    assert history[0].failures[0].code == "difficulty_matches"
    assert history[0].failures[0].detail == "difficulty_matches rationale"


async def test_failed_model_call_is_kept_with_no_candidate(run: GraphRunner) -> None:
    gen = first_call_per_slot(lambda n: ModelOutputError("bad output"), always_valid)
    await run(gen=gen, ver=always_pass, count=1)
    history = run.results[0].history
    assert len(history) == 1
    assert history[0].attempt == 1 and history[0].candidate is None
    assert history[0].failures[0].code == "generator_output_invalid"


async def test_verification_errors_are_recorded_and_retried(run: GraphRunner) -> None:
    errors: dict[int, Exception] = {
        1: ModelOutputError("bad output"),
        2: TimeoutError(),
        3: UpstreamUnavailable("Model y returned HTTP 503."),
    }
    ver = first_call_per_slot(lambda n: errors[n], always_pass)
    prompts: dict[int, list[Sequence[BaseMessage]]] = defaultdict(list)
    r = await run(gen=recording(always_valid, prompts), ver=ver, count=3)
    assert r.report.delivered == 3 and r.report.attempts == 6
    assert r.report.rejections == {
        "verifier_output_invalid": 1,
        "timeout": 1,
        "upstream_error": 1,
    }
    # Nothing was judged: the regeneration starts afresh, without previous attempt or reasons.
    assert regeneration_input(prompts[2][1]) == ""


class SlowFirstCall:
    """Async model double whose first call per slot outlives the node's run timeout."""

    def __init__(self, model_id: str, script: Script, delay_s: float = 0.5) -> None:
        self.model_id = model_id
        self._script = script
        self._delay_s = delay_s
        self._seen: set[int] = set()

    async def ainvoke[T: BaseModel](
        self,
        messages: Sequence[BaseMessage],
        schema: type[T],
        *,
        timeout_s: float,
        tags: Sequence[str],
    ) -> T:
        number = slot_number(tags)
        if number not in self._seen:
            self._seen.add(number)
            await asyncio.sleep(self._delay_s)
        outcome = self._script(schema, messages, tags)
        assert isinstance(outcome, schema)
        return outcome


@pytest.mark.parametrize("slow_node", ["generate", "verify"])
async def test_node_timeout_is_recorded_as_timeout_failure(
    run: GraphRunner, monkeypatch: pytest.MonkeyPatch, slow_node: str
) -> None:
    monkeypatch.setattr(graph_module, "NODE_TIMEOUT_MARGIN_S", 0.0)
    gen: Script | SlowFirstCall = always_valid
    ver: Script | SlowFirstCall = always_pass
    if slow_node == "generate":
        gen = SlowFirstCall("test/generator", always_valid)
    else:
        ver = SlowFirstCall("test/verifier", always_pass)
    r = await run(gen=gen, ver=ver, count=2, llm_timeout_s=0.05)
    assert r.report.delivered == 2 and r.report.rejections == {"timeout": 2}
    assert r.report.attempts == 4 and r.report.regenerations == 2


async def test_citation_outside_focus_is_rejected(run: GraphRunner, document: Document) -> None:
    outside = [HumanMessage(f'<passage id="p-0012">{document.passage_text("p-0012")}</passage>')]

    def gen(
        schema: type[BaseModel], messages: Sequence[BaseMessage], tags: Sequence[str]
    ) -> Outcome:
        return candidate_from_prompt(outside, type="single", n_correct=1)

    with pytest.raises(NoValidQuestion):
        await run(gen=gen, ver=always_pass, count=1, focus={"sections": ["La photosynthèse"]})
    assert run.results[0].failures == ["citation_out_of_focus"] * 2  # budget: 2 x 1


def english(
    schema: type[BaseModel], messages: Sequence[BaseMessage], tags: Sequence[str]
) -> Outcome:
    return valid(messages, tags).model_copy(
        update={
            "stem": "Which of the following statements is true?",
            "options": [
                "Green plants turn sunlight into sugar",
                "A rumor without any basis",
                "An old popular legend",
                "A hypothesis that was never checked",
            ],
        }
    )


async def test_wrong_language_is_rejected_when_checked(run: GraphRunner) -> None:
    with pytest.raises(NoValidQuestion):
        await run(gen=english, ver=always_pass, count=1)
    assert run.results[0].failures == ["wrong_language"] * 2  # budget: 2 x 1


async def test_language_is_not_checked_when_disabled(run: GraphRunner) -> None:
    r = await run(gen=english, ver=always_pass, count=1, check_language=False)
    assert r.report.delivered == 1


@pytest.mark.parametrize("failing", ["generator", "verifier"])
async def test_programming_errors_still_fail_the_run(run: GraphRunner, failing: str) -> None:
    # The OpenRouter adapter turns every failed call into a domain error, except programming
    # errors, which it lets through: those must still fail the run loudly.
    bug = raise_(NotImplementedError("bug in a node"))
    with pytest.raises(NotImplementedError, match="bug in a node"):
        if failing == "generator":
            await run(gen=bug, ver=always_pass, count=1)
        else:
            await run(gen=always_valid, ver=bug, count=1)


# --- credit limit (R18) --------------------------------------------------------------------

CREDIT = CreditLimitReached("Model x returned HTTP 402.")


@pytest.mark.parametrize("node", ["generate", "verify"])
async def test_credit_limit_without_any_question_raises_credit_limit(
    run: GraphRunner, node: str
) -> None:
    gen = raise_(CREDIT) if node == "generate" else always_valid
    ver = raise_(CREDIT) if node == "verify" else always_pass
    # One slot at a time: s-01 hits the limit, then nothing else is attempted.
    with pytest.raises(CreditLimitReached, match="HTTP 402"):
        await run(gen=gen, ver=ver, count=2, max_concurrency=1)
    assert run.ctx is not None and run.ctx.budget.used == 1
    attempts = sorted(res.attempts for res in run.results)
    assert attempts == [0, 1] and all(res.status == "failed" for res in run.results)
    assert len(run.results) == 2  # no replacement


async def test_credit_limit_after_some_questions_gives_partial_quiz_with_warning(
    run: GraphRunner,
) -> None:
    def gen(
        schema: type[BaseModel], messages: Sequence[BaseMessage], tags: Sequence[str]
    ) -> Outcome:
        assert run.ctx is not None
        if len(run.ctx.collector.accepted) >= 2:
            return CREDIT
        return always_valid(schema, messages, tags)

    r = await run(gen=gen, ver=always_pass, count=3, max_concurrency=1)
    assert r.report.delivered == 2 and r.report.replacements == 0
    assert r.report.partial_reason == "credit_limit_reached"
    assert r.report.warnings == ["sample_warning", "credit_limit_reached"]
    assert r.report.attempts == 3 and r.report.rejections == {"upstream_error": 1}
    stopped = next(res for res in run.results if res.status == "failed")
    assert stopped.attempts == 1 and stopped.upstream_errors == 1


@pytest.mark.parametrize(
    ("error", "warnings"),
    [
        (CREDIT, {"credit_limit_reached", "duplicate_check_skipped"}),
        (UpstreamUnavailable("embeddings returned HTTP 503."), {"duplicate_check_skipped"}),
    ],
)
async def test_embedding_errors_in_duplicate_check_keep_the_verified_question(
    run: GraphRunner, monkeypatch: pytest.MonkeyPatch, error: Exception, warnings: set[str]
) -> None:
    # docs/verification.md#duplicates: the duplicate check is best effort, it never discards a
    # verified question; a credit limit is still recorded, so that no attempt starts after it.
    ctx = await run.context(gen=always_valid, ver=always_pass, count=1)

    async def failing_embedding(text: str) -> list[float]:
        raise error

    monkeypatch.setattr(ctx.collector._index, "embed", failing_embedding)
    state = await build_graph(ctx.settings).ainvoke({}, {}, context=ctx)
    [result] = state["results"]
    assert result.status == "accepted" and result.attempts == 1 and result.failures == []
    assert (ctx.credit_limit_error is not None) == isinstance(error, CreditLimitReached)
    report = finish(ctx, state["results"]).report
    assert report.delivered == 1 and warnings <= set(report.warnings)


class _ScriptedRunnable:
    """Stands in for the ``ChatOpenRouter`` structured runnable inside the real adapter."""

    def __init__(self, script: Script) -> None:
        self._script = script

    async def ainvoke(self, messages: Sequence[BaseMessage], config: RunnableConfig) -> object:
        outcome = self._script(CandidateQuestion, messages, config.get("tags", []))
        if isinstance(outcome, Exception):
            raise outcome
        return {"raw": None, "parsed": outcome, "parsing_error": None}


async def test_unclassified_model_call_failure_costs_one_attempt(run: GraphRunner) -> None:
    # langchain_openrouter raises a plain ValueError when OpenRouter answers HTTP 200 with no
    # choices: through the real adapter, it costs one attempt instead of failing the request.
    no_choices = ValueError("OpenRouter API returned a response with no choices.")
    failed: set[int] = set()

    def script(
        schema: type[BaseModel], messages: Sequence[BaseMessage], tags: Sequence[str]
    ) -> Outcome:
        if slot_number(tags) == 2 and not failed:
            failed.add(2)
            return no_choices
        return always_valid(schema, messages, tags)

    generator = OpenRouterStructuredModel(
        model_id="test/generator", api_key=SecretStr("sk-test"), temperature=0.7, provider={}
    )
    generator._runnables[CandidateQuestion] = _ScriptedRunnable(script)  # type: ignore[assignment]
    r = await run(gen=generator, ver=always_pass, count=3)
    assert r.report.delivered == 3 and r.report.attempts == 4 and r.report.regenerations == 1
    assert r.report.rejections == {"upstream_error": 1}
    failed_once = next(res for res in run.results if res.attempts == 2)
    assert failed_once.upstream_errors == 1 and failed_once.status == "accepted"


async def test_upstream_unavailable_is_still_retried(run: GraphRunner) -> None:
    gen = first_call_per_slot(
        lambda n: UpstreamUnavailable("Model x returned HTTP 503."), always_valid
    )
    r = await run(gen=gen, ver=always_pass, count=2)
    assert (
        r.report.delivered == 2
        and r.report.attempts == 4
        and r.report.warnings == ["sample_warning"]
    )


# --- replayable zone windows (R19) ---------------------------------------------------------


def main_passage_ids(messages: Sequence[BaseMessage]) -> list[str]:
    main = str(messages[-1].content).split("Related passages (context):")[0]
    return [pid for pid, _ in prompt_passages([HumanMessage(main)])]


class DelayedGenerator:
    """Async generator double: records every prompt per slot and delays slot n by delay(n)."""

    def __init__(self, delay: Callable[[int], float]) -> None:
        self.model_id = "test/generator"
        self._delay = delay
        self.prompts: dict[int, list[Sequence[BaseMessage]]] = defaultdict(list)

    async def ainvoke[T: BaseModel](
        self,
        messages: Sequence[BaseMessage],
        schema: type[T],
        *,
        timeout_s: float,
        tags: Sequence[str],
    ) -> T:
        number = slot_number(tags)
        self.prompts[number].append(messages)
        await asyncio.sleep(self._delay(number))
        outcome = valid(messages, tags)
        assert isinstance(outcome, schema)
        return outcome


async def test_zone_windows_replay_from_the_seed_whatever_the_completion_order(
    run: GraphRunner, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Zones of 3 passages (~300 chars each) and a 700-char window: a window must be drawn.
    monkeypatch.setattr(generator_module, "ZONE_CONTEXT_MAX_CHARS", 700)
    windows: list[dict[int, list[list[str]]]] = []
    orders: list[list[str]] = []
    # Later slots answer sooner in the second run. Steps of 50 ms stay far above the scheduling
    # jitter of a busy CI runner (10 ms steps once swapped two slots there).
    for delay, concurrency in ((lambda n: 0.0, 1), (lambda n: 0.05 * (5 - n), 8)):
        generator = DelayedGenerator(delay)
        # Every slot is regenerated once, so draws interleave differently in the two runs.
        await run(
            gen=generator, ver=fail_first_time_per_slot(), count=4, max_concurrency=concurrency
        )
        assert run.ctx is not None
        orders.append([accepted.slot.id for accepted in run.ctx.collector.accepted])
        windows.append(
            {n: [main_passage_ids(m) for m in calls] for n, calls in generator.prompts.items()}
        )
    # The property under test is that the windows do not depend on the completion order; the
    # second run only has to complete in another order than the first.
    assert orders[0] == ["s-01", "s-02", "s-03", "s-04"]
    assert orders[1] != orders[0]
    assert windows[0] == windows[1]
    assert run.ctx is not None
    zone_sizes = {len(zone.passage_ids) for zone in run.ctx.zones}
    assert zone_sizes == {3}
    assert all(len(w) == 2 for calls in windows[0].values() for w in calls)


# --- review fix round 1 --------------------------------------------------------------------


def on_event_loop() -> bool:
    try:
        asyncio.get_running_loop()
    except RuntimeError:  # LangGraph runs sync callables in a thread pool, without a loop
        return False
    return True


class LoopCheckedBudget(AttemptBudget):
    """Budget that records any access made outside the event loop."""

    def __init__(self, total: int) -> None:
        super().__init__(total)
        self.acquisitions = 0
        self.off_loop: list[str] = []

    def try_acquire(self) -> bool:
        self.acquisitions += 1
        if not on_event_loop():
            self.off_loop.append("try_acquire")
        return super().try_acquire()

    @property
    def remaining(self) -> int:
        if not on_event_loop():
            self.off_loop.append("remaining")
        return super().remaining


class LoopCheckedClock(FakeClock):
    """Clock that counts the deadline checks made outside the event loop."""

    def __init__(self) -> None:
        super().__init__()
        self.off_loop = 0

    def __call__(self) -> float:
        if not on_event_loop():
            self.off_loop += 1
        return super().__call__()


async def test_routers_and_shared_state_run_on_the_event_loop(
    run: GraphRunner, document: Document
) -> None:
    zone_0 = set(build_zones(document.passages, 4)[0].passage_ids)
    clock = LoopCheckedClock()
    ctx = await run.context(
        gen=valid_except_in(zone_0),
        ver=fail_first_time_per_slot(),
        count=4,
        attempt_budget_factor=3.0,
        clock=clock,
    )
    budget = LoopCheckedBudget(12)
    ctx.budget = budget
    state = await build_graph(ctx.settings).ainvoke({}, {}, context=ctx)
    # Retries and a replacement wave were exercised (routers and replan).
    assert budget.acquisitions > 8
    assert any(result.slot.replacement_of for result in state["results"])
    assert budget.off_loop == [] and clock.off_loop == 0


async def test_cooperative_deadline_stop_reports_deadline_exceeded(
    run: GraphRunner, clock: FakeClock
) -> None:
    # 10 s left after the first generation: below min_attempt_s (15 s) but not expired.
    r = await run(
        gen=valid_but_clock_jumps(clock, 110),
        ver=always_pass,
        count=2,
        clock=clock,
        max_concurrency=1,
    )
    assert run.ctx is not None and not run.ctx.deadline.expired()
    assert r.report.delivered == 1 and r.report.partial_reason == "deadline_exceeded"


class Hangs:
    """Model double that never answers in time."""

    model_id = "test/generator"

    async def ainvoke[T: BaseModel](
        self,
        messages: Sequence[BaseMessage],
        schema: type[T],
        *,
        timeout_s: float,
        tags: Sequence[str],
    ) -> T:
        await asyncio.sleep(10)
        raise AssertionError("cancelled by the node timeout before this point")


@pytest.mark.parametrize("kind", ["adapter_timeout", "node_timeout"])
async def test_timeouts_on_every_attempt_map_to_upstream_unavailable(
    run: GraphRunner, monkeypatch: pytest.MonkeyPatch, kind: str
) -> None:
    if kind == "adapter_timeout":
        with pytest.raises(UpstreamUnavailable):
            await run(gen=raise_(TimeoutError()), ver=always_pass, count=1)
    else:
        monkeypatch.setattr(graph_module, "NODE_TIMEOUT_MARGIN_S", 0.0)
        with pytest.raises(UpstreamUnavailable):
            await run(gen=Hangs(), ver=always_pass, count=1, llm_timeout_s=0.05)
    assert run.results[0].failures == ["timeout", "timeout"]  # budget: 2 x 1


async def test_each_slot_logs_its_outcome_without_document_text(
    run: GraphRunner, document: Document
) -> None:
    zone_0 = set(build_zones(document.passages, 4)[0].passage_ids)
    with structlog.testing.capture_logs() as logs:
        r = await run(
            gen=valid_except_in(zone_0), ver=always_pass, count=4, attempt_budget_factor=3.0
        )
    assert r.report.replacements == 1
    finished = [event for event in logs if event["event"] == "slot_finished"]
    assert len(finished) == 5  # 4 initial slots + 1 replacement
    expected_keys = {
        "slot_id",
        "zone_id",
        "difficulty",
        "type",
        "status",
        "attempts",
        "failures",
        "upstream_errors",
        "replacement_of",
    }
    assert all(expected_keys <= set(event) for event in finished)
    failed = [event for event in finished if event["status"] == "failed"]
    assert len(failed) == 1
    assert failed[0]["attempts"] == 3 and failed[0]["failures"]
    replacement = [event for event in finished if event["replacement_of"] is not None]
    assert len(replacement) == 1
    assert replacement[0]["replacement_of"] == failed[0]["slot_id"]
    assert replacement[0]["status"] == "accepted"
    rendered = repr(finished)
    assert all(document.passage_text(pid)[:40] not in rendered for pid in zone_0)

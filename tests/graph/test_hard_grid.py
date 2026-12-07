"""Hard-question grid (setting ``hard_grid``, DESIGN C-53, PRD Q-15)."""

from collections import defaultdict
from collections.abc import Sequence

from langchain_core.messages import BaseMessage
from pydantic import BaseModel

from quiztonic.generation.schemas import (
    CandidateQuestion,
    GridFact,
    HardCandidateQuestion,
    PlannedDistractor,
)
from quiztonic.llm.prompts import fragment
from tests.graph.conftest import GraphRunner
from tests.graph.test_cost_levers import batching
from tests.graph.test_distractor_levers import _system_text
from tests.graph.test_graph import Outcome, always_pass, recording, regeneration_input, valid
from tests.support.fakes import ScriptedStructuredModel


def with_grid(candidate: CandidateQuestion, *, crossed: bool = True) -> HardCandidateQuestion:
    """``candidate`` with a grid on its two key passages; ``crossed=False`` lets fact A decide."""
    key = set(candidate.correct_indices)
    ids = [c.passage_id for c in candidate.citations if key.intersection(c.supports_options)]
    distractors = [o for i, o in enumerate(candidate.options) if i not in key]
    flags = [(False, True), (True, False), (True, True)] if crossed else [(True, False)] * 3
    plan = [
        PlannedDistractor(option=text, ruled_out_by_fact_a=a, ruled_out_by_fact_b=b)
        for text, (a, b) in zip(distractors, flags, strict=False)
    ]
    return HardCandidateQuestion(
        fact_a=GridFact(passage_id=ids[0], fact="Premier fait."),
        fact_b=GridFact(passage_id=ids[1], fact="Second fait."),
        bridge="Les deux faits ensemble.",
        distractor_plan=plan,
        **candidate.model_dump(),
    )


def grid_generator(*, crossed_after: int = 0) -> object:
    """Grid on hard calls; the first ``crossed_after`` hard calls of a slot let fact A decide."""
    calls: dict[str, int] = defaultdict(int)

    def script(
        schema: type[BaseModel], messages: Sequence[BaseMessage], tags: Sequence[str]
    ) -> Outcome:
        candidate = valid(messages, tags)
        if schema is not HardCandidateQuestion:
            return candidate
        slot = next(tag for tag in tags if tag.startswith("slot:"))
        calls[slot] += 1
        return with_grid(candidate, crossed=calls[slot] > crossed_after)

    return script


def _schemas(run: GraphRunner) -> list[str]:
    assert run.ctx is not None
    model = run.ctx.models.generation
    assert isinstance(model, ScriptedStructuredModel)
    return [name for name, _ in model.calls]


async def test_off_by_default_hard_slots_use_the_ordinary_schema(run: GraphRunner) -> None:
    prompts: dict[int, list[Sequence[BaseMessage]]] = defaultdict(list)
    r = await run(
        gen=recording(grid_generator(), prompts), ver=always_pass, count=3, difficulty={"hard": 1.0}
    )
    assert r.report.delivered == 3
    assert set(_schemas(run)) == {"CandidateQuestion"}
    assert all("## Hard questions" not in _system_text(p[0]) for p in prompts.values())


async def test_hard_slots_ask_for_the_grid_and_others_do_not(run: GraphRunner) -> None:
    prompts: dict[int, list[Sequence[BaseMessage]]] = defaultdict(list)
    r = await run(
        gen=recording(grid_generator(), prompts),
        ver=always_pass,
        count=6,
        difficulty={"easy": 0.34, "medium": 0.33, "hard": 0.33},
        hard_grid=True,
        deciding_quotes=False,  # on by default, it would end the prompt instead
    )
    assert r.report.delivered == 6 and r.report.rejections == {}
    assert run.ctx is not None
    model = run.ctx.models.generation
    assert isinstance(model, ScriptedStructuredModel)
    by_slot = {next(t for t in tags if t.startswith("slot:")): name for name, tags in model.calls}
    for result in run.results:
        hard = result.slot.difficulty == "hard"
        expected = "HardCandidateQuestion" if hard else "CandidateQuestion"
        assert by_slot[f"slot:{result.slot.id}"] == expected
    assert {result.slot.difficulty for result in run.results} == {"easy", "medium", "hard"}
    # One system prompt for the whole document, hard or not: the cache still holds (C-38).
    systems = {_system_text(p[0]) for p in prompts.values()}
    assert len(systems) == 1 and next(iter(systems)).endswith(fragment("hard_grid"))


async def test_a_grid_where_one_fact_decides_is_rejected_before_verification(
    run: GraphRunner,
) -> None:
    prompts: dict[int, list[Sequence[BaseMessage]]] = defaultdict(list)
    verified: dict[int, list[Sequence[BaseMessage]]] = defaultdict(list)
    r = await run(
        gen=recording(grid_generator(crossed_after=1), prompts),
        ver=recording(always_pass, verified),
        count=1,
        difficulty={"hard": 1.0},
        hard_grid=True,
    )
    assert r.report.delivered == 1 and r.report.rejections == {"hard_grid": 1}
    assert len(verified[1]) == 1  # the rejected attempt never reached the verifier
    shown = regeneration_input(prompts[1][1])
    assert '"distractor_plan"' in shown  # the previous grid is shown back
    assert "- hard_grid: fact A alone rules out every distractor" in shown


async def test_hard_slots_leave_the_batch_for_a_call_of_their_own(run: GraphRunner) -> None:
    script = batching()

    def gen(
        schema: type[BaseModel], messages: Sequence[BaseMessage], tags: Sequence[str]
    ) -> Outcome:
        if schema is HardCandidateQuestion:
            return with_grid(valid(messages, tags))
        return script(schema, messages, tags)

    r = await run(
        gen=gen,
        ver=always_pass,
        count=6,
        batch_size=3,
        difficulty={"easy": 0.5, "hard": 0.5},
        hard_grid=True,
    )
    names = _schemas(run)
    hard = sum(result.slot.difficulty == "hard" for result in run.results)
    assert r.report.delivered == 6 and hard >= 1
    assert names.count("HardCandidateQuestion") == hard
    assert names.count("CandidateQuestion") == 0  # every other slot came from its batch

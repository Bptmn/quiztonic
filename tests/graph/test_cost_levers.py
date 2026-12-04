"""Cost levers of DESIGN C-37: batch generation of first attempts and the prompt-cache marker."""

import re
from collections.abc import Sequence

from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage
from pydantic import BaseModel

from quiztonic.generation.generator import batch_groups
from quiztonic.generation.planner import Slot
from quiztonic.generation.schemas import CandidateBatch, CandidateQuestion
from quiztonic.llm.port import ModelOutputError
from tests.graph.conftest import GraphRunner
from tests.graph.test_graph import always_pass, always_valid
from tests.support.fakes import Script, ScriptedStructuredModel, candidate_from_prompt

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


def _generation_calls(run: GraphRunner) -> list[tuple[str, list[str]]]:
    assert run.ctx is not None
    model = run.ctx.models.generation
    assert isinstance(model, ScriptedStructuredModel)
    return model.calls


async def test_batch_writes_first_attempts_in_one_call_per_group(run: GraphRunner) -> None:
    r = await run(gen=batching(), ver=always_pass, count=6, batch_size=3)
    calls = _generation_calls(run)
    assert r.report.delivered == 6 and r.report.attempts == 6
    assert [name for name, _ in calls] == ["CandidateBatch", "CandidateBatch"]
    assert all("batch" in tags and "task:generation" in tags for _, tags in calls)


async def test_a_slot_missing_from_the_batch_falls_back_to_its_own_call(
    run: GraphRunner,
) -> None:
    r = await run(gen=batching(drop_last=True), ver=always_pass, count=4, batch_size=4)
    names = [name for name, _ in _generation_calls(run)]
    assert names == ["CandidateBatch", "CandidateQuestion"]
    assert r.report.delivered == 4 and r.report.attempts == 4


async def test_a_failed_batch_never_costs_an_attempt(run: GraphRunner) -> None:
    r = await run(gen=batching(fail=True), ver=always_pass, count=4, batch_size=2)
    names = [name for name, _ in _generation_calls(run)]
    assert names.count("CandidateBatch") == 2 and names.count("CandidateQuestion") == 4
    assert r.report.delivered == 4 and r.report.attempts == 4
    assert r.report.rejections == {}


async def test_regenerations_stay_one_call_per_slot(run: GraphRunner) -> None:
    failed_once: set[str] = set()

    def verifier(
        schema: type[BaseModel], messages: Sequence[BaseMessage], tags: Sequence[str]
    ) -> BaseModel | Exception:
        slot = next(tag for tag in tags if tag.startswith("slot:"))
        if slot not in failed_once:
            failed_once.add(slot)
            return ModelOutputError("verifier hiccup")
        return always_pass(schema, messages, tags)

    r = await run(gen=batching(), ver=verifier, count=2, batch_size=2)
    names = [name for name, _ in _generation_calls(run)]
    assert names == ["CandidateBatch", "CandidateQuestion", "CandidateQuestion"]
    assert r.report.delivered == 2 and r.report.regenerations == 2


async def test_batch_size_one_keeps_one_call_per_slot(run: GraphRunner) -> None:
    await run(gen=batching(), ver=always_pass, count=3)
    assert [name for name, _ in _generation_calls(run)] == ["CandidateQuestion"] * 3


async def test_prompt_cache_marks_the_generation_system_prompt(run: GraphRunner) -> None:
    seen: list[Sequence[BaseMessage]] = []

    def gen(
        schema: type[BaseModel], messages: Sequence[BaseMessage], tags: Sequence[str]
    ) -> BaseModel | Exception:
        seen.append(messages)
        return always_valid(schema, messages, tags)

    await run(gen=gen, ver=always_pass, count=3, prompt_cache=True)
    systems = [m[0] for m in seen]
    assert all(isinstance(s, SystemMessage) and isinstance(s.content, list) for s in systems)
    blocks = [s.content[0] for s in systems]
    assert all(isinstance(b, dict) and b["cache_control"] == {"type": "ephemeral"} for b in blocks)
    # The point of the marker: every slot of a document sends the same system prompt.
    assert len({str(b) for b in blocks}) == 1


def test_batch_groups_follow_the_zones() -> None:
    slots = [
        Slot(id=f"s-0{n}", zone_id=z, difficulty="easy", type="single")
        for n, z in [(1, 3), (2, 0), (3, 2), (4, 1), (5, 4)]
    ]
    groups = batch_groups(slots, 2)
    assert [[s.zone_id for s in g] for g in groups] == [[0, 1], [2, 3], [4]]

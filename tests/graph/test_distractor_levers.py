"""Distractor levers of the quality phase (DESIGN C-new): easy-distractor rule, key length check."""

from collections import defaultdict
from collections.abc import Sequence

from langchain_core.messages import BaseMessage, SystemMessage
from pydantic import BaseModel

from quiztonic.llm.prompts import fragment
from tests.graph.conftest import GraphRunner
from tests.graph.test_graph import (
    Outcome,
    always_pass,
    always_valid,
    recording,
    regeneration_input,
    valid,
)

RULE_TITLE = "## Distractors of easy questions"


def _system_text(messages: Sequence[BaseMessage]) -> str:
    system = messages[0]
    assert isinstance(system, SystemMessage)
    if isinstance(system.content, str):
        return system.content
    block = system.content[0]
    assert isinstance(block, dict)
    return str(block["text"])


async def test_easy_distractor_rule_is_off_by_default(run: GraphRunner) -> None:
    prompts: dict[int, list[Sequence[BaseMessage]]] = defaultdict(list)
    await run(gen=recording(always_valid, prompts), ver=always_pass, count=2)
    assert all(RULE_TITLE not in _system_text(p[0]) for p in prompts.values())


async def test_easy_distractor_rule_ends_the_same_system_prompt_for_every_slot(
    run: GraphRunner,
) -> None:
    prompts: dict[int, list[Sequence[BaseMessage]]] = defaultdict(list)
    await run(
        gen=recording(always_valid, prompts),
        ver=always_pass,
        count=3,
        easy_distractors=True,
        prompt_cache=True,
    )
    systems = {_system_text(p[0]) for p in prompts.values()}
    assert len(systems) == 1  # still one cacheable system prompt per document (C-38)
    (system,) = systems
    assert system.endswith(fragment("easy_distractors"))
    assert "Return only the structured object requested." in system


def _long_key_first(
    schema: type[BaseModel], messages: Sequence[BaseMessage], tags: Sequence[str]
) -> Outcome:
    """A key 30 characters longer than every distractor on the first attempt only."""
    candidate = valid(messages, tags)
    if regeneration_input(messages):
        return candidate
    options = list(candidate.options)
    options[candidate.correct_indices[0]] += " ainsi que tout le détail utile"
    return candidate.model_copy(update={"options": options})


async def test_key_length_check_rejects_a_conspicuous_key_before_verification(
    run: GraphRunner,
) -> None:
    prompts: dict[int, list[Sequence[BaseMessage]]] = defaultdict(list)
    verified: dict[int, list[Sequence[BaseMessage]]] = defaultdict(list)
    r = await run(
        gen=recording(_long_key_first, prompts),
        ver=recording(always_pass, verified),
        count=1,
        key_length_check=True,
    )
    assert r.report.delivered == 1 and r.report.rejections == {"length_cue": 1}
    assert len(verified[1]) == 1  # the rejected attempt never reached the verifier
    assert "- length_cue: the correct option is noticeably longer" in regeneration_input(
        prompts[1][1]
    )


async def test_key_length_check_is_off_by_default(run: GraphRunner) -> None:
    r = await run(gen=_long_key_first, ver=always_pass, count=1)
    assert r.report.delivered == 1 and r.report.rejections == {}

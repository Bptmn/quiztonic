"""Rule (b): an undetermined distractor goes to the blind solver
(docs/verification.md#blind-check)."""

import asyncio
import re
from collections.abc import Sequence

import pytest
from langchain_core.messages import BaseMessage
from pydantic import BaseModel

from quiztonic.domain.errors import NoValidQuestion, UpstreamUnavailable
from quiztonic.generation import graph as graph_module
from quiztonic.generation.blind import (
    blind_decision,
    build_blind_messages,
    read_solution,
    shuffled_order,
)
from quiztonic.generation.schemas import (
    BlindOption,
    BlindSolution,
    OptionVerdict,
    Verification,
)
from quiztonic.llm.port import ModelOutputError
from tests.graph.conftest import GraphRunner
from tests.graph.test_graph import (
    Outcome,
    always_pass,
    always_valid,
    blind_none_defensible,
    blind_solution,
    declared_key,
    fail_first_time_per_slot,
    regeneration_input,
    verdict,
)
from tests.support.fakes import Script, ScriptedStructuredModel, slot_number

_OPTION_LINE = re.compile(r"^(\d)\) (.+)$", re.MULTILINE)


def undetermined_distractor(
    schema: type[BaseModel], messages: Sequence[BaseMessage], tags: Sequence[str]
) -> Outcome:
    """The key is confirmed, but the last distractor stays undetermined."""
    passed = verdict(messages)
    last = passed.options[3].model_copy(update={"status": "not_determinable"})
    return passed.model_copy(update={"options": [*passed.options[:3], last]})


def shown_options(messages: Sequence[BaseMessage]) -> dict[str, int]:
    """Option text -> index shown to the blind solver."""
    content = str(messages[-1].content).split("Passages from the source document:")[0]
    return {text: int(index) for index, text in _OPTION_LINE.findall(content)}


def defend(option_text: str) -> Script:
    """A blind solver that finds the option with this text defensible, wherever it is shown."""

    def script(
        schema: type[BaseModel], messages: Sequence[BaseMessage], tags: Sequence[str]
    ) -> Outcome:
        shown = shown_options(messages)
        return blind_solution([shown[option_text]] if option_text in shown else [])

    return script


def defend_first_time_per_slot(option_text: str) -> Script:
    seen: set[int] = set()

    def script(
        schema: type[BaseModel], messages: Sequence[BaseMessage], tags: Sequence[str]
    ) -> Outcome:
        number = slot_number(tags)
        if number in seen:
            return blind_solution()
        seen.add(number)
        return defend(option_text)(schema, messages, tags)

    return script


_DISTRACTOR = "Une légende populaire ancienne"  # option 3 of single candidates (fakes._DISTRACTORS)


async def test_undetermined_distractor_is_delivered_when_the_blind_solver_refutes_it(
    run: GraphRunner,
) -> None:
    blind = ScriptedStructuredModel("test/blind", blind_none_defensible)
    r = await run(gen=always_valid, ver=undetermined_distractor, blind=blind, count=3)
    assert r.report.delivered == 3 and r.report.attempts == 3
    assert r.report.rejections == {} and r.report.first_pass_rejections == 0
    assert r.report.blind_check.model_dump() == {"checked": 3, "rejected": 0, "failed": 0}
    assert [schema for schema, _ in blind.calls] == ["BlindSolution"] * 3


async def test_blind_solver_is_not_called_when_every_distractor_is_refuted(
    run: GraphRunner,
) -> None:
    blind = ScriptedStructuredModel("test/blind", blind_none_defensible)
    r = await run(gen=always_valid, ver=always_pass, blind=blind, count=3)
    assert r.report.delivered == 3 and blind.calls == []
    assert r.report.blind_check.model_dump() == {"checked": 0, "rejected": 0, "failed": 0}


async def test_blind_solver_is_not_called_when_another_criterion_fails(run: GraphRunner) -> None:
    failing = fail_first_time_per_slot()

    def undetermined_and_unclear(
        schema: type[BaseModel], messages: Sequence[BaseMessage], tags: Sequence[str]
    ) -> Outcome:
        judged = undetermined_distractor(schema, messages, tags)
        assert isinstance(judged, Verification)
        other = failing(schema, messages, tags)
        assert isinstance(other, Verification)
        return judged.model_copy(update={"distractors_plausible": other.distractors_plausible})

    blind = ScriptedStructuredModel("test/blind", blind_none_defensible)
    r = await run(gen=always_valid, ver=undetermined_and_unclear, blind=blind, count=2)
    assert r.report.rejections == {"distractors_plausible": 2}
    # Only the second attempts, whose criteria pass, reach the blind check.
    assert r.report.blind_check.checked == 2 and len(blind.calls) == 2


async def test_defensible_distractor_rejects_and_feeds_the_regeneration(
    run: GraphRunner,
) -> None:
    from tests.graph.test_graph import recording

    prompts: dict[int, list[Sequence[BaseMessage]]] = {1: [], 2: []}
    r = await run(
        gen=recording(always_valid, prompts),
        ver=undetermined_distractor,
        blind=defend_first_time_per_slot(_DISTRACTOR),
        count=2,
    )
    assert r.report.delivered == 2 and r.report.attempts == 4
    assert r.report.rejections == {"blind_defensible": 2}
    assert r.report.first_pass_rejections == 2
    assert r.report.blind_check.model_dump() == {"checked": 4, "rejected": 2, "failed": 0}
    feedback = regeneration_input(prompts[1][1])
    assert "blind_defensible" in feedback and "outside the key [3]" in feedback
    assert "shown option" in feedback  # the solver's rationale reaches the generator


async def test_key_judged_defensible_does_not_reject(run: GraphRunner) -> None:
    def defend_everything_in_the_key(
        schema: type[BaseModel], messages: Sequence[BaseMessage], tags: Sequence[str]
    ) -> Outcome:
        shown = shown_options(messages)
        key_text = next(text for text in shown if text not in _DISTRACTORS)
        return blind_solution([shown[key_text]])

    r = await run(
        gen=always_valid, ver=undetermined_distractor, blind=defend_everything_in_the_key, count=2
    )
    assert r.report.delivered == 2 and r.report.blind_check.rejected == 0


_DISTRACTORS = {"Une hypothèse jamais vérifiée", "Une rumeur sans fondement réel", _DISTRACTOR}


async def test_blind_prompt_has_no_key_no_explanation_and_shuffled_options(
    run: GraphRunner,
) -> None:
    seen: list[tuple[list[BaseMessage], list[str]]] = []

    def spy(
        schema: type[BaseModel], messages: Sequence[BaseMessage], tags: Sequence[str]
    ) -> Outcome:
        seen.append((list(messages), list(tags)))
        return blind_solution()

    r = await run(gen=always_valid, ver=undetermined_distractor, blind=spy, count=4)
    assert r.report.delivered == 4 and len(seen) == 4
    orders = set()
    for messages, tags in seen:
        content = str(messages[-1].content)
        assert "Correct indices" not in content and "Explanation" not in content
        assert "Question type: single" in content
        assert '<passage id="p-' in content  # the cited passage and the evidence
        assert tags[0] == "task:blind" and tags[1].startswith("slot:s-")
        shown = shown_options(messages)
        assert set(shown) >= _DISTRACTORS
        orders.add(tuple(sorted(shown, key=shown.__getitem__)))
    assert len(orders) > 1  # the key is not always shown at the same place


@pytest.mark.parametrize(
    ("error", "code"),
    [
        (ModelOutputError("bad"), "blind_output_invalid"),
        (TimeoutError(), "timeout"),
        (UpstreamUnavailable("down"), "upstream_error"),
    ],
)
async def test_failed_blind_call_rejects_and_keeps_the_candidate_in_history(
    run: GraphRunner, error: Exception, code: str
) -> None:
    failed_once: set[int] = set()

    def flaky(
        schema: type[BaseModel], messages: Sequence[BaseMessage], tags: Sequence[str]
    ) -> Outcome:
        number = slot_number(tags)
        if number not in failed_once:
            failed_once.add(number)
            return error
        return blind_solution()

    r = await run(gen=always_valid, ver=undetermined_distractor, blind=flaky, count=2)
    assert r.report.delivered == 2 and r.report.rejections == {code: 2}
    assert r.report.blind_check.model_dump() == {"checked": 4, "rejected": 0, "failed": 2}
    for result in run.results:
        (record,) = result.history
        assert record.candidate is not None and record.failures[0].code == code


async def test_unusable_blind_indexes_reject_as_invalid_output(run: GraphRunner) -> None:
    def bad_indexes(
        schema: type[BaseModel], messages: Sequence[BaseMessage], tags: Sequence[str]
    ) -> Outcome:
        return BlindSolution(
            options=[BlindOption(index=0, defensible=False, rationale="r") for _ in range(4)]
        )

    with pytest.raises(NoValidQuestion):
        await run(gen=always_valid, ver=undetermined_distractor, blind=bad_indexes, count=1)
    assert run.results and all(
        set(result.failures) == {"blind_output_invalid"}
        and result.blind_failures == result.blind_checks == len(result.failures)
        for result in run.results
    )


class SlowBlind(ScriptedStructuredModel):
    """Hangs on each slot's first blind call, past the node's run timeout."""

    def __init__(self) -> None:
        super().__init__("test/blind", blind_none_defensible)
        self._slow: set[int] = set()

    async def ainvoke[T: BaseModel](
        self,
        messages: Sequence[BaseMessage],
        schema: type[T],
        *,
        timeout_s: float,
        tags: Sequence[str],
    ) -> T:
        number = slot_number(tags)
        if number not in self._slow:
            self._slow.add(number)
            await asyncio.sleep(5)
        return await super().ainvoke(messages, schema, timeout_s=timeout_s, tags=tags)


async def test_blind_node_timeout_is_a_timeout_failure(
    run: GraphRunner, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(graph_module, "NODE_TIMEOUT_MARGIN_S", 0.0)
    r = await run(
        gen=always_valid, ver=undetermined_distractor, blind=SlowBlind(), count=2,
        blind_timeout_s=0.05,
    )  # fmt: skip
    assert r.report.delivered == 2 and r.report.rejections == {"timeout": 2}
    assert r.report.blind_check.model_dump() == {"checked": 4, "rejected": 0, "failed": 2}


async def test_blind_call_timeout_is_bounded_by_its_setting_and_the_deadline(
    run: GraphRunner,
) -> None:
    timeouts: list[float] = []

    class Recording(ScriptedStructuredModel):
        async def ainvoke[T: BaseModel](
            self,
            messages: Sequence[BaseMessage],
            schema: type[T],
            *,
            timeout_s: float,
            tags: Sequence[str],
        ) -> T:
            timeouts.append(timeout_s)
            return await super().ainvoke(messages, schema, timeout_s=timeout_s, tags=tags)

    blind = Recording("test/blind", blind_none_defensible)
    await run(gen=always_valid, ver=undetermined_distractor, blind=blind, count=1,
              blind_timeout_s=7)  # fmt: skip
    assert timeouts == [7]


# --- pure helpers ---------------------------------------------------------------------------


def test_read_solution_maps_shown_indexes_back_to_the_original_options() -> None:
    order = [2, 0, 3, 1]  # order[shown] = original
    solution = BlindSolution(
        options=[
            BlindOption(index=shown, defensible=shown in {0, 2}, rationale=f"r{shown}")
            for shown in range(4)
        ]
    )
    verdict_ = read_solution(solution, order)
    assert verdict_.defensible == (2, 3)
    assert verdict_.rationales == ("r1", "r3", "r0", "r2")
    with pytest.raises(ModelOutputError):
        read_solution(BlindSolution(options=solution.options[:3]), order)


def test_blind_decision_accepts_only_when_no_option_outside_the_key_is_defensible() -> None:
    assert blind_decision([], [1]) and blind_decision([1], [1]) and blind_decision([0, 2], [0, 2])
    assert not blind_decision([1, 3], [1])


def test_shuffled_order_is_reproducible_and_a_permutation() -> None:
    assert shuffled_order("7:blind:s-01:1", 4) == shuffled_order("7:blind:s-01:1", 4)
    assert sorted(shuffled_order("x", 4)) == [0, 1, 2, 3]


def test_build_blind_messages_lists_passages_once_in_document_order(run: GraphRunner) -> None:
    document = run._document
    ids = [p.id for p in document.passages]
    messages = build_blind_messages(
        document,
        question_type="multiple",
        stem="Quels faits sont exacts ?",
        options=["a", "b", "c", "d"],
        order=[3, 2, 1, 0],
        passage_ids=[ids[4], ids[1], ids[4]],
    )
    content = str(messages[-1].content)
    assert content.count(f'id="{ids[4]}"') == 1
    assert content.index(f'id="{ids[1]}"') < content.index(f'id="{ids[4]}"')
    assert "0) d\n1) c\n2) b\n3) a" in content and "Question type: multiple" in content


def test_verdict_helper_keeps_the_declared_key() -> None:
    # Guard for the scripts above: the undetermined option is a distractor, never the key.
    messages = [BaseMessage(content="Correct indices: [0]", type="human")]
    judged = undetermined_distractor(Verification, messages, [])
    assert isinstance(judged, Verification)
    statuses = {v.index: v.status for v in judged.options}
    assert declared_key(messages) == {0} and statuses == {
        0: "correct",
        1: "incorrect",
        2: "incorrect",
        3: "not_determinable",
    }
    assert all(isinstance(v, OptionVerdict) for v in judged.options)

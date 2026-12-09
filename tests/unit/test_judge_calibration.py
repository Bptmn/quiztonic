import asyncio
from collections.abc import Sequence
from pathlib import Path
from typing import cast

import pytest
from langchain_core.messages import BaseMessage
from pydantic import BaseModel

from evals.bench.judge_calibration import (
    CalibrationItem,
    JudgeOutcome,
    build_pool,
    build_report,
    detection_by_kind,
    judge_items,
    load_reference,
    option_agreement,
    pedagogical_rates,
    rates,
    read_report,
    report_stem,
    select_items,
    to_markdown,
    write_reports,
)
from evals.judge import judge_candidate, judge_messages
from evals.replay import ReplayItem, run_budgeted
from evals.replay import read_report as read_run
from quiztonic.config import Limits
from quiztonic.domain.document import Document
from quiztonic.generation.schemas import (
    CandidateCitation,
    CandidateQuestion,
    CriterionVerdict,
    OptionVerdict,
    Verification,
)
from quiztonic.ingestion.sources import TextSource, ingest
from quiztonic.llm.costs import CostTracker
from quiztonic.llm.port import ModelOutputError
from tests.support.fakes import FakeEmbeddings, ScriptedStructuredModel

TEXT = "\n\n".join(
    [
        "Le noyau contient l'ADN de la cellule. " * 12,
        "Les mitochondries produisent l'énergie de la cellule. " * 12,
        "Le volcan rejette du magma pendant une éruption. " * 12,
        "La photosynthèse a lieu dans les chloroplastes des feuilles. " * 12,
    ]
)
ROOT = Path(__file__).resolve().parents[2]
REFERENCE = ROOT / "evals/datasets/bench-v1/components/verifier"
RUNS = ROOT / "evals/results/bench-v1/runs"


def _document() -> Document:
    return ingest(TextSource(text=TEXT, format="plain"), Limits(min_chars=1))


def _item(
    reference: Sequence[str],
    *,
    key: Sequence[int] = (0,),
    kind: str = "natural",
    support: str = "yes",
    confidence: str = "high",
    item_id: str = "v1-x-0001",
    passage_id: str = "p-0001",
) -> CalibrationItem:
    candidate = CandidateQuestion(
        type="single" if len(key) == 1 else "multiple",
        stem="Que contient le noyau ?",
        options=["L'ADN", "Le magma", "L'énergie", "La lave"],
        correct_indices=list(key),
        explanation="Le noyau contient l'ADN.",
        citations=[
            CandidateCitation(passage_id=passage_id, quote="Le noyau", supports_options=[0])
        ],
    )
    replay = ReplayItem(
        source=item_id,
        document_id="doc",
        difficulty="easy",
        type=candidate.type,
        candidate=candidate,
        reference_accepted=True,
        reference_codes=[],
    )
    return CalibrationItem(
        id=item_id if kind == "natural" else f"{item_id}+{kind}",
        base=item_id,
        document_id="doc",
        split="dev",
        confidence=confidence,
        kind=kind,  # type: ignore[arg-type]
        replay=replay,
        reference=list(reference),
        support=support,
    )


def _outcome(
    options: Sequence[str], *, key: bool = True, faithful: bool = True, item: str = "x"
) -> JudgeOutcome:
    return JudgeOutcome(
        item=item,
        criteria={
            "faithfulness": faithful,
            "key_exact": key,
            "distractors_plausible": True,
            "difficulty_matches": False,
            "self_contained": True,
        },
        options=list(options),
    )


SOUND = ["true", "false", "false", "false"]
JUDGED_SOUND = ["correct", "incorrect", "incorrect", "incorrect"]


def test_truth_follows_the_reference_labels() -> None:
    sound = _item(SOUND)
    assert [sound.truth(c) for c in ("key_exact", "key_exact_lenient", "faithfulness")] == [
        False,
        False,
        False,
    ]
    # An undetermined distractor is a defect for the guide, not for the product definition
    # (docs/product.md).
    undetermined = _item(["true", "undetermined", "false", "false"])
    assert undetermined.truth("key_exact") is True
    assert undetermined.truth("key_exact_lenient") is False
    # A key option not true, or a true distractor, breaks both readings.
    assert _item(["undetermined", "false", "false", "false"]).truth("key_exact_lenient") is True
    assert _item(["true", "true", "false", "false"]).truth("key_exact_lenient") is True
    assert _item(SOUND, support="no").truth("faithfulness") is True


def test_planted_items_score_only_their_criterion() -> None:
    wrong_key = _item(SOUND, key=(1,), kind="wrong_key")
    assert wrong_key.truth("key_exact") is True
    assert wrong_key.truth("key_exact_lenient") is True
    assert wrong_key.truth("faithfulness") is None
    shifted = _item(SOUND, kind="wrong_passage")
    assert shifted.truth("faithfulness") is True
    assert shifted.truth("key_exact") is None


def test_flagged_reads_the_option_statuses_for_the_lenient_key() -> None:
    outcome = _outcome(["correct", "not_determinable", "incorrect", "incorrect"], key=False)
    assert outcome.flagged("key_exact", [0]) is True
    assert outcome.flagged("key_exact_lenient", [0]) is False
    assert outcome.flagged("key_exact_lenient", [1]) is True
    assert (
        JudgeOutcome(item="x", criteria=None, error="TimeoutError").flagged("key_exact", [0])
        is None
    )


def test_rates_count_per_stratum_and_skip_non_verdicts() -> None:
    items = [
        _item(SOUND, item_id="a"),
        _item(SOUND, item_id="b"),
        _item(["true", "undetermined", "false", "false"], confidence="low", item_id="c"),
        _item(SOUND, key=(1,), kind="wrong_key", item_id="d"),
        _item(SOUND, item_id="e"),
    ]
    outcomes = [
        _outcome(JUDGED_SOUND),
        _outcome(["correct", "not_determinable", "incorrect", "incorrect"], key=False),
        _outcome(JUDGED_SOUND),  # misses the undetermined distractor
        _outcome(JUDGED_SOUND, key=False),  # catches the wrong key
        JudgeOutcome(item="e", criteria=None, error="TimeoutError"),
    ]
    high = rates(items, outcomes, "key_exact", "high")
    assert (high.positives, high.caught, high.negatives, high.passed) == (1, 1, 2, 1)
    assert high.specificity == 0.5 and high.specificity_interval is not None
    every = rates(items, outcomes, "key_exact", "all")
    assert (every.positives, every.caught) == (2, 1)
    lenient = rates(items, outcomes, "key_exact_lenient", "all")
    # Under the product definition item c is sound and b's undetermined distractor passes.
    assert (lenient.positives, lenient.negatives, lenient.passed) == (1, 3, 3)
    assert rates(items, outcomes, "faithfulness", "all").positives == 0
    assert detection_by_kind(items, outcomes, "key_exact") == {
        "natural": (1, 0),
        "wrong_key": (1, 1),
    }
    agreement = option_agreement(items, outcomes)
    assert agreement.options == 12
    assert agreement.confusion["false"] == {"false": 7, "undetermined": 1}
    assert pedagogical_rates(items, outcomes)["difficulty_matches"] == (2, 0)


def _judge_script(
    schema: type[BaseModel], messages: Sequence[BaseMessage], tags: Sequence[str]
) -> BaseModel | Exception:
    user = str(messages[1].content)
    if "Correct indices: [1]" in user:  # the planted wrong key: the judge sees option 0 true
        key = {0}
    elif "Correct indices: [2]" in user:
        return ModelOutputError("unparseable")
    else:
        key = {0}
    ok = CriterionVerdict(passed=True, rationale="ok")
    return Verification(
        options=[
            OptionVerdict(
                index=i,
                status="correct" if i in key else "incorrect",
                evidence_passage_ids=[],
                rationale="r",
            )
            for i in range(4)
        ],
        faithfulness=CriterionVerdict(passed="p-0001" in user.split("Evidence")[0], rationale="c"),
        distractors_plausible=ok,
        difficulty_matches=ok,
        self_contained=ok,
    )


async def test_judge_items_end_to_end(tmp_path: Path) -> None:
    document = _document()
    items = [
        _item(SOUND, item_id="a"),
        _item(SOUND, key=(1,), kind="wrong_key", item_id="b"),
        _item(SOUND, key=(2,), kind="wrong_key", item_id="c"),
        _item(SOUND, kind="wrong_passage", item_id="d", passage_id=document.passages[-1].id),
    ]
    tracker = CostTracker()
    launched, outcomes, stopped = await judge_items(
        items=items,
        documents={"doc": document},
        model=ScriptedStructuredModel("test/judge", _judge_script),
        embeddings=FakeEmbeddings(),
        tracker=tracker,
        budget_usd=1.0,
        concurrency=2,
        timeout_s=5.0,
    )
    assert not stopped and [i.id for i in launched] == [
        "a",
        "b+wrong_key",
        "c+wrong_key",
        "d+wrong_passage",
    ]
    by_id = {o.item: o for o in outcomes}
    assert by_id["a"].criteria is not None and by_id["a"].criteria["key_exact"] is True
    assert (
        by_id["b+wrong_key"].criteria is not None
        and by_id["b+wrong_key"].criteria["key_exact"] is False
    )
    assert by_id["c+wrong_key"].error == "ModelOutputError"
    assert by_id["d+wrong_passage"].criteria is not None
    assert by_id["d+wrong_passage"].criteria["faithfulness"] is False
    report = build_report(
        dataset="bench-v1",
        dataset_version="1.2.0",
        split="dev",
        reason=None,
        model="test/judge",
        reasoning=None,
        prompt_file=None,
        seed=0,
        clean=1,
        plant={"wrong_key": 2, "wrong_passage": 1},
        budget_usd=1.0,
        tracker=tracker,
        stopped=stopped,
        items=launched,
        outcomes=outcomes,
    )
    markdown = write_reports(report, tmp_path)
    assert markdown.name == f"{report_stem(report)}.md"
    assert read_report(markdown.with_suffix(".json")) == report
    text = to_markdown(report)
    assert "Exact key (strict rule, C-26)" in text
    assert "ModelOutputError 1" in text


def test_candidate_prompt_replaces_judge_md() -> None:
    document = _document()
    candidate = _item(SOUND).replay.candidate
    prompt = "System $difficulty\n---USER---\nUser $question / $cited_passages / $evidence"
    messages = judge_messages(
        document, candidate, difficulty="easy", question_type="single", evidence=[], prompt=prompt
    )
    assert str(messages[0].content) == "System easy"
    assert "Correct indices: [0]" in str(messages[1].content)
    with pytest.raises(ValueError, match="separator"):
        judge_messages(
            document, candidate, difficulty="easy", question_type="single", evidence=[], prompt="x"
        )


def test_reference_items_map_onto_their_run() -> None:
    items, labels = load_reference(REFERENCE)
    (run,) = {item.run for item in items}
    pool = build_pool(items, labels, read_run(RUNS / f"{run}.json"))
    assert len(pool) == 220
    assert sum(bool(c.truth("key_exact")) for c in pool) == 12
    assert not any(c.truth("key_exact") for c in pool if c.confidence == "high")
    by_id = {c.id: c for c in pool}
    multiple = next(c for c in pool if c.replay.type == "multiple" and c.replay.reference_accepted)
    assert not multiple.replay.candidate.stem.endswith(("possibles)", "apply)"))
    assert by_id["v1-h-0001"].replay.candidate.options[0].startswith("Un outil de gestion")


def test_select_items_keeps_every_lower_confidence_item_and_plants_in_sound_ones() -> None:
    document = _document()
    pool = [_item(SOUND, item_id=f"s{i}") for i in range(6)] + [
        _item(["true", "undetermined", "false", "false"], confidence="low", item_id="low")
    ]
    selected = select_items(
        pool,
        {"doc": document},
        split="dev",
        clean=2,
        plant={"wrong_key": 2, "wrong_passage": 1},
        seed=0,
    )
    kinds = sorted(c.kind for c in selected)
    assert kinds == ["natural", "natural", "natural", "wrong_key", "wrong_key", "wrong_passage"]
    assert any(c.id == "low" for c in selected)
    assert all(c.confidence == "high" for c in selected if c.kind != "natural")
    again = select_items(
        pool,
        {"doc": document},
        split="dev",
        clean=2,
        plant={"wrong_key": 2, "wrong_passage": 1},
        seed=0,
    )
    assert [c.id for c in again] == [c.id for c in selected]


class _Spend:
    """Stands in for a ``CostTracker``: every finished job adds one dollar."""

    def __init__(self) -> None:
        self.total_usd = 0.0

    def breakdown(self) -> _Spend:
        return self


@pytest.mark.parametrize(("reserve", "over_cap"), [(False, True), (True, False)])
async def test_run_budgeted_can_reserve_the_jobs_in_flight(reserve: bool, over_cap: bool) -> None:
    spend = _Spend()

    async def job(index: int) -> None:
        await asyncio.sleep(0)
        spend.total_usd += 1.0

    stopped = await run_budgeted(
        10,
        job,
        tracker=cast("CostTracker", spend),
        budget_usd=4.0,
        concurrency=3,
        reserve_in_flight=reserve,
    )
    assert stopped
    assert (spend.total_usd > 4.0) is over_cap


async def test_run_budgeted_stops_launching_jobs_after_a_failure() -> None:
    spend = _Spend()
    started: list[int] = []

    async def job(index: int) -> None:
        started.append(index)
        if index == 1:
            raise RuntimeError("provider down")
        await asyncio.sleep(0.01)

    with pytest.raises(RuntimeError, match="provider down"):
        await run_budgeted(
            20, job, tracker=cast("CostTracker", spend), budget_usd=100.0, concurrency=3
        )
    assert max(started) < 4  # nothing launched once the failure was seen


async def test_judge_key_follows_the_prd_definition() -> None:
    """An undetermined distractor no longer fails the key; an undetermined key option does."""
    document = _document()
    candidate = _item(SOUND).replay.candidate

    def judged(statuses: Sequence[str]) -> ScriptedStructuredModel:
        ok = CriterionVerdict(passed=True, rationale="ok")

        def script(
            schema: type[BaseModel], messages: Sequence[BaseMessage], tags: Sequence[str]
        ) -> BaseModel:
            return Verification(
                options=[
                    OptionVerdict(index=i, status=s, evidence_passage_ids=[], rationale="r")  # type: ignore[arg-type]
                    for i, s in enumerate(statuses)
                ],
                faithfulness=ok,
                distractors_plausible=ok,
                difficulty_matches=ok,
                self_contained=ok,
            )

        return ScriptedStructuredModel("test/judge", script)

    async def key_exact(statuses: Sequence[str]) -> bool:
        verdict = await judge_candidate(
            judged(statuses),
            document,
            candidate,
            difficulty="easy",
            question_type="single",
            evidence=[],
        )
        return verdict.criteria["key_exact"]

    assert await key_exact(["correct", "not_determinable", "incorrect", "incorrect"]) is True
    assert await key_exact(["not_determinable", "incorrect", "incorrect", "incorrect"]) is False
    assert await key_exact(["correct", "correct", "incorrect", "incorrect"]) is False

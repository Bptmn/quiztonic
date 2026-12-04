from collections.abc import Sequence
from datetime import date
from pathlib import Path
from typing import Any

from langchain_core.messages import BaseMessage
from pydantic import BaseModel
from typer.testing import CliRunner

from evals.blind import (
    BlindItem,
    BlindOption,
    BlindOutcome,
    BlindReport,
    BlindSolution,
    blind_decision,
    blind_decisions,
    blind_stem,
    blind_verdicts,
    build_blind_messages,
    items_from_replay,
    items_from_runs,
    run_blind,
    shuffled_order,
    solve_item,
    unique_items,
)
from evals.key_rules import candidate_key
from evals.replay import OptionRecord, ReplayItem, ReplayMetrics, ReplayOutcome, ReplayReport
from evals.report import AttemptRow, DocumentReport, SlotRecord, build_report
from quiztonic.config import Limits, Settings
from quiztonic.domain.document import Document
from quiztonic.generation.schemas import CandidateCitation, CandidateQuestion
from quiztonic.ingestion.sources import TextSource, ingest
from quiztonic.llm.port import ModelOutputError
from quiztonic.retrieval.index import PassageIndex
from tests.support.fakes import FakeEmbeddings, ScriptedStructuredModel
from tests.support.service import CostedEmbeddings, CostedModel

TEXT = (
    "Le noyau contient l'ADN de la cellule.\n\n"
    "Les mitochondries produisent l'énergie de la cellule.\n\n"
    "Le volcan rejette du magma pendant une éruption."
)


def _document() -> Document:
    return ingest(TextSource(text=TEXT, format="plain"), Limits(min_chars=1))


def _candidate(stem: str = "Que contient le noyau ?") -> CandidateQuestion:
    return CandidateQuestion(
        type="single",
        stem=stem,
        options=["L'ADN", "Le magma", "L'énergie", "La lave"],
        correct_indices=[0],
        explanation="SECRET EXPLANATION",
        citations=[CandidateCitation(passage_id="p-0001", quote="l'ADN", supports_options=[0])],
    )


def _item(candidate: CandidateQuestion | None = None, origin: str = "run") -> BlindItem:
    candidate = candidate or _candidate()
    return BlindItem(
        key=candidate_key("d", candidate),
        origin=origin,
        source="r1",
        suite="mini",
        document_id="d",
        type="single",
        candidate=candidate,
        undetermined=[2],
    )


def test_shuffled_order_is_a_reproducible_permutation() -> None:
    order = shuffled_order("k", 0, 4)
    assert sorted(order) == [0, 1, 2, 3]
    assert order == shuffled_order("k", 0, 4)
    assert {tuple(shuffled_order(f"k{n}", 0, 4)) for n in range(20)} != {tuple(order)}


def test_blind_decision_rejects_a_defensible_option_outside_the_key() -> None:
    assert blind_decision([0], [0])
    assert blind_decision([], [0])  # the key need not be found defensible
    assert not blind_decision([0, 2], [0])
    assert blind_decision([0, 1], [0, 1])
    assert not blind_decision([3], [0, 1])


def test_blind_prompt_hides_the_key_and_the_explanation_and_shuffles_options() -> None:
    document = _document()
    item = _item()
    messages = build_blind_messages(document, item, [], [2, 0, 3, 1])
    text = "\n".join(str(m.content) for m in messages)
    assert "SECRET EXPLANATION" not in text and "Correct indices" not in text
    assert "0) L'énergie\n1) L'ADN\n2) La lave\n3) Le magma" in text
    assert 'id="p-0001"' in text and 'id="p-0002"' not in text  # only the cited passage


async def test_solve_item_maps_shown_indexes_back_to_the_options() -> None:
    document = _document()
    index = await PassageIndex.build(document, FakeEmbeddings())
    item = _item()
    order = shuffled_order(item.key, 0, 4)
    shown_true = {order.index(0), order.index(2)}  # the key and option 2 judged defensible

    def script(
        schema: type[BaseModel], messages: Sequence[BaseMessage], tags: Sequence[str]
    ) -> BaseModel:
        assert list(tags) == ["task:blind", "blind"]
        return BlindSolution(
            options=[
                BlindOption(index=i, defensible=i in shown_true, rationale=f"r{i}")
                for i in range(4)
            ]
        )

    outcome = await solve_item(
        ScriptedStructuredModel("m", script), document, index, item, seed=0, timeout_s=5.0
    )
    assert outcome.defensible == [0, 2] and outcome.accepted is False and outcome.error is None
    assert outcome.rationales[0] == f"r{order.index(0)}"


async def test_solve_item_turns_failures_and_bad_indexes_into_non_verdicts() -> None:
    document = _document()
    index = await PassageIndex.build(document, FakeEmbeddings())

    def failing(schema: type[BaseModel], messages: Sequence[BaseMessage], tags: Any) -> BaseModel:
        raise ModelOutputError("bad")

    def duplicated(
        schema: type[BaseModel], messages: Sequence[BaseMessage], tags: Any
    ) -> BaseModel:
        return BlindSolution(
            options=[BlindOption(index=0, defensible=True, rationale="r") for _ in range(4)]
        )

    for script, error in ((failing, "ModelOutputError"), (duplicated, "invalid_indexes")):
        outcome = await solve_item(
            ScriptedStructuredModel("m", script), document, index, _item(), seed=0, timeout_s=5.0
        )
        assert (outcome.accepted, outcome.defensible, outcome.error) == (None, None, error)


async def test_run_blind_writes_a_report_with_the_cost_per_call(tmp_path: Path) -> None:
    def script(schema: type[BaseModel], messages: Sequence[BaseMessage], tags: Any) -> BaseModel:
        return BlindSolution(
            options=[BlindOption(index=i, defensible=False, rationale="r") for i in range(4)]
        )

    items = [_item(_candidate("A ?")), _item(_candidate("B ?"))]
    report = await run_blind(
        items=items,
        documents={("mini", "d"): _document()},
        model=CostedModel("vendor/solver", script, "blind"),
        embeddings=CostedEmbeddings(),
        reasoning=None,
        budget_usd=1.0,
        concurrency=2,
        timeout_s=5.0,
        seed=0,
        out_dir=tmp_path,
        today=date(2026, 12, 2),
    )
    assert [o.accepted for o in report.outcomes] == [True, True]
    assert report.cost_per_call_usd == 0.001
    written = tmp_path / f"{blind_stem(report)}.json"
    assert BlindReport.model_validate_json(written.read_text(encoding="utf-8")) == report
    assert blind_verdicts([report]) == {item.key: True for item in items}


def test_items_come_from_runs_and_replays_once_per_candidate() -> None:
    undetermined = {"code": "key_exact", "detail": "not determinable: options [2]"}
    disagreeing = {"code": "key_exact", "detail": "verifier disagrees on options [1]"}
    candidate = _candidate()
    rows = [
        AttemptRow(attempt=1, candidate=candidate.model_dump(), failures=[undetermined]),
        AttemptRow(attempt=2, candidate=candidate.model_dump(), failures=[disagreeing]),
    ]
    slot = SlotRecord(
        id="s-01",
        zone_id=0,
        difficulty="easy",
        type="single",
        status="failed",
        attempts=2,
        replacement_of=None,
        history=rows,
    )
    document = DocumentReport(id="d", language="fr", format="markdown", requested=1, slots=[slot])
    run = build_report(
        suite="mini",
        day=date(2026, 12, 2),
        config_hash="h",
        models={},
        prompt_versions={},
        documents=[document],
    )
    from_runs = items_from_runs([("r1", run)])
    assert [(i.origin, i.undetermined, i.suite) for i in from_runs] == [("run", [2], "mini")]

    replayed = ReplayItem(
        source="r1",
        document_id="d",
        difficulty="easy",
        type="single",
        candidate=candidate,
        reference_accepted=False,
        reference_codes=["key_exact"],
    )
    outcome = ReplayOutcome(
        item_index=0,
        accepted=False,
        codes=["key_exact"],
        error=None,
        source="r1",
        document_id="d",
        stem=candidate.stem,
        reference_codes=["key_exact"],
        option_verdicts=[
            OptionRecord(index=i, status=s, evidence_passage_ids=[])
            for i, s in enumerate(["correct", "incorrect", "not_determinable", "incorrect"])
        ],
    )
    replay = ReplayReport(
        date="2026-12-02",
        suite="mini",
        model="m",
        reasoning=None,
        sources=["r1"],
        budget_usd=1.0,
        spent_usd=0.0,
        stopped_by_budget=False,
        cost_per_verification_usd=None,
        output_tokens_per_call=None,
        metrics=ReplayMetrics(
            items=1,
            errors=0,
            invalid_outputs=0,
            agreement=None,
            reference_rejected=1,
            caught_by_code={},
            missed_critical=0,
            extra_rejections=0,
            extra_by_code={},
        ),
        outcomes=[outcome],
    )
    from_replay = items_from_replay(replay, [replayed])
    assert [i.origin for i in from_replay] == ["replay"]
    merged = unique_items([*from_runs, *from_replay])
    assert [i.origin for i in merged] == ["run"]


def _settings() -> Settings:
    return Settings(_env_file=None, openrouter_api_key="sk-or-test", api_key_hashes=["0" * 64])


def test_blind_cli_refuses_a_solver_of_the_generator_or_verifier_family(
    tmp_path: Path, monkeypatch: Any
) -> None:
    from quiztonic import cli as cli_module

    source = tmp_path / "run.json"
    source.write_text("{}")
    monkeypatch.setattr(cli_module, "_eval_settings", _settings)
    monkeypatch.setattr(cli_module, "configure_logging", lambda: None)
    settings = _settings()
    for model in (settings.models.generation, settings.models.verification):
        family = model.split("/", 1)[0]
        result = CliRunner().invoke(
            cli_module.app,
            ["blind-solve", "--runs", str(source), "--model", f"{family}/x", "--budget-usd", "1"],
        )
        assert result.exit_code != 0
        assert "family" in result.output


def test_all_planted_takes_planted_items_whatever_their_verdict() -> None:
    candidate = _candidate()
    planted = ReplayItem(
        source="r1",
        document_id="d",
        difficulty="easy",
        type="single",
        candidate=candidate,
        reference_accepted=False,
        reference_codes=["key_exact"],
        defect="uncited_true_distractor",
    )
    caught = ReplayOutcome(
        item_index=0,
        accepted=False,
        codes=["key_exact"],
        error=None,
        source="r1",
        document_id="d",
        stem=candidate.stem,
        reference_codes=["key_exact"],
        option_verdicts=[
            OptionRecord(index=i, status=s, evidence_passage_ids=[])
            for i, s in enumerate(["correct", "correct", "incorrect", "incorrect"])
        ],
    )
    replay = ReplayReport.model_validate(
        {
            "date": "2026-12-03",
            "suite": "mini",
            "model": "m",
            "reasoning": None,
            "sources": ["r1"],
            "budget_usd": 1.0,
            "spent_usd": 0.0,
            "stopped_by_budget": False,
            "cost_per_verification_usd": None,
            "output_tokens_per_call": None,
            "metrics": ReplayMetrics(
                items=1,
                errors=0,
                invalid_outputs=0,
                agreement=None,
                reference_rejected=1,
                caught_by_code={},
                missed_critical=0,
                extra_rejections=0,
                extra_by_code={},
            ),
            "outcomes": [caught],
        }
    )
    assert items_from_replay(replay, [planted]) == []
    [forced] = items_from_replay(replay, [planted], ["uncited_true_distractor"])
    assert forced.origin == "uncited_true_distractor" and forced.undetermined == []


def test_blind_decisions_keep_failed_calls_and_let_judged_ones_win() -> None:
    def report(*outcomes: tuple[str, bool | None]) -> BlindReport:
        common = {
            "origin": "run", "source": "r", "suite": "s", "document_id": "d", "type": "single",
            "stem": "Q", "options": ["a", "b"], "correct_indices": [0], "undetermined": [1],
            "defensible": None, "rationales": [],
        }  # fmt: skip
        return BlindReport(
            date="2026-12-04", model="v/m", reasoning=None, seed=0, budget_usd=1.0,
            spent_usd=0.0, stopped_by_budget=False, cost_per_call_usd=None,
            input_tokens_per_call=None, output_tokens_per_call=None,
            outcomes=[
                BlindOutcome(key=key, accepted=accepted, error=None if accepted is not None
                             else "timeout", **common)
                for key, accepted in outcomes
            ],
        )  # fmt: skip

    first = report(("judged", True), ("failed", None), ("later", True), ("flaky", None))
    second = report(("judged", None), ("later", False), ("flaky", True))
    assert blind_decisions([first, second]) == {
        "judged": True, "failed": None, "later": False, "flaky": True,
    }  # fmt: skip
    assert "failed" not in blind_verdicts([first, second])

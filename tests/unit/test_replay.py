import json
from collections.abc import Sequence
from datetime import date
from pathlib import Path
from typing import Any

import pytest
from langchain_core.messages import BaseMessage
from pydantic import BaseModel
from typer.testing import CliRunner

from evals.replay import (
    ReplayItem,
    ReplayMetrics,
    ReplayOutcome,
    ReplayReport,
    extract_replay_items,
    replay_item,
    replay_metrics,
    replay_to_markdown,
    run_replay,
)
from evals.report import AttemptRow, DocumentReport, SlotRecord, SuiteReport, build_report
from quiztonic.config import Limits, Settings
from quiztonic.domain.document import Document
from quiztonic.generation.generator import format_passage
from quiztonic.generation.planner import Slot
from quiztonic.generation.schemas import (
    CandidateCitation,
    CandidateQuestion,
    CriterionVerdict,
    OptionVerdict,
    Verification,
)
from quiztonic.generation.verifier import build_verification_messages, gather_evidence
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


def _candidate(passage_id: str = "p-0001") -> CandidateQuestion:
    return CandidateQuestion(
        type="single",
        stem="Que contient le noyau ?",
        options=["L'ADN", "Le magma", "L'énergie", "La lave"],
        correct_indices=[0],
        explanation="Le noyau contient l'ADN.",
        citations=[
            CandidateCitation(passage_id=passage_id, quote="Le noyau", supports_options=[0]),
            CandidateCitation(passage_id=passage_id, quote="l'ADN", supports_options=[0]),
        ],
    )


def _verification(*, correct: int = 0, faithful: bool = True) -> Verification:
    ok = CriterionVerdict(passed=True, rationale="ok")
    return Verification(
        options=[
            OptionVerdict(
                index=i,
                status="correct" if i == correct else "incorrect",
                evidence_passage_ids=[],
                rationale="r",
            )
            for i in range(4)
        ],
        faithfulness=ok if faithful else CriterionVerdict(passed=False, rationale="no"),
        distractors_plausible=ok,
        difficulty_matches=ok,
        self_contained=ok,
    )


async def _item_env() -> tuple[Document, PassageIndex]:
    document = _document()
    return document, await PassageIndex.build(document, FakeEmbeddings())


def _item(candidate: CandidateQuestion | None = None) -> ReplayItem:
    return ReplayItem(
        source="r",
        document_id="d",
        difficulty="easy",
        type="single",
        candidate=candidate or _candidate(),
        reference_accepted=True,
        reference_codes=[],
    )


async def test_build_verification_messages_matches_verify_candidate() -> None:
    from types import SimpleNamespace

    from quiztonic.generation.verifier import verify_candidate

    document, index = await _item_env()
    candidate = _candidate()
    captured: list[Sequence[BaseMessage]] = []

    def script(
        schema: type[BaseModel], messages: Sequence[BaseMessage], tags: Sequence[str]
    ) -> BaseModel:
        captured.append(messages)
        return _verification()

    model = ScriptedStructuredModel("m", script)

    class _Deadline:
        def remaining(self) -> float:
            return 30.0

    ctx: Any = SimpleNamespace(
        index=index,
        document=document,
        models=SimpleNamespace(verification=model),
        settings=SimpleNamespace(llm_timeout_s=10.0),
        deadline=_Deadline(),
    )
    slot = Slot(id="s-01", zone_id=0, difficulty="easy", type="single")
    from quiztonic.domain.quiz import Citation

    citations = [
        Citation(
            passage_id="p-0001",
            page=None,
            char_start=0,
            char_end=8,
            quote="Le noyau",
            origin="text_layer",
            supports_options=[0],
        )
    ]
    await verify_candidate(ctx, candidate, citations, slot=slot)
    evidence = await gather_evidence(index, document, candidate.stem, candidate.options)
    direct = build_verification_messages(
        document, candidate, ["p-0001"], evidence, difficulty="easy", question_type="single"
    )
    assert [m.content for m in captured[0]] == [m.content for m in direct]
    assert [type(m) for m in captured[0]] == [type(m) for m in direct]
    assert format_passage(document, "p-0001") in str(direct[-1].content)


def _question_dict() -> dict[str, Any]:
    return {
        "id": "q-1",
        "type": "multiple",
        "difficulty": "hard",
        "stem": "Stem delivered ?",
        "options": ["a", "b", "c", "d"],
        "correct_indices": [0, 1],
        "explanation": "because",
        "citations": [
            {
                "passage_id": "p-0002",
                "page": None,
                "char_start": 0,
                "char_end": 5,
                "quote": "quote",
                "origin": "text_layer",
                "supports_options": [0, 1],
            }
        ],
    }


def _row(attempt: int, candidate: bool, *codes: str) -> AttemptRow:
    return AttemptRow(
        attempt=attempt,
        candidate=_candidate().model_dump(mode="json") if candidate else None,
        failures=[{"code": code, "detail": "d"} for code in codes],
    )


def test_extract_replay_items_labels() -> None:
    slot = SlotRecord(
        id="s-01",
        zone_id=0,
        difficulty="medium",
        type="single",
        replacement_of=None,
        status="accepted",
        attempts=5,
        history=[
            _row(1, True, "faithfulness", "key_exact", "citation_not_found"),
            _row(2, True, "duplicate"),
            _row(3, True, "citation_not_found"),
            _row(4, False, "timeout"),
            _row(5, True, "self_contained", "zzz"),
        ],
    )
    document = DocumentReport(
        id="doc",
        language="fr",
        format="plain",
        requested=1,
        slots=[slot],
        questions=[_question_dict()],
    )
    report = SuiteReport.model_construct(
        suite="s",
        date="2026-12-02",
        config_hash="h",
        judge_calibrated=False,
        judge_note="",
        judge_skipped=True,
        models={},
        prompt_versions={},
        documents=[document],
    )
    items = extract_replay_items([("stem", report)])
    assert len(items) == 4
    first, dup, other, delivered = items
    assert first.source == "stem" and first.document_id == "doc"
    assert (first.difficulty, first.type) == ("medium", "single")
    assert not first.reference_accepted
    assert first.reference_codes == ["faithfulness", "key_exact"]
    assert dup.reference_accepted and dup.reference_codes == []
    assert not other.reference_accepted and other.reference_codes == ["self_contained"]
    assert delivered.reference_accepted and delivered.reference_codes == []
    assert (delivered.difficulty, delivered.type) == ("hard", "multiple")
    assert delivered.candidate.citations == [
        CandidateCitation(passage_id="p-0002", quote="quote", supports_options=[0, 1])
    ]
    assert delivered.candidate.correct_indices == [0, 1]


async def test_replay_item_aggregates_the_verdict() -> None:
    document, index = await _item_env()
    verdicts = iter([_verification(), _verification(faithful=False)])
    seen_tags: list[Sequence[str]] = []

    def script(
        schema: type[BaseModel], messages: Sequence[BaseMessage], tags: Sequence[str]
    ) -> BaseModel:
        seen_tags.append(tags)
        return next(verdicts)

    model = ScriptedStructuredModel("m", script)
    ok = await replay_item(model, document, index, _item(), timeout_s=5.0, item_index=3)
    bad = await replay_item(model, document, index, _item(), timeout_s=5.0, item_index=4)
    assert ok == ReplayOutcome(
        item_index=3,
        accepted=True,
        codes=[],
        error=None,
        source="r",
        document_id="d",
        stem="Que contient le noyau ?",
        reference_codes=[],
    )
    assert bad.accepted is False and bad.codes == ["faithfulness"] and bad.item_index == 4
    assert list(seen_tags[0]) == ["task:verification", "replay"]
    assert model.calls[0][0] == "Verification"


async def test_replay_item_counts_model_errors() -> None:
    document, index = await _item_env()
    from quiztonic.domain.errors import QuizTonicError

    for error in (ModelOutputError("bad"), TimeoutError(), QuizTonicError("up")):
        model = ScriptedStructuredModel("m", lambda *_args, e=error: e)
        out = await replay_item(model, document, index, _item(), timeout_s=5.0, item_index=0)
        assert out.accepted is None and out.error == type(error).__name__ and out.codes == []


def _ritem(accepted: bool, *codes: str) -> ReplayItem:
    return ReplayItem(
        source="r",
        document_id="d",
        difficulty="easy",
        type="single",
        candidate=_candidate(),
        reference_accepted=accepted,
        reference_codes=list(codes),
    )


def _out(i: int, accepted: bool | None, *codes: str, error: str = "TimeoutError") -> ReplayOutcome:
    return ReplayOutcome(
        item_index=i,
        accepted=accepted,
        codes=list(codes),
        error=error if accepted is None else None,
        source="r",
        document_id="d",
        stem="s",
        reference_codes=[],
    )


def test_replay_metrics_counts_agreement_missed_and_extra() -> None:
    items = [
        _ritem(False, "faithfulness", "key_exact"),  # caught
        _ritem(False, "faithfulness"),  # missed critical
        _ritem(False, "self_contained"),  # caught with another code
        _ritem(True),  # agree
        _ritem(True),  # extra rejection
        _ritem(False, "key_exact"),  # error
    ]
    outcomes = [
        _out(0, False, "faithfulness"),
        _out(1, True),
        _out(2, False, "difficulty_matches"),
        _out(3, True),
        _out(4, False, "distractors_plausible", "self_contained"),
        _out(5, None),
    ]
    m = replay_metrics(items, outcomes)
    assert isinstance(m, ReplayMetrics)
    assert (m.items, m.errors) == (6, 1)
    assert m.agreement == 0.6  # 3 of 5 non-error
    assert m.reference_rejected == 3
    assert m.caught_by_code == {
        "faithfulness": {"total": 2, "rejected": 1},
        "key_exact": {"total": 1, "rejected": 1},
        "self_contained": {"total": 1, "rejected": 1},
    }
    assert m.missed_critical == 1
    assert m.extra_rejections == 1
    assert m.extra_by_code == {"distractors_plausible": 1, "self_contained": 1}


def test_replay_metrics_empty() -> None:
    assert replay_metrics([], []).agreement is None


# --- run_replay and the replay-verifier command ---------------------------------------------


TODAY = date(2026, 12, 2)


def _settings() -> Settings:
    return Settings(_env_file=None, openrouter_api_key="sk-or-test", api_key_hashes=["0" * 64])


def _question(n: int) -> dict[str, Any]:
    question = _question_dict()
    question["id"] = f"q-{n}"
    question["type"] = "single"
    question["correct_indices"] = [0]
    question["citations"][0]["supports_options"] = [0]
    question["stem"] = f"Stem {n} ?"
    question["citations"][0]["passage_id"] = "p-0001"
    return question


def _source_file(
    tmp_path: Path,
    name: str,
    *,
    document_id: str = "course-fr",
    n: int = 3,
    passage_id: str = "p-0001",
) -> Path:
    questions = [_question(i) for i in range(n)]
    questions[-1]["citations"][0]["passage_id"] = passage_id
    document = DocumentReport(
        id=document_id,
        language="fr",
        format="markdown",
        requested=n,
        questions=questions,
    )
    report = build_report(
        suite="mini",
        day=TODAY,
        config_hash="h",
        models={},
        prompt_versions={},
        documents=[document],
    )
    path = tmp_path / f"{name}.json"
    path.write_text(report.model_dump_json(), encoding="utf-8")
    return path


def _passing(
    schema: type[BaseModel], messages: Sequence[BaseMessage], tags: Sequence[str]
) -> BaseModel:
    return _verification()


async def _replay(
    tmp_path: Path, datasets: Path, script: Any, *, budget: float = 1.0, n: int = 3, **kwargs: Any
) -> ReplayReport:
    return await run_replay(
        sources=kwargs.pop("sources", [_source_file(tmp_path, "run-a", n=n)]),
        suite="mini",
        settings=_settings(),
        model=CostedModel("vendor/model", script, "verification"),
        embeddings=CostedEmbeddings(),
        budget_usd=budget,
        concurrency=kwargs.pop("concurrency", 2),
        timeout_s=5.0,
        out_dir=tmp_path / "out",
        today=TODAY,
        datasets_dir=datasets,
        **kwargs,
    )


async def test_run_replay_writes_reports_and_metrics(tmp_path: Path, datasets: Path) -> None:
    report = await _replay(tmp_path, datasets, _passing)
    assert report.metrics.items == 3 and report.metrics.errors == 0
    assert report.metrics.agreement == 1.0
    assert [o.item_index for o in report.outcomes] == [0, 1, 2]
    assert not report.stopped_by_budget
    assert report.model == "vendor/model"
    assert report.cost_per_verification_usd == pytest.approx(0.001)
    assert report.output_tokens_per_call == pytest.approx(50)
    assert report.spent_usd >= 0.003
    stems = list((tmp_path / "out").glob("2026-12-02_replay_*"))
    assert sorted(p.suffix for p in stems) == [".json", ".md"]
    name = stems[0].stem
    assert name.startswith("2026-12-02_replay_") and len(name.rsplit("_", 1)[1]) == 8
    raw = (tmp_path / "out" / f"{name}.json").read_text(encoding="utf-8")
    assert raw.endswith("\n") and json.loads(raw)["metrics"]["items"] == 3
    markdown = (tmp_path / "out" / f"{name}.md").read_text(encoding="utf-8")
    assert "run-a" in markdown and "accord" in markdown.lower()


async def test_run_replay_keeps_going_after_a_model_error(tmp_path: Path, datasets: Path) -> None:
    calls = iter(range(10))

    def script(
        schema: type[BaseModel], messages: Sequence[BaseMessage], tags: Sequence[str]
    ) -> BaseModel | Exception:
        return ModelOutputError("bad") if next(calls) == 1 else _verification()

    report = await _replay(tmp_path, datasets, script, concurrency=1)
    assert report.metrics.errors == 1 and len(report.outcomes) == 3
    assert [o.accepted for o in report.outcomes] == [True, None, True]


async def test_run_replay_stops_launching_at_the_budget(tmp_path: Path, datasets: Path) -> None:
    report = await _replay(tmp_path, datasets, _passing, budget=0.0025, n=6, concurrency=1)
    assert report.stopped_by_budget
    assert 1 <= len(report.outcomes) < 6
    assert report.metrics.items == len(report.outcomes)
    assert report.spent_usd <= 0.0025 + 0.0011


async def test_run_replay_rejects_unknown_document_before_spending(
    tmp_path: Path, datasets: Path
) -> None:
    source = _source_file(tmp_path, "run-b", document_id="ghost")
    model = CostedModel("vendor/model", _passing, "verification")
    with pytest.raises(ValueError, match="ghost"):
        await run_replay(
            sources=[source],
            suite="mini",
            settings=_settings(),
            model=model,
            embeddings=CostedEmbeddings(),
            budget_usd=1.0,
            concurrency=1,
            timeout_s=5.0,
            out_dir=tmp_path / "out",
            today=TODAY,
            datasets_dir=datasets,
        )
    assert model.calls == []


def test_replay_cli_requires_from_model_and_budget() -> None:
    from quiztonic.cli import app

    runner = CliRunner()
    assert runner.invoke(app, ["replay-verifier"]).exit_code == 2
    assert (
        runner.invoke(app, ["replay-verifier", "--model", "m", "--budget-usd", "1"]).exit_code == 2
    )
    result = runner.invoke(app, ["replay-verifier", "--from", "x.json", "--model", "m"])
    assert result.exit_code == 2
    result = runner.invoke(
        app, ["replay-verifier", "--from", "x.json", "--model", "m", "--budget-usd", "0"]
    )
    assert result.exit_code == 2


# --- final review fixes (R13-R17) ----------------------------------------------------------


def _suite(*documents: DocumentReport) -> SuiteReport:
    return SuiteReport.model_construct(
        suite="s",
        date="2026-12-02",
        config_hash="h",
        judge_calibrated=False,
        judge_note="",
        judge_skipped=True,
        models={},
        prompt_versions={},
        documents=list(documents),
    )


def test_extract_replay_items_strips_the_multiple_suffix_in_both_languages() -> None:
    def question(stem: str, question_type: str = "multiple") -> dict[str, Any]:
        return _question_dict() | {"stem": stem, "type": question_type}

    french = DocumentReport(
        id="fr",
        language="fr",
        format="plain",
        requested=3,
        questions=[
            question("Quels organites ? (plusieurs réponses possibles)"),
            question("Lesquels ? (select all that apply)"),  # the other language's suffix
            question("Un seul ? (plusieurs réponses possibles)", "single"),
        ],
    )
    english = DocumentReport(
        id="en",
        language="en",
        format="plain",
        requested=1,
        questions=[question("Which organelles? (select all that apply)")],
    )
    items = extract_replay_items([("stem", _suite(french, english))])
    assert [item.candidate.stem for item in items] == [
        "Quels organites ?",
        "Lesquels ? (select all that apply)",
        "Un seul ? (plusieurs réponses possibles)",
        "Which organelles?",
    ]


def _invalid_verification() -> Verification:
    valid = _verification()
    options = [valid.options[0], *valid.options[:3]]  # index 0 twice, index 3 missing
    return valid.model_copy(update={"options": options})


async def test_replay_item_treats_an_invalid_verifier_output_as_a_non_verdict() -> None:
    document, index = await _item_env()
    model = ScriptedStructuredModel("m", lambda *_args: _invalid_verification())
    out = await replay_item(model, document, index, _item(), timeout_s=5.0, item_index=0)
    assert out.accepted is None
    assert out.error == "verifier_output_invalid"
    assert out.codes == []


def test_replay_metrics_counts_invalid_outputs_apart_from_errors() -> None:
    items = [_ritem(False, "faithfulness"), _ritem(True), _ritem(True), _ritem(False, "key_exact")]
    outcomes = [
        _out(0, None, error="verifier_output_invalid"),
        _out(1, None),
        _out(2, True),
        _out(3, False, "key_exact"),
    ]
    m = replay_metrics(items, outcomes)
    assert (m.errors, m.invalid_outputs) == (1, 1)
    assert m.agreement == 1.0  # 2 of 2 judged outcomes
    assert m.reference_rejected == 1
    assert m.caught_by_code == {"key_exact": {"total": 1, "rejected": 1}}
    assert m.missed_critical == 0 and m.extra_rejections == 0


def _replay_report(outcomes: list[ReplayOutcome], items: list[ReplayItem]) -> ReplayReport:
    return ReplayReport(
        date="2026-12-02",
        suite="mini",
        model="vendor/model",
        reasoning=None,
        sources=["run-a"],
        budget_usd=1.0,
        spent_usd=0.01,
        stopped_by_budget=False,
        cost_per_verification_usd=0.001,
        output_tokens_per_call=50.0,
        metrics=replay_metrics(items, outcomes),
        outcomes=outcomes,
    )


def test_replay_markdown_lists_the_missed_critical_items() -> None:
    long_stem = "Pourquoi " + "x" * 200
    items = [_ritem(False, "faithfulness", "self_contained"), _ritem(False, "self_contained")]
    missed = ReplayOutcome(
        item_index=0,
        accepted=True,
        codes=[],
        error=None,
        source="run-a",
        document_id="course-fr",
        stem=long_stem,
        reference_codes=["faithfulness", "self_contained"],
    )
    not_critical = missed.model_copy(
        update={
            "item_index": 1,
            "document_id": "other-doc",
            "stem": "Pas critique ?",
            "reference_codes": ["self_contained"],
        }
    )
    md = replay_to_markdown(_replay_report([missed, not_critical], items), total=2)
    assert "Rejets critiques manqués" in md
    line = next(line for line in md.splitlines() if "course-fr" in line)
    assert "`run-a`" in line and "faithfulness" in line
    assert long_stem[:119] + "…" in line and long_stem not in line
    assert "other-doc" not in md


async def test_replay_item_copies_the_item_identity() -> None:
    document, index = await _item_env()
    item = ReplayItem(
        source="run-x",
        document_id="doc-x",
        difficulty="easy",
        type="single",
        candidate=_candidate(),
        reference_accepted=False,
        reference_codes=["key_exact"],
    )
    model = ScriptedStructuredModel("m", _passing)
    out = await replay_item(model, document, index, item, timeout_s=5.0, item_index=0)
    assert (out.source, out.document_id, out.stem) == ("run-x", "doc-x", "Que contient le noyau ?")
    assert out.reference_codes == ["key_exact"]


async def test_run_replay_rejects_cited_passages_absent_from_the_document_before_verifying(
    tmp_path: Path, datasets: Path
) -> None:
    source = _source_file(tmp_path, "run-c", passage_id="p-9999")
    model = CostedModel("vendor/model", _passing, "verification")
    with pytest.raises(ValueError, match="p-9999"):
        await run_replay(
            sources=[source],
            suite="mini",
            settings=_settings(),
            model=model,
            embeddings=CostedEmbeddings(),
            budget_usd=1.0,
            concurrency=1,
            timeout_s=5.0,
            out_dir=tmp_path / "out",
            today=TODAY,
            datasets_dir=datasets,
        )
    assert model.calls == []
    assert not (tmp_path / "out").exists()


async def test_run_replay_markdown_reports_invalid_outputs_and_unknown_agreement(
    tmp_path: Path, datasets: Path
) -> None:
    def invalid(
        schema: type[BaseModel], messages: Sequence[BaseMessage], tags: Sequence[str]
    ) -> BaseModel:
        return _invalid_verification()

    report = await _replay(tmp_path, datasets, invalid)
    assert report.metrics.invalid_outputs == 3 and report.metrics.errors == 0
    assert report.metrics.agreement is None
    [markdown] = (tmp_path / "out").glob("*.md")
    text = markdown.read_text(encoding="utf-8")
    assert "Sorties invalides du vérifieur : 3" in text
    assert "Erreurs : 0" in text
    assert "Accord avec la référence : n/d" in text
    assert "vérifieur" in text and "vérificateur" not in text


def test_replay_cli_prints_an_unknown_agreement(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from contextlib import asynccontextmanager
    from types import SimpleNamespace

    import evals.replay as replay_module
    import quiztonic.cli as cli_module
    import quiztonic.wiring as wiring_module

    class _Catalog:
        async def current(self) -> Any:
            return SimpleNamespace(ok=True, errors=[])

    @asynccontextmanager
    async def fake_wiring(settings: Settings) -> Any:
        yield SimpleNamespace(
            catalog=_Catalog(),
            models=SimpleNamespace(verification=object()),
            embeddings=object(),
        )

    async def fake_run_replay(**kwargs: Any) -> ReplayReport:
        return _replay_report([], [])

    source = tmp_path / "run-a.json"
    source.write_text("{}")
    monkeypatch.setattr(wiring_module, "open_wiring", fake_wiring)
    monkeypatch.setattr(replay_module, "run_replay", fake_run_replay)
    monkeypatch.setattr(cli_module, "_eval_settings", _settings)
    monkeypatch.setattr(cli_module, "configure_logging", lambda: None)
    result = CliRunner().invoke(
        cli_module.app,
        ["replay-verifier", "--from", str(source), "--model", "m/x", "--budget-usd", "1"],
    )
    assert result.exit_code == 0, result.output
    assert "Agreement n/a" in result.output
    assert "invalid outputs 0" in result.output

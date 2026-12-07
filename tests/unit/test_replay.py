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
    defect_detection,
    extract_replay_items,
    plant_defects,
    replay_item,
    replay_metrics,
    replay_stem,
    replay_to_json,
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
from tests.support.cli import patch_measure_settings
from tests.support.fakes import FakeEmbeddings, ScriptedStructuredModel, prompt_passages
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
        settings=SimpleNamespace(llm_timeout_s=10.0, quote_faithfulness=False),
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
    blank = {"evidence_ids": None, "option_verdicts": [], "latency_s": None}
    assert ok.model_copy(update=blank) == ReplayOutcome(
        item_index=3,
        accepted=True,
        codes=[],
        error=None,
        source="r",
        document_id="d",
        stem="Que contient le noyau ?",
        reference_codes=[],
    )
    assert ok.evidence_ids == [p.id for p in document.passages]  # 3 passages, k=3 per option
    assert [(v.index, v.status) for v in ok.option_verdicts] == [
        (0, "correct"),
        (1, "incorrect"),
        (2, "incorrect"),
        (3, "incorrect"),
    ]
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
    patch_measure_settings(monkeypatch, _settings)
    result = CliRunner().invoke(
        cli_module.app,
        ["replay-verifier", "--from", str(source), "--model", "m/x", "--budget-usd", "1"],
    )
    assert result.exit_code == 0, result.output
    assert "Agreement n/a" in result.output
    assert "invalid outputs 0" in result.output


# --- planted defects ------------------------------------------------------------------------


def _accepted(
    candidate: CandidateQuestion, *, document_id: str = "d", question_type: str = "single"
) -> ReplayItem:
    return ReplayItem(
        source="r",
        document_id=document_id,
        difficulty="easy",
        type=question_type,  # type: ignore[arg-type]
        candidate=candidate,
        reference_accepted=True,
        reference_codes=[],
    )


def _three_passage_document() -> Document:
    """The text split in three passages: p-0001 (noyau), p-0002 (mitochondries), p-0003 (volcan)."""
    base = _document()
    template = base.passages[0]
    passages = []
    start = 0
    for number, chunk in enumerate(TEXT.split("\n\n"), start=1):
        passages.append(
            template.model_copy(
                update={"id": f"p-{number:04d}", "start": start, "end": start + len(chunk)}
            )
        )
        start += len(chunk) + 2
    return base.model_copy(update={"passages": passages})


def _multiple_candidate() -> CandidateQuestion:
    return CandidateQuestion(
        type="multiple",
        stem="Que trouve-t-on dans la cellule ?",
        options=["L'ADN", "Le magma", "L'énergie", "La lave"],
        correct_indices=[0, 2],
        explanation="e",
        citations=[
            CandidateCitation(passage_id="p-0001", quote="l'ADN", supports_options=[0]),
            CandidateCitation(passage_id="p-0002", quote="l'énergie", supports_options=[2]),
        ],
    )


def test_replay_item_defect_defaults_to_none_and_old_json_loads() -> None:
    item = _item()
    assert item.defect is None
    raw = item.model_dump(mode="json")
    del raw["defect"]
    assert ReplayItem.model_validate(raw).defect is None


def test_plant_wrong_key_swaps_one_correct_index_for_an_incorrect_one() -> None:
    document = _three_passage_document()
    items = [_accepted(_multiple_candidate(), question_type="multiple"), _accepted(_candidate())]
    planted = plant_defects(items, {"d": document}, ["wrong_key"], per_kind=10, seed=1)
    assert len(planted) == 2
    by_stem = {item.candidate.stem: item for item in items}
    for item in planted:
        original = by_stem[item.candidate.stem]
        assert item.defect == "wrong_key"
        assert not item.reference_accepted and item.reference_codes == ["key_exact"]
        before = set(original.candidate.correct_indices)
        after = set(item.candidate.correct_indices)
        assert len(item.candidate.correct_indices) == len(before)
        assert len(before - after) == 1 and len(after - before) == 1
        assert after != before
        assert after <= set(range(len(original.candidate.options)))
        assert item.candidate.citations == original.candidate.citations
        assert item.candidate.stem == original.candidate.stem
        assert item.candidate.options == original.candidate.options
        assert (item.source, item.document_id, item.type) == ("r", "d", original.type)
    assert items[0].defect is None and items[0].reference_accepted


def test_plant_true_distractor_only_from_multiple_items() -> None:
    document = _three_passage_document()
    items = [_accepted(_candidate()), _accepted(_multiple_candidate(), question_type="multiple")]
    planted = plant_defects(items, {"d": document}, ["true_distractor"], per_kind=10, seed=3)
    assert len(planted) == 1
    item = planted[0]
    assert item.defect == "true_distractor" and item.type == "single"
    assert item.candidate.type == "single"
    assert item.reference_codes == ["key_exact"] and not item.reference_accepted
    [kept] = item.candidate.correct_indices
    assert kept in (0, 2)
    other_true = {0, 2} - {kept}
    assert other_true and other_true.isdisjoint(item.candidate.correct_indices)
    assert item.candidate.options == _multiple_candidate().options


def test_plant_wrong_passage_uses_neighbours_without_the_cited_quotes() -> None:
    document = _three_passage_document()
    candidate = _candidate("p-0001")
    planted = plant_defects(
        [_accepted(candidate)], {"d": document}, ["wrong_passage"], per_kind=5, seed=0
    )
    assert len(planted) == 1
    item = planted[0]
    assert item.defect == "wrong_passage" and item.reference_codes == ["faithfulness"]
    ids = {c.passage_id for c in item.candidate.citations}
    assert ids == {"p-0002"}  # the next passage first
    for citation in item.candidate.citations:
        for quote in (c.quote for c in candidate.citations):
            assert quote.casefold() not in document.passage_text(citation.passage_id).casefold()
    assert [c.quote for c in item.candidate.citations] == [c.quote for c in candidate.citations]
    assert item.candidate.correct_indices == candidate.correct_indices


def test_plant_wrong_passage_skips_neighbours_with_a_quote_and_cited_ones() -> None:
    document = _three_passage_document()
    # p-0002 cited, p-0003 contains the quote "volcan", p-0001 does not: next is rejected,
    # the previous one is taken.
    candidate = _candidate("p-0002").model_copy(
        update={
            "citations": [
                CandidateCitation(passage_id="p-0002", quote="mitochondries", supports_options=[0]),
                CandidateCitation(passage_id="p-0002", quote="volcan", supports_options=[0]),
            ]
        }
    )
    [item] = plant_defects(
        [_accepted(candidate)], {"d": document}, ["wrong_passage"], per_kind=5, seed=0
    )
    assert {c.passage_id for c in item.candidate.citations} == {"p-0001"}
    # Every neighbour holds a quote: the item cannot be planted.
    blocked = candidate.model_copy(
        update={
            "citations": [
                CandidateCitation(passage_id="p-0002", quote="noyau", supports_options=[0]),
                CandidateCitation(passage_id="p-0002", quote="volcan", supports_options=[0]),
            ]
        }
    )
    assert (
        plant_defects([_accepted(blocked)], {"d": document}, ["wrong_passage"], per_kind=5, seed=0)
        == []
    )


def test_plant_wrong_passage_looks_further_when_adjacent_passages_are_cited() -> None:
    document = _three_passage_document()
    candidate = _candidate("p-0001").model_copy(
        update={
            "citations": [
                CandidateCitation(passage_id="p-0001", quote="noyau", supports_options=[0]),
                CandidateCitation(passage_id="p-0002", quote="mitochondries", supports_options=[0]),
            ]
        }
    )
    [item] = plant_defects(
        [_accepted(candidate)], {"d": document}, ["wrong_passage"], per_kind=5, seed=0
    )
    assert [c.passage_id for c in item.candidate.citations] == ["p-0003", "p-0003"]


def test_plant_is_reproducible_by_seed_and_samples_min_of_per_kind_and_eligible() -> None:
    document = _three_passage_document()
    items = [
        _accepted(_candidate().model_copy(update={"stem": f"Question {n} ?"})) for n in range(8)
    ]
    kwargs: dict[str, Any] = {"per_kind": 3}
    first = plant_defects(items, {"d": document}, ["wrong_key"], seed=7, **kwargs)
    again = plant_defects(items, {"d": document}, ["wrong_key"], seed=7, **kwargs)
    other = plant_defects(items, {"d": document}, ["wrong_key"], seed=8, **kwargs)
    assert first == again and len(first) == 3
    assert first != other
    assert len(plant_defects(items, {"d": document}, ["wrong_key"], per_kind=50, seed=7)) == 8


def test_plant_ignores_items_the_reference_rejected_and_keeps_kind_order() -> None:
    document = _three_passage_document()
    rejected = _item().model_copy(update={"reference_accepted": False, "reference_codes": ["x"]})
    planted = plant_defects(
        [rejected, _accepted(_multiple_candidate(), question_type="multiple")],
        {"d": document},
        ["true_distractor", "wrong_key"],
        per_kind=5,
        seed=0,
    )
    assert [item.defect for item in planted] == ["true_distractor", "wrong_key"]


def _planted_report(items: list[ReplayItem], outcomes: list[ReplayOutcome]) -> ReplayReport:
    report = _replay_report(outcomes, items)
    return report.model_copy(update={"defect_detection": defect_detection(items, outcomes)})


def test_defect_detection_counts_detected_and_expected_code_without_non_verdicts() -> None:
    def planted(kind: str, code: str) -> ReplayItem:
        return _ritem(False, code).model_copy(update={"defect": kind})

    items = [
        planted("wrong_key", "key_exact"),
        planted("wrong_key", "key_exact"),
        planted("wrong_key", "key_exact"),
        planted("wrong_key", "key_exact"),
        planted("wrong_passage", "faithfulness"),
        planted("wrong_passage", "faithfulness"),
    ]
    outcomes = [
        _out(0, False, "key_exact"),  # detected, expected code
        _out(1, False, "self_contained"),  # detected, other code
        _out(2, True),  # missed
        _out(3, None),  # error: excluded
        _out(4, False, "faithfulness", "key_exact"),
        _out(5, None, error="verifier_output_invalid"),  # invalid: excluded
    ]
    assert defect_detection(items, outcomes) == {
        "wrong_key": {"total": 3, "detected": 2, "expected_code": 1},
        "wrong_passage": {"total": 1, "detected": 1, "expected_code": 1},
    }
    assert defect_detection([_ritem(True)], [_out(0, True)]) == {}


def test_replay_markdown_has_a_planted_defects_section_only_when_planting() -> None:
    plain = replay_to_markdown(_replay_report([], []), total=0)
    assert "Défauts plantés" not in plain
    item = _ritem(False, "key_exact").model_copy(update={"defect": "wrong_key"})
    md = replay_to_markdown(_planted_report([item], [_out(0, False, "key_exact")]), total=1)
    assert "Défauts plantés" in md
    line = next(line for line in md.splitlines() if "wrong_key" in line)
    assert "1" in line
    assert ReplayReport.model_validate_json(plain_json := replay_to_json(_replay_report([], [])))
    assert json.loads(plain_json)["defect_detection"] == {}


async def test_run_replay_with_plant_replays_only_planted_items(
    tmp_path: Path, datasets: Path
) -> None:
    def script(
        schema: type[BaseModel], messages: Sequence[BaseMessage], tags: Sequence[str]
    ) -> BaseModel:
        return _verification(correct=1)  # disagrees with the key: key_exact failure

    report = await _replay(tmp_path, datasets, script, plant=["wrong_key"], per_kind=2, seed=5)
    assert len(report.outcomes) == 2 and report.metrics.items == 2
    assert all(o.reference_codes == ["key_exact"] for o in report.outcomes)
    assert report.defect_detection["wrong_key"]["total"] == 2
    assert report.defect_detection["wrong_key"]["detected"] == 2
    [markdown] = (tmp_path / "out").glob("*.md")
    assert "Défauts plantés" in markdown.read_text(encoding="utf-8")
    [name] = {p.stem for p in (tmp_path / "out").glob("*.json")}
    assert "plant" in name


async def test_run_replay_without_plant_is_unchanged(tmp_path: Path, datasets: Path) -> None:
    report = await _replay(tmp_path, datasets, _passing)
    assert report.defect_detection == {}
    assert len(report.outcomes) == 3
    names = {p.stem for p in (tmp_path / "out").glob("*.json")}
    assert all("plant" not in name for name in names)
    [markdown] = (tmp_path / "out").glob("*.md")
    assert "Défauts plantés" not in markdown.read_text(encoding="utf-8")


def test_replay_cli_plant_options_validate(tmp_path: Path) -> None:
    from quiztonic.cli import app

    source = tmp_path / "run-a.json"
    source.write_text("{}")
    base = ["replay-verifier", "--from", str(source), "--model", "m/x", "--budget-usd", "1"]
    runner = CliRunner()
    assert runner.invoke(app, [*base, "--plant", "nonsense"]).exit_code == 2
    assert runner.invoke(app, [*base, "--per-kind", "0"]).exit_code == 2


def test_replay_cli_passes_the_plant_options(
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

    captured: dict[str, Any] = {}

    async def fake_run_replay(**kwargs: Any) -> ReplayReport:
        captured.update(kwargs)
        return _replay_report([], [])

    source = tmp_path / "run-a.json"
    source.write_text("{}")
    monkeypatch.setattr(wiring_module, "open_wiring", fake_wiring)
    monkeypatch.setattr(replay_module, "run_replay", fake_run_replay)
    patch_measure_settings(monkeypatch, _settings)
    base = ["replay-verifier", "--from", str(source), "--model", "m/x", "--budget-usd", "1"]
    result = CliRunner().invoke(cli_module.app, base)
    assert result.exit_code == 0, result.output
    assert (captured["plant"], captured["per_kind"], captured["seed"]) == ([], 50, 0)
    result = CliRunner().invoke(
        cli_module.app,
        [
            *base,
            "--plant",
            "wrong_key",
            "--plant",
            "wrong_passage",
            "--per-kind",
            "7",
            "--seed",
            "4",
        ],
    )
    assert result.exit_code == 0, result.output
    assert captured["plant"] == ["wrong_key", "wrong_passage"]
    assert (captured["per_kind"], captured["seed"]) == (7, 4)


async def test_replay_item_renders_only_the_neighbour_passage_for_wrong_passage() -> None:
    document = _three_passage_document()
    index = await PassageIndex.build(document, FakeEmbeddings())
    [item] = plant_defects(
        [_accepted(_candidate("p-0001"))], {"d": document}, ["wrong_passage"], per_kind=1, seed=0
    )
    captured: list[str] = []

    def script(
        schema: type[BaseModel], messages: Sequence[BaseMessage], tags: Sequence[str]
    ) -> BaseModel:
        captured.append(str(messages[-1].content))
        return _verification()

    model = ScriptedStructuredModel("m", script)
    await replay_item(model, document, index, item, timeout_s=5.0, item_index=0)
    cited = captured[0].split("Cited passages:")[1].split("Evidence retrieved")[0]
    assert format_passage(document, "p-0002") in cited
    assert "p-0001" not in cited and "p-0003" not in cited


async def test_replay_item_renders_a_planted_true_distractor_as_single() -> None:
    document = _three_passage_document()
    index = await PassageIndex.build(document, FakeEmbeddings())
    [item] = plant_defects(
        [_accepted(_multiple_candidate(), question_type="multiple")],
        {"d": document},
        ["true_distractor"],
        per_kind=1,
        seed=0,
    )
    captured: list[str] = []

    def script(
        schema: type[BaseModel], messages: Sequence[BaseMessage], tags: Sequence[str]
    ) -> BaseModel:
        captured.append(str(messages[-1].content))
        return _verification()

    await replay_item(
        ScriptedStructuredModel("m", script), document, index, item, timeout_s=5.0, item_index=0
    )
    assert "Type: single" in captured[0] and "Type: multiple" not in captured[0]


def test_cli_defect_kinds_match_the_evals() -> None:
    from evals.replay import DEFECT_KINDS
    from quiztonic.cli.measure.replays import DefectKind

    assert tuple(kind.value for kind in DefectKind) == DEFECT_KINDS


def test_plant_interleaves_the_kinds_round_robin() -> None:
    document = _three_passage_document()
    items = [
        _accepted(
            _multiple_candidate().model_copy(update={"stem": f"Q{n} ?"}), question_type="multiple"
        )
        for n in range(3)
    ]
    planted = plant_defects(
        items,
        {"d": document},
        ["wrong_key", "true_distractor", "wrong_passage"],
        per_kind=3,
        seed=0,
    )
    assert [p.defect for p in planted] == ["wrong_key", "true_distractor", "wrong_passage"] * 3


def test_plant_records_the_neighbour_distance() -> None:
    document = _three_passage_document()
    far = _candidate("p-0001").model_copy(
        update={
            "citations": [
                CandidateCitation(passage_id="p-0001", quote="noyau", supports_options=[0]),
                CandidateCitation(passage_id="p-0002", quote="mitochondries", supports_options=[0]),
            ]
        }
    )
    [near] = plant_defects(
        [_accepted(_candidate("p-0001"))], {"d": document}, ["wrong_passage"], per_kind=1, seed=0
    )
    [wide] = plant_defects([_accepted(far)], {"d": document}, ["wrong_passage"], per_kind=1, seed=0)
    assert near.neighbour_distance == 1.0
    assert wide.neighbour_distance == 1.5  # p-0001 -> p-0003 (2), p-0002 -> p-0003 (1)
    assert _item().neighbour_distance is None


def test_planted_markdown_states_the_lower_bound_and_the_mean_distance() -> None:
    item = _ritem(False, "faithfulness").model_copy(
        update={"defect": "wrong_passage", "neighbour_distance": 1.5}
    )
    report = _planted_report([item], [_out(0, False, "faithfulness")]).model_copy(
        update={"wrong_passage_mean_distance": 1.5}
    )
    md = replay_to_markdown(report, total=1)
    assert "borne basse" in md
    assert "1.50" in md


def test_plant_stem_records_non_default_seed_and_per_kind() -> None:
    day = date(2026, 12, 2)
    base = replay_stem(day, "m", None, ["a"], ["wrong_key"])
    assert base.endswith(f"_plant-wrong_key_{base.rsplit('_', 1)[1]}")
    assert "_s" not in base.split("plant-")[1]
    assert "_s0_n50" not in replay_stem(day, "m", None, ["a"], ["wrong_key"], 0, 50)
    other = replay_stem(day, "m", None, ["a"], ["wrong_key"], 4, 7)
    assert "_plant-wrong_key_s4_n7_" in other
    assert replay_stem(day, "m", None, ["a"], ["wrong_key"], 0, 7) != base
    assert replay_stem(day, "m", None, ["a"]) == replay_stem(day, "m", None, ["a"], (), 4, 7)


async def test_run_replay_records_seed_and_per_kind_for_plant_runs_only(
    tmp_path: Path, datasets: Path
) -> None:
    planted = await _replay(tmp_path, datasets, _passing, plant=["wrong_key"], per_kind=2, seed=5)
    assert (planted.seed, planted.per_kind) == (5, 2)
    [name] = {p.stem for p in (tmp_path / "out").glob("*.json")}
    assert "_s5_n2_" in name
    (tmp_path / "x").mkdir()
    plain = await _replay(tmp_path / "x", datasets, _passing)
    assert (plain.seed, plain.per_kind) == (None, None)


# --- evidence modes: top-k and the whole document (RETRIEVAL.md) ----------------------------


def _evidence_section(messages: Sequence[BaseMessage]) -> str:
    return str(messages[-1].content).split("Evidence retrieved from the whole document")[1]


async def test_replay_item_full_document_gives_every_passage_as_evidence() -> None:
    document = _three_passage_document()
    index = await PassageIndex.build(document, FakeEmbeddings())
    captured: list[Sequence[BaseMessage]] = []

    def script(
        schema: type[BaseModel], messages: Sequence[BaseMessage], tags: Sequence[str]
    ) -> BaseModel:
        captured.append(messages)
        return _verification()

    model = ScriptedStructuredModel("m", script)
    full = await replay_item(
        model, document, index, _item(), timeout_s=5.0, item_index=0, evidence_k=None
    )
    top1 = await replay_item(
        model, document, index, _item(), timeout_s=5.0, item_index=1, evidence_k=1
    )
    full_ids = [pid for pid, _ in prompt_passages([captured[0][-1]])]
    assert _evidence_section(captured[0]).count("<passage ") == 3
    assert full_ids[-3:] == ["p-0001", "p-0002", "p-0003"]  # after the cited passage
    assert full.evidence_ids is None and full.accepted is True
    assert top1.evidence_ids is not None and 1 <= len(top1.evidence_ids) <= 3
    assert _evidence_section(captured[1]).count("<passage ") == len(top1.evidence_ids)


def test_full_evidence_matches_the_formatted_passages_in_document_order() -> None:
    from evals.replay import full_evidence

    document = _three_passage_document()
    assert full_evidence(document) == [format_passage(document, p.id) for p in document.passages]


async def test_replay_item_records_no_verdicts_when_the_call_fails() -> None:
    document, index = await _item_env()
    model = ScriptedStructuredModel("m", lambda *_: ModelOutputError("bad"))
    outcome = await replay_item(model, document, index, _item(), timeout_s=5.0, item_index=0)
    assert outcome.accepted is None and outcome.option_verdicts == []


def test_replay_stem_marks_non_default_evidence_only() -> None:
    from evals.replay import DEFAULT_EVIDENCE, evidence_label

    day = date(2026, 12, 2)
    base = replay_stem(day, "v/m", None, ["a"])
    assert DEFAULT_EVIDENCE == evidence_label(3) == "top3"
    assert replay_stem(day, "v/m", None, ["a"], evidence="top3") == base
    full = replay_stem(day, "v/m", None, ["a"], ["wrong_key"], evidence="full")
    assert full.startswith("2026-12-02_replay_v-m_full_plant-wrong_key_")
    assert "_v-m_top5_" in replay_stem(day, "v/m", None, ["a"], evidence="top5")


def test_old_replay_json_loads_with_the_default_evidence() -> None:
    raw = json.loads(replay_to_json(_replay_report([], [])))
    for key in ("evidence", "input_tokens_per_call"):
        raw.pop(key)
    report = ReplayReport.model_validate(raw)
    assert report.evidence == "top3" and report.input_tokens_per_call is None
    outcome = ReplayOutcome.model_validate(
        {
            "item_index": 0,
            "accepted": True,
            "codes": [],
            "error": None,
            "source": "r",
            "document_id": "d",
            "stem": "s",
            "reference_codes": [],
        }
    )
    assert outcome.evidence_ids is None and outcome.option_verdicts == []


async def test_run_replay_full_document_records_the_mode_and_input_tokens(
    tmp_path: Path, datasets: Path
) -> None:
    report = await _replay(tmp_path, datasets, _passing, evidence_k=None)
    assert report.evidence == "full"
    assert report.input_tokens_per_call == pytest.approx(100)
    assert all(o.evidence_ids is None for o in report.outcomes)
    [name] = {p.stem for p in (tmp_path / "out").glob("*.json")}
    assert "_vendor-model_full_" in name
    markdown = (tmp_path / "out" / f"{name}.md").read_text(encoding="utf-8")
    assert "Preuves : document entier" in markdown
    assert "Tokens d'entrée par appel : 100" in markdown


async def test_run_replay_default_evidence_keeps_the_file_name(
    tmp_path: Path, datasets: Path
) -> None:
    report = await _replay(tmp_path, datasets, _passing)
    assert report.evidence == "top3"
    [name] = {p.stem for p in (tmp_path / "out").glob("*.json")}
    assert "_top3" not in name and "_full" not in name
    markdown = (tmp_path / "out" / f"{name}.md").read_text(encoding="utf-8")
    assert "Preuves : 3 passages par option" in markdown


def test_replay_cli_passes_the_evidence_options(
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

    captured: dict[str, Any] = {}

    async def fake_run_replay(**kwargs: Any) -> ReplayReport:
        captured.update(kwargs)
        return _replay_report([], [])

    source = tmp_path / "run-a.json"
    source.write_text("{}")
    monkeypatch.setattr(wiring_module, "open_wiring", fake_wiring)
    monkeypatch.setattr(replay_module, "run_replay", fake_run_replay)
    patch_measure_settings(monkeypatch, _settings)
    base = ["replay-verifier", "--from", str(source), "--model", "m/x", "--budget-usd", "1"]
    runner = CliRunner()
    assert runner.invoke(cli_module.app, base).exit_code == 0
    assert captured["evidence_k"] == 3
    assert runner.invoke(cli_module.app, [*base, "--evidence-k", "5"]).exit_code == 0
    assert captured["evidence_k"] == 5
    result = runner.invoke(cli_module.app, [*base, "--full-document"])
    assert result.exit_code == 0, result.output
    assert captured["evidence_k"] is None
    assert "evidence top3" in result.output  # the faked report keeps the default
    both = runner.invoke(cli_module.app, [*base, "--full-document", "--evidence-k", "5"])
    assert both.exit_code == 2
    assert runner.invoke(cli_module.app, [*base, "--evidence-k", "0"]).exit_code == 2


async def test_replay_item_records_the_call_latency_even_on_a_timeout() -> None:
    document, index = await _item_env()
    ok = await replay_item(
        ScriptedStructuredModel("m", _passing),
        document,
        index,
        _item(),
        timeout_s=5.0,
        item_index=0,
    )
    late = await replay_item(
        ScriptedStructuredModel("m", lambda *_: TimeoutError()),
        document,
        index,
        _item(),
        timeout_s=5.0,
        item_index=1,
    )
    assert ok.latency_s is not None and ok.latency_s >= 0
    assert late.error == "TimeoutError" and late.latency_s is not None


def test_percentile_of_call_latencies() -> None:
    from evals.replay import _percentile

    assert _percentile([], 95) is None
    assert _percentile([2.0], 95) == 2.0
    assert _percentile([float(v) for v in range(1, 101)], 50) == pytest.approx(50.5)
    assert _percentile([1.0, 2.0, 3.0, 100.0], 95) == pytest.approx(85.45)


async def test_run_replay_reports_the_timeout_and_latency_percentiles(
    tmp_path: Path, datasets: Path
) -> None:
    report = await _replay(tmp_path, datasets, _passing)
    assert report.timeout_s == 5.0
    assert report.latency_p50_s is not None and report.latency_p95_s is not None
    assert all(o.latency_s is not None for o in report.outcomes)
    [name] = {p.stem for p in (tmp_path / "out").glob("*.md")}
    markdown = (tmp_path / "out" / f"{name}.md").read_text(encoding="utf-8")
    assert "Latence de l'appel p50 / p95" in markdown and "délai par appel : 5 s" in markdown


def test_replay_stem_names_suites_other_than_mini() -> None:
    day = date(2026, 12, 2)
    mini = replay_stem(day, "v/m", None, ["2026-12-02_h_nojudge_r1"])
    fiction = replay_stem(day, "v/m", None, ["2026-12-02_h_nojudge_r1"], suite="fiction")
    assert mini.startswith("2026-12-02_replay_v-m_")
    assert fiction.startswith("2026-12-02_replay_fiction_v-m_") and fiction != mini
    default = replay_stem(day, "v/m", None, ["a"])
    assert replay_stem(day, "v/m", None, ["a"], suite="mini") == default


def test_plant_uncited_true_distractor_drops_the_citation_of_the_other_true_option() -> None:
    document = _three_passage_document()
    items = [_accepted(_candidate()), _accepted(_multiple_candidate(), question_type="multiple")]
    planted = plant_defects(
        items, {"d": document}, ["uncited_true_distractor"], per_kind=10, seed=3
    )
    assert len(planted) == 1
    item = planted[0]
    assert item.defect == "uncited_true_distractor" and item.type == "single"
    assert item.reference_codes == ["key_exact"] and not item.reference_accepted
    candidate = item.candidate
    assert candidate.type == "single" and candidate.options == _multiple_candidate().options
    [kept] = candidate.correct_indices
    assert kept in (0, 2)
    # Only the citations of the kept option remain, and they support only it.
    assert candidate.citations and all(c.supports_options == [kept] for c in candidate.citations)
    original = {c.passage_id for c in _multiple_candidate().citations if kept in c.supports_options}
    assert {c.passage_id for c in candidate.citations} == original
    # The explanation, which named both true options, is reduced to the kept quotes.
    assert candidate.explanation == " ".join(c.quote for c in candidate.citations)


def test_plant_uncited_true_distractor_needs_a_passage_cited_only_for_the_other_option() -> None:
    shared = _multiple_candidate().model_copy(
        update={
            "citations": [
                CandidateCitation(passage_id="p-0001", quote="l'ADN", supports_options=[0, 2]),
            ]
        }
    )
    items = [_accepted(shared, question_type="multiple")]
    document = _three_passage_document()
    assert (
        plant_defects(items, {"d": document}, ["uncited_true_distractor"], per_kind=5, seed=0) == []
    )


async def test_quote_faithfulness_lists_the_quotes_and_overrides_the_rule() -> None:
    from quiztonic.generation.verifier import format_quotes
    from quiztonic.llm.prompts import fragment

    document, index = await _item_env()
    candidate = _candidate()
    evidence = await gather_evidence(index, document, candidate.stem, candidate.options)
    plain = build_verification_messages(
        document, candidate, ["p-0001"], evidence, difficulty="easy", question_type="single"
    )
    quotes = build_verification_messages(
        document,
        candidate,
        ["p-0001"],
        evidence,
        difficulty="easy",
        question_type="single",
        quote_faithfulness=True,
    )
    assert str(quotes[0].content) == f"{plain[0].content}\n\n{fragment('verification_quotes')}"
    assert str(quotes[-1].content) == f"{plain[-1].content}\n\n{format_quotes(candidate)}"
    assert "quotes alone" in fragment("verification_quotes")
    listed = format_quotes(candidate)
    for citation in candidate.citations:
        line = f"[{citation.passage_id}] options {citation.supports_options}: «{citation.quote}»"
        assert line in listed


async def test_replay_item_passes_the_quote_faithfulness_lever() -> None:
    document, index = await _item_env()
    seen: list[str] = []

    def script(
        schema: type[BaseModel], messages: Sequence[BaseMessage], tags: Sequence[str]
    ) -> BaseModel:
        seen.append(str(messages[-1].content))
        return _verification()

    model = ScriptedStructuredModel("m", script)
    for lever in (False, True):
        await replay_item(
            model, document, index, _item(), timeout_s=5.0, item_index=0, quote_faithfulness=lever
        )
    assert "Quotes shown to the learner" not in seen[0]
    assert "Quotes shown to the learner" in seen[1]


def test_filter_items_keeps_delivered_questions_of_the_given_difficulties() -> None:
    from evals.replay import filter_items

    attempt = _item()
    delivered_easy = _item().model_copy(update={"delivered": True})
    delivered_hard = _item().model_copy(update={"delivered": True, "difficulty": "hard"})
    items = [attempt, delivered_easy, delivered_hard]
    assert filter_items(items) == items
    assert filter_items(items, delivered_only=True) == [delivered_easy, delivered_hard]
    assert filter_items(items, difficulties=["hard"]) == [delivered_hard]
    assert filter_items(items, delivered_only=True, difficulties=["easy", "medium"]) == [
        delivered_easy
    ]


def test_extract_replay_items_marks_delivered_questions() -> None:
    document = DocumentReport(
        id="doc",
        language="fr",
        format="plain",
        requested=1,
        slots=[
            SlotRecord(
                id="s-01",
                zone_id=0,
                difficulty="medium",
                type="single",
                replacement_of=None,
                status="accepted",
                attempts=2,
                history=[_row(1, True, "faithfulness")],
            )
        ],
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
    attempt, delivered = extract_replay_items([("stem", report)])
    assert not attempt.delivered and delivered.delivered


def test_replay_stem_names_the_lever_and_the_filters() -> None:
    from evals.replay import report_stem

    base = _replay_report([], [])
    assert "_quotes" not in report_stem(base) and "_delivered" not in report_stem(base)
    variant = base.model_copy(
        update={"quote_faithfulness": True, "delivered_only": True, "difficulties": ["medium"]}
    )
    assert "_vendor-model_quotes_delivered_medium_" in report_stem(variant)
    markdown = replay_to_markdown(variant, total=0)
    assert "citations seules" in markdown and "niveaux medium" in markdown


def test_replay_cli_passes_the_lever_and_the_filters(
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

    captured: dict[str, Any] = {}

    async def fake_run_replay(**kwargs: Any) -> ReplayReport:
        captured.update(kwargs)
        return _replay_report([], [])

    source = tmp_path / "run-a.json"
    source.write_text("{}")
    monkeypatch.setattr(wiring_module, "open_wiring", fake_wiring)
    monkeypatch.setattr(replay_module, "run_replay", fake_run_replay)
    patch_measure_settings(monkeypatch, _settings)
    base = ["replay-verifier", "--from", str(source), "--model", "m/x", "--budget-usd", "1"]
    result = CliRunner().invoke(cli_module.app, base)
    assert result.exit_code == 0, result.output
    assert not captured["settings"].generation.quote_faithfulness
    assert (captured["delivered_only"], captured["difficulties"]) == (False, [])
    options = ["--quote-faithfulness", "--delivered-only", "--difficulty", "medium"]
    result = CliRunner().invoke(cli_module.app, [*base, *options, "--difficulty", "hard"])
    assert result.exit_code == 0, result.output
    assert captured["settings"].generation.quote_faithfulness
    assert (captured["delivered_only"], captured["difficulties"]) == (True, ["medium", "hard"])

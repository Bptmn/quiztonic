import json
import random
from datetime import date
from pathlib import Path
from typing import Any

import pytest
from typer.testing import CliRunner

from evals.replay import OptionRecord, ReplayItem, ReplayOutcome, ReplayReport, replay_metrics
from evals.report import AttemptRow, DocumentReport, SlotRecord, build_report
from evals.retrieval import (
    BM25,
    RetrievalReport,
    oracle_verdicts,
    retrieval_stem,
    rrf,
    run_retrieval_check,
    tokenize,
    window_around,
)
from quiztonic.config import Limits, Settings
from quiztonic.generation.schemas import CandidateCitation, CandidateQuestion
from quiztonic.ingestion.sources import TextSource, ingest
from tests.graph.conftest import SECTIONS, markdown_course
from tests.support.service import CostedEmbeddings

TODAY = date(2026, 12, 2)


# --- building blocks -------------------------------------------------------------------------


def test_tokenize_folds_case_and_accents() -> None:
    assert tokenize("L'Égypte, 1867 : CHAMPOLLION") == ["l", "egypte", "1867", "champollion"]


def test_bm25_ranks_the_text_with_the_rare_term_first() -> None:
    texts = [
        "Le volcan rejette du magma.",
        "Champollion déchiffre les hiéroglyphes en 1822.",
        "Le magma remonte du volcan.",
    ]
    bm25 = BM25(texts)
    assert bm25.ranking("Qui déchiffre les hiéroglyphes ? Champollion")[0] == 1
    assert bm25.ranking("magma volcan")[2] == 1
    assert bm25.scores("mot absent") == [0.0, 0.0, 0.0]
    assert all(score >= 0 for score in bm25.scores("le du"))  # common terms never go negative


def test_rrf_rewards_agreement_and_keeps_the_first_ranking_on_ties() -> None:
    assert rrf([["a", "b", "c"], ["b", "c", "a"]])[0] == "b"
    assert rrf([["a", "b"], ["b", "a"]]) == ["a", "b"]  # equal scores: first ranking's order
    assert rrf([["x"], ["y"]]) == ["x", "y"]  # keys of one ranking only still count


def _course() -> Any:
    source = TextSource(text=markdown_course(SECTIONS), format="markdown")
    return ingest(source, Limits(min_chars=1))


def _rng(seed: int) -> random.Random:
    return random.Random(seed)  # noqa: S311 - the module draws windows, not secrets


def test_window_around_holds_the_cited_passages_and_has_the_size() -> None:
    document = _course()
    ids = [p.id for p in document.passages]
    for seed in range(20):
        window = window_around(document, ["p-0005", "p-0007"], 4, _rng(seed))
        assert window is not None and len(window) == 4
        assert {"p-0005", "p-0007"} <= set(window)
        assert window == ids[ids.index(window[0]) : ids.index(window[0]) + 4]
    assert window_around(document, ["p-0001", "p-0009"], 4, _rng(0)) is None
    assert window_around(document, ["p-0001"], len(ids), _rng(0)) is None


# --- oracle verdicts -------------------------------------------------------------------------


def _replay_item(stem: str) -> ReplayItem:
    return ReplayItem(
        source="run-a",
        document_id="course-fr",
        difficulty="easy",
        type="single",
        candidate=CandidateQuestion(
            type="single",
            stem=stem,
            options=["a", "b", "c", "d"],
            correct_indices=[0],
            explanation="e",
            citations=[CandidateCitation(passage_id="p-0001", quote="q", supports_options=[0])],
        ),
        reference_accepted=True,
        reference_codes=[],
    )


def _outcome(index: int, stem: str, used: list[str]) -> ReplayOutcome:
    return ReplayOutcome(
        item_index=index,
        accepted=True,
        codes=[],
        error=None,
        source="run-a",
        document_id="course-fr",
        stem=stem,
        reference_codes=[],
        option_verdicts=[
            OptionRecord(index=i, status="incorrect" if i else "correct", evidence_passage_ids=used)
            for i in range(4)
        ],
    )


def _oracle_report(outcomes: list[ReplayOutcome], **update: Any) -> ReplayReport:
    return ReplayReport(
        date="2026-12-02",
        suite="mini",
        model="m",
        reasoning=None,
        sources=["run-a"],
        budget_usd=1.0,
        spent_usd=0.0,
        stopped_by_budget=False,
        cost_per_verification_usd=None,
        output_tokens_per_call=None,
        metrics=replay_metrics([], []),
        outcomes=outcomes,
        evidence="full",
    ).model_copy(update=update)


def test_oracle_verdicts_line_up_by_index_and_skip_mismatched_stems() -> None:
    items = [_replay_item("S0 ?"), _replay_item("S1 ?")]
    report = _oracle_report([_outcome(0, "S0 ?", ["p-0003"]), _outcome(1, "other", ["p-0004"])])
    verdicts = oracle_verdicts([report], items)
    assert list(verdicts) == [0]
    assert verdicts[0][1] == ("incorrect", ["p-0003"])


def test_oracle_verdicts_refuse_top_k_and_planted_reports() -> None:
    with pytest.raises(ValueError, match="full-document"):
        oracle_verdicts([_oracle_report([], evidence="top3")], [])
    planted = _oracle_report([], defect_detection={"wrong_key": {"total": 0}})
    with pytest.raises(ValueError, match="unplanted"):
        oracle_verdicts([planted], [])


# --- run_retrieval_check ---------------------------------------------------------------------


def _settings() -> Settings:
    return Settings(_env_file=None, openrouter_api_key="sk-or-test", api_key_hashes=["0" * 64])


def _question(n: int, passage_id: str, quote: str, options: list[str]) -> dict[str, Any]:
    return {
        "id": f"q-{n}",
        "type": "single",
        "difficulty": "easy",
        "stem": f"Question {n} ?",
        "options": options,
        "correct_indices": [0],
        "explanation": "e",
        "citations": [
            {
                "passage_id": passage_id,
                "page": None,
                "char_start": 0,
                "char_end": 5,
                "quote": quote,
                "origin": "text_layer",
                "supports_options": [0],
            }
        ],
    }


def _source(tmp_path: Path) -> Path:
    questions = [
        _question(1, "p-0002", "magma", ["magma volcan", "lave", "glace", "sable"]),
        _question(2, "p-0011", "Gutenberg", ["Gutenberg imprimerie", "Pascal", "Volta", "Ader"]),
    ]
    rejected = {
        "type": "single",
        "stem": "Question rejetée ?",
        "options": ["cellule", "atome", "pierre", "verre"],
        "correct_indices": [0],
        "explanation": "e",
        "citations": [{"passage_id": "p-0004", "quote": "cellule", "supports_options": [0]}],
    }
    slot = SlotRecord(
        id="s-01",
        zone_id=0,
        difficulty="easy",
        type="single",
        replacement_of=None,
        status="accepted",
        attempts=2,
        history=[
            AttemptRow(
                attempt=1,
                candidate=rejected,
                failures=[{"code": "key_exact", "detail": "not determinable: options [1]"}],
            )
        ],
    )
    document = DocumentReport(
        id="course-fr",
        language="fr",
        format="markdown",
        requested=2,
        questions=questions,
        slots=[slot],
    )
    report = build_report(
        suite="mini",
        day=TODAY,
        config_hash="h",
        models={},
        prompt_versions={},
        documents=[document],
    )
    path = tmp_path / "run-a.json"
    path.write_text(report.model_dump_json(), encoding="utf-8")
    return path


async def _check(tmp_path: Path, datasets: Path, **kwargs: Any) -> RetrievalReport:
    return await run_retrieval_check(
        sources=[_source(tmp_path)],
        suite="mini",
        settings=_settings(),
        embeddings=CostedEmbeddings(),
        out_dir=tmp_path / "out",
        today=TODAY,
        datasets_dir=datasets,
        **kwargs,
    )


async def test_run_retrieval_check_measures_accepted_and_rejected_candidates(
    tmp_path: Path, datasets: Path
) -> None:
    report = await _check(tmp_path, datasets, ks=(1, 12), windows=(4,))
    assert (report.questions, report.rejected_questions) == (2, 1)
    assert report.documents == {"course-fr": {"passages": 12, "chars": 3146, "questions": 2}}
    assert report.spent_usd > 0  # passages and queries went through the tracked embeddings
    scopes = {(row.scope, row.method, row.k) for row in report.rows}
    assert ("all", "hybrid", 12) in scopes and ("course-fr", "bm25", 1) in scopes
    by_key = {(row.scope, row.method, row.k): row for row in report.rows}
    for method in ("dense", "bm25", "hybrid"):
        whole = by_key[("all", method, 12)]  # k = every passage: everything is found
        assert whole.citation_recall == whole.questions_covered == whole.option_recall == 1.0
        assert whole.evidence_chars == whole.pool_chars
        one = by_key[("all", method, 1)]
        assert one.evidence_passages is not None and 1 <= one.evidence_passages <= 4
    # BM25 finds the exact names of these toy questions with one passage per option.
    assert by_key[("all", "bm25", 1)].citation_recall == 1.0
    rejected = {row.scope for row in report.rejected_rows}
    assert rejected == {"rejected", "rejected:key_exact"}
    assert all(row.questions == 1 for row in report.rejected_rows)
    assert {row.scope for row in report.windows} == {"4"}
    assert all(row.pool_chars is not None and row.pool_chars < 3146 for row in report.windows)
    assert report.oracle == [] and report.oracle_questions == 0


async def test_run_retrieval_check_writes_the_reports(tmp_path: Path, datasets: Path) -> None:
    report = await _check(tmp_path, datasets, ks=(3,), windows=(4,))
    stem = retrieval_stem(TODAY, "mini", report.sources)
    raw = (tmp_path / "out" / f"{stem}.json").read_text(encoding="utf-8")
    assert raw.endswith("\n") and json.loads(raw)["questions"] == 2
    markdown = (tmp_path / "out" / f"{stem}.md").read_text(encoding="utf-8")
    for heading in ("Documents réels", "Candidates rejetées", "Fenêtres", "document entier"):
        assert heading in markdown
    assert "Aucun rapport fourni." in markdown


async def test_run_retrieval_check_reads_oracle_evidence_outside_the_citations(
    tmp_path: Path, datasets: Path
) -> None:
    # Item order of extract_replay_items: the rejected candidate, then the two questions.
    oracle = _oracle_report(
        [
            _outcome(1, "Question 1 ?", ["p-0002", "p-0009"]),  # p-0002 is cited: left out
            _outcome(2, "Question 2 ?", ["p-0011"]),  # only the cited passage: no row
        ]
    )
    path = tmp_path / "oracle.json"
    path.write_text(oracle.model_dump_json(), encoding="utf-8")
    report = await _check(tmp_path, datasets, ks=(12,), windows=(), oracle=[path])
    assert report.oracle_questions == 2 and report.oracle_sources == ["oracle"]
    rows = {(row.method, row.status): row for row in report.oracle}
    every = rows[("dense", "all")]
    assert (every.verdicts, every.passages, every.recall) == (4, 4, 1.0)  # k = 12: all present
    assert rows[("dense", "incorrect")].verdicts == 3


def test_retrieval_cli_validates_its_options(tmp_path: Path) -> None:
    from quiztonic.cli import app

    runner = CliRunner()
    assert runner.invoke(app, ["retrieval-check"]).exit_code == 2
    source = tmp_path / "run-a.json"
    source.write_text("{}")
    assert runner.invoke(app, ["retrieval-check", "--from", "missing.json"]).exit_code == 2
    unknown = runner.invoke(app, ["retrieval-check", "--from", str(source), "--suite", "nope"])
    assert unknown.exit_code == 2
    zero = runner.invoke(app, ["retrieval-check", "--from", str(source), "--k", "0"])
    assert zero.exit_code == 2

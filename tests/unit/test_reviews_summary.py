"""``quiztonic reviews summary``: the owner's reviews, aggregated offline (DESIGN C-49)."""

import json
from datetime import UTC, datetime
from pathlib import Path

from typer.testing import CliRunner

from quiztonic.cli import app
from quiztonic.cli.measure import reviews
from quiztonic.domain.options import Difficulty, QuestionType, QuizOptions
from quiztonic.domain.quiz import Citation, Question, Quiz
from quiztonic.domain.report import BlindCheckReport, CostBreakdown, GenerationReport, QuizResult
from quiztonic.domain.review import (
    QuestionReview,
    QuestionTag,
    QuizReview,
    QuizTag,
    ReviewRecord,
    ServerInfo,
    StoredSource,
    Verdict,
)
from tests.support.cli import command_names, plain

runner = CliRunner()


def _question(
    qid: str, difficulty: Difficulty, correct: list[int], kind: QuestionType = "single"
) -> Question:
    citation = Citation(
        passage_id="p-0",
        page=None,
        char_start=0,
        char_end=5,
        quote="Texte",
        origin="text_layer",
        supports_options=correct,
    )
    return Question(
        id=qid,
        type=kind,
        difficulty=difficulty,
        stem="Énoncé ?",
        options=["A", "B", "C", "D"],
        correct_indices=correct,
        explanation="Parce que.",
        citations=[citation],
    )


def _report(count: int) -> GenerationReport:
    return GenerationReport(
        requested=count,
        delivered=count,
        by_type={"single": count, "multiple": 0},
        by_difficulty={"easy": 0, "medium": count, "hard": 0},
        attempts=count,
        regenerations=0,
        replacements=0,
        first_pass_rejections=0,
        rejections={},
        blind_check=BlindCheckReport(checked=0, rejected=0, failed=0),
        coverage=1.0,
        cost=CostBreakdown(total_usd=0.01, complete=True, by_task={}),
        latency_ms=1000,
        models={},
        seed=1,
        partial_reason=None,
        warnings=[],
        skipped_pages=[],
        damaged_pages=[],
        ocr_pages=[],
        ocr_failed_pages=[],
        request_id="r",
        trace_id="t",
    )


def _review(
    qid: str,
    verdicts: list[Verdict],
    felt: Difficulty | None = None,
    tags: list[QuestionTag] | None = None,
    *,
    skipped: bool = False,
    comment: str = "",
) -> QuestionReview:
    return QuestionReview(
        question_id=qid,
        verdicts=verdicts,
        felt_difficulty=felt,
        tags=tags or [],
        skipped=skipped,
        comment=comment,
    )


def _record(
    review_id: str,
    questions: list[Question],
    question_reviews: list[QuestionReview],
    *,
    options: QuizOptions | None = None,
    quiz_tags: list[QuizTag] | None = None,
    comment: str = "",
) -> ReviewRecord:
    return ReviewRecord(
        review_id=review_id,
        saved_at=datetime(2026, 12, 7, tzinfo=UTC),
        source=StoredSource(kind="markdown", stored_as="source/text.md"),
        options=options or QuizOptions(count=len(questions)),
        result=QuizResult(
            quiz=Quiz(language="fr", questions=questions), report=_report(len(questions))
        ),
        review=QuizReview(questions=question_reviews, tags=quiz_tags or [], comment=comment),
        server=ServerInfo(version="0.0.0"),
    )


AGREE: list[Verdict] = ["correct", "incorrect", "incorrect", "incorrect"]


def _records() -> list[ReviewRecord]:
    first = _record(
        "2026-12-07T10-00-00_aaaa0001",
        [
            _question("q1", "easy", [0]),
            _question("q2", "medium", [0]),
            _question("q3", "hard", [0, 1], "multiple"),
        ],
        [
            _review("q1", AGREE, "easy"),
            # The claimed answer judged false, a distractor judged true.
            _review(
                "q2", ["incorrect", "correct", "incorrect", "incorrect"], "easy", ["ambiguous"]
            ),
            _review("q3", ["correct", "correct", "undeterminable", "incorrect"], None),
        ],
        quiz_tags=["repetitive"],
        comment="Commentaire global",
    )
    second = _record(
        "2026-12-07T11-00-00_bbbb0002",
        [_question("q1", "easy", [0]), _question("q2", "easy", [1])],
        [
            _review("q1", AGREE, "medium", ["trivial_detail", "ambiguous"], comment="Bof"),
            _review("q2", AGREE, skipped=True),
        ],
        options=QuizOptions(count=2, difficulty={"easy": 1}),
        quiz_tags=["repetitive", "too_easy_overall"],
    )
    return [first, second]


def test_summarize_counts_agreement_levels_and_tags() -> None:
    summary = reviews.summarize(_records())
    assert (summary.reviews, summary.questions, summary.skipped) == (2, 5, 1)
    every = summary.agreement["all"]
    assert (every.questions, every.fully_agreed, every.options, every.agreed) == (4, 2, 16, 13)
    assert (every.answer_judged_false, every.distractor_judged_true, every.undeterminable) == (
        1,
        1,
        1,
    )
    assert summary.agreement["multiple"].questions == 1
    assert summary.agreement["medium"].fully_agreed == 0
    assert summary.agreement["easy"].questions == 2  # the skipped one left out
    assert summary.levels == {
        ("easy", "easy"): 1,
        ("easy", "medium"): 1,
        ("medium", "easy"): 1,
        ("hard", "unset"): 1,
    }
    assert summary.question_tags == {"ambiguous": 2, "trivial_detail": 1}
    assert summary.question_tags_by_level[("ambiguous", "medium")] == 1
    assert summary.quiz_tags == {"repetitive": 2, "too_easy_overall": 1}
    assert summary.presets == {"mixed": 1, "all easy": 1}


def test_render_prints_counts_but_no_comment() -> None:
    text = "\n".join(reviews.render(reviews.summarize(_records())))
    assert "2 reviewed quizzes, 4 questions counted (1 left out" in text
    assert "Commentaire global" not in text and "Bof" not in text
    assert "ambiguous" in text and "too_easy_overall" in text
    comments = reviews.render_comments(_records())
    assert comments == [
        "2026-12-07T10-00-00_aaaa0001 quiz: Commentaire global",
        "2026-12-07T11-00-00_bbbb0002 Q1 (easy): Bof",
    ]


def _write(folder: Path, records: list[ReviewRecord]) -> None:
    for record in records:
        target = folder / record.review_id
        target.mkdir(parents=True)
        (target / reviews.RECORD_FILE).write_text(record.model_dump_json(), encoding="utf-8")


def test_summary_command_reads_a_folder(tmp_path: Path) -> None:
    _write(tmp_path, _records())
    broken = tmp_path / "2026-12-07T12-00-00_cccc0003"
    broken.mkdir()
    (broken / reviews.RECORD_FILE).write_text(json.dumps({"schema_version": 1}))
    result = runner.invoke(app, ["reviews", "summary", "--dir", str(tmp_path), "--comments"])
    assert result.exit_code == 0, result.output
    output = plain(result.output)
    assert "1 unreadable record(s), left out: 2026-12-07T12-00-00_cccc0003" in output
    assert "2 reviewed quizzes" in output and "Bof" in output


def test_summary_command_without_a_folder_says_so(tmp_path: Path) -> None:
    result = runner.invoke(app, ["reviews", "summary", "--dir", str(tmp_path / "none")])
    assert result.exit_code == 1
    assert "No review folder" in plain(result.output)


def test_reviews_is_a_measurement_command() -> None:
    assert "reviews" in command_names(app)
    assert command_names(app, "reviews") == {"summary"}


def test_default_folder_is_in_the_main_checkout() -> None:
    folder = reviews.default_reviews_dir()
    assert folder.name == ".reviews"
    assert (folder.parent / ".git").exists()


def _private_record() -> ReviewRecord:
    """A record whose question, quote, comment and file name must never be shared."""
    question = _question("q1", "easy", [0]).model_copy(
        update={"stem": "SECRET-STEM ?", "options": ["SECRET-A", "B", "C", "D"]}
    )
    record = _record(
        "2026-12-07T13-00-00_dddd0004",
        [question],
        [_review("q1", AGREE, "easy", comment="SECRET-COMMENT")],
    )
    report = record.result.report.model_copy(
        update={"models": {"generation": "anthropic/m", "verification": "openai/v"}}
    )
    return record.model_copy(
        update={
            "source": StoredSource(
                kind="file",
                filename="Mon-CV-SECRET.PDF",
                stored_as="source/Mon-CV-SECRET.PDF",
                sha256="0" * 64,
                size_bytes=10,
            ),
            "result": record.result.model_copy(update={"report": report}),
            "server": ServerInfo(version="0.1.0", commit="abcdef0123456789"),
        }
    )


def test_share_prints_aggregates_and_nothing_of_the_documents(tmp_path: Path) -> None:
    _write(tmp_path, [*_records(), _private_record()])
    result = runner.invoke(app, ["reviews", "summary", "--dir", str(tmp_path), "--share"])
    assert result.exit_code == 0, result.output
    output = plain(result.output)
    assert "**Reviewed quizzes**: 3" in output
    assert "0.1.0 (abcdef0)" in output
    assert "generation anthropic/m 1" in output
    assert "file .pdf 1" in output and "markdown 2" in output
    assert "0.0100 $" in output
    assert "3 reviewed quizzes" in output
    for private in ("SECRET", "Texte", "Énoncé", str(tmp_path), "Bof", "Commentaire global"):
        assert private not in output


def test_share_adds_comments_only_when_asked(tmp_path: Path) -> None:
    _write(tmp_path, [_private_record()])
    result = runner.invoke(
        app, ["reviews", "summary", "--dir", str(tmp_path), "--share", "--comments"]
    )
    assert result.exit_code == 0, result.output
    output = plain(result.output)
    assert "SECRET-COMMENT" in output
    assert "check that none copies a passage" in output
    assert "SECRET-STEM" not in output and "Mon-CV" not in output


def test_share_without_reviews_fails(tmp_path: Path) -> None:
    result = runner.invoke(app, ["reviews", "summary", "--dir", str(tmp_path), "--share"])
    assert result.exit_code == 1
    assert "No review saved yet" in plain(result.output)

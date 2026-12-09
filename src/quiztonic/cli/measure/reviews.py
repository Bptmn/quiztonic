"""``quiztonic reviews``: what the owner's reviews from the web app's review mode say (C-49).

The web app saves each review under ``.reviews/`` in the main checkout (``start.sh``). The
reviews hold the owner's own documents: ``reviews summary`` is free and offline, reads them in
place and prints to the terminal only. Nothing it prints goes into ``evals/results/`` or any
other versioned file.

``reviews summary --share`` prints the same aggregates as Markdown, for a tester to paste into the
feedback issue (docs/tester-guide.md): counts, models, versions, file types, cost and duration,
but no question, option, quote, file name, URL or local path; comments only with ``--comments``.
"""

import statistics
from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Annotated

import typer
from pydantic import ValidationError

from quiztonic.cli.measure.costs import main_checkout
from quiztonic.domain.options import Difficulty
from quiztonic.domain.quiz import Question
from quiztonic.domain.review import (
    QUESTION_TAGS,
    QUIZ_TAGS,
    QuestionReview,
    ReviewRecord,
    StoredSource,
    Verdict,
)

REVIEWS_FOLDER = ".reviews"
RECORD_FILE = "review.json"  # api/review.py writes it; the CLI does not import the API
LEVELS: tuple[Difficulty, ...] = ("easy", "medium", "hard")
UNSET = "unset"

reviews_app = typer.Typer(
    help="The owner's reviews saved by the web app's review mode (local, never versioned).",
    no_args_is_help=True,
)


def default_reviews_dir() -> Path:
    """``.reviews/`` in the main checkout, where ``start.sh`` points the web app."""
    return main_checkout() / REVIEWS_FOLDER


@dataclass
class Agreement:
    """The reviewer's verdicts against the answer the quiz claims, over a group of questions."""

    questions: int = 0
    fully_agreed: int = 0  # every option's verdict matches the claimed answer
    options: int = 0
    agreed: int = 0
    # Disagreements, by direction: a claimed answer judged false, a distractor judged true.
    answer_judged_false: int = 0
    distractor_judged_true: int = 0
    undeterminable: int = 0

    def add(self, question: Question, review: QuestionReview) -> None:
        correct = set(question.correct_indices)
        outcomes = [_outcome(i in correct, verdict) for i, verdict in enumerate(review.verdicts)]
        self.questions += 1
        self.fully_agreed += all(outcome == "agreed" for outcome in outcomes)
        self.options += len(outcomes)
        self.agreed += outcomes.count("agreed")
        self.answer_judged_false += outcomes.count("answer_judged_false")
        self.distractor_judged_true += outcomes.count("distractor_judged_true")
        self.undeterminable += outcomes.count("undeterminable")


def _outcome(claimed_correct: bool, verdict: Verdict) -> str:
    if verdict == "undeterminable":
        return "undeterminable"
    if (verdict == "correct") == claimed_correct:
        return "agreed"
    return "answer_judged_false" if claimed_correct else "distractor_judged_true"


@dataclass
class Summary:
    reviews: int = 0
    questions: int = 0
    skipped: int = 0
    agreement: dict[str, Agreement] = field(default_factory=dict)
    # (level the question was generated at, level the reviewer felt or "unset") -> questions
    levels: Counter[tuple[str, str]] = field(default_factory=Counter)
    question_tags: Counter[str] = field(default_factory=Counter)
    question_tags_by_level: Counter[tuple[str, str]] = field(default_factory=Counter)
    quiz_tags: Counter[str] = field(default_factory=Counter)
    presets: Counter[str] = field(default_factory=Counter)


def summarize(records: Iterable[ReviewRecord]) -> Summary:
    summary = Summary()
    groups = ("single", "multiple", *LEVELS, "all")
    summary.agreement = {group: Agreement() for group in groups}
    for record in records:
        summary.reviews += 1
        summary.presets[_preset(record)] += 1
        summary.quiz_tags.update(record.review.tags)
        for question, review in zip(
            record.result.quiz.questions, record.review.questions, strict=True
        ):
            summary.questions += 1
            if review.skipped:
                summary.skipped += 1
                continue
            for group in (question.type, question.difficulty, "all"):
                summary.agreement[group].add(question, review)
            summary.levels[question.difficulty, review.felt_difficulty or UNSET] += 1
            summary.question_tags.update(review.tags)
            summary.question_tags_by_level.update((tag, question.difficulty) for tag in review.tags)
    return summary


def _preset(record: ReviewRecord) -> str:
    """The difficulty asked for the whole quiz: one level, or a mix."""
    levels = [level for level, count in record.options.difficulty_counts().items() if count]
    return f"all {levels[0]}" if len(levels) == 1 else "mixed"


def load_records(directory: Path) -> tuple[list[ReviewRecord], list[str]]:
    """The readable records under ``directory``, and the folders whose record is not."""
    records: list[ReviewRecord] = []
    unreadable: list[str] = []
    for path in sorted(directory.glob(f"*/{RECORD_FILE}")):
        try:
            records.append(ReviewRecord.model_validate_json(path.read_bytes()))
        except ValidationError, OSError:
            unreadable.append(path.parent.name)
    return records, unreadable


def _percent(part: int, whole: int) -> str:
    return f"{100 * part / whole:5.1f}%" if whole else "    — "


def render(summary: Summary) -> list[str]:
    counted = summary.questions - summary.skipped
    lines = [
        f"{summary.reviews} reviewed quizzes, {counted} questions counted "
        f"({summary.skipped} left out by the reviewer)",
        "Difficulty presets: "
        + (", ".join(f"{name} {n}" for name, n in sorted(summary.presets.items())) or "—"),
        "",
        "Agreement with the claimed answer (per option; a question agrees when every option does)",
        f"{'group':<10}{'questions':>10}{'agree':>10}{'options':>9}{'agree':>10}"
        f"{'answer false':>14}{'distr. true':>13}{'undeterm.':>11}",
    ]
    for group, agreement in summary.agreement.items():
        if not agreement.questions and group != "all":
            continue
        lines.append(
            f"{group:<10}{agreement.questions:>10}"
            f"{_percent(agreement.fully_agreed, agreement.questions):>10}"
            f"{agreement.options:>9}{_percent(agreement.agreed, agreement.options):>10}"
            f"{agreement.answer_judged_false:>14}{agreement.distractor_judged_true:>13}"
            f"{agreement.undeterminable:>11}"
        )
    felt = (*LEVELS, UNSET)
    lines += [
        "",
        "Generated level (rows) vs felt level (columns)",
        f"{'':<10}" + "".join(f"{level:>9}" for level in felt),
    ]
    for level in LEVELS:
        row = [summary.levels[level, other] for other in felt]
        if any(row):
            lines.append(f"{level:<10}" + "".join(f"{n:>9}" for n in row))
    lines += ["", f"Question tags (of {counted} questions; by generated level)"]
    width = max(len(tag) for tag in QUESTION_TAGS)
    for tag in QUESTION_TAGS:
        by_level = ", ".join(
            f"{level} {summary.question_tags_by_level[tag, level]}"
            for level in LEVELS
            if summary.question_tags_by_level[tag, level]
        )
        count = summary.question_tags[tag]
        lines.append(f"  {tag:<{width}} {count:>4}" + (f"   ({by_level})" if by_level else ""))
    lines += ["", f"Quiz tags (of {summary.reviews} quizzes)"]
    width = max(len(tag) for tag in QUIZ_TAGS)
    lines += [f"  {tag:<{width}} {summary.quiz_tags[tag]:>4}" for tag in QUIZ_TAGS]
    return lines


def render_comments(records: Iterable[ReviewRecord]) -> list[str]:
    lines: list[str] = []
    for record in records:
        if record.review.comment:
            lines.append(f"{record.review_id} quiz: {record.review.comment}")
        for number, (question, review) in enumerate(
            zip(record.result.quiz.questions, record.review.questions, strict=True), start=1
        ):
            if review.comment:
                lines.append(
                    f"{record.review_id} Q{number} ({question.difficulty}): {review.comment}"
                )
    return lines


def _source_label(source: StoredSource) -> str:
    """The kind of source, and a file's extension: never its name, its text or its URL."""
    if source.kind != "file":
        return source.kind
    suffix = Path(source.filename or source.stored_as or "").suffix.lower()
    return f"file {suffix}" if suffix else "file"


def _counts(counter: Counter[str]) -> str:
    return ", ".join(f"{name} {n}" for name, n in sorted(counter.items())) or "—"


def render_share(records: list[ReviewRecord], *, comments: bool) -> list[str]:
    """The summary as Markdown for the feedback issue: aggregates only, nothing of the documents."""
    reports = [record.result.report for record in records]
    versions = Counter(
        record.server.version + (f" ({record.server.commit[:7]})" if record.server.commit else "")
        for record in records
    )
    models = Counter(
        f"{task} {model}"
        for report in reports
        for task, model in sorted(report.models.items())
        if task in ("generation", "verification", "blind", "ocr")
    )
    warnings = Counter(warning for report in reports for warning in report.warnings)
    lines = [
        "<!-- quiztonic reviews summary --share: aggregates only, no document text, "
        "question, file name or path -->",
        f"- **Reviewed quizzes**: {len(records)}",
        f"- **QuizTonic**: {_counts(versions)}",
        f"- **Models**: {_counts(models)}",
        f"- **Sources**: {_counts(Counter(_source_label(r.source) for r in records))}",
        f"- **Questions delivered / requested**: {sum(r.delivered for r in reports)} / "
        f"{sum(r.requested for r in reports)}",
        f"- **Per quiz (median)**: {statistics.median(r.cost.total_usd for r in reports):.4f} $, "
        f"{statistics.median(r.latency_ms for r in reports) / 1000:.0f} s",
        f"- **Warnings**: {_counts(warnings)}",
        "",
        "```text",
        *render(summarize(records)),
        "```",
    ]
    if comments:
        lines += [
            "",
            "Comments (check that none copies a passage of your document):",
            "",
            "```text",
            *(render_comments(records) or ["—"]),
            "```",
        ]
    return lines


@reviews_app.command("summary")
def summary_command(
    directory: Annotated[
        Path | None,
        typer.Option(
            "--dir",
            help="Folder of the reviews (default: .reviews/ in the main checkout).",
            show_default=False,
        ),
    ] = None,
    comments: Annotated[
        bool, typer.Option("--comments", help="Also print the reviewer's comments.")
    ] = False,
    share: Annotated[
        bool,
        typer.Option(
            "--share",
            help="Markdown to paste into the feedback issue: aggregates only, no document text.",
        ),
    ] = False,
) -> None:
    """Aggregate the saved reviews: agreement, levels, tags (free, offline, terminal only)."""
    folder = directory or default_reviews_dir()
    if not folder.is_dir():
        typer.echo(
            f"No review folder at {folder}: run `make start ARGS=--review` and save a review first."
        )
        raise typer.Exit(code=1)
    records, unreadable = load_records(folder)
    if share:
        if not records:
            typer.echo("No review saved yet.")
            raise typer.Exit(code=1)
        for line in render_share(records, comments=comments):
            typer.echo(line)
        return
    typer.echo(f"Reviews in {folder}")
    if unreadable:
        typer.echo(f"{len(unreadable)} unreadable record(s), left out: {', '.join(unreadable)}")
    if not records:
        typer.echo("No review saved yet.")
        return
    for line in render(summarize(records)):
        typer.echo(line)
    if comments:
        typer.echo("")
        typer.echo("Comments")
        for line in render_comments(records) or ["  —"]:
            typer.echo(line)

"""Answer check: can a cheap model answer delivered questions without understanding the document?

Five conditions, all with the options shuffled per item (``random.Random(f"{seed}:{index}")``) so
the position of the key carries no signal: ``options_only`` (stem and options), ``single_passage``
(one cited passage at a time, for hard questions citing at least two), ``cited_sentence`` (the
question's quotes only, for every question: an easy question should be answerable from its cited
sentence, QUALITY_PHASE §2.3), ``cited_passages`` (every cited passage together, for the same hard
questions as ``single_passage``: with both, the necessity indicator of a hard question, DESIGN
C-new) and ``retrieved_passage`` (the one passage of the whole document closest to the stem, for
every question: a hurried reader, who should succeed less often from easy to medium to hard). The
first two run by default.
"""

import hashlib
import json
import random
from collections import defaultdict
from collections.abc import Collection, Sequence
from datetime import date
from pathlib import Path
from typing import Literal, cast, get_args

from langchain_core.embeddings import Embeddings
from pydantic import BaseModel, Field

from evals.replay import _usd, read_reports, recorded_documents, run_budgeted
from evals.report import SuiteReport, _pct, _table
from evals.runner import DATASETS_DIR, tracked
from quiztonic.config import Settings
from quiztonic.domain.document import Document
from quiztonic.domain.errors import QuizTonicError
from quiztonic.domain.options import Difficulty, QuestionType
from quiztonic.generation.generator import format_passage
from quiztonic.llm.costs import CostTracker
from quiztonic.llm.port import ModelOutputError, StructuredModel
from quiztonic.llm.prompts import render
from quiztonic.retrieval.embeddings import TrackableEmbeddings
from quiztonic.retrieval.index import PassageIndex

Condition = Literal[
    "options_only", "single_passage", "cited_sentence", "cited_passages", "retrieved_passage"
]
CONDITIONS: tuple[Condition, ...] = get_args(Condition)
DEFAULT_CONDITIONS: tuple[Condition, ...] = ("options_only", "single_passage")
CHANCE_SINGLE = 0.25
RETRIEVED_K = 1  # the hurried reader reads one passage


class Answer(BaseModel):
    """The model's answer: the 0-based indices of the options it chooses."""

    chosen_indices: list[int]


class AnswerItem(BaseModel):
    """A delivered question; the key and the citations are kept for scoring, never prompted."""

    source: str
    document_id: str
    difficulty: Difficulty
    type: QuestionType
    stem: str
    options: list[str]
    correct_indices: list[int]
    cited_passage_ids: list[str]  # distinct, in citation order
    cited_quotes: list[tuple[str, str]] = []  # (passage id, quote), distinct, in citation order


class AnswerOutcome(BaseModel):
    item_index: int
    condition: Condition
    passage_id: str | None
    chosen: list[int] | None
    correct: bool | None  # None: the call failed
    error: str | None


class Tally(BaseModel):
    total: int = 0
    correct: int = 0
    accuracy: float | None = None


class AnswerMetrics(BaseModel):
    """``errors`` are failed calls; they are in no tally."""

    errors: int
    options_only: Tally
    by_type: dict[str, Tally]
    by_difficulty: dict[str, Tally]
    single_longest: dict[str, Tally]  # single questions: key is the longest option (ties) or not
    single_passage_questions: int  # hard questions citing at least two passages, asked
    single_passage_solved: int  # of those, answered correctly with at least one passage
    single_passage_fully_judged: int = 0  # of those, every cited passage's call was judged
    single_passage_calls: Tally
    cited_sentence: Tally = Field(default_factory=Tally)  # answered with the quotes only
    cited_sentence_by_difficulty: dict[str, Tally] = Field(default_factory=dict)
    # Hard questions citing at least two passages, every cited passage given together
    cited_passages: Tally = Field(default_factory=Tally)
    # Of those solved with all their passages and judged with each one alone: how many no single
    # passage solves (each passage needed), against how many were judged that way
    necessity_judged: int = 0
    necessity_each_needed: int = 0
    # Every question, with the one passage of the document closest to its stem
    retrieved_passage: Tally = Field(default_factory=Tally)
    retrieved_passage_by_difficulty: dict[str, Tally] = Field(default_factory=dict)


class AnswerReport(BaseModel):
    date: str
    suite: str
    model: str
    reasoning: str | None
    sources: list[str]
    seed: int
    conditions: list[Condition] = Field(default_factory=lambda: list(DEFAULT_CONDITIONS))
    budget_usd: float
    spent_usd: float
    stopped_by_budget: bool
    calls: int
    cost_per_call_usd: float | None
    metrics: AnswerMetrics
    outcomes: list[AnswerOutcome]


def extract_answer_items(reports: Sequence[tuple[str, SuiteReport]]) -> list[AnswerItem]:
    """The delivered questions of recorded runs."""
    return [
        AnswerItem(
            source=source,
            document_id=document.id,
            difficulty=question["difficulty"],
            type=question["type"],
            stem=question["stem"],
            options=list(question["options"]),
            correct_indices=list(question["correct_indices"]),
            cited_passage_ids=list(dict.fromkeys(c["passage_id"] for c in question["citations"])),
            cited_quotes=list(
                dict.fromkeys((c["passage_id"], c["quote"]) for c in question["citations"])
            ),
        )
        for source, report in reports
        for document in report.documents
        for question in document.questions
    ]


def shuffle_item(item: AnswerItem, item_index: int, *, seed: int) -> tuple[list[str], list[int]]:
    """Shuffle the options with ``random.Random(f"{seed}:{item_index}")`` and renumber the key."""
    order = list(range(len(item.options)))
    random.Random(f"{seed}:{item_index}").shuffle(order)  # noqa: S311 - not crypto
    key = {old for old in item.correct_indices}
    return [item.options[old] for old in order], [
        new for new, old in enumerate(order) if old in key
    ]


def is_correct(chosen: Sequence[int], key: Sequence[int], option_count: int) -> bool:
    """The chosen set equals the key; out-of-range or duplicate indices are wrong."""
    if len(set(chosen)) != len(chosen) or any(not 0 <= i < option_count for i in chosen):
        return False
    return set(chosen) == set(key)


def _format_question(item: AnswerItem, options: Sequence[str]) -> str:
    """Stem and indexed options only: no key, explanation or quotes."""
    lines = [f"Stem: {item.stem}", "Options:"]
    lines.extend(f"{index}) {option}" for index, option in enumerate(options))
    return "\n".join(lines)


def _is_multi_passage_hard(item: AnswerItem) -> bool:
    return item.difficulty == "hard" and len(item.cited_passage_ids) >= 2


def _tally(correct: Sequence[bool]) -> Tally:
    total = len(correct)
    right = sum(correct)
    return Tally(total=total, correct=right, accuracy=right / total if total else None)


def _group(pairs: Sequence[tuple[str, bool]]) -> dict[str, Tally]:
    groups: dict[str, list[bool]] = defaultdict(list)
    for key, correct in pairs:
        groups[key].append(correct)
    return {key: _tally(values) for key, values in sorted(groups.items())}


def _key_is_longest(item: AnswerItem) -> bool:
    lengths = [len(option) for option in item.options]
    return len(item.correct_indices) == 1 and lengths[item.correct_indices[0]] == max(lengths)


def answer_metrics(items: Sequence[AnswerItem], outcomes: Sequence[AnswerOutcome]) -> AnswerMetrics:
    errors = sum(outcome.correct is None for outcome in outcomes)
    judged = [o for o in outcomes if o.correct is not None]
    options_only = [o for o in judged if o.condition == "options_only"]
    passage_calls = [o for o in judged if o.condition == "single_passage"]
    sentence_calls = [o for o in judged if o.condition == "cited_sentence"]
    together_calls = [o for o in judged if o.condition == "cited_passages"]
    retrieved_calls = [o for o in judged if o.condition == "retrieved_passage"]
    by_question: dict[int, list[bool]] = defaultdict(list)
    for outcome in passage_calls:
        by_question[outcome.item_index].append(bool(outcome.correct))
    solved_together = {o.item_index for o in together_calls if o.correct}
    necessity = [
        not any(values)
        for index, values in by_question.items()
        if index in solved_together and len(values) == len(items[index].cited_passage_ids)
    ]
    singles = [o for o in options_only if items[o.item_index].type == "single"]
    return AnswerMetrics(
        errors=errors,
        options_only=_tally([bool(o.correct) for o in options_only]),
        by_type=_group([(items[o.item_index].type, bool(o.correct)) for o in options_only]),
        by_difficulty=_group(
            [(items[o.item_index].difficulty, bool(o.correct)) for o in options_only]
        ),
        single_longest=_group(
            [
                (
                    "longest" if _key_is_longest(items[o.item_index]) else "not_longest",
                    bool(o.correct),
                )
                for o in singles
            ]
        ),
        single_passage_questions=len(by_question),
        single_passage_solved=sum(any(values) for values in by_question.values()),
        single_passage_fully_judged=sum(
            len(values) == len(items[index].cited_passage_ids)
            for index, values in by_question.items()
        ),
        single_passage_calls=_tally([bool(o.correct) for o in passage_calls]),
        cited_sentence=_tally([bool(o.correct) for o in sentence_calls]),
        cited_sentence_by_difficulty=_group(
            [(items[o.item_index].difficulty, bool(o.correct)) for o in sentence_calls]
        ),
        cited_passages=_tally([bool(o.correct) for o in together_calls]),
        necessity_judged=len(necessity),
        necessity_each_needed=sum(necessity),
        retrieved_passage=_tally([bool(o.correct) for o in retrieved_calls]),
        retrieved_passage_by_difficulty=_group(
            [(items[o.item_index].difficulty, bool(o.correct)) for o in retrieved_calls]
        ),
    )


def _format_quotes(item: AnswerItem) -> str:
    """The question's quotes as passages: what the reader sees is the cited sentences only."""
    return "\n\n".join(f'<passage id="{pid}">{quote}</passage>' for pid, quote in item.cited_quotes)


async def answer_call(
    model: StructuredModel,
    item: AnswerItem,
    item_index: int,
    condition: Condition,
    passage_id: str | None,
    *,
    options: Sequence[str],
    key: Sequence[int],
    document: Document | None,
    timeout_s: float,
) -> AnswerOutcome:
    """One answering call; a failed call is a non-verdict (``correct=None``)."""
    identity = {"item_index": item_index, "condition": condition, "passage_id": passage_id}
    if condition == "cited_sentence":
        passages = _format_quotes(item)
    elif condition == "cited_passages" and document:
        passages = "\n\n".join(format_passage(document, pid) for pid in item.cited_passage_ids)
    elif document and passage_id is not None:
        passages = format_passage(document, passage_id)
    else:
        passages = "(none)"
    messages = render(
        "answer",
        question_type=item.type,
        question=_format_question(item, options),
        passages=passages,
    )
    try:
        answer = await model.ainvoke(
            messages, Answer, timeout_s=timeout_s, tags=["task:answer", condition]
        )
    except (ModelOutputError, TimeoutError, QuizTonicError) as exc:
        return AnswerOutcome(**identity, chosen=None, correct=None, error=type(exc).__name__)
    chosen = list(answer.chosen_indices)
    return AnswerOutcome(
        **identity,
        chosen=chosen,
        correct=is_correct(chosen, key, len(options)),
        error=None,
    )


def _interleave(
    jobs: list[tuple[int, Condition, str | None]],
) -> list[tuple[int, Condition, str | None]]:
    """Spread each condition's jobs evenly over the run, ``options_only`` first on ties (stable)."""
    rank = {c: n for n, c in enumerate(CONDITIONS)}
    groups = {c: [j for j in jobs if j[1] == c] for c in CONDITIONS}
    keyed = [
        ((n + 0.5) / len(group), rank[c], job)
        for c, group in groups.items()
        for n, job in enumerate(group)
    ]
    return [job for _, _, job in sorted(keyed, key=lambda k: (k[0], k[1]))]


async def retrieve_passages(
    items: Sequence[AnswerItem], documents: dict[str, Document], embeddings: Embeddings
) -> dict[int, str]:
    """Item index -> the passage of its document closest to its stem (one embeddings call per
    document for the passages, one for the stems)."""
    retrieved: dict[int, str] = {}
    for document_id, document in documents.items():
        indices = [i for i, item in enumerate(items) if item.document_id == document_id]
        if not indices:
            continue
        index = await PassageIndex.build(document, embeddings)
        vectors = await index.embed_many([items[i].stem for i in indices])
        for item_index, vector in zip(indices, vectors, strict=True):
            hits = index.search(vector, RETRIEVED_K)
            if hits:
                retrieved[item_index] = hits[0][0]
    return retrieved


def answer_stem(
    day: date,
    model: str,
    reasoning: str | None,
    source_stems: Sequence[str],
    conditions: Collection[Condition] = DEFAULT_CONDITIONS,
) -> str:
    """Report name; conditions other than the default ones add a suffix, so they never overwrite
    a default report."""
    slug = model.replace("/", "-") + (f"@{reasoning}" if reasoning else "")
    digest = hashlib.sha256("\n".join(sorted(source_stems)).encode()).hexdigest()[:8]
    suffix = ""
    if set(conditions) != set(DEFAULT_CONDITIONS):
        suffix = "_" + "+".join(c.replace("_", "-") for c in CONDITIONS if c in conditions)
    return f"{day.isoformat()}_answer_{slug}_{digest}{suffix}"


async def run_answer_check(
    *,
    sources: Sequence[Path],
    suite: str,
    settings: Settings,
    model: StructuredModel,
    budget_usd: float,
    concurrency: int,
    timeout_s: float,
    out_dir: Path,
    seed: int = 0,
    conditions: Collection[Condition] = DEFAULT_CONDITIONS,
    embeddings: TrackableEmbeddings | None = None,
    today: date | None = None,
    datasets_dir: Path = DATASETS_DIR,
) -> AnswerReport:
    """Ask ``model`` to answer the delivered questions of ``sources`` under a spend cap.

    Per condition asked: one ``options_only`` call per question, one ``single_passage`` call per
    cited passage of each hard question citing at least two, one ``cited_sentence`` call per
    question with a quote, one ``cited_passages`` call per hard question citing at least two,
    one ``retrieved_passage`` call per question; the calls of each condition are spread over the
    run. Documents are re-ingested only for the conditions that show passages; a cited passage
    they lack raises ``ValueError`` before any call. ``retrieved_passage`` needs ``embeddings``
    to index each document (``ValueError`` otherwise); that cost counts against the cap. The
    spend cap works as in ``run_replay``. The Markdown and JSON reports are written to
    ``out_dir``.
    """
    if not conditions or not set(conditions) <= set(CONDITIONS):
        raise ValueError(f"conditions must be among {', '.join(CONDITIONS)}")
    if "retrieved_passage" in conditions and embeddings is None:
        raise ValueError("retrieved_passage needs embeddings to index the documents")
    stems, reports = read_reports(sources)
    items = extract_answer_items(reports)
    multi = [
        i
        for i, item in enumerate(items)
        if {"single_passage", "cited_passages"} & set(conditions) and _is_multi_passage_hard(item)
    ]
    retrieved_items = list(range(len(items))) if "retrieved_passage" in conditions else []
    documents = recorded_documents(
        [report for _, report in reports],
        [items[i].document_id for i in [*multi, *retrieved_items]],
        suite,
        settings,
        datasets_dir,
    )
    missing = sorted(
        {
            f"{items[i].document_id}:{pid}"
            for i in multi
            for pid in items[i].cited_passage_ids
            if pid not in {p.id for p in documents[items[i].document_id].passages}
        }
    )
    if missing:
        raise ValueError(
            f"cited passages absent from the re-ingested documents: {', '.join(missing)}"
        )

    tracker = CostTracker()
    retrieved: dict[int, str] = {}
    if retrieved_items and embeddings is not None:
        with tracked(tracker):
            retrieved = await retrieve_passages(
                items,
                documents,
                cast("Embeddings", embeddings.with_tracker(tracker)),
            )

    jobs: list[tuple[int, Condition, str | None]] = []
    if "options_only" in conditions:
        jobs += [(i, "options_only", None) for i in range(len(items))]
    if "single_passage" in conditions:
        jobs += [(i, "single_passage", pid) for i in multi for pid in items[i].cited_passage_ids]
    if "cited_sentence" in conditions:
        jobs += [(i, "cited_sentence", None) for i, item in enumerate(items) if item.cited_quotes]
    if "cited_passages" in conditions:
        jobs += [(i, "cited_passages", None) for i in multi]
    jobs += [(i, "retrieved_passage", retrieved[i]) for i in retrieved_items if i in retrieved]
    jobs = _interleave(jobs)
    shuffled = {i: shuffle_item(item, i, seed=seed) for i, item in enumerate(items)}

    outcomes: dict[int, AnswerOutcome] = {}

    async def run_one(job_index: int) -> None:
        item_index, condition, passage_id = jobs[job_index]
        item = items[item_index]
        options, key = shuffled[item_index]
        outcomes[job_index] = await answer_call(
            model,
            item,
            item_index,
            condition,
            passage_id,
            options=options,
            key=key,
            document=documents.get(item.document_id),
            timeout_s=timeout_s,
        )

    with tracked(tracker):
        stopped = await run_budgeted(
            len(jobs), run_one, tracker=tracker, budget_usd=budget_usd, concurrency=concurrency
        )

    ordered = [outcomes[j] for j in sorted(outcomes)]
    breakdown = tracker.breakdown()
    usage = breakdown.by_task.get("answer")
    report = AnswerReport(
        date=(today or date.today()).isoformat(),
        suite=suite,
        model=model.model_id,
        reasoning=settings.reasoning.verification,
        sources=stems,
        seed=seed,
        conditions=[c for c in CONDITIONS if c in conditions],
        budget_usd=budget_usd,
        spent_usd=breakdown.total_usd,
        stopped_by_budget=stopped,
        calls=len(ordered),
        cost_per_call_usd=usage.cost_usd / usage.calls if usage and usage.calls else None,
        metrics=answer_metrics(items, ordered),
        outcomes=ordered,
    )
    write_answer_reports(report, out_dir)
    return report


def report_stem(report: AnswerReport) -> str:
    return answer_stem(
        date.fromisoformat(report.date),
        report.model,
        report.reasoning,
        report.sources,
        report.conditions,
    )


def write_answer_reports(report: AnswerReport, out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = report_stem(report)
    (out_dir / f"{stem}.json").write_text(answer_to_json(report), encoding="utf-8")
    (out_dir / f"{stem}.md").write_text(answer_to_markdown(report), encoding="utf-8")


def answer_to_json(report: AnswerReport) -> str:
    return (
        json.dumps(report.model_dump(mode="json"), sort_keys=True, indent=2, ensure_ascii=False)
        + "\n"
    )


def _acc(tally: Tally) -> str:
    return "n/d" if tally.accuracy is None else _pct(tally.accuracy)


def _rows(groups: dict[str, Tally]) -> list[list[str]]:
    return [[f"`{key}`", str(t.total), str(t.correct), _acc(t)] for key, t in groups.items()]


def answer_to_markdown(report: AnswerReport) -> str:
    m = report.metrics
    header = ["Groupe", "Appels", "Justes", "Exactitude"]
    cost = report.cost_per_call_usd
    lines = [
        f"# Test de réponse, suite `{report.suite}`",
        "",
        f"- Date : {report.date}",
        f"- Modèle : `{report.model}`",
        f"- Raisonnement : {report.reasoning or 'défaut du modèle'}",
        "- Sources : " + ", ".join(f"`{s}`" for s in report.sources),
        f"- Graine du mélange : {report.seed}",
        "- Conditions : " + ", ".join(f"`{c}`" for c in report.conditions),
        f"- Appels : {report.calls}",
        f"- Erreurs : {m.errors}",
        f"- Coût total : {_usd(report.spent_usd)}",
        f"- Coût par appel : {_usd(cost)}",
        f"- Plafond : {report.budget_usd:.4f} $ ("
        + ("atteint, test interrompu" if report.stopped_by_budget else "non atteint")
        + ")",
        "",
    ]
    if "options_only" in report.conditions:
        lines += [
            "## Options seules",
            "",
            "Attention : un score au-dessus du hasard mêle la devinabilité des questions et la "
            "culture générale du modèle.",
            "",
            f"Exactitude globale : {_acc(m.options_only)} sur {m.options_only.total} appels. "
            f"Le hasard donne {_pct(CHANCE_SINGLE)} pour une question à réponse unique "
            "à quatre options.",
            "",
            "### Par type",
            "",
            *_table(header, _rows(m.by_type)),
            "### Par difficulté",
            "",
            *_table(header, _rows(m.by_difficulty)),
            "### Réponse unique : la bonne réponse est-elle l'option la plus longue ?",
            "",
            "Égalités comprises dans « longest ».",
            "",
            *_table(header, _rows(m.single_longest)),
        ]
    if "single_passage" in report.conditions:
        lines += [
            "## Un seul passage",
            "",
            f"- Questions difficiles citant au moins deux passages : {m.single_passage_questions}",
            f"- Dont tous les appels ont été jugés : {m.single_passage_fully_judged}",
            f"- Résolues avec au moins un passage seul : {m.single_passage_solved}",
            f"- Exactitude par appel : {_acc(m.single_passage_calls)} "
            f"({m.single_passage_calls.correct} / {m.single_passage_calls.total})",
            "",
        ]
    if "cited_passages" in report.conditions:
        lines += [
            "## Tous les passages cités ensemble (nécessité)",
            "",
            "Questions difficiles citant au moins deux passages, avec tous leurs passages cités. "
            "Une question difficile combine des faits de passages distincts : avec un seul de "
            "ses passages, le modèle devrait échouer plus souvent qu'avec tous.",
            "",
            f"- Exactitude avec tous les passages : {_acc(m.cited_passages)} "
            f"({m.cited_passages.correct} / {m.cited_passages.total})",
            f"- Exactitude avec un seul passage, par appel : {_acc(m.single_passage_calls)} "
            f"({m.single_passage_calls.correct} / {m.single_passage_calls.total})",
            f"- Résolues avec tous les passages et jugées avec chacun seul : {m.necessity_judged}",
            f"- Dont aucun passage seul ne suffit (chacun nécessaire) : {m.necessity_each_needed}",
            "",
        ]
    if "retrieved_passage" in report.conditions:
        lines += [
            "## Lecteur pressé : le passage le plus proche de l'énoncé",
            "",
            "Le modèle reçoit l'énoncé, les options et le seul passage du document le plus "
            "proche de l'énoncé (embeddings). Il devrait réussir moins souvent d'un niveau au "
            "suivant : facile, moyen, difficile.",
            "",
            f"Exactitude globale : {_acc(m.retrieved_passage)} sur {m.retrieved_passage.total} "
            "appels.",
            "",
            "### Par difficulté",
            "",
            *_table(header, _rows(m.retrieved_passage_by_difficulty)),
        ]
    if "cited_sentence" in report.conditions:
        lines += [
            "## Phrase citée seule",
            "",
            "Le modèle reçoit l'énoncé, les options et les seules citations de la question. "
            "Une question facile devrait se résoudre ainsi : un échec signale une citation qui "
            "ne porte pas la réponse, ou une question ambiguë.",
            "",
            f"Exactitude globale : {_acc(m.cited_sentence)} sur {m.cited_sentence.total} appels.",
            "",
            "### Par difficulté",
            "",
            *_table(header, _rows(m.cited_sentence_by_difficulty)),
        ]
    return "\n".join(lines)

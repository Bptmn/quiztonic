"""Run report: per-document results, aggregation and Markdown rendering (DESIGN C-25)."""

import hashlib
from collections import Counter
from collections.abc import Sequence
from datetime import date
from typing import Any

import numpy as np
from pydantic import BaseModel

from evals.anchoring import ANCHORED, question_anchoring
from evals.judge import CRITERIA
from quiztonic.domain.document import Document, OcrTranscripts
from quiztonic.generation.checks import MEDIUM_COPIED_RUN_MAX, copied_run
from quiztonic.llm.cache import CacheStats

JUDGE_NOTE = (
    "Juge non calibré : cette configuration du juge n'a pas été mesurée contre la référence "
    "d'annotation, ses taux sont indicatifs et ne constituent pas un critère de sortie."
)
CALIBRATED_JUDGE_NOTE = (
    "Juge calibré pour la clé exacte et la fidélité des citations seulement "
    "(evals/results/bench-v1/JUDGE_CALIBRATION.md) : les distracteurs plausibles, la justesse de "
    "difficulté et l'autonomie de l'énoncé restent indicatifs et ne sont pas un critère de sortie."
)
# The judge configuration measured against the bench-v1 reference on 2026-12-04 (model,
# reasoning setting, judge.md version): PRD N-3 is met for key_exact and faithfulness only.
CALIBRATED_JUDGE = ("google/gemini-4-hydrogen", None, "03b91c2fe417")
JUDGE_SKIPPED_NOTE = (
    "Juge non exécuté : il est désactivé par défaut (DESIGN C-30) et `--judge` l'active. Ce "
    "rapport ne mesure ni la clé exacte ni la fidélité des citations selon le juge."
)


def judge_is_calibrated(
    models: dict[str, str],
    reasoning: dict[str, str | None],
    prompt_versions: dict[str, str],
) -> bool:
    """Whether the run's judge is the calibrated configuration (``CALIBRATED_JUDGE``)."""
    configured = (models.get("judge"), reasoning.get("judge"), prompt_versions.get("judge"))
    return configured == CALIBRATED_JUDGE


DIFFICULTIES = ("easy", "medium", "hard")


class AttemptRow(BaseModel):
    """One rejected attempt of a slot; ``candidate`` is ``None`` when the model call failed."""

    attempt: int
    candidate: dict[str, Any] | None
    failures: list[dict[str, str]]


class SlotRecord(BaseModel):
    id: str
    zone_id: int
    difficulty: str
    type: str
    replacement_of: str | None
    status: str
    attempts: int
    history: list[AttemptRow]


class OcrRecord(BaseModel):
    """The raw OCR transcripts of a run's PDF pages, by page number (``OcrTranscripts``)."""

    texts: dict[int, str] = {}
    empty: list[int] = []
    failed: list[int] = []

    def transcripts(self) -> OcrTranscripts:
        return OcrTranscripts(
            texts=dict(self.texts), empty=frozenset(self.empty), failed=frozenset(self.failed)
        )


class DocumentReading(BaseModel):
    """How a run read a document, so that a replay reads the same text (``evals.replay``).

    The text itself is not stored: the file is in the benchmark, and only the pages OCR read
    depend on a model. ``text_sha256`` fingerprints the text the questions were made from.
    """

    text_sha256: str
    ocr: OcrRecord | None = None  # set when OCR read pages of the PDF

    @classmethod
    def of(cls, document: Document, ocr: OcrTranscripts | None) -> DocumentReading:
        record = None
        if ocr is not None:
            record = OcrRecord(
                texts=dict(sorted(ocr.texts.items())),
                empty=sorted(ocr.empty),
                failed=sorted(ocr.failed),
            )
        return cls(text_sha256=text_sha256(document.text), ocr=record)


def text_sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


class DocumentReport(BaseModel):
    id: str
    language: str
    format: str
    requested: int
    delivered: int = 0
    error: str | None = None
    partial_reason: str | None = None
    attempts: int = 0
    regenerations: int = 0
    replacements: int = 0
    first_pass_rejections: int = 0
    rejections: dict[str, int] = {}
    cost_by_task: dict[str, float] = {}
    latency_s: float = 0.0
    metrics: dict[str, float] = {}
    judge: dict[str, float] = {}
    judged: int = 0
    judge_errors: int = 0
    judge_cost_usd: float = 0.0
    slots: list[SlotRecord] = []
    questions: list[dict[str, Any]] = []
    usage_by_task: dict[str, dict[str, float]] = {}
    cache: CacheStats | None = None  # calls replayed from the response cache (DESIGN C-30)
    reading: DocumentReading | None = None  # None: failed, or run before readings were kept
    # Per delivered question, in order: distinct passages behind its correct options, overlapping
    # neighbours counted once (``checks.answer_passage_count``). Empty before DESIGN C-new.
    answer_passages: list[int] = []


class Totals(BaseModel):
    requested: int
    delivered: int
    delivery_rate: float
    attempts: int
    regenerations: int
    replacements: int
    first_pass_rejections: int
    rejections: dict[str, int]
    cost_by_task: dict[str, float]
    first_pass_by_difficulty: dict[str, dict[str, int]] = {}
    rejections_by_difficulty: dict[str, dict[str, int]] = {}
    # Delivered questions whose correct options' words are in a cited quote (evals.anchoring)
    anchoring_by_difficulty: dict[str, dict[str, int]] = {}
    # Free level features of delivered questions (``level_features_by_difficulty``)
    level_features_by_difficulty: dict[str, dict[str, int]] = {}
    cost_per_delivered_usd: float | None = None
    tokens_by_task: dict[str, dict[str, float]] = {}


class SuiteReport(BaseModel):
    suite: str
    date: str
    config_hash: str
    judge_calibrated: bool
    judge_note: str
    judge_skipped: bool
    models: dict[str, str]
    reasoning: dict[str, str | None] = {}
    prompt_versions: dict[str, str]
    documents: list[DocumentReport]
    totals: Totals
    averages: dict[str, float]
    judge_averages: dict[str, float]
    latency_p50_s: float
    latency_p95_s: float
    generation_cost_usd: float
    judge_cost_usd: float
    total_cost_usd: float
    cache: CacheStats | None = None

    @property
    def spent_usd(self) -> float:
        """Money actually spent: the product cost minus what the response cache replayed."""
        replayed = self.cache.replayed_usd if self.cache is not None else 0.0
        return self.total_cost_usd - replayed


def _mean(values: Sequence[float]) -> float:
    return float(np.mean(values)) if values else 0.0


def _first_attempt_failed(slot: SlotRecord) -> bool:
    """Same rule as ``assemble._first_attempt_failed``."""
    return slot.attempts > 1 or (slot.attempts == 1 and slot.status == "failed")


def _difficulty_order(difficulty: str) -> tuple[int, str]:
    known = DIFFICULTIES.index(difficulty) if difficulty in DIFFICULTIES else len(DIFFICULTIES)
    return known, difficulty


def _by_difficulty(documents: Sequence[DocumentReport]) -> tuple[dict[str, dict[str, int]], ...]:
    """First-pass counts (initial slots only) and rejection codes, both keyed by difficulty."""
    first_pass: dict[str, Counter[str]] = {}
    rejections: dict[str, Counter[str]] = {}
    for slot in (s for d in documents for s in d.slots):
        if slot.replacement_of is None:
            counts = first_pass.setdefault(slot.difficulty, Counter())
            counts["slots"] += 1
            counts["rejected"] += _first_attempt_failed(slot)
        for row in slot.history:
            rejections.setdefault(slot.difficulty, Counter()).update(
                f["code"] for f in row.failures
            )
    return (
        {
            k: {"slots": first_pass[k]["slots"], "rejected": first_pass[k]["rejected"]}
            for k in sorted(first_pass, key=_difficulty_order)
        },
        {k: dict(sorted(rejections[k].items())) for k in sorted(rejections, key=_difficulty_order)},
    )


def anchoring_by_difficulty(documents: Sequence[DocumentReport]) -> dict[str, dict[str, int]]:
    """Delivered questions and those anchored (score >= ``ANCHORED``), keyed by difficulty."""
    counts: dict[str, Counter[str]] = {}
    for question in (q for d in documents for q in d.questions):
        if not question.get("options") or not question.get("correct_indices"):
            continue
        score = question_anchoring(
            question["options"],
            question["correct_indices"],
            [(c["quote"], c.get("supports_options", [])) for c in question.get("citations", [])],
        )
        found = counts.setdefault(question.get("difficulty", "?"), Counter())
        found["questions"] += 1
        found["anchored"] += score >= ANCHORED
        found["fully_anchored"] += score == 1.0
    return {
        k: {name: counts[k][name] for name in ("questions", "anchored", "fully_anchored")}
        for k in sorted(counts, key=_difficulty_order)
    }


def reworded(question: dict[str, Any]) -> bool:
    """The stem and every correct option copy at most ``MEDIUM_COPIED_RUN_MAX`` consecutive words
    of the question's quotes (medium feature (a), DESIGN C-new)."""
    quotes = [c["quote"] for c in question.get("citations", [])]
    options = question["options"]
    texts = [question.get("stem", ""), *(options[i] for i in question["correct_indices"])]
    return all(copied_run(text, quotes) <= MEDIUM_COPIED_RUN_MAX for text in texts)


def level_features_by_difficulty(
    documents: Sequence[DocumentReport],
) -> dict[str, dict[str, int]]:
    """Free level features of delivered questions, keyed by difficulty (DESIGN C-new).

    ``reworded`` (medium feature (a)) for every question; ``one_passage`` and ``two_passages``
    (the distinct passages behind the correct options) for the questions of runs that recorded
    them, counted in ``passages_known``.
    """
    counts: dict[str, Counter[str]] = {}
    for document in documents:
        known = len(document.answer_passages) == len(document.questions)
        for n, question in enumerate(document.questions):
            if not question.get("options") or not question.get("correct_indices"):
                continue
            found = counts.setdefault(question.get("difficulty", "?"), Counter())
            found["questions"] += 1
            found["reworded"] += reworded(question)
            if known:
                found["passages_known"] += 1
                found["one_passage"] += document.answer_passages[n] <= 1
                found["two_passages"] += document.answer_passages[n] >= 2
    names = ("questions", "reworded", "passages_known", "one_passage", "two_passages")
    return {
        k: {name: counts[k][name] for name in names} for k in sorted(counts, key=_difficulty_order)
    }


def build_report(
    *,
    suite: str,
    day: date,
    config_hash: str,
    models: dict[str, str],
    prompt_versions: dict[str, str],
    documents: list[DocumentReport],
    judge_skipped: bool = False,
    reasoning: dict[str, str | None] | None = None,
) -> SuiteReport:
    requested = sum(d.requested for d in documents)
    delivered = sum(d.delivered for d in documents)
    rejections: Counter[str] = Counter()
    cost_by_task: Counter[str] = Counter()
    tokens_by_task: dict[str, Counter[str]] = {}
    for d in documents:
        rejections.update(d.rejections)
        cost_by_task.update(d.cost_by_task)
        for task, usage in d.usage_by_task.items():
            tokens_by_task.setdefault(task, Counter()).update(usage)
    first_pass_by_difficulty, rejections_by_difficulty = _by_difficulty(documents)
    keys = sorted({key for d in documents for key in d.metrics})
    averages = {k: _mean([d.metrics[k] for d in documents if k in d.metrics]) for k in keys}
    judged = sum(d.judged for d in documents)
    judge_averages = (
        {
            c: sum(d.judge[c] * d.judged for d in documents if c in d.judge) / judged
            for c in CRITERIA
        }
        if judged
        else {}
    )
    latencies = [d.latency_s for d in documents]
    generation_cost = sum(cost_by_task.values())
    judge_cost = sum(d.judge_cost_usd for d in documents)
    calibrated = judge_is_calibrated(models, reasoning or {}, prompt_versions)
    cached = [d.cache for d in documents if d.cache is not None]
    return SuiteReport(
        suite=suite,
        date=day.isoformat(),
        config_hash=config_hash,
        judge_calibrated=calibrated,
        judge_note=CALIBRATED_JUDGE_NOTE if calibrated else JUDGE_NOTE,
        judge_skipped=judge_skipped,
        models=models,
        reasoning=reasoning or {},
        prompt_versions=prompt_versions,
        documents=documents,
        totals=Totals(
            requested=requested,
            delivered=delivered,
            delivery_rate=delivered / requested if requested else 0.0,
            attempts=sum(d.attempts for d in documents),
            regenerations=sum(d.regenerations for d in documents),
            replacements=sum(d.replacements for d in documents),
            first_pass_rejections=sum(d.first_pass_rejections for d in documents),
            rejections=dict(sorted(rejections.items())),
            cost_by_task=dict(sorted(cost_by_task.items())),
            first_pass_by_difficulty=first_pass_by_difficulty,
            rejections_by_difficulty=rejections_by_difficulty,
            anchoring_by_difficulty=anchoring_by_difficulty(documents),
            level_features_by_difficulty=level_features_by_difficulty(documents),
            cost_per_delivered_usd=generation_cost / delivered if delivered else None,
            tokens_by_task={
                t: dict(sorted(tokens_by_task[t].items())) for t in sorted(tokens_by_task)
            },
        ),
        averages=averages,
        judge_averages=judge_averages,
        latency_p50_s=float(np.percentile(latencies, 50)) if latencies else 0.0,
        latency_p95_s=float(np.percentile(latencies, 95)) if latencies else 0.0,
        generation_cost_usd=generation_cost,
        judge_cost_usd=judge_cost,
        total_cost_usd=generation_cost + judge_cost,
        cache=sum(cached, start=CacheStats()) if cached else None,
    )


def _pct(value: float) -> str:
    return f"{value * 100:.1f} %"


def _table(header: list[str], rows: list[list[str]]) -> list[str]:
    lines = ["| " + " | ".join(header) + " |", "|" + "|".join(["---"] * len(header)) + "|"]
    lines.extend("| " + " | ".join(row) + " |" for row in rows)
    return [*lines, ""]


def _single_answer_position_section(documents: Sequence[DocumentReport]) -> list[str]:
    """Position and length of the correct answer in single-answer questions."""
    single = [
        (q["options"], q["correct_indices"][0])
        for d in documents
        for q in d.questions
        if q.get("type") == "single" and q.get("correct_indices")
    ]
    lines = ["## Position de la bonne réponse (réponse unique)", ""]
    if not single:
        return [*lines, "Aucune question à réponse unique.", ""]
    positions = Counter(correct for _, correct in single)
    lines += _table(
        ["Position", "Questions", "Part"],
        [
            [chr(ord("A") + i), str(positions[i]), _pct(positions[i] / len(single))]
            for i in range(max(4, max(positions) + 1))
        ],
    )
    longest = sum(
        len(options[correct]) == max(len(o) for o in options) for options, correct in single
    )
    lines += [
        f"Bonne réponse la plus longue : {longest} / {len(single)} "
        f"({_pct(longest / len(single))}), égalités comprises.",
        "",
    ]
    return lines


def _cache_rows(report: SuiteReport) -> list[list[str]]:
    """Real spend and hit rate of the response cache, or a row saying it was off."""
    cache = report.cache
    if cache is None:
        return [["Cache des réponses", "non utilisé : chaque appel a été payé"]]
    rate = cache.hit_rate
    return [
        ["Dépense réelle de ce run", f"{report.spent_usd:.4f} $"],
        [
            "Appels de modèle rejoués depuis le cache",
            f"{cache.hits} / {cache.calls}" + (f" ({_pct(rate)})" if rate is not None else ""),
        ],
    ]


def to_markdown(report: SuiteReport) -> str:
    totals = report.totals
    avg = report.averages
    cache = report.cache
    lines = [
        f"# Évaluation QuizTonic, suite `{report.suite}`",
        "",
        f"> **{JUDGE_SKIPPED_NOTE if report.judge_skipped else report.judge_note}**",
        "",
        f"- Date : {report.date}",
        f"- Configuration : `{report.config_hash}`",
        "- Modèles : " + ", ".join(f"{k} = `{v}`" for k, v in sorted(report.models.items())),
        *(
            [
                "- Raisonnement : "
                + ", ".join(f"{k} = {v or 'défaut du modèle'}" for k, v in report.reasoning.items())
            ]
            if report.reasoning
            else []
        ),
        "- Prompts : "
        + ", ".join(f"{k} = `{v}`" for k, v in sorted(report.prompt_versions.items())),
        "- Juge : non exécuté (désactivé par défaut, `--judge` pour l'activer)"
        if report.judge_skipped
        else "- Juge calibré : "
        + ("clé exacte et fidélité seulement" if report.judge_calibrated else "non"),
        "",
        "## Synthèse",
        "",
    ]
    lines += _table(
        ["Indicateur", "Valeur"],
        [
            ["Questions livrées / demandées", f"{totals.delivered} / {totals.requested}"],
            ["Taux de livraison (global)", _pct(totals.delivery_rate)],
            ["Citations valides (moyenne)", _pct(avg.get("citations_valid", 0.0))],
            ["Couverture (moyenne)", _pct(avg.get("coverage", 0.0))],
            [
                "Taux de rejet en première passe (moyenne)",
                _pct(avg.get("first_pass_rejection_rate", 0.0)),
            ],
            [
                "Tentatives / régénérations / remplacements",
                f"{totals.attempts} / {totals.regenerations} / {totals.replacements}",
            ],
            [
                "Latence p50 / p95",
                f"{report.latency_p50_s:.1f} s / {report.latency_p95_s:.1f} s"
                + (" (appels rejoués à leur durée enregistrée)" if cache and cache.hits else ""),
            ],
            [
                "Coût par question livrée",
                "-"
                if totals.cost_per_delivered_usd is None
                else f"{totals.cost_per_delivered_usd:.4f} $",
            ],
            [
                "Coût génération / juge / total"
                + (" (comme sans cache)" if cache is not None else ""),
                f"{report.generation_cost_usd:.4f} $ / {report.judge_cost_usd:.4f} $ / "
                f"{report.total_cost_usd:.4f} $",
            ],
            *_cache_rows(report),
        ],
    )
    if cache is not None and (cache.hits or cache.embedding_hits):
        lines += [
            "Cache des réponses (DESIGN C-30) : un appel rejoué reprend le coût, les tokens et "
            "la durée de l'appel enregistré. Les coûts et latences ci-dessus sont donc ceux du "
            "produit sans cache ; seule la dépense réelle baisse.",
            "",
        ]

    lines += ["## Par document", ""]
    rows = []
    for d in report.documents:
        m = d.metrics
        rows.append(
            [
                d.id,
                d.language,
                f"{d.delivered} / {d.requested}",
                str(d.attempts),
                str(d.first_pass_rejections),
                _pct(m["citations_valid"]) if "citations_valid" in m else "-",
                _pct(m["coverage"]) if "coverage" in m else "-",
                f"{sum(d.cost_by_task.values()):.4f} $",
                f"{d.latency_s:.1f} s",
                d.partial_reason or "-",
                d.error or "-",
            ]
        )
    lines += _table(
        [
            "Document",
            "Langue",
            "Livrées",
            "Tentatives",
            "Rejets 1re passe",
            "Citations valides",
            "Couverture",
            "Coût",
            "Latence",
            "Partiel",
            "Erreur",
        ],
        rows,
    )

    lines += ["## Rejets par raison", ""]
    reasons = sorted(totals.rejections, key=lambda r: (-totals.rejections[r], r))
    if reasons:
        lines += _table(
            ["Raison", "Total", *[d.id for d in report.documents]],
            [
                [
                    r,
                    str(totals.rejections[r]),
                    *[str(d.rejections.get(r, 0)) for d in report.documents],
                ]
                for r in reasons
            ],
        )
    else:
        lines += ["Aucun rejet.", ""]

    lines += ["## Rejet au premier passage par difficulté", ""]
    if totals.first_pass_by_difficulty:
        lines += _table(
            ["Difficulté", "Slots initiaux", "Rejetés", "Taux"],
            [
                [d, str(c["slots"]), str(c["rejected"]), _pct(c["rejected"] / c["slots"])]
                for d, c in totals.first_pass_by_difficulty.items()
            ],
        )
    else:
        lines += ["Aucun slot enregistré.", ""]

    lines += ["## Rejets par motif et par difficulté", ""]
    by_difficulty = totals.rejections_by_difficulty
    codes = sorted({code for counts in by_difficulty.values() for code in counts})
    if codes:
        lines += _table(
            ["Motif", *by_difficulty, "Total"],
            [
                [
                    code,
                    *[str(counts.get(code, 0)) for counts in by_difficulty.values()],
                    str(sum(counts.get(code, 0) for counts in by_difficulty.values())),
                ]
                for code in codes
            ],
        )
    else:
        lines += ["Aucun rejet.", ""]

    lines += ["## Ancrage des bonnes réponses par difficulté", ""]
    if totals.anchoring_by_difficulty:
        lines += [
            "Une question est ancrée quand au moins la moitié des mots porteurs de sa bonne "
            "réponse figurent dans une de ses citations ; entièrement ancrée quand tous y "
            "figurent. Une question facile devrait l'être : elle reprend une phrase citée. Une "
            "question moyenne reformule, et l'est moins (QUALITY_PHASE §2.3).",
            "",
        ]
        lines += _table(
            ["Difficulté", "Questions", "Ancrées", "Entièrement ancrées"],
            [
                [
                    d,
                    str(c["questions"]),
                    f"{c['anchored']} ({_pct(c['anchored'] / c['questions'])})",
                    f"{c['fully_anchored']} ({_pct(c['fully_anchored'] / c['questions'])})",
                ]
                for d, c in totals.anchoring_by_difficulty.items()
            ],
        )
    else:
        lines += ["Aucune question livrée.", ""]

    lines += _level_features_section(totals)
    lines += _single_answer_position_section(report.documents)

    lines += [
        "## Juge (calibré : clé exacte, fidélité)"
        if report.judge_calibrated
        else "## Juge (non calibré)",
        "",
    ]
    if report.judge_skipped:
        lines += [
            "Juge non exécuté : désactivé par défaut (DESIGN C-30), `--judge` pour l'activer.",
            "",
        ]
    elif report.judge_averages:
        lines += _table(
            ["Critère", "Global", *[d.id for d in report.documents]],
            [
                [
                    c,
                    _pct(report.judge_averages[c]),
                    *[_pct(d.judge[c]) if c in d.judge else "-" for d in report.documents],
                ]
                for c in CRITERIA
            ],
        )
        lines += [
            "Questions jugées / erreurs du juge : "
            f"{sum(d.judged for d in report.documents)} / "
            f"{sum(d.judge_errors for d in report.documents)}",
            "",
        ]
    else:
        lines += ["Aucune question jugée.", ""]

    lines += ["## Coût par tâche (génération)", ""]
    lines += _table(
        ["Tâche", "Coût"],
        [[t, f"{c:.4f} $"] for t, c in totals.cost_by_task.items()],
    )

    lines += ["## Tokens par tâche", ""]
    lines += _table(
        ["Tâche", "Entrée", "Sortie", "Appels", "Coût"],
        [
            [
                task,
                f"{u.get('input_tokens', 0):.0f}",
                f"{u.get('output_tokens', 0):.0f}",
                f"{u.get('calls', 0):.0f}",
                f"{u.get('cost_usd', 0.0):.4f} $",
            ]
            for task, u in totals.tokens_by_task.items()
        ],
    )
    return "\n".join(lines)


def _level_features_section(totals: Totals) -> list[str]:
    lines = ["## Indicateurs de niveau (gratuits)", ""]
    if not totals.level_features_by_difficulty:
        return [*lines, "Aucune question livrée.", ""]
    lines += [
        "Une question moyenne s'établit avec un passage (son voisin qui le chevauche compte "
        "avec lui) ; une difficile en combine au moins deux distincts. « Reformulée » : "
        f"l'énoncé et la bonne réponse ne copient pas plus de {MEDIUM_COPIED_RUN_MAX} mots qui "
        "se suivent dans les citations, noms et nombres à part (l'une des quatre voies d'une "
        "question moyenne). Les passages ne sont comptés que pour les runs qui les "
        "enregistrent (docs/research/DIFFICULTY_LEVELS.md).",
        "",
    ]

    def share(count: int, total: int) -> str:
        return f"{count} ({_pct(count / total)})" if total else "n/d"

    return lines + _table(
        ["Difficulté", "Questions", "Un passage", "Deux passages distincts ou plus", "Reformulées"],
        [
            [
                d,
                str(c["questions"]),
                share(c["one_passage"], c["passages_known"]),
                share(c["two_passages"], c["passages_known"]),
                share(c["reworded"], c["questions"]),
            ]
            for d, c in totals.level_features_by_difficulty.items()
        ],
    )

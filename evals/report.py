"""Suite report: per-document results, aggregation, JSON and Markdown rendering."""

import json
from collections import Counter
from collections.abc import Sequence
from datetime import date
from typing import Any

import numpy as np
from pydantic import BaseModel

from evals.judge import CRITERIA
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


def _base_stem(date_: str, config_hash: str, judge_skipped: bool) -> str:
    return f"{date_}_{config_hash}{'_nojudge' if judge_skipped else ''}"


def report_stem(report: SuiteReport, run: int | None = None) -> str:
    """``<date>_<config hash>``, with ``_nojudge`` when the judge was skipped.

    A tuning run without judge never overwrites the judged report of the same configuration.
    ``run`` (1-based, for repeated runs) appends ``_r{run}``.
    """
    stem = _base_stem(report.date, report.config_hash, report.judge_skipped)
    return stem if run is None else f"{stem}_r{run}"


def to_json(report: SuiteReport) -> str:
    return (
        json.dumps(report.model_dump(mode="json"), sort_keys=True, indent=2, ensure_ascii=False)
        + "\n"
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


class MetricSpread(BaseModel):
    mean: float
    min: float
    max: float


class RepeatSummary(BaseModel):
    suite: str
    date: str
    config_hash: str
    judge_skipped: bool
    runs: int
    report_stems: list[str]
    metrics: dict[str, MetricSpread]


def _run_metrics(report: SuiteReport) -> dict[str, float]:
    """The comparable metrics of one run; a metric the run cannot compute is left out."""
    totals = report.totals
    metrics = {
        "delivery_rate": totals.delivery_rate,
        "generation_cost_usd": report.generation_cost_usd,
        "latency_p50_s": report.latency_p50_s,
        "latency_p95_s": report.latency_p95_s,
    }
    if "first_pass_rejection_rate" in report.averages:
        metrics["first_pass_rejection_rate"] = report.averages["first_pass_rejection_rate"]
    if totals.requested:
        metrics["first_pass_rejection_rate_global"] = (
            totals.first_pass_rejections / totals.requested
        )
    if totals.cost_per_delivered_usd is not None:
        metrics["cost_per_delivered_usd"] = totals.cost_per_delivered_usd
    if totals.delivered:
        metrics["attempts_per_delivered"] = totals.attempts / totals.delivered
    metrics.update(report.judge_averages)
    return metrics


def summarize_runs(reports: Sequence[SuiteReport]) -> RepeatSummary:
    """Mean, min and max of the key metrics over repeated runs of the same configuration."""
    first = reports[0]
    per_run = [_run_metrics(r) for r in reports]
    keys = sorted({key for metrics in per_run for key in metrics})
    spreads = {}
    for key in keys:
        values = [metrics[key] for metrics in per_run if key in metrics]
        spreads[key] = MetricSpread(mean=_mean(values), min=min(values), max=max(values))
    return RepeatSummary(
        suite=first.suite,
        date=first.date,
        config_hash=first.config_hash,
        judge_skipped=first.judge_skipped,
        runs=len(reports),
        report_stems=[report_stem(r, k) for k, r in enumerate(reports, start=1)],
        metrics=spreads,
    )


def summary_stem(summary: RepeatSummary) -> str:
    return f"{_base_stem(summary.date, summary.config_hash, summary.judge_skipped)}_x{summary.runs}"


def summary_to_json(summary: RepeatSummary) -> str:
    return (
        json.dumps(summary.model_dump(mode="json"), sort_keys=True, indent=2, ensure_ascii=False)
        + "\n"
    )


def summary_to_markdown(summary: RepeatSummary) -> str:
    lines = [
        f"# Évaluation QuizTonic, suite `{summary.suite}`, synthèse de {summary.runs} répétitions",
        "",
        f"- Date : {summary.date}",
        f"- Configuration : `{summary.config_hash}`",
        "- Rapports : " + ", ".join(f"`{s}`" for s in summary.report_stems),
        "",
        "## Métriques",
        "",
    ]
    lines += _table(
        ["Métrique", "Moyenne", "Min", "Max"],
        [
            [name, f"{m.mean:.4f}", f"{m.min:.4f}", f"{m.max:.4f}"]
            for name, m in summary.metrics.items()
        ],
    )
    return "\n".join(lines)

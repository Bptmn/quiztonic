"""Suite report: per-document results, aggregation, JSON and Markdown rendering."""

import json
from collections import Counter
from collections.abc import Sequence
from datetime import date

import numpy as np
from pydantic import BaseModel

from evals.judge import CRITERIA

JUDGE_NOTE = (
    "Juge non calibré : aucun jeu d'étiquettes humaines ne l'a encore validé, ses taux sont "
    "indicatifs et ne constituent pas un critère de sortie."
)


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


class SuiteReport(BaseModel):
    suite: str
    date: str
    config_hash: str
    judge_calibrated: bool
    judge_note: str
    judge_skipped: bool
    models: dict[str, str]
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


def _mean(values: Sequence[float]) -> float:
    return float(np.mean(values)) if values else 0.0


def build_report(
    *,
    suite: str,
    day: date,
    config_hash: str,
    models: dict[str, str],
    prompt_versions: dict[str, str],
    documents: list[DocumentReport],
    judge_skipped: bool = False,
) -> SuiteReport:
    requested = sum(d.requested for d in documents)
    delivered = sum(d.delivered for d in documents)
    rejections: Counter[str] = Counter()
    cost_by_task: Counter[str] = Counter()
    for d in documents:
        rejections.update(d.rejections)
        cost_by_task.update(d.cost_by_task)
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
    return SuiteReport(
        suite=suite,
        date=day.isoformat(),
        config_hash=config_hash,
        judge_calibrated=False,
        judge_note=JUDGE_NOTE,
        judge_skipped=judge_skipped,
        models=models,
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
        ),
        averages=averages,
        judge_averages=judge_averages,
        latency_p50_s=float(np.percentile(latencies, 50)) if latencies else 0.0,
        latency_p95_s=float(np.percentile(latencies, 95)) if latencies else 0.0,
        generation_cost_usd=generation_cost,
        judge_cost_usd=judge_cost,
        total_cost_usd=generation_cost + judge_cost,
    )


def report_stem(report: SuiteReport) -> str:
    """``<date>_<config hash>``, with ``_nojudge`` when the judge was skipped.

    A tuning run without judge never overwrites the judged report of the same configuration.
    """
    suffix = "_nojudge" if report.judge_skipped else ""
    return f"{report.date}_{report.config_hash}{suffix}"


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


def to_markdown(report: SuiteReport) -> str:
    totals = report.totals
    avg = report.averages
    lines = [
        f"# Évaluation QuizTonic, suite `{report.suite}`",
        "",
        f"> **{report.judge_note}**",
        "",
        f"- Date : {report.date}",
        f"- Configuration : `{report.config_hash}`",
        "- Modèles : " + ", ".join(f"{k} = `{v}`" for k, v in sorted(report.models.items())),
        "- Prompts : "
        + ", ".join(f"{k} = `{v}`" for k, v in sorted(report.prompt_versions.items())),
        f"- Juge calibré : {'oui' if report.judge_calibrated else 'non'}",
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
            ["Latence p50 / p95", f"{report.latency_p50_s:.1f} s / {report.latency_p95_s:.1f} s"],
            [
                "Coût génération / juge / total",
                f"{report.generation_cost_usd:.4f} $ / {report.judge_cost_usd:.4f} $ / "
                f"{report.total_cost_usd:.4f} $",
            ],
        ],
    )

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

    lines += ["## Juge (non calibré)", ""]
    if report.judge_skipped:
        lines += ["Juge non exécuté (--no-judge).", ""]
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
    return "\n".join(lines)

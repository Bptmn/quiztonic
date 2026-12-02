"""What to do with an option the verifier cannot determine: rules compared offline (DESIGN §9.3).

The verifier's per-option verdicts do not depend on how the code aggregates them, so a key rule is
measured by re-aggregating recorded verdicts, without calling any model:

- run reports keep the ``key_exact`` detail of every rejected attempt, from which the options the
  verifier judged correct and those it could not determine are recovered;
- replay reports keep the status of every option.

Rules (``key_passes``):

- ``strict``: the product rule. The options judged correct are exactly the key, and no option is
  ``not_determinable``.
- ``lenient``: the options judged correct are exactly the key; an undetermined distractor does
  not reject (an undetermined key option still does, since it is not judged correct).
- ``by_type``: ``lenient`` for ``single`` questions (the key is established, the other options
  are false by exclusion); ``strict`` for ``multiple`` questions.
- ``lenient_blind``: ``lenient``, plus, when an option is undetermined, a blind solver of another
  model family (``evals.blind``) must find no defensible option outside the key.
"""

import hashlib
import itertools
import json
import re
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Literal, get_args

from pydantic import BaseModel

from evals.replay import (
    VERIFIER_CODES,
    ReplayItem,
    ReplayReport,
    extract_replay_items,
    ingest_documents,
    plant_defects,
    read_reports,
)
from evals.report import AttemptRow, SlotRecord, SuiteReport, _pct, _table
from quiztonic.config import Settings
from quiztonic.domain.document import Document
from quiztonic.generation.schemas import CandidateQuestion

KeyRule = Literal["strict", "lenient", "by_type", "lenient_blind"]
KEY_RULES: tuple[KeyRule, ...] = get_args(KeyRule)
RULE_LABELS: dict[KeyRule, str] = {
    "strict": "actuelle (stricte)",
    "lenient": "(a) indéterminable accepté",
    "by_type": "(c) selon le type",
    "lenient_blind": "(b) (a) + solveur à l'aveugle",
}

_DISAGREES = re.compile(r"verifier disagrees on options \[([0-9, ]*)\]")
_UNDETERMINED = re.compile(r"not determinable: options \[([0-9, ]*)\]")


class MissingBlindVerdict(LookupError):
    """``lenient_blind`` needs a blind verdict that was not recorded for this candidate."""


class KeyVerdict(BaseModel):
    """What the verifier said about the options of one candidate, against its declared key."""

    expected: frozenset[int]
    judged_correct: frozenset[int]
    undetermined: frozenset[int]


def candidate_key(document_id: str, candidate: CandidateQuestion) -> str:
    """Stable fingerprint of a candidate in its document, to look up its blind verdict."""
    payload = document_id + "\n" + candidate.model_dump_json()
    return hashlib.sha256(payload.encode()).hexdigest()[:16]


def _indexes(match: re.Match[str] | None) -> frozenset[int]:
    if match is None:
        return frozenset()
    return frozenset(int(part) for part in match.group(1).split(",") if part.strip())


def verdict_from_detail(expected: Sequence[int], detail: str | None) -> KeyVerdict:
    """Recover the verdict from a ``key_exact`` detail (``None``: the key passed).

    ``aggregate`` writes ``verifier disagrees on options [...]`` (judged correct XOR key) and
    ``not determinable: options [...]``.
    """
    key = frozenset(expected)
    if detail is None:
        return KeyVerdict(expected=key, judged_correct=key, undetermined=frozenset())
    disagreeing = _indexes(_DISAGREES.search(detail))
    return KeyVerdict(
        expected=key,
        judged_correct=disagreeing ^ key,
        undetermined=_indexes(_UNDETERMINED.search(detail)),
    )


def verdict_from_statuses(expected: Sequence[int], statuses: Mapping[int, str]) -> KeyVerdict:
    return KeyVerdict(
        expected=frozenset(expected),
        judged_correct=frozenset(i for i, s in statuses.items() if s == "correct"),
        undetermined=frozenset(i for i, s in statuses.items() if s == "not_determinable"),
    )


def needs_blind(verdict: KeyVerdict) -> bool:
    """The candidate passes ``lenient`` only because undetermined options no longer reject."""
    return verdict.judged_correct == verdict.expected and bool(verdict.undetermined)


def key_passes(
    rule: KeyRule, question_type: str, verdict: KeyVerdict, blind_ok: bool | None = None
) -> bool:
    """Whether the key check passes under ``rule``; ``blind_ok`` is the blind solver's decision.

    Raises ``MissingBlindVerdict`` when ``lenient_blind`` needs a blind decision and has none.
    """
    exact = verdict.judged_correct == verdict.expected
    if rule == "strict":
        return exact and not verdict.undetermined
    if rule == "lenient":
        return exact
    if rule == "by_type":
        return exact and (question_type == "single" or not verdict.undetermined)
    if not exact:
        return False
    if not verdict.undetermined:
        return True
    if blind_ok is None:
        raise MissingBlindVerdict
    return blind_ok


# --- run reports ------------------------------------------------------------------------------


def attempt_verdict(row: AttemptRow) -> KeyVerdict | None:
    """Verdict of a rejected attempt, ``None`` when it failed for anything but its key.

    An attempt with any other failure (pre-check, another criterion, timeout, duplicate, invalid
    verifier output) fails under every rule.
    """
    if row.candidate is None:
        return None
    codes = {failure["code"] for failure in row.failures}
    if codes != {"key_exact"}:
        return None
    detail = next(f["detail"] for f in row.failures if f["code"] == "key_exact")
    return verdict_from_detail(row.candidate["correct_indices"], detail)


class RuleRun(BaseModel):
    """Recorded runs re-played under one rule, by truncating each slot's attempt history."""

    initial_slots: int = 0
    first_pass_rejections: int = 0
    attempts: int = 0
    delivered: int = 0
    blind_calls: int = 0
    missing_blind: int = 0  # lenient_blind decisions taken as rejections for want of a verdict
    # Deliveries whose accepted attempt the strict rule rejected: they carry an undetermined option.
    relaxed_deliveries: int = 0


def attempt_passes(
    rule: KeyRule,
    row: AttemptRow,
    document_id: str,
    blind: Mapping[str, bool],
    tally: RuleRun | None = None,
) -> bool:
    """Whether a recorded rejected attempt passes under ``rule``; counts solver calls in ``tally``.

    A ``lenient_blind`` attempt without a recorded blind verdict is taken as a rejection.
    """
    verdict = attempt_verdict(row)
    if verdict is None or row.candidate is None:
        return False
    blind_ok = None
    if rule == "lenient_blind" and needs_blind(verdict):
        candidate = CandidateQuestion.model_validate(row.candidate)
        blind_ok = blind.get(candidate_key(document_id, candidate))
        if tally is not None:
            tally.blind_calls += 1
            tally.missing_blind += blind_ok is None
        if blind_ok is None:
            return False
    return key_passes(rule, row.candidate["type"], verdict, blind_ok)


def _walk(
    rule: KeyRule, slot: SlotRecord, document_id: str, blind: Mapping[str, bool], tally: RuleRun
) -> tuple[int, bool]:
    """Attempts the slot makes under ``rule`` and whether it delivers.

    Rejected attempts are in ``history``; the last attempt of an accepted slot is not, and passes
    under every rule (no rule rejects what ``strict`` accepts).
    """
    rows = {row.attempt: row for row in slot.history}
    for number in range(1, slot.attempts + 1):
        row = rows.get(number)
        if row is None:
            if slot.status == "accepted" and number == slot.attempts:
                return number, True
            continue  # an unrecorded rejected attempt: it fails under every rule
        if attempt_passes(rule, row, document_id, blind, tally):
            tally.relaxed_deliveries += 1
            return number, True
    return slot.attempts, False


def simulate_document(
    rule: KeyRule, document_id: str, slots: Sequence[SlotRecord], blind: Mapping[str, bool]
) -> RuleRun:
    """Re-play one document's slots: a slot that delivers earlier saves its replacements."""
    tally = RuleRun()
    replacements: dict[str, list[SlotRecord]] = {}
    for slot in slots:
        if slot.replacement_of is not None:
            replacements.setdefault(slot.replacement_of, []).append(slot)

    def run(slot: SlotRecord) -> tuple[int, bool]:
        """The slot's own attempts and whether it, or a replacement of it, delivers."""
        attempts, delivered = _walk(rule, slot, document_id, blind, tally)
        tally.attempts += attempts
        if delivered:
            return attempts, True
        for child in replacements.get(slot.id, []):
            if run(child)[1]:
                return attempts, True
        return attempts, False

    for slot in slots:
        if slot.replacement_of is not None:
            continue
        tally.initial_slots += 1
        first_ok = bool(slot.attempts) and _first_passes(rule, slot, document_id, blind)
        _, delivered = run(slot)
        tally.first_pass_rejections += not first_ok
        tally.delivered += delivered
    return tally


def _first_passes(
    rule: KeyRule, slot: SlotRecord, document_id: str, blind: Mapping[str, bool]
) -> bool:
    """Whether the slot's first attempt passes under ``rule`` (no solver call counted)."""
    row = next((row for row in slot.history if row.attempt == 1), None)
    if row is None:
        return slot.status == "accepted"
    return attempt_passes(rule, row, document_id, blind)


class SuiteRules(BaseModel):
    """Runs of one suite re-played under every rule, with the measured cost per attempt."""

    suite: str
    sources: list[str]
    recorded_attempts: int
    recorded_delivered: int
    cost_per_attempt_usd: float  # generation + verification, averaged over recorded attempts
    fixed_cost_usd: float  # embeddings (index, evidence, duplicates)
    rules: dict[str, RuleRun]


def simulate_suite(
    suite: str,
    reports: Sequence[tuple[str, SuiteReport]],
    blind: Mapping[str, bool],
    rules: Sequence[KeyRule] = KEY_RULES,
) -> SuiteRules:
    attempts = sum(report.totals.attempts for _, report in reports)
    delivered = sum(report.totals.delivered for _, report in reports)
    variable = sum(
        report.totals.cost_by_task.get(task, 0.0)
        for _, report in reports
        for task in ("generation", "verification")
    )
    fixed = sum(report.totals.cost_by_task.get("embeddings", 0.0) for _, report in reports)
    by_rule: dict[str, RuleRun] = {}
    for rule in rules:
        total = RuleRun()
        for _, report in reports:
            for document in report.documents:
                one = simulate_document(rule, document.id, document.slots, blind)
                for field in RuleRun.model_fields:
                    setattr(total, field, getattr(total, field) + getattr(one, field))
        by_rule[rule] = total
    return SuiteRules(
        suite=suite,
        sources=[stem for stem, _ in reports],
        recorded_attempts=attempts,
        recorded_delivered=delivered,
        cost_per_attempt_usd=variable / attempts if attempts else 0.0,
        fixed_cost_usd=fixed,
        rules=by_rule,
    )


def cost_per_delivered(suite: SuiteRules, rule: str, blind_cost_usd: float) -> float | None:
    run = suite.rules[rule]
    if not run.delivered:
        return None
    total = (
        run.attempts * suite.cost_per_attempt_usd
        + suite.fixed_cost_usd
        + run.blind_calls * blind_cost_usd
    )
    return total / run.delivered


def blind_candidates_from_runs(
    reports: Sequence[tuple[str, SuiteReport]],
) -> list[tuple[str, str, str, CandidateQuestion, list[int]]]:
    """(source, document id, question type, candidate, undetermined options) needing the solver.

    Every recorded attempt whose only failure is undetermined options, in report order.
    """
    found = []
    for source, report in reports:
        for document in report.documents:
            for slot in document.slots:
                for row in slot.history:
                    verdict = attempt_verdict(row)
                    if verdict is None or row.candidate is None or not needs_blind(verdict):
                        continue
                    candidate = CandidateQuestion.model_validate(row.candidate)
                    found.append(
                        (
                            source,
                            document.id,
                            row.candidate["type"],
                            candidate,
                            sorted(verdict.undetermined),
                        )
                    )
    return found


# --- replay reports ---------------------------------------------------------------------------


def replay_sources(report: ReplayReport, results_dir: Path) -> list[Path]:
    """Run reports a replay read: ``<results>/<suite>/<stem>.json``, else ``<results>/<stem>``."""
    paths = []
    for stem in report.sources:
        scoped = results_dir / report.suite / f"{stem}.json"
        paths.append(scoped if scoped.is_file() else results_dir / f"{stem}.json")
    return paths


def replay_items(
    report: ReplayReport,
    results_dir: Path,
    settings: Settings,
    datasets_dir: Path,
    documents: dict[str, Document] | None = None,
) -> list[ReplayItem]:
    """Rebuild the items a replay judged, in its ``item_index`` order.

    The report keeps the planted kinds sorted, not in the order they were planted (which sets the
    interleaving): every order is tried, and the one whose stems match every outcome is kept.
    """
    _, reports = read_reports(replay_sources(report, results_dir))
    recorded = extract_replay_items(reports)
    kinds = list(report.defect_detection)
    if not kinds:
        candidates_lists = [recorded]
    else:
        docs = documents or ingest_documents(
            [item.document_id for item in recorded], report.suite, settings, datasets_dir
        )
        candidates_lists = [
            plant_defects(
                recorded,
                docs,
                list(order),  # type: ignore[arg-type]
                per_kind=report.per_kind or 50,
                seed=report.seed or 0,
            )
            for order in itertools.permutations(kinds)
        ]
    for items in candidates_lists:
        if all(
            o.item_index < len(items) and items[o.item_index].candidate.stem == o.stem
            for o in report.outcomes
        ):
            return items
    raise ValueError(f"cannot rebuild the items of the replay of {report.sources}")


class GroupRules(BaseModel):
    """Judged replay outcomes of one group and how many each rule accepts."""

    judged: int
    accepted: dict[str, int]


class ReplayRules(BaseModel):
    name: str
    suite: str
    evidence: str
    groups: dict[str, GroupRules]  # reference_accepted, reference_rejected, or a planted kind
    blind_calls: int  # outcomes that need the blind solver under lenient_blind
    missing_blind: int


def rules_on_replay(
    name: str,
    report: ReplayReport,
    items: Sequence[ReplayItem],
    blind: Mapping[str, bool],
    rules: Sequence[KeyRule] = KEY_RULES,
) -> ReplayRules:
    """Re-aggregate a replay's option verdicts; criteria other than the key are kept as judged."""
    groups: dict[str, GroupRules] = {}
    blind_calls = 0
    missing = 0
    for outcome in report.outcomes:
        if outcome.accepted is None or not outcome.option_verdicts:
            continue
        item = items[outcome.item_index]
        group = item.defect or (
            "reference_accepted" if item.reference_accepted else "reference_rejected"
        )
        row = groups.setdefault(group, GroupRules(judged=0, accepted=dict.fromkeys(rules, 0)))
        row.judged += 1
        statuses = {v.index: v.status for v in outcome.option_verdicts}
        verdict = verdict_from_statuses(item.candidate.correct_indices, statuses)
        others = set(outcome.codes) & (VERIFIER_CODES - {"key_exact"})
        key = candidate_key(item.document_id, item.candidate)
        if needs_blind(verdict) and not others:
            blind_calls += 1
            missing += key not in blind
        for rule in rules:
            if others:
                continue
            try:
                passed = key_passes(rule, item.type, verdict, blind.get(key))
            except MissingBlindVerdict:
                passed = False
            row.accepted[rule] += passed
    return ReplayRules(
        name=name,
        suite=report.suite,
        evidence=report.evidence,
        groups=dict(sorted(groups.items())),
        blind_calls=blind_calls,
        missing_blind=missing,
    )


# --- report -----------------------------------------------------------------------------------


class KeyRulesReport(BaseModel):
    date: str
    blind_model: str | None
    blind_cost_per_call_usd: float
    suites: list[SuiteRules]
    replays: list[ReplayRules]


def key_rules_stem(report: KeyRulesReport) -> str:
    names = [s.suite + ":" + ",".join(s.sources) for s in report.suites]
    names += [r.name for r in report.replays]
    digest = hashlib.sha256("\n".join(sorted(names)).encode()).hexdigest()[:8]
    return f"{report.date}_key_rules_{digest}"


def write_key_rules(report: KeyRulesReport, out_dir: Path) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = key_rules_stem(report)
    payload = json.dumps(
        report.model_dump(mode="json"), sort_keys=True, indent=2, ensure_ascii=False
    )
    (out_dir / f"{stem}.json").write_text(payload + "\n", encoding="utf-8")
    path = out_dir / f"{stem}.md"
    path.write_text(key_rules_to_markdown(report), encoding="utf-8")
    return path


def _ratio(part: int, whole: int) -> str:
    return "n/d" if not whole else f"{part} / {whole} ({_pct(part / whole)})"


def key_rules_to_markdown(report: KeyRulesReport) -> str:
    lines = [
        "# Règles de clé : options indéterminables (recalcul hors ligne)",
        "",
        f"- Date : {report.date}",
        f"- Solveur à l'aveugle : {f'`{report.blind_model}`' if report.blind_model else 'aucun'}"
        f" ({report.blind_cost_per_call_usd:.6f} $ par appel)",
        "",
        "Les verdicts du vérifieur ne dépendent pas de la règle d'agrégation : chaque règle "
        "est recalculée sur les verdicts enregistrés. Pour les runs, l'historique de chaque "
        "créneau est tronqué à la première tentative acceptée par la règle ; un créneau livré "
        "plus tôt économise ses remplacements.",
        "",
    ]
    for suite in report.suites:
        lines += [
            f"## Runs `{suite.suite}`",
            "",
            "- Sources : " + ", ".join(f"`{s}`" for s in suite.sources),
            f"- Coût mesuré par tentative (génération + vérification) : "
            f"{suite.cost_per_attempt_usd:.5f} $ ; embeddings : {suite.fixed_cost_usd:.4f} $",
            "",
            *_table(
                [
                    "Règle",
                    "Rejet au 1er passage",
                    "Tentatives",
                    "Livrées",
                    "dont avec une option indéterminable",
                    "Appels du solveur",
                    "Coût / question livrée",
                ],
                [
                    [
                        RULE_LABELS[rule],  # type: ignore[index]
                        _ratio(run.first_pass_rejections, run.initial_slots),
                        str(run.attempts),
                        str(run.delivered),
                        str(run.relaxed_deliveries),
                        str(run.blind_calls)
                        + (f" ({run.missing_blind} sans verdict)" if run.missing_blind else ""),
                        _cost(cost_per_delivered(suite, rule, report.blind_cost_per_call_usd)),
                    ]
                    for rule, run in suite.rules.items()
                ],
            ),
        ]
    if report.replays:
        lines += ["## Rejeux", ""]
    for replay in report.replays:
        rules = list(next(iter(replay.groups.values())).accepted) if replay.groups else []
        lines += [
            f"### `{replay.name}`",
            "",
            f"Suite `{replay.suite}`, preuves `{replay.evidence}`. Appels du solveur nécessaires : "
            f"{replay.blind_calls}"
            + (f" (dont {replay.missing_blind} sans verdict)" if replay.missing_blind else "")
            + ".",
            "",
            *_table(
                ["Groupe", "Jugés", *[RULE_LABELS[r] for r in rules]],  # type: ignore[index]
                [
                    [f"`{group}`", str(row.judged), *[str(row.accepted[r]) for r in rules]]
                    for group, row in replay.groups.items()
                ],
            ),
        ]
    return "\n".join(lines)


def _cost(value: float | None) -> str:
    return "n/d" if value is None else f"{value:.5f} $"


# --- orchestration (CLI) ----------------------------------------------------------------------


def group_runs(paths: Sequence[Path]) -> dict[str, list[tuple[str, SuiteReport]]]:
    """Run reports by suite, in the order given."""
    _, reports = read_reports(paths)
    grouped: dict[str, list[tuple[str, SuiteReport]]] = {}
    for stem, report in reports:
        grouped.setdefault(report.suite, []).append((stem, report))
    return grouped


def load_replays(
    paths: Sequence[Path], results_dir: Path, settings: Settings, datasets_dir: Path
) -> list[tuple[str, ReplayReport, list[ReplayItem]]]:
    """Replay reports with their rebuilt items; documents are ingested once per suite."""
    loaded = []
    documents: dict[str, dict[str, Document]] = {}
    for path in paths:
        report = ReplayReport.model_validate_json(path.read_text(encoding="utf-8"))
        docs = None
        if report.defect_detection:
            _, runs = read_reports(replay_sources(report, results_dir))
            docs = documents.setdefault(report.suite, {})
            missing = {item.document_id for item in extract_replay_items(runs)} - docs.keys()
            if missing:
                docs.update(ingest_documents(sorted(missing), report.suite, settings, datasets_dir))
        items = replay_items(report, results_dir, settings, datasets_dir, docs)
        loaded.append((path.stem, report, items))
    return loaded


def build_key_rules_report(
    runs: Mapping[str, Sequence[tuple[str, SuiteReport]]],
    replays: Sequence[tuple[str, ReplayReport, Sequence[ReplayItem]]],
    blind: Mapping[str, bool],
    *,
    blind_model: str | None,
    blind_cost_per_call_usd: float,
    day: str,
) -> KeyRulesReport:
    return KeyRulesReport(
        date=day,
        blind_model=blind_model,
        blind_cost_per_call_usd=blind_cost_per_call_usd,
        suites=[simulate_suite(suite, reports, blind) for suite, reports in runs.items()],
        replays=[rules_on_replay(name, report, items, blind) for name, report, items in replays],
    )

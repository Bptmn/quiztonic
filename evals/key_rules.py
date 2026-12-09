"""What to do with an option the verifier cannot determine: rules compared offline
(docs/verification.md#aggregation-in-code).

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

Escalation (the competing fix measured in RETRIEVAL.md, section 7) re-verifies with the whole
document a candidate whose top-3 verification left an option undetermined, and keeps that second
verdict. It is simulated by pairing a top-3 replay with a whole-document replay of the same
candidates; ``escalate_<rule>`` applies a rule above to the verdict escalation keeps, and
``full_strict`` is the whole document for every candidate.
"""

import hashlib
import itertools
import json
import re
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Literal, get_args

from pydantic import BaseModel

from evals.bench.subsets import check_one_subset, run_subsets
from evals.replay import (
    VERIFIER_CODES,
    ReplayItem,
    ReplayOutcome,
    ReplayReport,
    check_one_profile,
    extract_replay_items,
    plant_defects,
    read_reports,
    recorded_documents,
    run_profiles,
)
from evals.report import AttemptRow, SlotRecord, SuiteReport, md_table, pct
from quiztonic.config import Settings
from quiztonic.domain.document import Document
from quiztonic.generation.schemas import CandidateQuestion

KeyRule = Literal["strict", "lenient", "by_type", "lenient_blind"]
KEY_RULES: tuple[KeyRule, ...] = get_args(KeyRule)
EscalatedRule = Literal["full_strict", "escalate_strict", "escalate_lenient", "escalate_blind"]
Strategy = KeyRule | EscalatedRule
ESCALATED_RULES: tuple[EscalatedRule, ...] = get_args(EscalatedRule)
# The key rule each escalated strategy applies to the verdict it keeps.
BASE_RULE: dict[EscalatedRule, KeyRule] = {
    "full_strict": "strict",
    "escalate_strict": "strict",
    "escalate_lenient": "lenient",
    "escalate_blind": "lenient_blind",
}
# Escalation needs the whole-document verdict of every escalated attempt; ``full_strict`` would
# need it for accepted attempts too, which runs do not record, so it is measured on replays only.
RUN_ESCALATIONS: tuple[EscalatedRule, ...] = (
    "escalate_strict",
    "escalate_lenient",
    "escalate_blind",
)
RULE_LABELS: dict[str, str] = {
    "strict": "current (strict)",
    "lenient": "(a) undetermined accepted",
    "by_type": "(c) by type",
    "lenient_blind": "(b) (a) + blind solver",
    "full_strict": "whole document everywhere (strict)",
    "escalate_strict": "escalation (strict)",
    "escalate_lenient": "escalation + (a)",
    "escalate_blind": "escalation + (b)",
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


class Judged(BaseModel):
    """One recorded verification: option statuses and the other verifier criteria that failed."""

    statuses: dict[int, str]
    others: frozenset[str]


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


def judged_outcome(outcome: ReplayOutcome) -> Judged | None:
    """The verification a replay recorded, ``None`` when it gave no verdict."""
    if outcome.accepted is None or not outcome.option_verdicts:
        return None
    return Judged(
        statuses={v.index: v.status for v in outcome.option_verdicts},
        others=frozenset(set(outcome.codes) & (VERIFIER_CODES - {"key_exact"})),
    )


def judged_passes(
    rule: KeyRule,
    question_type: str,
    expected: Sequence[int],
    judged: Judged,
    blind_ok: bool | None,
    tally: RuleRun | None = None,
) -> tuple[bool, bool]:
    """Whether a recorded verification passes under ``rule``, and whether it leaves an option
    undetermined. A ``lenient_blind`` decision without a blind verdict is a rejection."""
    verdict = verdict_from_statuses(expected, judged.statuses)
    left = bool(verdict.undetermined)
    if judged.others:
        return False, left
    if rule == "lenient_blind" and needs_blind(verdict):
        if tally is not None:
            tally.blind_calls += 1
            tally.missing_blind += blind_ok is None
        if blind_ok is None:
            return False, left
    return key_passes(rule, question_type, verdict, blind_ok), left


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
    # Deliveries whose accepted attempt leaves an option undetermined.
    relaxed_deliveries: int = 0
    escalations: int = 0  # whole-document re-verifications (escalation strategies)
    missing_escalation: int = 0  # escalations without a recorded verdict: top-3 verdict kept


def _row_undetermined(row: AttemptRow) -> bool:
    """Whether the attempt's top-3 verdict left an option undetermined, whatever else failed."""
    detail = next((f["detail"] for f in row.failures if f["code"] == "key_exact"), None)
    if detail is None or row.candidate is None:
        return False
    return bool(verdict_from_detail(row.candidate["correct_indices"], detail).undetermined)


def attempt_outcome(
    rule: Strategy,
    row: AttemptRow,
    document_id: str,
    blind: Mapping[str, bool],
    tally: RuleRun | None = None,
    escalation: Mapping[str, Judged] | None = None,
) -> tuple[bool, bool]:
    """Whether a recorded rejected attempt passes under ``rule``, and whether the verdict it is
    judged on leaves an option undetermined; counts solver calls and escalations in ``tally``.

    An escalated attempt is judged on its whole-document verdict from ``escalation``; without
    one, its recorded top-3 verdict is kept. A ``lenient_blind`` decision without a blind verdict
    is taken as a rejection.
    """
    if rule in ESCALATED_RULES:
        base = BASE_RULE[rule]
        if row.candidate is not None and _row_undetermined(row):
            candidate = CandidateQuestion.model_validate(row.candidate)
            key = candidate_key(document_id, candidate)
            judged = (escalation or {}).get(key)
            if tally is not None:
                tally.escalations += 1
                tally.missing_escalation += judged is None
            if judged is not None:
                return judged_passes(
                    base,
                    row.candidate["type"],
                    row.candidate["correct_indices"],
                    judged,
                    blind.get(key),
                    tally,
                )
        rule = base
    verdict = attempt_verdict(row)
    if verdict is None or row.candidate is None:
        return False, False
    blind_ok = None
    if rule == "lenient_blind" and needs_blind(verdict):
        candidate = CandidateQuestion.model_validate(row.candidate)
        blind_ok = blind.get(candidate_key(document_id, candidate))
        if tally is not None:
            tally.blind_calls += 1
            tally.missing_blind += blind_ok is None
        if blind_ok is None:
            return False, True
    # rule is a KeyRule here (escalated rules were mapped to their base above); mypy cannot narrow
    return key_passes(rule, row.candidate["type"], verdict, blind_ok), bool(verdict.undetermined)  # type: ignore[arg-type]


def attempt_passes(
    rule: Strategy,
    row: AttemptRow,
    document_id: str,
    blind: Mapping[str, bool],
    tally: RuleRun | None = None,
    escalation: Mapping[str, Judged] | None = None,
) -> bool:
    """Whether a recorded rejected attempt passes under ``rule`` (see ``attempt_outcome``)."""
    return attempt_outcome(rule, row, document_id, blind, tally, escalation)[0]


def _walk(
    rule: Strategy,
    slot: SlotRecord,
    document_id: str,
    blind: Mapping[str, bool],
    tally: RuleRun,
    escalation: Mapping[str, Judged] | None = None,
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
        passed, left = attempt_outcome(rule, row, document_id, blind, tally, escalation)
        if passed:
            tally.relaxed_deliveries += left
            return number, True
    return slot.attempts, False


def simulate_document(
    rule: Strategy,
    document_id: str,
    slots: Sequence[SlotRecord],
    blind: Mapping[str, bool],
    escalation: Mapping[str, Judged] | None = None,
) -> RuleRun:
    """Re-play one document's slots: a slot that delivers earlier saves its replacements."""
    tally = RuleRun()
    replacements: dict[str, list[SlotRecord]] = {}
    for slot in slots:
        if slot.replacement_of is not None:
            replacements.setdefault(slot.replacement_of, []).append(slot)

    def run(slot: SlotRecord) -> tuple[int, bool]:
        """The slot's own attempts and whether it, or a replacement of it, delivers."""
        attempts, delivered = _walk(rule, slot, document_id, blind, tally, escalation)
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
        first_ok = bool(slot.attempts) and _first_passes(rule, slot, document_id, blind, escalation)
        _, delivered = run(slot)
        tally.first_pass_rejections += not first_ok
        tally.delivered += delivered
    return tally


def _first_passes(
    rule: Strategy,
    slot: SlotRecord,
    document_id: str,
    blind: Mapping[str, bool],
    escalation: Mapping[str, Judged] | None = None,
) -> bool:
    """Whether the slot's first attempt passes under ``rule`` (no call counted)."""
    row = next((row for row in slot.history if row.attempt == 1), None)
    if row is None:
        return slot.status == "accepted"
    return attempt_passes(rule, row, document_id, blind, escalation=escalation)


class SuiteRules(BaseModel):
    """Runs of one suite re-played under every rule, with the measured cost per attempt."""

    suite: str
    sources: list[str]
    recorded_attempts: int
    recorded_delivered: int
    cost_per_attempt_usd: float  # generation + verification, averaged over recorded attempts
    fixed_cost_usd: float  # embeddings (index, evidence, duplicates)
    rules: dict[str, RuleRun]
    # Cost of one whole-document verification, measured on the paired replays (escalation only).
    escalation_cost_usd: float | None = None


def simulate_suite(
    suite: str,
    reports: Sequence[tuple[str, SuiteReport]],
    blind: Mapping[str, bool],
    rules: Sequence[Strategy] = KEY_RULES,
    escalation: Mapping[str, Judged] | None = None,
    escalation_cost_usd: float | None = None,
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
                one = simulate_document(rule, document.id, document.slots, blind, escalation)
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
        escalation_cost_usd=escalation_cost_usd,
    )


def cost_per_delivered(suite: SuiteRules, rule: str, blind_cost_usd: float) -> float | None:
    run = suite.rules[rule]
    if not run.delivered:
        return None
    total = (
        run.attempts * suite.cost_per_attempt_usd
        + suite.fixed_cost_usd
        + run.blind_calls * blind_cost_usd
        + run.escalations * (suite.escalation_cost_usd or 0.0)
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


def check_inputs_profile(runs: Sequence[Path], replays: Sequence[Path], results_dir: Path) -> None:
    """Refuse runs and replays that do not share one request profile and one document subset
    (``ValueError``).

    A replay's profile is the profile of the runs it read (``replay_sources``); a source that
    is no longer on disk is left to the loader, which names it.
    """
    sources = [
        path
        for replay in replays
        for path in replay_sources(
            ReplayReport.model_validate_json(replay.read_text(encoding="utf-8")), results_dir
        )
        if path.is_file()
    ]
    check_one_profile(run_profiles([*runs, *sources]))
    check_one_subset(run_subsets([*runs, *sources]))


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
        docs = documents or recorded_documents(
            [run for _, run in reports],
            [item.document_id for item in recorded],
            report.suite,
            settings,
            datasets_dir,
        )
        candidates_lists = [
            plant_defects(
                recorded,
                docs,
                list(order),  # type: ignore[arg-type]  # report kinds are DefectKind values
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
    # Escalation tables only (a top-3 replay paired with a whole-document replay).
    escalated: int | None = (
        None  # paired candidates whose top-3 verdict left an option undetermined
    )
    escalate_blind_calls: int = 0
    escalate_missing_blind: int = 0
    cost_per_verification_usd: dict[str, float] = {}


def _group(item: ReplayItem) -> str:
    return item.defect or (
        "reference_accepted" if item.reference_accepted else "reference_rejected"
    )


def rules_on_replay(
    name: str,
    report: ReplayReport,
    items: Sequence[ReplayItem],
    blind: Mapping[str, bool],
    rules: Sequence[KeyRule] = KEY_RULES,
) -> ReplayRules:
    """Re-aggregate a replay's option verdicts; criteria other than the key are kept as judged."""
    groups: dict[str, GroupRules] = {}
    tally = RuleRun()
    for outcome in report.outcomes:
        judged = judged_outcome(outcome)
        if judged is None:
            continue
        item = items[outcome.item_index]
        row = groups.setdefault(
            _group(item), GroupRules(judged=0, accepted=dict.fromkeys(rules, 0))
        )
        row.judged += 1
        key = candidate_key(item.document_id, item.candidate)
        for rule in rules:
            passed, _ = judged_passes(
                rule,
                item.type,
                item.candidate.correct_indices,
                judged,
                blind.get(key),
                tally if rule == "lenient_blind" else None,
            )
            row.accepted[rule] += passed
    return ReplayRules(
        name=name,
        suite=report.suite,
        evidence=report.evidence,
        groups=dict(sorted(groups.items())),
        blind_calls=tally.blind_calls,
        missing_blind=tally.missing_blind,
    )


def judged_by_key(report: ReplayReport, items: Sequence[ReplayItem]) -> dict[str, Judged]:
    """The verdicts of a replay, by candidate fingerprint."""
    found = {}
    for outcome in report.outcomes:
        judged = judged_outcome(outcome)
        if judged is not None:
            item = items[outcome.item_index]
            found[candidate_key(item.document_id, item.candidate)] = judged
    return found


def escalation_on_replays(
    name: str,
    top3: tuple[ReplayReport, Sequence[ReplayItem]],
    full: tuple[ReplayReport, Sequence[ReplayItem]],
    blind: Mapping[str, bool],
) -> ReplayRules:
    """Every rule and escalation strategy on the candidates judged in both replays.

    Candidates are paired by fingerprint. Escalation keeps the whole-document verdict when the
    top-3 verdict left an option undetermined, else the top-3 verdict (RETRIEVAL.md, section 7);
    its cost per verification is the top-3 cost plus the escalated share of the whole-document cost.
    """
    top3_report, top3_items = top3
    full_report, full_items = full
    whole = judged_by_key(full_report, full_items)
    strategies: tuple[Strategy, ...] = (*KEY_RULES, *ESCALATED_RULES)
    groups: dict[str, GroupRules] = {}
    tally, escalated_tally = RuleRun(), RuleRun()
    escalated = 0
    for outcome in top3_report.outcomes:
        first = judged_outcome(outcome)
        if first is None:
            continue
        item = top3_items[outcome.item_index]
        key = candidate_key(item.document_id, item.candidate)
        second = whole.get(key)
        if second is None:
            continue
        undetermined = "not_determinable" in first.statuses.values()
        escalated += undetermined
        row = groups.setdefault(
            _group(item), GroupRules(judged=0, accepted=dict.fromkeys(strategies, 0))
        )
        row.judged += 1
        for strategy in strategies:
            if strategy in ESCALATED_RULES:
                rule = BASE_RULE[strategy]
                kept = second if strategy == "full_strict" or undetermined else first
                count = escalated_tally if strategy == "escalate_blind" else None
            else:
                rule, kept = strategy, first  # type: ignore[assignment]  # not escalated: a KeyRule
                count = tally if strategy == "lenient_blind" else None
            passed, _ = judged_passes(
                rule, item.type, item.candidate.correct_indices, kept, blind.get(key), count
            )
            row.accepted[strategy] += passed
    paired = sum(row.judged for row in groups.values())
    top, entire = top3_report.cost_per_verification_usd, full_report.cost_per_verification_usd
    costs: dict[str, float] = {}
    if top is not None:
        costs.update(dict.fromkeys(KEY_RULES, top))
    if entire is not None:
        costs["full_strict"] = entire
    if top is not None and entire is not None and paired:
        costs.update(dict.fromkeys(RUN_ESCALATIONS, top + escalated / paired * entire))
    return ReplayRules(
        name=name,
        suite=top3_report.suite,
        evidence=f"{top3_report.evidence}+{full_report.evidence}",
        groups=dict(sorted(groups.items())),
        blind_calls=tally.blind_calls,
        missing_blind=tally.missing_blind,
        escalated=escalated,
        escalate_blind_calls=escalated_tally.blind_calls,
        escalate_missing_blind=escalated_tally.missing_blind,
        cost_per_verification_usd=costs,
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
    return "n/a" if not whole else f"{part} / {whole} ({pct(part / whole)})"


def key_rules_to_markdown(report: KeyRulesReport) -> str:
    lines = [
        "# Key rules: undetermined options (offline recomputation)",
        "",
        f"- Date: {report.date}",
        f"- Blind solver: {f'`{report.blind_model}`' if report.blind_model else 'none'}"
        f" ({report.blind_cost_per_call_usd:.6f} $ per call)",
        "",
        "The verifier's verdicts do not depend on the aggregation rule: each rule is "
        "recomputed on the recorded verdicts. For runs, the history of each slot is cut at "
        "the first attempt the rule accepts; a slot delivered earlier saves its "
        "replacements.",
        "",
    ]
    for suite in report.suites:
        escalating = any(rule in ESCALATED_RULES for rule in suite.rules)
        header = [
            "Rule",
            "First-attempt rejection",
            "Attempts",
            "Delivered",
            "of which with an undetermined option",
            "Solver calls",
        ]
        lines += [
            f"## Runs `{suite.suite}`",
            "",
            "- Sources: " + ", ".join(f"`{s}`" for s in suite.sources),
            f"- Measured cost per attempt (generation + verification): "
            f"{suite.cost_per_attempt_usd:.5f} $; embeddings: {suite.fixed_cost_usd:.4f} $",
        ]
        if escalating:
            lines.append(
                f"- Measured cost of a re-verification with the whole document: "
                f"{_cost(suite.escalation_cost_usd)}"
            )
        rows = []
        for rule, run in suite.rules.items():
            row = [
                RULE_LABELS[rule],
                _ratio(run.first_pass_rejections, run.initial_slots),
                str(run.attempts),
                str(run.delivered),
                str(run.relaxed_deliveries),
                str(run.blind_calls)
                + (f" ({run.missing_blind} without verdict)" if run.missing_blind else ""),
            ]
            if escalating:
                row.append(
                    str(run.escalations)
                    + (
                        f" ({run.missing_escalation} without verdict)"
                        if run.missing_escalation
                        else ""
                    )
                )
            row.append(_cost(cost_per_delivered(suite, rule, report.blind_cost_per_call_usd)))
            rows.append(row)
        if escalating:
            header.append("Re-verifications")
        lines += ["", *md_table([*header, "Cost / delivered question"], rows)]
    if report.replays:
        lines += ["## Replays", ""]
    for replay in report.replays:
        if replay.escalated is not None:
            lines += _escalation_markdown(replay)
            continue
        rules = list(next(iter(replay.groups.values())).accepted) if replay.groups else []
        lines += [
            f"### `{replay.name}`",
            "",
            f"Suite `{replay.suite}`, evidence `{replay.evidence}`. Solver calls needed: "
            f"{replay.blind_calls}"
            + (
                f" (of which {replay.missing_blind} without verdict)"
                if replay.missing_blind
                else ""
            )
            + ".",
            "",
            *md_table(
                ["Group", "Judged", *[RULE_LABELS[r] for r in rules]],
                [
                    [f"`{group}`", str(row.judged), *[str(row.accepted[r]) for r in rules]]
                    for group, row in replay.groups.items()
                ],
            ),
        ]
    return "\n".join(lines)


def _escalation_markdown(replay: ReplayRules) -> list[str]:
    """Strategies as rows and groups as columns, for a paired top-3 and whole-document replay."""
    groups = list(replay.groups)
    strategies = list(replay.groups[groups[0]].accepted) if groups else []
    paired = sum(row.judged for row in replay.groups.values())
    calls = f"(b) {replay.blind_calls}, escalation + (b) {replay.escalate_blind_calls}"
    missing = replay.missing_blind + replay.escalate_missing_blind
    return [
        f"### `{replay.name}`",
        "",
        f"Suite `{replay.suite}`, evidence `{replay.evidence}`. Candidates judged in both "
        f"modes: {paired}; escalated: {_ratio(replay.escalated or 0, paired)}. "
        f"Solver calls: {calls}"
        + (f" (of which {missing} without verdict)" if missing else "")
        + ".",
        "",
        *md_table(
            [
                "Strategy",
                *[f"`{group}` ({replay.groups[group].judged})" for group in groups],
                "Cost / verification",
            ],
            [
                [
                    RULE_LABELS[strategy],
                    *[str(replay.groups[group].accepted[strategy]) for group in groups],
                    _cost(replay.cost_per_verification_usd.get(strategy)),
                ]
                for strategy in strategies
            ],
        ),
    ]


def _cost(value: float | None) -> str:
    return "n/a" if value is None else f"{value:.5f} $"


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
                docs.update(
                    recorded_documents(
                        [run for _, run in runs],
                        sorted(missing),
                        report.suite,
                        settings,
                        datasets_dir,
                    )
                )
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
    escalations: Sequence[
        tuple[
            str,
            tuple[ReplayReport, Sequence[ReplayItem]],
            tuple[ReplayReport, Sequence[ReplayItem]],
        ]
    ] = (),
    whole: Sequence[tuple[ReplayReport, Sequence[ReplayItem]]] = (),
) -> KeyRulesReport:
    """Every rule on the runs and replays.

    ``escalations`` pairs a top-3 replay with a whole-document replay of the same suite. Their
    whole-document verdicts, and those of ``whole`` (whole-document replays of run candidates),
    feed the escalation strategies on that suite's runs and give the cost of a re-verification.
    """
    lookup: dict[str, dict[str, Judged]] = {}
    weighted: dict[str, list[tuple[float, int]]] = {}
    for full_report, full_items in [*(full for _, _, full in escalations), *whole]:
        verdicts = judged_by_key(full_report, full_items)
        lookup.setdefault(full_report.suite, {}).update(verdicts)
        # The cost of a re-verification is measured on real candidates, not planted ones.
        if full_report.cost_per_verification_usd is not None and not full_report.defect_detection:
            weighted.setdefault(full_report.suite, []).append(
                (full_report.cost_per_verification_usd, len(verdicts))
            )
    full_cost = {
        suite: sum(cost * n for cost, n in pairs) / sum(n for _, n in pairs)
        for suite, pairs in weighted.items()
        if sum(n for _, n in pairs)
    }
    suites = [
        simulate_suite(
            suite,
            reports,
            blind,
            rules=(*KEY_RULES, *RUN_ESCALATIONS) if suite in lookup else KEY_RULES,
            escalation=lookup.get(suite),
            escalation_cost_usd=full_cost.get(suite),
        )
        for suite, reports in runs.items()
    ]
    return KeyRulesReport(
        date=day,
        blind_model=blind_model,
        blind_cost_per_call_usd=blind_cost_per_call_usd,
        suites=suites,
        replays=[rules_on_replay(name, report, items, blind) for name, report, items in replays]
        + [escalation_on_replays(name, top3, full, blind) for name, top3, full in escalations],
    )

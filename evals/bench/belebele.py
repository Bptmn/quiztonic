"""Belebele component: the verifier on public, human-checked questions (bench-v1 1.1.0).

Belebele (Bandarkar et al., ACL 2024; evaluation set under CC BY-SA 4.0) pairs a FLORES-200
passage with a question and four options whose key was checked by people, in parallel across
languages. The component asks the product verifier to judge every option of a fixed sample of
French and English questions against their passage, then the same questions with a wrong key
planted (``evals.replay.plant_defects``). It measures what run reports cannot: how often the
verifier rejects a right key (false rejections) and how often it lets a wrong key through, on
questions QuizTonic did not write.

Belebele questions are not written to QuizTonic's criteria: many say "according to the passage"
(the self-contained criterion fails by design) and their difficulty is no QuizTonic target. The
measure is the verdict on the key (``evals.key_rules``); the other criteria are counted apart.
Inverted questions ("which is NOT...", "least likely") are reported apart: the verifier judges
whether each option is true, so the right answer to such a question is a false statement and the
verdict on its key has no defined meaning. Passages are ingested without the product's minimum
length: half the English ones are shorter, and that minimum guards the API, not the verification.
"""

import hashlib
import json
import random
import re
from collections import Counter
from collections.abc import Mapping, Sequence
from datetime import date
from pathlib import Path
from typing import Literal, get_args

from pydantic import BaseModel, ConfigDict, model_validator

from evals.bench.stats import wilson
from evals.key_rules import key_passes, verdict_from_statuses
from evals.replay import (
    VERIFIER_CODES,
    ReplayItem,
    ReplayOutcome,
    _percentile,
    plant_defects,
    replay_item,
    run_budgeted,
)
from evals.report import _table
from evals.runner import tracked
from quiztonic.config import Limits, Settings
from quiztonic.domain.document import Document
from quiztonic.domain.options import Difficulty
from quiztonic.generation.schemas import CandidateCitation, CandidateQuestion
from quiztonic.ingestion.sources import TextSource, ingest
from quiztonic.llm.costs import CostTracker
from quiztonic.llm.port import StructuredModel

COMPONENT = "belebele"
ITEMS_FILE = "items.jsonl"
SOURCE_REPO = "facebook/belebele"
SOURCE_REVISION = "c8e56b6fb6e58e7000e648ffb8828375ac7c059b"
Language = Literal["fr", "en"]
LANGUAGES: tuple[Language, ...] = get_args(Language)
# Path in the dataset repository and SHA-256 of the whole file, per language.
SOURCE_FILES: dict[Language, tuple[str, str]] = {
    "fr": (
        "data/fra_Latn.jsonl",
        "11c3cd50907631642e6dca8396974e4d0dfbf6603e0f6e35d6c1e64eed662060",
    ),
    "en": (
        "data/eng_Latn.jsonl",
        "15af884c2b5994fdc71199e79d553a1864b08ce1b31894aa87f6be925a064a31",
    ),
}
SAMPLE_PAIRS = 100
SAMPLE_SEED = 0
# Belebele has no difficulty; the verifier needs a target, so every item gets the middle one and
# the difficulty criterion is only reported, never counted against the key.
DIFFICULTY: Difficulty = "medium"
Condition = Literal["clean", "wrong_key"]
CONDITIONS: tuple[Condition, ...] = get_args(Condition)
_CRITICAL = ("faithfulness", "key_exact")
# An inverted stem asks for the option that is false, absent or least likely. Detected on the
# English version (French translations sometimes rephrase it positively), applied to the pair.
INVERTED_STEM = re.compile(
    r"\b(not|n't|except|least|never|false|untrue|incorrect(?:ly)?)\b", re.IGNORECASE
)
Group = Literal["fr", "en", "affirmative", "inverted", "all"]
GROUPS: tuple[Group, ...] = get_args(Group)


def source_url(language: Language) -> str:
    path, _ = SOURCE_FILES[language]
    return f"https://huggingface.co/datasets/{SOURCE_REPO}/resolve/{SOURCE_REVISION}/{path}"


class BelebeleItem(BaseModel):
    """One Belebele question in one language; ``pair`` is shared by its translations."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    id: str
    pair: str
    language: Language
    link: str
    question_number: int
    passage: str
    question: str
    options: list[str]
    correct_index: int  # 0-based

    @model_validator(mode="after")
    def _check(self) -> BelebeleItem:
        if len(self.options) != 4 or not 0 <= self.correct_index < 4:
            raise ValueError(f"{self.id}: four options and a key among them")
        if self.id != f"{self.pair}-{self.language}":
            raise ValueError(f"{self.id}: id is <pair>-<language>")
        return self


def pair_id(link: str, question_number: int) -> str:
    return f"{hashlib.sha256(link.encode()).hexdigest()[:8]}-q{question_number}"


def parse_source(text: str, language: Language) -> list[BelebeleItem]:
    """Rows of a Belebele JSONL file (read as data only) as items."""
    items: list[BelebeleItem] = []
    for line in text.splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        number = int(row["question_number"])
        pair = pair_id(row["link"], number)
        items.append(
            BelebeleItem(
                id=f"{pair}-{language}",
                pair=pair,
                language=language,
                link=row["link"],
                question_number=number,
                passage=row["flores_passage"],
                question=row["question"],
                options=[row[f"mc_answer{n}"] for n in range(1, 5)],
                correct_index=int(row["correct_answer_num"]) - 1,
            )
        )
    return items


def sample_pairs(
    sources: Mapping[Language, Sequence[BelebeleItem]], *, pairs: int, seed: int
) -> list[BelebeleItem]:
    """``pairs`` questions present in every language, at most one per passage, seeded.

    One question is drawn per passage, then ``pairs`` passages; the result lists each chosen
    question in every language (``LANGUAGES`` order), sorted by pair id.
    """
    if set(sources) != set(LANGUAGES):
        raise ValueError(f"one source per language: {', '.join(LANGUAGES)}")
    by_language = {lang: {item.pair: item for item in sources[lang]} for lang in LANGUAGES}
    common = sorted(set.intersection(*(set(found) for found in by_language.values())))
    by_link: dict[str, list[str]] = {}
    for pair in common:
        by_link.setdefault(by_language[LANGUAGES[0]][pair].link, []).append(pair)
    rng = random.Random(f"{seed}:belebele")  # noqa: S311 - not crypto
    one_per_passage = [rng.choice(by_link[link]) for link in sorted(by_link)]
    if pairs > len(one_per_passage):
        raise ValueError(f"only {len(one_per_passage)} passages to draw {pairs} pairs from")
    chosen = sorted(rng.sample(one_per_passage, pairs))
    return [by_language[lang][pair] for pair in chosen for lang in LANGUAGES]


def inverted_pairs(items: Sequence[BelebeleItem]) -> frozenset[str]:
    """Pairs whose English question is inverted (``INVERTED_STEM``)."""
    return frozenset(
        i.pair for i in items if i.language == "en" and INVERTED_STEM.search(i.question)
    )


def items_to_jsonl(items: Sequence[BelebeleItem]) -> str:
    return "".join(
        json.dumps(item.model_dump(mode="json"), ensure_ascii=False) + "\n" for item in items
    )


def items_from_jsonl(text: str) -> list[BelebeleItem]:
    return [BelebeleItem.model_validate_json(line) for line in text.splitlines() if line.strip()]


def replay_input(item: BelebeleItem, limits: Limits) -> tuple[Document, ReplayItem]:
    """The passage as a document and the question as a candidate citing every passage of it."""
    document = ingest(TextSource(item.passage, "plain"), limits.model_copy(update={"min_chars": 0}))
    candidate = CandidateQuestion(
        type="single",
        stem=item.question,
        options=list(item.options),
        correct_indices=[item.correct_index],
        explanation="",
        citations=[
            CandidateCitation(
                passage_id=passage.id,
                quote=document.text[passage.start : passage.end],
                supports_options=[item.correct_index],
            )
            for passage in document.passages
        ],
    )
    replay = ReplayItem(
        source="clean",
        document_id=item.id,
        difficulty=DIFFICULTY,
        type="single",
        candidate=candidate,
        reference_accepted=True,
        reference_codes=[],
    )
    return document, replay


def build_replay(
    items: Sequence[BelebeleItem], limits: Limits, *, seed: int
) -> tuple[dict[str, Document], list[ReplayItem]]:
    """Every item clean, each followed by its wrong-key twin (``source`` is the condition).

    The interleaving makes a budget stop cut both conditions, and both languages, evenly.
    """
    documents: dict[str, Document] = {}
    clean: list[ReplayItem] = []
    for item in items:
        document, replay = replay_input(item, limits)
        documents[item.id] = document
        clean.append(replay)
    planted = plant_defects(clean, documents, ["wrong_key"], per_kind=len(clean), seed=seed)
    twins = {p.document_id: p.model_copy(update={"source": "wrong_key"}) for p in planted}
    return documents, [entry for c in clean for entry in (c, twins[c.document_id])]


class KeyCounts(BaseModel):
    """Verdicts on the declared key of one group (for ``wrong_key``, the planted key)."""

    items: int
    errors: int  # failed calls and invalid outputs: not judged
    judged: int
    key_strict: int  # options judged correct are the key, none undetermined (product rule)
    key_lenient: int  # options judged correct are the key (rule b: undetermined distractor ok)
    key_refuted: int  # a key option judged incorrect
    key_undetermined: int  # a key option not determinable
    distractor_correct: int  # an option outside the key judged correct
    distractor_undetermined: int  # an option outside the key not determinable
    accepted: int  # the product's decision, every criterion included
    critical_passed: int  # neither faithfulness nor key_exact failed
    codes: dict[str, int]  # failed verifier criteria


def key_counts(items: Sequence[ReplayItem], outcomes: Sequence[ReplayOutcome]) -> KeyCounts:
    judged = [(i, o) for i, o in zip(items, outcomes, strict=True) if o.accepted is not None]
    counts: Counter[str] = Counter()
    codes: Counter[str] = Counter()
    for item, outcome in judged:
        statuses = {v.index: v.status for v in outcome.option_verdicts}
        verdict = verdict_from_statuses(item.candidate.correct_indices, statuses)
        key, others = verdict.expected, set(statuses) - verdict.expected
        counts["key_strict"] += key_passes("strict", item.type, verdict)
        counts["key_lenient"] += key_passes("lenient", item.type, verdict)
        counts["key_refuted"] += any(statuses.get(i) == "incorrect" for i in key)
        counts["key_undetermined"] += bool(key & verdict.undetermined)
        counts["distractor_correct"] += bool(others & verdict.judged_correct)
        counts["distractor_undetermined"] += bool(others & verdict.undetermined)
        counts["accepted"] += bool(outcome.accepted)
        counts["critical_passed"] += not set(outcome.codes) & set(_CRITICAL)
        codes.update(outcome.codes)
    return KeyCounts(
        items=len(outcomes),
        errors=len(outcomes) - len(judged),
        judged=len(judged),
        key_strict=counts["key_strict"],
        key_lenient=counts["key_lenient"],
        key_refuted=counts["key_refuted"],
        key_undetermined=counts["key_undetermined"],
        distractor_correct=counts["distractor_correct"],
        distractor_undetermined=counts["distractor_undetermined"],
        accepted=counts["accepted"],
        critical_passed=counts["critical_passed"],
        codes={code: codes[code] for code in sorted(VERIFIER_CODES) if codes[code]},
    )


class BelebeleReport(BaseModel):
    date: str
    dataset: str
    dataset_version: str
    model: str
    reasoning: str | None
    source: str  # repository@revision
    items_sha256: str
    pairs: int
    inverted_pairs: int
    seed: int
    budget_usd: float
    spent_usd: float
    stopped_by_budget: bool
    cost_per_verification_usd: float | None
    input_tokens_per_call: float | None
    output_tokens_per_call: float | None
    timeout_s: float
    latency_p50_s: float | None
    latency_p95_s: float | None
    # condition ("clean", "wrong_key") -> group (``GROUPS``: language, stem polarity, all)
    counts: dict[str, dict[str, KeyCounts]]
    # ``source`` is the condition and ``document_id`` the Belebele item id.
    outcomes: list[ReplayOutcome]


def _in_group(item_id: str, group: Group, inverted: frozenset[str]) -> bool:
    pair, language = item_id.rsplit("-", 1)
    if group == "all":
        return True
    if group == "inverted":
        return pair in inverted
    if group == "affirmative":
        return pair not in inverted
    return language == group


def group_counts(
    items: Sequence[ReplayItem], outcomes: Sequence[ReplayOutcome], inverted: frozenset[str]
) -> dict[str, dict[str, KeyCounts]]:
    result: dict[str, dict[str, KeyCounts]] = {}
    for condition in CONDITIONS:
        rows = [(i, o) for i, o in zip(items, outcomes, strict=True) if i.source == condition]
        groups: dict[str, KeyCounts] = {}
        for group in GROUPS:
            chosen = [(i, o) for i, o in rows if _in_group(i.document_id, group, inverted)]
            groups[group] = key_counts([i for i, _ in chosen], [o for _, o in chosen])
        result[condition] = groups
    return result


async def run_belebele(
    *,
    items: Sequence[BelebeleItem],
    items_sha256: str,
    dataset: str,
    dataset_version: str,
    settings: Settings,
    model: StructuredModel,
    budget_usd: float,
    concurrency: int,
    timeout_s: float,
    out_dir: Path,
    seed: int = SAMPLE_SEED,
    today: date | None = None,
) -> BelebeleReport:
    """Verify every item clean and with a wrong key, under a spend cap; write the reports.

    The verifier gets the whole passage (one or two passages: no retrieval, no embeddings).
    Items are launched while ``spent + mean cost per finished item`` fits the budget.
    """
    documents, replay = build_replay(items, settings.limits, seed=seed)
    tracker = CostTracker()
    outcomes: dict[int, ReplayOutcome] = {}
    with tracked(tracker):

        async def run_one(index: int) -> None:
            entry = replay[index]
            outcomes[index] = await replay_item(
                model,
                documents[entry.document_id],
                None,
                entry,
                timeout_s=timeout_s,
                item_index=index,
                evidence_k=None,
            )

        stopped = await run_budgeted(
            len(replay), run_one, tracker=tracker, budget_usd=budget_usd, concurrency=concurrency
        )
    inverted = inverted_pairs(items)
    launched = sorted(outcomes)
    launched_items = [replay[i] for i in launched]
    renumbered = [outcomes[i].model_copy(update={"item_index": n}) for n, i in enumerate(launched)]
    breakdown = tracker.breakdown()
    usage = breakdown.by_task.get("verification")
    calls = usage.calls if usage else 0
    latencies = [o.latency_s for o in renumbered if o.latency_s is not None]
    report = BelebeleReport(
        date=(today or date.today()).isoformat(),
        dataset=dataset,
        dataset_version=dataset_version,
        model=model.model_id,
        reasoning=settings.reasoning.verification,
        source=f"{SOURCE_REPO}@{SOURCE_REVISION}",
        items_sha256=items_sha256,
        pairs=len({item.pair for item in items}),
        inverted_pairs=len(inverted),
        seed=seed,
        budget_usd=budget_usd,
        spent_usd=breakdown.total_usd,
        stopped_by_budget=stopped,
        cost_per_verification_usd=usage.cost_usd / calls if usage and calls else None,
        input_tokens_per_call=usage.input_tokens / calls if usage and calls else None,
        output_tokens_per_call=usage.output_tokens / calls if usage and calls else None,
        timeout_s=timeout_s,
        latency_p50_s=_percentile(latencies, 50),
        latency_p95_s=_percentile(latencies, 95),
        counts=group_counts(launched_items, renumbered, inverted),
        outcomes=renumbered,
    )
    write_reports(report, out_dir, total=len(replay))
    return report


def report_stem(report: BelebeleReport) -> str:
    slug = report.model.replace("/", "-") + (f"@{report.reasoning}" if report.reasoning else "")
    return f"{report.date}_{COMPONENT}_{report.dataset}_{slug}_{report.items_sha256[:8]}"


def write_reports(report: BelebeleReport, out_dir: Path, *, total: int) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = report_stem(report)
    payload = json.dumps(report.model_dump(mode="json"), sort_keys=True, indent=2)
    (out_dir / f"{stem}.json").write_text(payload + "\n", encoding="utf-8")
    markdown = out_dir / f"{stem}.md"
    markdown.write_text(to_markdown(report, total=total), encoding="utf-8")
    return markdown


def _rate(part: int, whole: int) -> str:
    if not whole:
        return "n/d"
    low, high = wilson(part, whole)
    return f"{part / whole * 100:.1f} % [{low * 100:.0f} ; {high * 100:.0f}]"


def _share(part: int, whole: int) -> str:
    return "n/d" if not whole else f"{part} ({part / whole * 100:.0f} %)"


_GROUP_LABELS: dict[str, str] = {
    "fr": "français",
    "en": "anglais",
    "affirmative": "affirmatives",
    "inverted": "inversées",
    "all": "toutes",
}
_CODE_LABELS = {
    "faithfulness": "fidélité aux passages cités (a)",
    "key_exact": "clé exacte (b)",
    "distractors_plausible": "distracteurs plausibles (c)",
    "difficulty_matches": "difficulté visée (d)",
    "self_contained": "question autonome (e)",
}


def _clean_rows(counts: Mapping[str, KeyCounts]) -> list[list[str]]:
    return [
        [
            _GROUP_LABELS[group],
            str(c.judged),
            _rate(c.key_strict, c.judged),
            _rate(c.key_lenient, c.judged),
            _share(c.key_refuted, c.judged),
            _share(c.key_undetermined, c.judged),
            _share(c.distractor_correct, c.judged),
            _share(c.distractor_undetermined, c.judged),
        ]
        for group, c in counts.items()
    ]


def _planted_rows(counts: Mapping[str, KeyCounts]) -> list[list[str]]:
    return [
        [
            _GROUP_LABELS[group],
            str(c.judged),
            _rate(c.judged - c.key_strict, c.judged),
            _rate(c.judged - c.key_lenient, c.judged),
            _share(c.key_refuted, c.judged),
            _share(c.key_undetermined, c.judged),
            _share(c.distractor_correct, c.judged),
        ]
        for group, c in counts.items()
    ]


def to_markdown(report: BelebeleReport, *, total: int) -> str:
    clean, planted = report.counts["clean"], report.counts["wrong_key"]
    plain, inverted, wrong = clean["affirmative"], clean["inverted"], planted["all"]
    wrong_plain = planted["affirmative"]
    cost = report.cost_per_verification_usd
    latency = (
        "n/d"
        if report.latency_p50_s is None or report.latency_p95_s is None
        else f"{report.latency_p50_s:.1f} s / {report.latency_p95_s:.1f} s"
    )
    lines = [
        f"# Vérifieur sur Belebele, benchmark `{report.dataset}` {report.dataset_version}",
        "",
        f"- Date : {report.date}",
        f"- Modèle : `{report.model}`",
        f"- Raisonnement : {report.reasoning or 'défaut du modèle'}",
        f"- Source : `{report.source}` (jeu d'évaluation, CC BY-SA 4.0)",
        f"- Échantillon : {report.pairs} questions posées en français et en anglais, une par"
        f" passage (graine {report.seed}), dont {report.inverted_pairs} inversées ; fichier"
        f" `{report.items_sha256[:12]}`",
        f"- Vérifications : {len(report.outcomes)} sur {total}"
        f"{' (arrêt par le plafond)' if report.stopped_by_budget else ''}",
        f"- Coût total : {report.spent_usd:.4f} $ (plafond {report.budget_usd:.2f} $)",
        f"- Coût par vérification : {'n/d' if cost is None else f'{cost:.6f} $'}",
        f"- Latence p50 / p95 : {latency}",
        "",
        "Le vérifieur reçoit le passage entier et juge chaque option : vraie, fausse ou"
        " indéterminable. Belebele n'est pas écrit selon les critères de QuizTonic : beaucoup de"
        " questions commencent par « D'après l'extrait », ce que le critère « question autonome »"
        " refuse par construction, et la difficulté visée est arbitraire. La mesure porte donc sur"
        " le verdict du vérifieur sur la clé. Intervalles de Wilson à 95 % entre crochets.",
        "",
        "Une question **inversée** demande l'option fausse, absente ou la moins probable"
        " (« Laquelle n'est pas… », « le moins »). Sa bonne réponse est une affirmation fausse :"
        " le vérifieur, qui juge si chaque option est vraie, n'a pas de règle pour elle. Ces"
        " questions sont comptées à part.",
        "",
        "## En bref",
        "",
        f"- **Bonne clé confirmée, questions affirmatives** :"
        f" {_rate(plain.key_strict, plain.judged)} avec la règle du produit ;"
        f" {_rate(plain.key_lenient, plain.judged)} si une option fausse indéterminable ne rejette"
        " plus (règle b).",
        "- **Questions inversées** : bonne clé confirmée"
        f" {_rate(inverted.key_strict, inverted.judged)}"
        f" (règle b : {_rate(inverted.key_lenient, inverted.judged)}) ; clé jugée fausse"
        f" {_share(inverted.key_refuted, inverted.judged)}.",
        f"- **Mauvaise clé détectée** : {_rate(wrong.judged - wrong.key_strict, wrong.judged)}"
        f" avec la règle du produit, {_rate(wrong.judged - wrong.key_lenient, wrong.judged)} avec"
        f" la règle b ; sur les affirmatives,"
        f" {_rate(wrong_plain.judged - wrong_plain.key_lenient, wrong_plain.judged)} (règle b).",
        "",
        "## Questions saines : la bonne clé est-elle confirmée ?",
        "",
    ]
    lines += _table(
        [
            "Questions",
            "Jugées",
            "Clé confirmée (produit)",
            "Clé confirmée (règle b)",
            "Clé jugée fausse",
            "Clé indéterminable",
            "Autre option jugée vraie",
            "Autre option indéterminable",
        ],
        _clean_rows(clean),
    )
    lines += ["## Mauvaise clé glissée : est-elle détectée ?", ""]
    lines += _table(
        [
            "Questions",
            "Jugées",
            "Détectée (produit)",
            "Détectée (règle b)",
            "Clé glissée jugée fausse",
            "Clé glissée indéterminable",
            "Autre option jugée vraie",
        ],
        _planted_rows(planted),
    )
    both = clean["all"]
    lines += [
        "## Les autres critères, sur les questions saines",
        "",
        f"Le produit accepterait {_share(both.accepted, both.judged)} des questions saines ;"
        f" {_share(both.critical_passed, both.judged)} passent les deux critères graves"
        " (fidélité et clé). Les échecs des critères de style mesurent l'écart entre Belebele et"
        " les consignes de QuizTonic, pas une erreur du vérifieur.",
        "",
    ]
    lines += _table(
        ["Critère", "Échecs"],
        [
            [_CODE_LABELS[code], _share(both.codes.get(code, 0), both.judged)]
            for code in _CODE_LABELS
        ],
    )
    errors = both.errors + wrong.errors
    lines += [
        "## Limites",
        "",
        f"- Appels sans verdict (échec ou sortie invalide) : {errors}, exclus des taux.",
        "- Questions inversées repérées sur la version anglaise par une liste de mots (« not »,"
        " « least », « except »…) : quelques questions peuvent être mal classées.",
        "- Belebele est public depuis 2023 : le vérifieur a pu en voir des questions à"
        " l'entraînement, ce qui peut flatter la confirmation des bonnes clés.",
        "- Un passage court suffit à trancher : la mesure porte sur la lecture du vérifieur, pas"
        " sur la recherche des preuves dans un long document.",
        "- Questions écrites par des personnes pour un test de lecture : les ambiguïtés des"
        " questions écrites par le générateur de QuizTonic ne sont pas les mêmes.",
        "",
    ]
    return "\n".join(lines)

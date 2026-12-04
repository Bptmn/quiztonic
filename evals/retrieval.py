"""Offline retrieval check: does the verifier's top-k evidence hold what a question needs?

The verifier gets the cited passages plus the top-k passages of the whole document for each
"stem + option" query (DESIGN §5.3). This module measures, on recorded questions and with
embeddings only (no chat model), how often that evidence holds:

- the passages the question cites (citation recall, per question and per correct option);
- the passages a verifier that saw the whole document used to judge each option (oracle
  coverage, read from a ``replay-verifier --full-document`` report).

It compares dense retrieval (the product), BM25 and their fusion by reciprocal rank (RRF), for
several k, on the real documents and on windows of fewer passages cut around the cited ones,
which stand in for shorter documents.
"""

import hashlib
import json
import math
import random
import re
import unicodedata
from collections import Counter
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Literal, cast

from langchain_core.embeddings import Embeddings
from pydantic import BaseModel

from evals.replay import (
    ReplayItem,
    ReplayReport,
    extract_replay_items,
    read_reports,
    recorded_documents,
)
from evals.report import _pct, _table
from evals.runner import DATASETS_DIR, tracked
from quiztonic.config import Settings
from quiztonic.domain.document import Document
from quiztonic.ingestion.normalize import find_quote
from quiztonic.llm.costs import CostTracker
from quiztonic.retrieval.embeddings import TrackableEmbeddings
from quiztonic.retrieval.index import PassageIndex

Method = Literal["dense", "bm25", "hybrid"]
METHODS: tuple[Method, ...] = ("dense", "bm25", "hybrid")
DEFAULT_KS = (3, 5, 8)
WINDOWS = (12, 25, 50, 100)
RRF_SMOOTHING = 60  # the constant of the LangChain hybrid-search example (and of the RRF paper)
BM25_K1 = 1.5  # rank_bm25's Okapi defaults, the library behind LangChain's BM25Retriever
BM25_B = 0.75
_TOKEN = re.compile(r"\w+")


def tokenize(text: str) -> list[str]:
    """Lower-case word tokens without accents ("Égypte" and "egypte" match)."""
    folded = unicodedata.normalize("NFKD", text.casefold())
    stripped = "".join(c for c in folded if not unicodedata.combining(c))
    return _TOKEN.findall(stripped)


class BM25:
    """Okapi BM25 over a fixed list of texts (in memory, no dependency)."""

    def __init__(self, texts: Sequence[str], *, k1: float = BM25_K1, b: float = BM25_B) -> None:
        self._docs = [Counter(tokenize(text)) for text in texts]
        self._lengths = [sum(doc.values()) for doc in self._docs]
        self._avg = (sum(self._lengths) / len(self._lengths)) if self._lengths else 0.0
        frequency: Counter[str] = Counter()
        for doc in self._docs:
            frequency.update(doc.keys())
        n = len(self._docs)
        # The "+1" keeps the idf positive for terms present in more than half of the texts.
        self._idf = {
            term: math.log(1 + (n - df + 0.5) / (df + 0.5)) for term, df in frequency.items()
        }
        self._k1, self._b = k1, b

    def scores(self, query: str) -> list[float]:
        terms = [t for t in tokenize(query) if t in self._idf]
        result = []
        for doc, length in zip(self._docs, self._lengths, strict=True):
            norm = self._k1 * (1 - self._b + self._b * length / self._avg) if self._avg else 0.0
            score = 0.0
            for term in terms:
                tf = doc.get(term, 0)
                if tf:
                    score += self._idf[term] * tf * (self._k1 + 1) / (tf + norm)
            result.append(score)
        return result

    def ranking(self, query: str) -> list[int]:
        """Indexes of the texts, best first; ties keep the text order."""
        scores = self.scores(query)
        return sorted(range(len(scores)), key=lambda i: -scores[i])


def rrf(rankings: Sequence[Sequence[str]], smoothing: int = RRF_SMOOTHING) -> list[str]:
    """Fuse full rankings by reciprocal rank: ``sum(1 / (smoothing + rank))``, rank from 0.

    Ties keep the order of first appearance in the first ranking.
    """
    scores: dict[str, float] = {}
    for ranking in rankings:
        for rank, key in enumerate(ranking):
            scores[key] = scores.get(key, 0.0) + 1.0 / (smoothing + rank)
    order = {key: i for i, key in enumerate(rankings[0])} if rankings else {}
    return sorted(scores, key=lambda key: (-scores[key], order.get(key, len(order))))


@dataclass(frozen=True)
class _Citation:
    passage_id: str
    quote: str
    supports: tuple[int, ...]


@dataclass(frozen=True)
class _Question:
    """A recorded candidate with the dense ranking of every option query."""

    item_index: int
    accepted: bool  # by the reference verifier; False: rejected by it
    reference_codes: tuple[str, ...]
    document_id: str
    stem: str
    options: tuple[str, ...]
    correct: frozenset[int]
    citations: tuple[_Citation, ...]
    dense: tuple[tuple[str, ...], ...]  # per option, every passage id, best first

    @property
    def queries(self) -> list[str]:
        return [f"{self.stem} {option}" for option in self.options]

    @property
    def cited(self) -> list[str]:
        return list(dict.fromkeys(c.passage_id for c in self.citations))


def _rankings(
    question: _Question, method: Method, pool: Sequence[str], document: Document
) -> list[list[str]]:
    """Per option, the passages of ``pool`` ranked by ``method``."""
    allowed = set(pool)
    dense = [[pid for pid in ranking if pid in allowed] for ranking in question.dense]
    if method == "dense":
        return dense
    bm25 = BM25([document.passage_text(pid) for pid in pool])
    sparse = [[pool[i] for i in bm25.ranking(query)] for query in question.queries]
    if method == "bm25":
        return sparse
    return [rrf([d, s]) for d, s in zip(dense, sparse, strict=True)]


def _found(document: Document, citation: _Citation, passages: Iterable[str]) -> bool:
    """The cited passage is there, or another one holds the quote (passages overlap)."""
    ids = set(passages)
    if citation.passage_id in ids:
        return True
    return any(find_quote(document.passage_text(pid), citation.quote) for pid in ids)


class RecallRow(BaseModel):
    """Citation recall of one method and k over a set of questions."""

    scope: str  # "all", a document id, or a window size such as "25"
    method: str
    k: int
    questions: int
    citations: int
    citation_recall: float | None  # citations found in the evidence
    questions_covered: float | None  # questions whose citations were all found
    correct_options: int
    option_recall: float | None  # correct options whose own query found a supporting passage
    evidence_passages: float | None  # mean distinct passages sent, per question
    evidence_chars: float | None  # mean characters of those passages
    pool_chars: float | None  # mean characters of every passage of the pool (full document)


class OracleRow(BaseModel):
    """Coverage of the passages a full-document verifier used, outside the cited ones."""

    method: str
    k: int
    status: str  # verdict of the option: correct, incorrect, not_determinable, or "all"
    verdicts: int  # option verdicts that named at least one passage outside the citations
    passages: int
    recall: float | None  # those passages present in the top-k evidence
    verdicts_covered: float | None  # verdicts whose passages were all present


class RetrievalReport(BaseModel):
    date: str
    suite: str
    embeddings_model: str
    sources: list[str]
    oracle_sources: list[str]
    spent_usd: float
    questions: int  # accepted by the reference verifier
    rejected_questions: int  # rejected by the reference verifier (its codes, not prechecks)
    documents: dict[str, dict[str, int]]  # id -> passages, chars, questions
    ks: list[int]
    rows: list[RecallRow]
    rejected_rows: list[RecallRow]
    windows: list[RecallRow]
    oracle: list[OracleRow]
    oracle_questions: int


def _recall_row(
    scope: str,
    method: Method,
    k: int,
    entries: Sequence[tuple[_Question, Document, Sequence[str]]],
) -> RecallRow:
    citations = found = covered = correct_options = option_hits = 0
    evidence_passages = evidence_chars = pool_chars = 0
    for question, document, pool in entries:
        per_option = _rankings(question, method, pool, document)
        top = [ranking[:k] for ranking in per_option]
        evidence = {pid for ranking in top for pid in ranking}
        hits = [_found(document, c, evidence) for c in question.citations]
        citations += len(hits)
        found += sum(hits)
        covered += all(hits)
        for option in question.correct:
            supporting = [c for c in question.citations if option in c.supports]
            if not supporting:
                continue
            correct_options += 1
            option_hits += any(_found(document, c, top[option]) for c in supporting)
        evidence_passages += len(evidence)
        evidence_chars += sum(len(document.passage_text(pid)) for pid in evidence)
        pool_chars += sum(len(document.passage_text(pid)) for pid in pool)
    n = len(entries)
    return RecallRow(
        scope=scope,
        method=method,
        k=k,
        questions=n,
        citations=citations,
        citation_recall=found / citations if citations else None,
        questions_covered=covered / n if n else None,
        correct_options=correct_options,
        option_recall=option_hits / correct_options if correct_options else None,
        evidence_passages=evidence_passages / n if n else None,
        evidence_chars=evidence_chars / n if n else None,
        pool_chars=pool_chars / n if n else None,
    )


def window_around(
    document: Document, cited: Sequence[str], size: int, rng: random.Random
) -> list[str] | None:
    """``size`` contiguous passage ids holding every cited one, at a random offset.

    ``None`` when the cited passages span more than ``size`` passages or the document has no
    more than ``size`` passages (the window would be the document itself).
    """
    ids = [p.id for p in document.passages]
    if len(ids) <= size:
        return None
    positions = [ids.index(pid) for pid in cited]
    first, last = min(positions), max(positions)
    if last - first + 1 > size:
        return None
    low, high = max(0, last - size + 1), min(first, len(ids) - size)
    start = rng.randint(low, high)
    return ids[start : start + size]


def _oracle_rows(
    questions: Sequence[_Question],
    documents: dict[str, Document],
    verdicts: dict[int, list[tuple[str, list[str]]]],
    ks: Sequence[int],
) -> list[OracleRow]:
    rows: list[OracleRow] = []
    for method in METHODS:
        for k in ks:
            stats: dict[str, list[int]] = {}
            for question in questions:
                if question.item_index not in verdicts:
                    continue
                document = documents[question.document_id]
                pool = [p.id for p in document.passages]
                known = set(pool)
                top = [r[:k] for r in _rankings(question, method, pool, document)]
                seen = {pid for ranking in top for pid in ranking}
                cited = set(question.cited)
                for status, used in verdicts[question.item_index]:
                    outside = {pid for pid in used if pid in known} - cited
                    if not outside:
                        continue
                    present = len(outside & seen)
                    for key in (status, "all"):
                        row = stats.setdefault(key, [0, 0, 0, 0])
                        row[0] += 1
                        row[1] += len(outside)
                        row[2] += present
                        row[3] += present == len(outside)
            for status, (n, passages, present, all_present) in sorted(stats.items()):
                rows.append(
                    OracleRow(
                        method=method,
                        k=k,
                        status=status,
                        verdicts=n,
                        passages=passages,
                        recall=present / passages if passages else None,
                        verdicts_covered=all_present / n if n else None,
                    )
                )
    return rows


def oracle_verdicts(
    reports: Sequence[ReplayReport], items: Sequence[ReplayItem]
) -> dict[int, list[tuple[str, list[str]]]]:
    """Per-option ``(status, evidence passage ids)`` of full-document replays, by item index.

    A replay's ``item_index`` indexes the items it replayed; only unplanted replays of the same
    sources line up with ``items``, so an outcome whose stem or document differs is skipped.
    """
    found: dict[int, list[tuple[str, list[str]]]] = {}
    for report in reports:
        if report.evidence != "full" or report.defect_detection:
            raise ValueError("oracle reports must be unplanted --full-document replays")
        for outcome in report.outcomes:
            if not 0 <= outcome.item_index < len(items) or not outcome.option_verdicts:
                continue
            item = items[outcome.item_index]
            if (item.candidate.stem, item.document_id) != (outcome.stem, outcome.document_id):
                continue
            found[outcome.item_index] = [
                (v.status, list(v.evidence_passage_ids)) for v in outcome.option_verdicts
            ]
    return found


async def _questions(
    items: Sequence[ReplayItem],
    documents: dict[str, Document],
    embeddings: Embeddings,
) -> list[_Question]:
    """Unplanted items with the dense ranking of each option query (one call per document)."""
    questions: list[_Question] = []
    for document_id, document in documents.items():
        index = await PassageIndex.build(document, embeddings)
        selected = [
            (i, item)
            for i, item in enumerate(items)
            if item.document_id == document_id and item.defect is None
        ]
        queries = [
            f"{item.candidate.stem} {option}"
            for _, item in selected
            for option in item.candidate.options
        ]
        vectors = iter(await index.embed_many(queries)) if queries else iter([])
        for i, item in selected:
            candidate = item.candidate
            dense = tuple(
                tuple(pid for pid, _ in index.search(next(vectors), index.size))
                for _ in candidate.options
            )
            questions.append(
                _Question(
                    item_index=i,
                    accepted=item.reference_accepted,
                    reference_codes=tuple(item.reference_codes),
                    document_id=document_id,
                    stem=candidate.stem,
                    options=tuple(candidate.options),
                    correct=frozenset(candidate.correct_indices),
                    citations=tuple(
                        _Citation(c.passage_id, c.quote, tuple(c.supports_options))
                        for c in candidate.citations
                    ),
                    dense=dense,
                )
            )
    return sorted(questions, key=lambda q: q.item_index)


def retrieval_stem(day: date, suite: str, source_stems: Sequence[str]) -> str:
    digest = hashlib.sha256("\n".join(sorted(source_stems)).encode()).hexdigest()[:8]
    return f"{day.isoformat()}_retrieval_{suite}_{digest}"


async def run_retrieval_check(
    *,
    sources: Sequence[Path],
    suite: str,
    settings: Settings,
    embeddings: TrackableEmbeddings,
    out_dir: Path,
    oracle: Sequence[Path] = (),
    ks: Sequence[int] = DEFAULT_KS,
    windows: Sequence[int] = WINDOWS,
    seed: int = 0,
    today: date | None = None,
    datasets_dir: Path = DATASETS_DIR,
) -> RetrievalReport:
    """Measure the evidence recall of the recorded candidates of ``sources``.

    The main tables cover the questions the reference verifier accepted; ``rejected_rows`` the
    candidates it rejected (all, and those rejected on ``key_exact``). Embeds every passage and
    every "stem + option" query (the only paid calls), then ranks offline. Windows of
    ``windows`` passages are drawn with ``random.Random(f"{seed}:{i}:{w}")`` for item ``i``.
    ``oracle`` takes ``replay-verifier --full-document`` reports of the same sources. Writes
    ``<date>_retrieval_<suite>_<digest>.{json,md}`` to ``out_dir``.
    """
    stems, reports = read_reports(sources)
    items = extract_replay_items(reports)
    documents = recorded_documents(
        [report for _, report in reports],
        [item.document_id for item in items],
        suite,
        settings,
        datasets_dir,
    )
    oracle_reports = [
        ReplayReport.model_validate_json(path.read_text(encoding="utf-8")) for path in oracle
    ]
    verdicts = oracle_verdicts(oracle_reports, items)
    tracker = CostTracker()
    with tracked(tracker):
        candidates = await _questions(
            items, documents, cast("Embeddings", embeddings.with_tracker(tracker))
        )
    questions = [q for q in candidates if q.accepted]
    rejected = [q for q in candidates if not q.accepted]

    def full(selected: Iterable[_Question]) -> list[tuple[_Question, Document, Sequence[str]]]:
        return [
            (q, documents[q.document_id], [p.id for p in documents[q.document_id].passages])
            for q in selected
        ]

    rows: list[RecallRow] = []
    scopes = ["all", *dict.fromkeys(q.document_id for q in questions)]
    for scope in scopes:
        selected = [q for q in questions if scope in ("all", q.document_id)]
        for method in METHODS:
            rows.extend(_recall_row(scope, method, k, full(selected)) for k in ks)

    rejected_rows: list[RecallRow] = []
    for scope, subset in (
        ("rejected", rejected),
        ("rejected:key_exact", [q for q in rejected if "key_exact" in q.reference_codes]),
    ):
        for method in METHODS:
            rejected_rows.extend(_recall_row(scope, method, k, full(subset)) for k in ks)

    window_rows: list[RecallRow] = []
    for size in windows:
        entries: list[tuple[_Question, Document, Sequence[str]]] = []
        for question in questions:
            document = documents[question.document_id]
            rng = random.Random(f"{seed}:{question.item_index}:{size}")  # noqa: S311 - not crypto
            pool = window_around(document, question.cited, size, rng)
            if pool is not None:
                entries.append((question, document, pool))
        for method in METHODS:
            window_rows.extend(_recall_row(str(size), method, k, entries) for k in ks)

    per_document = Counter(q.document_id for q in questions)
    report = RetrievalReport(
        date=(today or date.today()).isoformat(),
        suite=suite,
        embeddings_model=settings.models.embeddings,
        sources=stems,
        oracle_sources=[path.stem for path in oracle],
        spent_usd=tracker.breakdown().total_usd,
        questions=len(questions),
        rejected_questions=len(rejected),
        documents={
            document_id: {
                "passages": len(document.passages),
                "chars": len(document.text),
                "questions": per_document[document_id],
            }
            for document_id, document in documents.items()
        },
        ks=list(ks),
        rows=rows,
        rejected_rows=rejected_rows,
        windows=window_rows,
        oracle=_oracle_rows(candidates, documents, verdicts, ks),
        oracle_questions=sum(q.item_index in verdicts for q in candidates),
    )
    write_retrieval_reports(report, out_dir)
    return report


def write_retrieval_reports(report: RetrievalReport, out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = retrieval_stem(date.fromisoformat(report.date), report.suite, report.sources)
    (out_dir / f"{stem}.json").write_text(
        json.dumps(report.model_dump(mode="json"), sort_keys=True, indent=2, ensure_ascii=False)
        + "\n",
        encoding="utf-8",
    )
    (out_dir / f"{stem}.md").write_text(retrieval_to_markdown(report), encoding="utf-8")


def _rate(value: float | None) -> str:
    return "n/d" if value is None else _pct(value)


def _num(value: float | None, digits: int = 1) -> str:
    return "n/d" if value is None else f"{value:,.{digits}f}".replace(",", " ")


def _recall_table(rows: Sequence[RecallRow], first: str) -> list[str]:
    return _table(
        [
            first,
            "Méthode",
            "k",
            "Questions",
            "Citations trouvées",
            "Questions couvertes",
            "Bonne réponse trouvée par sa requête",
            "Passages envoyés",
            "Caractères envoyés",
            "Caractères du document",
        ],
        [
            [
                f"`{row.scope}`",
                row.method,
                str(row.k),
                str(row.questions),
                _rate(row.citation_recall),
                _rate(row.questions_covered),
                _rate(row.option_recall),
                _num(row.evidence_passages),
                _num(row.evidence_chars, 0),
                _num(row.pool_chars, 0),
            ]
            for row in rows
        ],
    )


def retrieval_to_markdown(report: RetrievalReport) -> str:
    lines = [
        f"# Rappel des preuves du vérifieur, suite `{report.suite}`",
        "",
        f"- Date : {report.date}",
        f"- Modèle d'embeddings : `{report.embeddings_model}`",
        "- Sources : " + ", ".join(f"`{s}`" for s in report.sources),
        f"- Questions acceptées analysées : {report.questions}",
        f"- Candidates rejetées analysées : {report.rejected_questions}",
        f"- Coût (embeddings) : {report.spent_usd:.6f} $",
        "",
        "Une citation est trouvée si son passage, ou un autre passage qui contient l'extrait, "
        "figure dans l'union des k premiers passages des requêtes « énoncé + option ». Les "
        "passages cités sont toujours fournis au vérifieur à part : une citation manquée ne le "
        "prive donc pas de cette preuve, mais mesure ce que la recherche retrouve seule.",
        "",
        "## Documents",
        "",
        *_table(
            ["Document", "Passages", "Caractères", "Questions"],
            [
                [f"`{d}`", str(v["passages"]), str(v["chars"]), str(v["questions"])]
                for d, v in report.documents.items()
            ],
        ),
        "## Documents réels",
        "",
        *_recall_table(report.rows, "Portée"),
        "## Candidates rejetées par le vérifieur de référence",
        "",
        f"{report.rejected_questions} candidates, toutes, puis celles rejetées sur `key_exact`. "
        "Une recherche qui retrouve moins bien leurs citations que celles des questions "
        "acceptées suggère que des preuves manquées causent des rejets.",
        "",
        *_recall_table(report.rejected_rows, "Portée"),
        "## Fenêtres de passages (documents plus courts simulés)",
        "",
        "Chaque question est rejouée sur une fenêtre de N passages contigus qui contient tous ses "
        "passages cités, à une position tirée au hasard ; les questions dont les citations "
        "débordent la fenêtre en sont exclues, comme les documents qui ne la dépassent pas.",
        "",
        *_recall_table(report.windows, "Fenêtre (passages)"),
    ]
    lines += ["## Preuves du vérifieur en mode document entier", ""]
    if report.oracle:
        lines += [
            f"Rapports : {', '.join(f'`{s}`' for s in report.oracle_sources)} "
            f"({report.oracle_questions} questions et candidates). Pour chaque verdict d'option, "
            "les passages "
            "que le vérifieur cite comme preuve hors des passages cités de la question : part "
            "présente dans les k premiers passages (borne basse : un passage voisin peut porter "
            "le même fait).",
            "",
            *_table(
                [
                    "Méthode",
                    "k",
                    "Verdict",
                    "Verdicts",
                    "Passages",
                    "Passages présents",
                    "Verdicts entièrement couverts",
                ],
                [
                    [
                        row.method,
                        str(row.k),
                        row.status,
                        str(row.verdicts),
                        str(row.passages),
                        _rate(row.recall),
                        _rate(row.verdicts_covered),
                    ]
                    for row in report.oracle
                ],
            ),
        ]
    else:
        lines += ["Aucun rapport fourni.", ""]
    return "\n".join(lines)

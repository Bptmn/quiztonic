import re

from quiztonic.domain.document import Document, DocumentStats, Page, Passage, Section
from quiztonic.generation.generator import format_passage
from quiztonic.generation.schemas import CandidateCitation, CandidateQuestion
from quiztonic.generation.verifier import format_question, gather_evidence
from quiztonic.retrieval.index import PassageIndex
from tests.support.fakes import FakeEmbeddings

_BLOCK_ID = re.compile(r'<passage id="([^"]+)"')


def test_format_passage_without_page(document: Document) -> None:
    block = format_passage(document, "p-0002")
    assert block == f'<passage id="p-0002">{document.passage_text("p-0002")}</passage>'


def test_format_passage_with_page() -> None:
    text = "Le noyau contient l'ADN de la cellule."
    doc = Document(
        text=text,
        source_type="pdf",
        pages=[Page(number=3, start=0, end=len(text), origin="text_layer")],
        sections=[Section(id="s-001", title=None, level=0, start=0, end=len(text))],
        passages=[
            Passage(
                id="p-0007",
                start=0,
                end=len(text),
                page_start=3,
                page_end=3,
                section_id="s-001",
                origin="text_layer",
            )
        ],
        language="fr",
        fingerprint="f",
        stats=DocumentStats(pages=3, chars=len(text), skipped_pages=[]),
    )
    assert format_passage(doc, "p-0007") == f'<passage id="p-0007" page="3">{text}</passage>'


async def test_gather_evidence_searches_whole_document_per_option(
    index: PassageIndex, document: Document
) -> None:
    blocks = await gather_evidence(
        index,
        document,
        "Quel phénomène décrit-on ?",
        [
            "La photosynthèse des plantes vertes et la chlorophylle",
            "Les éruptions du volcan et le magma",
            "La prise de la Bastille en 1789",
            "Les courants marins des océans",
        ],
    )
    ids = [_BLOCK_ID.match(block).group(1) for block in blocks]  # type: ignore[union-attr]
    assert len(ids) == len(set(ids)) and len(ids) <= 12
    assert ids == sorted(ids, key=lambda pid: [p.id for p in document.passages].index(pid))
    assert {"p-0001", "p-0002", "p-0003", "p-0012"} <= set(ids)
    assert all(
        block == format_passage(document, pid) for block, pid in zip(blocks, ids, strict=True)
    )


class _CountingEmbeddings(FakeEmbeddings):
    def __init__(self) -> None:
        self.calls: list[str] = []

    async def aembed_documents(self, texts: list[str]) -> list[list[float]]:
        self.calls.append(f"documents:{len(texts)}")
        return await super().aembed_documents(texts)

    async def aembed_query(self, text: str) -> list[float]:
        self.calls.append("query")
        return await super().aembed_query(text)


async def test_gather_evidence_embeds_all_option_queries_in_one_call(document: Document) -> None:
    embeddings = _CountingEmbeddings()
    index = await PassageIndex.build(document, embeddings)
    embeddings.calls.clear()
    await gather_evidence(index, document, "Quel phénomène ?", ["a", "b", "c", "d"])
    assert embeddings.calls == ["documents:4"]


async def test_gather_evidence_respects_k(index: PassageIndex, document: Document) -> None:
    blocks = await gather_evidence(index, document, "volcan", ["magma", "lave"], k=1)
    assert 1 <= len(blocks) <= 2


def test_format_question_states_options_and_declared_key() -> None:
    q = CandidateQuestion(
        type="multiple",
        stem="Quel organite produit l'énergie ?",
        options=["La mitochondrie", "Le noyau", "Le chloroplaste", "La membrane"],
        correct_indices=[0, 2],
        explanation="",
        citations=[CandidateCitation(passage_id="p-0001", quote="x", supports_options=[0, 2])],
    )
    text = format_question(q)
    assert "Quel organite produit l'énergie ?" in text
    assert "0) La mitochondrie" in text and "3) La membrane" in text
    assert "Correct indices: [0, 2]" in text and "multiple" in text

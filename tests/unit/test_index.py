import pytest

from quiztonic.domain.document import Document, DocumentStats, Passage, Section
from quiztonic.domain.errors import UpstreamUnavailable
from quiztonic.retrieval.index import PassageIndex
from tests.support.fakes import FakeEmbeddings

TEXTS = [
    "photosynthèse chlorophylle lumière plante",
    "volcan magma éruption lave",
    "photosynthèse glucose dioxyde carbone",
    "révolution française bastille 1789",
]


def _doc() -> Document:
    text = ""
    passages: list[Passage] = []
    for i, t in enumerate(TEXTS, start=1):
        passages.append(
            Passage(
                id=f"p-{i:04d}",
                start=len(text),
                end=len(text) + len(t),
                page_start=None,
                page_end=None,
                section_id="s-0001",
                origin="text_layer",
            )
        )
        text += t + "\n"
    return Document(
        text=text,
        source_type="text",
        pages=[],
        sections=[Section(id="s-0001", title=None, level=0, start=0, end=len(text))],
        passages=passages,
        language="fr",
        fingerprint="f",
        stats=DocumentStats(pages=1, chars=len(text), skipped_pages=[]),
    )


async def test_index_search_respects_allowed_and_exclude() -> None:
    idx = await PassageIndex.build(_doc(), FakeEmbeddings())
    query = await idx.embed("photosynthèse chlorophylle")
    hits = idx.search(query, k=3, allowed={"p-0001", "p-0002"})
    assert {pid for pid, _ in hits} <= {"p-0001", "p-0002"}
    assert hits[0][0] == "p-0001"
    hits = idx.search(query, k=4, exclude={"p-0001"})
    assert "p-0001" not in {pid for pid, _ in hits}
    assert len(hits) == 3
    assert [s for _, s in hits] == sorted((s for _, s in hits), reverse=True)


async def test_index_search_without_filters_ranks_best_first() -> None:
    idx = await PassageIndex.build(_doc(), FakeEmbeddings())
    hits = idx.search(await idx.embed("photosynthèse"), k=2)
    assert {pid for pid, _ in hits} == {"p-0001", "p-0003"}
    assert idx.search(await idx.embed("x"), k=2, allowed=set()) == []


async def test_vector_is_normalized_and_centroid_is_normalized_mean() -> None:
    idx = await PassageIndex.build(_doc(), FakeEmbeddings())
    v = idx.vector("p-0001")
    assert sum(x * x for x in v) == pytest.approx(1.0)
    c = idx.centroid(["p-0001", "p-0002"])
    assert sum(x * x for x in c) == pytest.approx(1.0)
    mean = [(a + b) / 2 for a, b in zip(v, idx.vector("p-0002"), strict=True)]
    norm = sum(x * x for x in mean) ** 0.5
    assert c == pytest.approx([x / norm for x in mean])
    with pytest.raises(KeyError):
        idx.vector("p-9999")


class _ShortEmbeddings(FakeEmbeddings):
    """Returns one vector fewer than asked, in one long row (a reshape would hide it)."""

    async def aembed_documents(self, texts: list[str]) -> list[list[float]]:
        vectors = await super().aembed_documents(texts)
        return vectors[:-1]


async def test_index_build_rejects_a_vector_count_mismatch() -> None:
    with pytest.raises(UpstreamUnavailable, match="3 vectors for 4 passages"):
        await PassageIndex.build(_doc(), _ShortEmbeddings())


async def test_index_embed_many_uses_one_documents_call() -> None:
    calls: list[list[str]] = []

    class Recording(FakeEmbeddings):
        async def aembed_documents(self, texts: list[str]) -> list[list[float]]:
            calls.append(texts)
            return await super().aembed_documents(texts)

    idx = await PassageIndex.build(_doc(), Recording())
    vectors = await idx.embed_many(["volcan", "bastille"])
    assert calls[1:] == [["volcan", "bastille"]]
    assert vectors == [await idx.embed("volcan"), await idx.embed("bastille")]

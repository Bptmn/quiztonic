import hashlib
import textwrap

import pytest

from quiztonic.config import Limits
from quiztonic.domain.errors import DocumentTooLong, DocumentTooShort
from quiztonic.ingestion.sources import FileSource, TextSource, ingest
from tests.support.timing import assert_fast

PARAGRAPH = (
    "La photosynthèse est le processus par lequel les plantes vertes transforment la "
    "lumière du soleil en énergie chimique. Pendant la phase claire, la chlorophylle "
    "absorbe les photons et produit de l'ATP et du NADPH. "
)


def test_ingest_text_limits():
    with pytest.raises(DocumentTooShort) as short:
        ingest(TextSource(text="court", format="plain"), Limits())
    assert "5" in short.value.detail and "500" in short.value.detail
    with pytest.raises(DocumentTooLong) as long:
        ingest(TextSource(text="a " * 200_000, format="plain"), Limits())
    assert "250000" in long.value.detail


def test_ingest_limits_use_normalized_length():
    # 400 non-breaking-space-separated words normalise to far fewer chars than raw.
    raw = "x" + "\u00a0\u00a0\u00a0" * 200
    with pytest.raises(DocumentTooShort):
        ingest(TextSource(text=raw, format="plain"), Limits())


def test_ingest_markdown_document():
    raw = "# Photosynthèse\n\n" + PARAGRAPH * 6 + "\n## Détails\n\n" + PARAGRAPH * 6
    doc = ingest(TextSource(text=raw, format="markdown"), Limits())
    assert doc.source_type == "markdown"
    assert doc.language == "fr"
    assert doc.pages == []
    assert len(doc.sections) == 2
    assert doc.passages
    assert doc.stats.chars == len(doc.text)
    assert doc.stats.pages == 0 and doc.stats.skipped_pages == []
    assert doc.fingerprint == hashlib.sha256(raw.encode("utf-8")).hexdigest()
    assert doc.text.startswith("# Photosynthèse\n\n")
    assert all(p.page_start is None for p in doc.passages)


def test_ingest_plain_text_single_section():
    raw = PARAGRAPH * 8
    doc = ingest(TextSource(text=raw, format="plain"), Limits())
    assert doc.source_type == "text"
    assert len(doc.sections) == 1
    assert doc.sections[0].start == 0 and doc.sections[0].end == len(doc.text)


def test_ingest_text_with_lone_surrogate():
    raw = PARAGRAPH * 6 + "Un caract\ud800re cassé."
    doc = ingest(TextSource(text=raw, format="plain"), Limits())
    assert "�" in doc.text
    doc.text.encode("utf-8")
    assert doc.fingerprint == hashlib.sha256(raw.encode("utf-8", "surrogatepass")).hexdigest()


def test_plain_text_keeps_list_items_and_one_paragraph_per_line() -> None:
    # Wrapped text: list items keep their line (lines.py); Markdown is not concerned.
    wrapped = "\n".join(textwrap.wrap(PARAGRAPH * 6, width=72))
    raw = f"{wrapped}\nIngrédients :\n- farine\n- sucre"
    doc = ingest(TextSource(text=raw, format="plain"), Limits())
    assert doc.text.endswith(f"{PARAGRAPH.strip()}\nIngrédients :\n- farine\n- sucre")
    assert doc.text.count("\n") == 3
    # One paragraph per line, as copied from a web page: every newline is kept.
    raw = "\n".join([PARAGRAPH.strip()] * 6)
    doc = ingest(TextSource(text=raw, format="plain"), Limits())
    assert doc.text == raw
    assert all(doc.text[p.start - 1] == "\n" for p in doc.passages if p.start)


@pytest.mark.parametrize(
    ("source", "before"),
    [
        (TextSource(text="\ufdfa" * 500_000, format="plain"), "2.3 s"),  # 9 million in NFKC
        (FileSource(data=("\ufdfa" * 6_600_000).encode(), filename="a.txt"), "36 s, 3 GB"),
        (FileSource(data=b"word " * 4_000_000, filename="a.txt"), "3.9 s"),  # 20 MB
        (TextSource(text="<p>" + "\ufdfa" * 400_000 + "</p>", format="plain"), "2 s"),  # HTML
    ],
    ids=["expanding-json", "expanding-upload", "long-upload", "html"],
)
def test_texts_too_long_to_end_under_the_maximum_are_413_before_normalizing(
    source: TextSource | FileSource, before: str
) -> None:
    # The message says the refusal came before normalizing; the old path normalized first.
    with pytest.raises(DocumentTooLong, match=r"before cleaning|compatibility characters"):
        assert_fast(lambda: ingest(source, Limits()), before=before)


def test_pasted_html_is_judged_on_its_text_not_on_its_markup() -> None:
    # A page saved whole holds its pictures inline: far more markup than text, as a fetched
    # page may, which is judged on its extracted text too.
    picture = "<img src='data:image/png;base64," + "A" * 4_100_000 + "'>"
    article = f"<article><h1>Titre</h1><p>{PARAGRAPH * 4}</p></article>"
    page = f"<html><body>{picture}{article}</body></html>"
    document = ingest(TextSource(text=page, format="plain"), Limits())
    assert document.source_type == "html"
    assert "photosynthèse" in document.text

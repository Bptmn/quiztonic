"""Generate the public demo's quizzes (docs/deployment.md#a-demo-instance): paid, run once.

Each quiz is made by QuizTonic itself from one Wikipedia article read by address, exactly as the
API would, then written as JSON to ``src/quiztonic/api/demo_quizzes/``, which the demo instance
loads into its memory at every reset (``api/demo.py``). Every quote is checked against the text
QuizTonic read before the file is written. About $0.02 a quiz; untraced.

    uv run --env-file .env python scripts/make_demo_quizzes.py [slug ...]

With slugs, only those quizzes are (re)generated; the others stay as they are.

The committed quizzes are then curated by hand (docs/deployment.md#a-demo-instance): weak questions
removed, the best first, each file's ``curation`` entry saying what changed and why. A regenerated
quiz starts uncurated, so curate it again before committing it.
"""

import asyncio
import json
import os
import sys
import uuid
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import quote, urlsplit

os.environ["LANGSMITH_TRACING"] = "false"  # C-29: never traced, whatever .env says

import httpx

from quiztonic.config import Settings
from quiztonic.domain.document import Document, OcrTranscripts
from quiztonic.domain.options import Focus, QuizOptions
from quiztonic.domain.sources import UrlSource
from quiztonic.ingestion.sources import ingest_page
from quiztonic.ingestion.web import PageFetcher
from quiztonic.wiring import open_wiring

OUT = Path(__file__).resolve().parents[1] / "src/quiztonic/api/demo_quizzes"

# slug, language, article title on its Wikipedia, the title the demo lists it under; in the
# order the demo lists them (the file of the n-th is ``NN-slug.json``, and the demo lists files in
# name order), English and French alternating, the strongest quiz first.
ARTICLES: list[tuple[str, str, str, str]] = [
    ("apollo-11", "en", "Apollo 11", "Apollo 11"),
    ("photosynthese", "fr", "Photosynthèse", "La photosynthèse"),
    ("great-barrier-reef", "en", "Great Barrier Reef", "The Great Barrier Reef"),
    ("systeme-solaire", "fr", "Système solaire", "Le Système solaire"),
    ("ada-lovelace", "en", "Ada Lovelace", "Ada Lovelace"),
    ("tour-eiffel", "fr", "Tour Eiffel", "La tour Eiffel"),
    ("honey-bee", "en", "Honey bee", "Honey bees"),
    ("revolution-francaise", "fr", "Révolution française", "La Révolution française"),
    ("volcano", "en", "Volcano", "Volcanoes"),
    ("marie-curie", "fr", "Marie Curie", "Marie Curie"),
]


# Sections that list sources rather than tell the subject: a question on a book list or a
# footnote is a poor showcase, so the quiz is focused on every other section.
APPARATUS = {
    "notes",
    "references",
    "notes et références",
    "références",
    "bibliographie",
    "further reading",
    "external links",
    "liens externes",
    "see also",
    "voir aussi",
    "sources",
    "citations",
    "works cited",
    "general and cited sources",
    "articles connexes",
    "annexes",
    "filmographie",
    "discographie",
    "in popular culture",
    "dans la culture populaire",
    "documentaires",
    "ouvrages",
    "bibliography",
    "notes and references",
    "footnotes",
}


def content_sections(document: Document) -> list[str]:
    """The titles of the sections outside the reference apparatus and its subsections."""
    kept: list[str] = []
    skip_below: int | None = None
    for section in document.sections:
        if skip_below is not None and section.level > skip_below:
            continue
        skip_below = None
        title = (section.title or "").strip()
        if title.lower() in APPARATUS:
            skip_below = section.level
            continue
        if title:
            kept.append(title)
    return kept


def page_url(language: str, article: str) -> str:
    return f"https://{language}.wikipedia.org/wiki/{quote(article.replace(' ', '_'))}"


async def revision_of(client: httpx.AsyncClient, language: str, article: str) -> int:
    """The id of the article's current revision, recorded for the attribution."""
    response = await client.get(
        f"https://{language}.wikipedia.org/w/api.php",
        params={
            "action": "query",
            "prop": "revisions",
            "rvprop": "ids",
            "titles": article,
            "format": "json",
            "formatversion": "2",
        },
        headers={"User-Agent": "QuizTonic demo data builder"},
    )
    response.raise_for_status()
    return int(response.json()["query"]["pages"][0]["revisions"][0]["revid"])


async def main(selected: set[str]) -> None:
    settings = Settings()
    settings = settings.model_copy(
        update={"limits": settings.limits.model_copy(update={"max_chars": 400_000})}
    )
    OUT.mkdir(parents=True, exist_ok=True)
    total = 0.0
    async with open_wiring(settings) as wiring, httpx.AsyncClient(timeout=20) as client:
        for position, (slug, language, article, title) in enumerate(ARTICLES, start=1):
            if selected and slug not in selected:
                continue
            url = page_url(language, article)
            read: list[Document] = []

            def keep(document: Document, _ocr: OcrTranscripts | None, read=read) -> None:
                read.append(document)

            revision = await revision_of(client, language, article)
            page = await PageFetcher(settings.web).fetch(url)
            sections = content_sections(ingest_page(page, settings.limits))
            result = await wiring.service.generate(
                UrlSource(url=url),
                QuizOptions(  # type: ignore[arg-type]
                    count=10, language=language, focus=Focus(sections=sections)
                ),
                request_id=f"demo-{slug}",
                trace_id=uuid.uuid7(),
                api_key_id="demo-builder",
                on_document=keep,
            )
            text = read[0].text
            for question in result.quiz.questions:
                for citation in question.citations:
                    if text[citation.char_start : citation.char_end] != citation.quote:
                        sys.exit(f"{slug}: a quote of {question.id} does not match the page text")
            levels = sorted({q.difficulty for q in result.quiz.questions})
            cost = result.report.cost.total_usd
            total += cost
            record = {
                "title": title,
                "source_kind": "url",
                "source": {
                    "url": url,
                    "site": urlsplit(url).netloc,
                    "revision": revision,
                    "retrieved": datetime.now(UTC).date().isoformat(),
                    "licence": "CC BY-SA 4.0",
                },
                "result": result.model_dump(mode="json"),
            }
            for stale in OUT.glob(f"[0-9][0-9]-{slug}.json"):
                stale.unlink()  # its place in ARTICLES may have changed
            path = OUT / f"{position:02d}-{slug}.json"
            path.write_text(json.dumps(record, ensure_ascii=False, indent=1) + "\n", "utf-8")
            print(
                f"{slug}: {len(result.quiz.questions)} questions, levels {levels}, "
                f"${cost:.4f}, warnings {result.report.warnings}"
            )
    print(f"total ${total:.4f}")
    write_licence()


def write_licence() -> None:
    """Write ``LICENSE.md`` beside the quizzes: the licence and attribution of each source."""
    rows = []
    for path in sorted(OUT.glob("*.json")):
        record = json.loads(path.read_text("utf-8"))
        source = record["source"]
        rows.append(
            f"| `{path.name}` | {record['title']} | <{source['url']}> | {source['revision']} "
            f"| {source['retrieved']} |"
        )
    OUT.joinpath("LICENSE.md").write_text(LICENCE_HEAD + "\n".join(rows) + "\n", "utf-8")


LICENCE_HEAD = """# Demo quizzes: licence and attribution

The quizzes in this folder were generated by QuizTonic (`scripts/make_demo_quizzes.py`) from the
Wikipedia articles below, read by address at the revision given. Their questions, options,
explanations and quotes are derived from those articles, so they are distributed, like them,
under the [Creative Commons Attribution-ShareAlike 4.0 licence](https://creativecommons.org/licenses/by-sa/4.0/)
(CC BY-SA 4.0). The articles' authors are listed in each article's history on Wikipedia.

These files are data, loaded by the public demo instance (`api/demo.py`); the code of QuizTonic
keeps its own licence.

| File | Title | Source article | Revision | Retrieved |
|---|---|---|---|---|
"""


if __name__ == "__main__":
    asyncio.run(main(set(sys.argv[1:])))

"""The same content in several formats: text PDF, DOCX, PPTX, HTML page and scanned PDF.

The benchmark keeps, for a few documents, one file per format that QuizTonic reads now or will
read in phase P1 (docs/product.md#9-constraints), all made from one structured Markdown source.
Measuring the same questions on each format then isolates the cost of the format itself. The files
are generated once, reviewed and committed with their SHA-256 (``quiztonic quality
build-variants``): the scan noise of Pillow is not seeded and rendering libraries change, so
regenerating is not a way to reproduce them, only to build the next version.

The Markdown here is the small subset the benchmark sources use: ``#`` to ``###`` headings,
paragraphs, ``-`` and ``1.`` list items, pipe tables, ``**bold**`` and ``*italic*``.
"""

import json
import re
from dataclasses import dataclass
from html import escape
from typing import TYPE_CHECKING, Any

from evals.corpus import generate, ooxml

if TYPE_CHECKING:
    from evals.bench.manifest import BenchDocument, Benchmark

Truth = str | dict[str, str] | None

_HEADING = re.compile(r"^(#{1,3})\s+(.*)$")
_ORDERED = re.compile(r"^\d+\.\s+(.*)$")
_SENTENCE = re.compile(r"(?<=[.!?])\s+(?=[A-ZÀ-ÖØ-Þ«\"(])")
_KINDS = {1: "title", 2: "h1", 3: "h2"}


@dataclass(frozen=True)
class Variant:
    data: bytes
    truth: Truth = None


def parse_markdown(markdown: str) -> list[ooxml.Block]:
    """Blocks of the Markdown subset: headings, paragraphs, list items and tables."""
    blocks: list[ooxml.Block] = []
    paragraph: list[str] = []
    table: list[tuple[str, ...]] = []

    def flush() -> None:
        if paragraph:
            blocks.append(ooxml.Block("p", " ".join(paragraph)))
            paragraph.clear()
        if table:
            blocks.append(ooxml.Block("table", rows=tuple(table)))
            table.clear()

    for raw in markdown.splitlines():
        line = raw.strip()
        if not line:
            flush()
            continue
        if line.startswith("|"):
            if paragraph:
                flush()
            if re.fullmatch(r"\|[\s:|-]+\|", line):
                continue
            table.append(tuple(cell.strip() for cell in line.strip("|").split("|")))
            continue
        if table:
            flush()
        heading = _HEADING.match(line)
        ordered = _ORDERED.match(line)
        if heading:
            flush()
            # _KINDS values are valid Block kinds, typed as plain str
            blocks.append(ooxml.Block(_KINDS[len(heading.group(1))], heading.group(2)))  # type: ignore[arg-type]
        elif line.startswith("- "):
            flush()
            blocks.append(ooxml.Block("ul", line[2:]))
        elif ordered:
            flush()
            blocks.append(ooxml.Block("ol", ordered.group(1)))
        else:
            paragraph.append(line)
    flush()
    return blocks


def markdown_from_text(text: str) -> str:
    """Structure a plain text: first line as title, short unpunctuated lines as headings.

    Lines already starting with ``#`` (the ``mini`` PDF sources) move one level down.
    """
    lines = text.strip().splitlines()
    out = [f"# {lines[0].strip()}"]
    for raw in lines[1:]:
        line = raw.strip()
        if line.startswith("#"):
            out.append("#" + line)
        elif line and len(line) <= 70 and not re.search(r"[.!?:;,»)]$", line):
            out.append(f"## {line}")
        else:
            out.append(line)
    return "\n".join(out).strip() + "\n"


def _plain(text: str) -> str:
    return text.replace("**", "").replace("*", "")


def _inline_html(text: str) -> str:
    html = escape(text, quote=False)
    html = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", html)
    return re.sub(r"\*([^*]+)\*", r"<em>\1</em>", html)


_BOILERPLATE: dict[str, dict[str, Any]] = {
    "fr": {
        "site": "Plateforme de cours",
        "nav": ("Tous les cours", "Mon espace", "Connexion"),
        "aside": "À lire aussi",
        "related": ("Méthodologie : réussir un QCM", "Fiches de révision de l'année"),
        "footer": "© 2026 Plateforme de cours · Mentions légales · Ce site utilise des cookies "
        "de mesure d'audience.",
    },
    "en": {
        "site": "Course platform",
        "nav": ("All courses", "My space", "Sign in"),
        "aside": "Read next",
        "related": ("How to revise for a quiz", "Revision sheets for the year"),
        "footer": "© 2026 Course platform · Legal notice · This site uses audience-measurement "
        "cookies.",
    },
}


def html_page(markdown: str, *, title: str, language: str) -> Variant:
    """A web page: the course in ``<article>``, inside a site header, an aside and a footer.

    The boilerplate is the noise a P1 HTML adapter has to drop; the truth is the Markdown.
    """
    words = _BOILERPLATE[language]
    body: list[str] = []
    open_list: str | None = None
    for block in parse_markdown(markdown):
        tag = {"ul": "ul", "ol": "ol"}.get(block.kind)
        if open_list and tag != open_list:
            body.append(f"</{open_list}>")
            open_list = None
        if tag and open_list is None:
            body.append(f"<{tag}>")
            open_list = tag
        if block.kind in ("title", "h1", "h2"):
            level = {"title": 1, "h1": 2, "h2": 3}[block.kind]
            body.append(f"<h{level}>{_inline_html(block.text)}</h{level}>")
        elif tag:
            body.append(f"<li>{_inline_html(block.text)}</li>")
        elif block.kind == "table":
            head, *rows = block.rows
            cells = "".join(f"<th>{_inline_html(c)}</th>" for c in head)
            lines = "".join(
                "<tr>" + "".join(f"<td>{_inline_html(c)}</td>" for c in row) + "</tr>"
                for row in rows
            )
            body.append(f"<table><thead><tr>{cells}</tr></thead><tbody>{lines}</tbody></table>")
        else:
            body.append(f"<p>{_inline_html(block.text)}</p>")
    if open_list:
        body.append(f"</{open_list}>")
    nav = "".join(f'<li><a href="#">{escape(item)}</a></li>' for item in words["nav"])
    related = "".join(f'<li><a href="#">{escape(item)}</a></li>' for item in words["related"])
    page = (
        f'<!DOCTYPE html>\n<html lang="{language}">\n<head>\n<meta charset="utf-8">\n'
        f"<title>{escape(_plain(title))} · {escape(words['site'])}</title>\n"
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        "<style>body{font-family:sans-serif;max-width:46rem;margin:auto;line-height:1.5}"
        "table{border-collapse:collapse}td,th{border:1px solid #999;padding:.2rem .5rem}</style>\n"
        f'</head>\n<body>\n<header><a href="#">{escape(words["site"])}</a>'
        f"<nav><ul>{nav}</ul></nav></header>\n<main>\n<article>\n"
        + "\n".join(body)
        + f"\n</article>\n<aside><h2>{escape(words['aside'])}</h2><ul>{related}</ul></aside>\n"
        f"</main>\n<footer><p>{escape(words['footer'])}</p></footer>\n</body>\n</html>\n"
    )
    return Variant(page.encode("utf-8"), markdown)


def docx_file(markdown: str, *, title: str, language: str) -> Variant:
    """A DOCX with real heading, list and table styles (French style ids for French)."""
    data = ooxml.docx_document(parse_markdown(markdown), title=title, french=language == "fr")
    return Variant(data, markdown)


_SLIDE_BULLETS = 5
_SLIDE_CHARS = 560


def _slides(blocks: list[ooxml.Block], title: str, language: str) -> list[ooxml.Slide]:
    slides: list[ooxml.Slide] = []
    subtitle = "Cours" if language == "fr" else "Course"
    suite = "suite" if language == "fr" else "continued"
    current = title
    bullets: list[str] = []

    def emit() -> None:
        chunk: list[str] = []
        size = 0
        continued = False
        for bullet in bullets:
            if chunk and (len(chunk) == _SLIDE_BULLETS or size + len(bullet) > _SLIDE_CHARS):
                slides.append(
                    ooxml.Slide(f"{current} ({suite})" if continued else current, tuple(chunk))
                )
                chunk, size, continued = [], 0, True
            chunk.append(bullet)
            size += len(bullet)
        if chunk:
            slides.append(
                ooxml.Slide(f"{current} ({suite})" if continued else current, tuple(chunk))
            )
        bullets.clear()

    first = next((b for b in blocks if b.kind == "p"), None)
    lead_block = first if first is not None and first.text.startswith("*") else None
    for block in blocks:
        if block.kind == "title" or block is lead_block:
            continue
        if block.kind in ("h1", "h2"):
            emit()
            current = _plain(block.text)
        elif block.kind == "table":
            emit()
            rows = tuple(tuple(_plain(c) for c in row) for row in block.rows)
            slides.append(ooxml.Slide(current, table=rows))
        elif block.kind in ("ul", "ol"):
            bullets.append(_plain(block.text))
        else:
            bullets.extend(_SENTENCE.split(_plain(block.text)))
    emit()
    lead = _plain(lead_block.text) if lead_block is not None else subtitle
    return [ooxml.Slide(_plain(title), body=(lead,)), *slides]


def pptx_file(markdown: str, *, title: str, language: str) -> Variant:
    """Slides made from the course: one title slide, then each section as bulleted slides
    (one sentence or list item per bullet, at most five per slide), tables as table slides."""
    blocks = parse_markdown(markdown)
    lang = "fr-FR" if language == "fr" else "en-GB"
    data, truth = ooxml.pptx_package(
        tuple(_slides(blocks, title, language)), title=title, lang=lang
    )
    return Variant(data, truth)


def pdf_text(markdown: str) -> Variant:
    """A native PDF of the text (12 pt Vera, A4), as a word processor would export it."""
    return Variant(generate._text_pdf(generate._layout(markdown), 12, 16))


def pdf_scan(markdown: str, *, seed: int, dpi: int = 150, angle: float = 0.7) -> Variant:
    """The text PDF printed and scanned: grey, slightly rotated, noisy, JPEG pages, no text
    layer. The truth is the text of each page as laid out before scanning."""
    pages = generate._layout(markdown)
    clean = generate._text_pdf(pages, 12, 16)
    research = generate._research()
    images = [
        research._scanify(research._render(clean, index, dpi), angle, seed + index)
        for index in range(len(pages))
    ]
    return Variant(generate._image_pdf_dpi(images, 55, dpi), generate._page_truth(pages))


GENERATORS = ("html_page", "docx_file", "pptx_file", "pdf_text", "pdf_scan", "markdown_from_text")


def build(generator: str, markdown: str, *, title: str, language: str, seed: int) -> Variant:
    """Run one generator on the structured Markdown source of a document."""
    if generator == "html_page":
        return html_page(markdown, title=title, language=language)
    if generator == "docx_file":
        return docx_file(markdown, title=title, language=language)
    if generator == "pptx_file":
        return pptx_file(markdown, title=title, language=language)
    if generator == "pdf_text":
        return pdf_text(markdown)
    if generator == "pdf_scan":
        return pdf_scan(markdown, seed=seed)
    if generator == "markdown_from_text":
        return Variant(markdown.encode("utf-8"))
    raise ValueError(f"unknown generator {generator}")


def truth_bytes(truth: Truth) -> bytes | None:
    if truth is None:
        return None
    if isinstance(truth, str):
        return truth.encode("utf-8")
    return (json.dumps(truth, ensure_ascii=False, indent=1) + "\n").encode("utf-8")


def structured_source(bench: Benchmark, document: BenchDocument) -> str:
    """The Markdown the generated files of ``document`` are made from.

    The main file when it is Markdown; otherwise the ``markdown_from_text`` file, built from
    the first plain-text file of the document (the main file or the author's text).
    """
    if document.main.format == "markdown":
        return bench.path(document.main).read_text(encoding="utf-8")
    text_file = next(f for f in document.files if f.format == "text")
    return markdown_from_text(bench.path(text_file).read_text(encoding="utf-8"))


def build_all(bench: Benchmark) -> list[str]:
    """Write every generated file of an unsealed version and its truth; returns their paths."""
    from evals.bench.manifest import SUMS_NAME

    if (bench.folder / SUMS_NAME).exists():
        raise RuntimeError(f"{bench.name} is sealed: create a new version instead")
    written = []
    for index, document in enumerate(bench.manifest.documents):
        generated = [f for f in document.variants if f.kind == "generated"]
        if not generated:
            continue
        markdown = structured_source(bench, document)
        for file in generated:
            variant = build(
                file.generator or "",
                markdown,
                title=document.title,
                language=document.language,
                seed=bench.manifest.default_seed + 100 * index,
            )
            target = bench.path(file)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(variant.data)
            written.append(file.path)
            data = truth_bytes(variant.truth)
            if file.truth and data is not None and file.truth.endswith(".json"):
                bench.folder.joinpath(file.truth).write_bytes(data)
                written.append(file.truth)
    return written

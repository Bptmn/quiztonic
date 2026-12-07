"""Sections and passages with exact offsets into the normalized text
(docs/ingestion.md#sections-and-passages)."""

import itertools
import re
from collections.abc import Sequence

from langchain_text_splitters import RecursiveCharacterTextSplitter

from quiztonic.domain.document import Page, Passage, Section, TextOrigin

CHUNK_SIZE = 1200
CHUNK_OVERLAP = 150

_HEADING = re.compile(r"^ {0,3}(#{1,6})[ \t]+(.*?)[ \t]*$")
_CLOSING_HASHES = re.compile(r"[ \t]+#+$")
_FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})")


def _section_id(index: int) -> str:
    return f"s-{index:03d}"


def single_section(text: str) -> list[Section]:
    """The whole text as one untitled section (a source without Markdown headings)."""
    return [Section(id=_section_id(1), title=None, level=0, start=0, end=len(text))]


def split_markdown_sections(text: str) -> list[Section]:
    """Split on ATX headings outside fenced code blocks; a preamble is an untitled section."""
    headings: list[tuple[int, int, str]] = []  # (offset, level, title)
    fence: str | None = None
    offset = 0
    for line in text.splitlines(keepends=True):
        stripped = line.rstrip("\r\n")
        fence_match = _FENCE.match(stripped)
        if fence is not None:
            if (
                fence_match
                and fence_match.group(1)[0] == fence[0]
                and len(fence_match.group(1)) >= len(fence)
            ):
                fence = None
        elif fence_match:
            fence = fence_match.group(1)
        elif heading := _HEADING.match(stripped):
            title = _CLOSING_HASHES.sub("", heading.group(2)).strip()
            headings.append((offset, len(heading.group(1)), title))
        offset += len(line)

    if not headings:
        return single_section(text)

    starts: list[tuple[int, int, str | None]] = []
    if text[: headings[0][0]].strip():
        starts.append((0, 0, None))
    starts.extend((at, lvl, name or None) for at, lvl, name in headings)

    sections: list[Section] = []
    for index, (start, level, heading_title) in enumerate(starts, start=1):
        end = starts[index][0] if index < len(starts) else len(text)
        sections.append(
            Section(id=_section_id(index), title=heading_title, level=level, start=start, end=end)
        )
    return sections


def has_atx_heading(text: str) -> bool:
    """Whether ``text`` has an ATX heading (``# Title``) outside fenced code blocks."""
    return any(section.level > 0 for section in split_markdown_sections(text))


def _page_at(pages: Sequence[Page], offset: int) -> Page | None:
    for page in pages:
        if page.start <= offset < page.end:
            return page
    return None


def _origin_runs(section: Section, pages: Sequence[Page]) -> list[tuple[int, int]]:
    """Split a section where the text origin changes (``text_layer`` / ``ocr``, F-35).

    Consecutive pages of the same origin form one run; without pages, the whole section.
    """
    runs: list[tuple[int, int, TextOrigin]] = []
    for page in pages:
        start, end = max(page.start, section.start), min(page.end, section.end)
        if start >= end:
            continue
        if runs and runs[-1][2] == page.origin:
            runs[-1] = (runs[-1][0], end, page.origin)
        else:
            runs.append((start, end, page.origin))
    if len(runs) <= 1:
        return [(section.start, section.end)]
    # Each run reaches the next one, so the page separators stay inside a run.
    bounds = [section.start] + [start for start, _, _ in runs[1:]] + [section.end]
    return list(itertools.pairwise(bounds))


def build_passages(text: str, sections: Sequence[Section], pages: Sequence[Page]) -> list[Passage]:
    """Chunk each section independently; offsets are absolute in ``text``.

    A passage never crosses a section boundary, nor a boundary between pages of different
    origins: a citation's ``origin`` then holds for its whole passage.
    """
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE, chunk_overlap=CHUNK_OVERLAP, add_start_index=True
    )
    passages: list[Passage] = []
    for section in sections:
        for run_start, run_end in _origin_runs(section, pages):
            run_text = text[run_start:run_end]
            for chunk in splitter.create_documents([run_text]):
                local_start = chunk.metadata["start_index"]
                if local_start < 0 or not chunk.page_content:
                    continue
                start = run_start + local_start
                end = start + len(chunk.page_content)
                first = _page_at(pages, start)
                last = _page_at(pages, end - 1)
                origin: TextOrigin = first.origin if first else "text_layer"
                passages.append(
                    Passage(
                        id=f"p-{len(passages) + 1:04d}",
                        start=start,
                        end=end,
                        page_start=first.number if first else None,
                        page_end=last.number if last else None,
                        section_id=section.id,
                        origin=origin,
                    )
                )
    return passages

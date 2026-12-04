"""Line structure of a PDF page: which of PDFium's line breaks carry structure (DESIGN 4.3).

PDFium ends every drawn line with "\\r\\n" and never writes a blank line, so normalization used
to join every page into a single paragraph. Here each break is classified from the geometry of
the drawn lines: a wrapped line stays a plain break (normalization joins it), a break that carries
structure becomes ``LINE_BREAK`` (list item, heading, short line) or ``PARAGRAPH_BREAK``
(vertical gap, change of font size, new column ending a paragraph). The text itself is left
untouched, so offsets and citations work as before.
"""

import ctypes
import re
import statistics
from collections.abc import Sequence
from dataclasses import dataclass
from enum import Enum

import pypdfium2 as pdfium
import pypdfium2.raw as pdfium_c

from quiztonic.ingestion.normalize import LINE_BREAK, PARAGRAPH_BREAK

WRAP = "\r\n"
# PDFium marks a generated hyphen with U+0002 or U+FFFE (see pdf.py); they are not visible text.
_INVISIBLE = "\x02\ufffe"

# Thresholds, in units of the line height (font ascent to descent).
_SAME_ROW_BELOW = 0.5  # a smaller drop is a subscript or a fraction part, not a new line
_SAME_ROW_ABOVE = 1.0  # a smaller rise is a superscript; a larger one goes to another column
_SIZE_CHANGE = 1.2  # ratio of line heights: a heading or a footnote
_GAP_RATIO = 1.3  # line pitch above the local pitch that makes a paragraph gap...
_GAP_MIN = 0.25  # ...when it also exceeds it by this much
_PITCH_RANGE = (0.5, 3.0)
_PITCH_WINDOW = 3  # breaks on each side that give the local pitch
_DEFAULT_PITCH = 1.2
_SPACE = 0.25  # width of a space
_SHORT_LINE = 0.6  # share of the column width below which a line is short
_WINDOW = 5  # lines on each side that give the right margin of a block

# A list item: a bullet glyph, a dash, Word's "o" sub-bullet, "1)", "1.", "a)" or "1.2".
_LIST_MARKER = re.compile(
    r"[•●○◦▪■□❏➢►→✓✔❖\uf0a7\uf0b7\uf0d8]"
    r"|(?:[-\u2013\u2014*o]|\d{1,2}[.)]|[a-z]\)|\d{1,2}(?:\.\d{1,2})+\.?)\s"
)
_SENTENCE_END = re.compile(r"[.!?:;…][\"'»)\]]*$")


@dataclass(frozen=True)
class Line:
    """One drawn line: its visible characters and where it sits, in PDF points.

    PDFium sometimes runs two drawn lines together, so a line has the baseline of its first
    characters and that of its last ones.
    """

    text: str  # visible characters only, without whitespace
    left: float
    right: float
    baseline: float
    end_baseline: float
    size: float  # line height, from the loose character boxes
    first_word: float  # width of the first word


class _Block(Enum):
    """How the drawn position of a line relates to the one before it."""

    SAME_ROW = "same_row"
    COLUMN = "column"  # back up the page: next column or text box
    FONT = "font"  # change of font size: a heading or a footnote
    GAP = "gap"  # vertical gap


def read_lines(textpage: pdfium.PdfTextPage) -> list[Line]:
    """The drawn lines of a page from PDFium's character list (generated line feeds split it)."""
    lines: list[Line] = []
    entries: list[tuple[int, str]] = []  # (char index, char), " " for a word boundary
    count = textpage.count_chars()
    index = 0
    while index <= count:
        code = pdfium_c.FPDFText_GetUnicode(textpage, index) if index < count else 10
        step = 1
        if 0xD800 <= code < 0xDC00 and index + 1 < count:  # UTF-16 surrogate pair
            low = pdfium_c.FPDFText_GetUnicode(textpage, index + 1)
            if 0xDC00 <= low < 0xE000:
                code, step = 0x10000 + ((code - 0xD800) << 10) + (low - 0xDC00), 2
        char = chr(code) if code < 0x110000 else "\ufffd"
        if code == 10:
            if line := _measure(textpage, entries):
                lines.append(line)
            entries = []
        elif char.isspace():
            if entries and entries[-1][1] != " ":
                entries.append((index, " "))
        elif char not in _INVISIBLE:
            entries.append((index, char))
        index += step
    return lines


def _measure(textpage: pdfium.PdfTextPage, entries: list[tuple[int, str]]) -> Line | None:
    visible = [index for index, char in entries if char != " "]
    if not visible:
        return None
    first_word_end = visible[0]  # entries start with a visible character
    for index, char in entries:
        if char == " ":
            break
        first_word_end = index
    # A few characters give the height and the baselines, so that a bullet, a superscript or a
    # footnote mark at either end does not set them.
    step = max(1, len(visible) // 6)
    sample = sorted({*visible[:3], *visible[-3:], *visible[::step]})
    heights = [top - bottom for _, bottom, _, top in (_box(textpage, i) for i in sample)]
    return Line(
        text="".join(char for _, char in entries if char != " "),
        left=_box(textpage, visible[0])[0],
        right=_box(textpage, visible[-1])[2],
        baseline=statistics.median(_baseline(textpage, i) for i in visible[:3]),
        end_baseline=statistics.median(_baseline(textpage, i) for i in visible[-3:]),
        size=max(statistics.median([h for h in heights if h > 0] or [1.0]), 1.0),
        first_word=_box(textpage, first_word_end)[2] - _box(textpage, visible[0])[0],
    )


def _box(textpage: pdfium.PdfTextPage, index: int) -> tuple[float, float, float, float]:
    rect = pdfium_c.FS_RECTF()
    pdfium_c.FPDFText_GetLooseCharBox(textpage, index, rect)
    return rect.left, rect.bottom, rect.right, rect.top


def _baseline(textpage: pdfium.PdfTextPage, index: int) -> float:
    x, y = ctypes.c_double(), ctypes.c_double()
    pdfium_c.FPDFText_GetCharOrigin(textpage, index, x, y)
    return y.value


def mark_line_breaks(text: str, lines: Sequence[Line] | None) -> str:
    """``text`` with each "\\r\\n" kept as a wrap or replaced by a line or paragraph break.

    ``lines`` are the drawn lines of the page (``read_lines``). When they do not match the text
    (text outside the page box, for instance) or are missing, the same rules run on character
    counts, without the vertical ones.
    """
    rows = text.split(WRAP)
    if len(rows) == 1:
        return text
    aligned = _align(rows, lines) if lines else None
    geometric = aligned is not None
    placed = aligned if aligned is not None else _by_characters(rows)
    blocks: list[_Block | None] = [None] * len(rows)
    if geometric:
        pitches = [None] + [_pitch(placed[k - 1], placed[k]) for k in range(1, len(rows))]
        for k in range(1, len(rows)):
            blocks[k] = _block(placed[k - 1], placed[k], _local_pitch(pitches, k))
    page_margin = max((line.right for line in placed if line), default=0.0)
    parts = [rows[0]]
    for k in range(1, len(rows)):
        above, below = placed[k - 1], placed[k]
        if above is None or below is None:
            separator = WRAP
        else:
            margin = _block_margin(placed, blocks, k, above, below) if geometric else page_margin
            separator = _separator(above, below, rows[k], blocks[k], margin, geometric)
        parts += [separator, rows[k]]
    return "".join(parts)


def _separator(
    above: Line, below: Line, below_text: str, block: _Block | None, margin: float, geometric: bool
) -> str:
    if block is _Block.SAME_ROW:
        return WRAP
    if block in (_Block.FONT, _Block.GAP):
        return PARAGRAPH_BREAK
    ends = bool(_LIST_MARKER.match(below_text.lstrip())) or _ends_here(
        above, below, below_text, margin, geometric
    )
    if not ends:
        return WRAP
    return PARAGRAPH_BREAK if block is _Block.COLUMN else LINE_BREAK


def _ends_here(above: Line, below: Line, below_text: str, margin: float, geometric: bool) -> bool:
    """Whether the line ends on purpose rather than because the next word did not fit.

    A line that leaves room for the next word is a hard break, unless the next line goes on with
    the same sentence: layout tools balance ragged lines and leave some room on purpose.
    """
    space = _SPACE * below.size if geometric else 1.0
    if above.right + space + below.first_word > margin:
        return False
    if _SENTENCE_END.search(above.text):
        return True
    first = below_text.lstrip()[:1]
    if first and not first.islower():
        return True
    return above.right - above.left < _SHORT_LINE * (margin - above.left)


def _block(above: Line | None, below: Line | None, pitch: float) -> _Block | None:
    if above is None or below is None:
        return None
    height = max(above.size, below.size)
    drop = above.end_baseline - below.baseline
    if -_SAME_ROW_ABOVE * height < drop < _SAME_ROW_BELOW * height:
        return _Block.SAME_ROW
    if drop <= -_SAME_ROW_ABOVE * height:
        return _Block.COLUMN
    if height / min(above.size, below.size) > _SIZE_CHANGE:
        return _Block.FONT
    ratio = drop / height
    if ratio > _GAP_RATIO * pitch and ratio - pitch > _GAP_MIN:
        return _Block.GAP
    return None


def _pitch(above: Line | None, below: Line | None) -> float | None:
    """Distance between two baselines in line heights, when they are plausibly one block."""
    if above is None or below is None:
        return None
    height = max(above.size, below.size)
    ratio = (above.end_baseline - below.baseline) / height
    if height / min(above.size, below.size) > _SIZE_CHANGE:
        return None
    return ratio if _PITCH_RANGE[0] <= ratio <= _PITCH_RANGE[1] else None


def _local_pitch(pitches: Sequence[float | None], k: int) -> float:
    """The usual line pitch around break ``k``: the median of its neighbours.

    Local rather than page-wide, because a page may hold a tight list and widely spaced prose.
    """
    near = [p for p in pitches[max(1, k - _PITCH_WINDOW) : k + _PITCH_WINDOW + 1] if p is not None]
    if len(near) < 3:
        near = [p for p in pitches if p is not None]
    return statistics.median(near) if near else _DEFAULT_PITCH


def _block_margin(
    placed: Sequence[Line | None],
    blocks: Sequence[_Block | None],
    k: int,
    above: Line,
    below: Line,
) -> float:
    """Right margin of the block around the break before line ``k``.

    It comes from nearby lines of the same column (overlapping either line), up to a column
    change or a change of font size, so that the other column or a title does not make full lines
    look short. Across a column change, only the first column counts.
    """
    joined = (None, _Block.SAME_ROW, _Block.GAP)
    anchors = [above] if blocks[k] is _Block.COLUMN else [above, below]
    lo = k - 1  # blocks[j] relates line j - 1 to line j
    while lo > max(0, k - 1 - _WINDOW) and blocks[lo] in joined:
        lo -= 1
    hi = k - 1
    if blocks[k] is not _Block.COLUMN:
        hi = k
        while hi < min(len(placed) - 1, k + _WINDOW) and blocks[hi + 1] in joined:
            hi += 1
    rights = [
        line.right
        for line in placed[lo : hi + 1]
        if line is not None
        and any(line.left < anchor.right and line.right > anchor.left for anchor in anchors)
    ]
    return max([*rights, above.right])


def _visible(text: str) -> str:
    return "".join(char for char in text if not char.isspace() and char not in _INVISIBLE)


def _align(rows: list[str], lines: Sequence[Line]) -> list[Line | None] | None:
    """The drawn geometry of each text row, or ``None`` when the two do not hold the same text.

    The text may join two drawn lines (after a generated hyphen): the row then takes the start
    of the first and the end of the last.
    """
    visible = [_visible(row) for row in rows]
    if "".join(visible) != "".join(line.text for line in lines):
        return None
    starts: dict[int, Line] = {}
    ends: dict[int, Line] = {}
    offset = 0
    for line in lines:
        starts[offset] = line
        offset += len(line.text)
        ends[offset] = line
    aligned: list[Line | None] = []
    offset = 0
    for row in visible:
        if not row:
            aligned.append(None)
            continue
        first, last = starts.get(offset), ends.get(offset + len(row))
        if first is None or last is None:
            return None
        offset += len(row)
        aligned.append(
            Line(
                text=row,
                left=first.left,
                right=last.right,
                baseline=first.baseline,
                end_baseline=last.end_baseline,
                size=max(first.size, last.size),
                first_word=first.first_word,
            )
        )
    return aligned


def _by_characters(rows: list[str]) -> list[Line | None]:
    """Rows measured in characters, for the rules that do not need the drawn position."""
    placed: list[Line | None] = []
    for row in rows:
        words = row.split()
        placed.append(
            Line(
                text=_visible(row),
                left=0.0,
                right=float(len(row.strip())),
                baseline=0.0,
                end_baseline=0.0,
                size=1.0,
                first_word=float(len(words[0])),
            )
            if words
            else None
        )
    return placed

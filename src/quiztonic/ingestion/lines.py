"""Line structure of plain text, and the line rules it shares with PDF pages
(docs/ingestion.md#normalization).

A plain text holds either one paragraph per line (copied from a web page or a word processor),
where every newline carries structure, or lines wrapped at a fixed width (an e-mail, a Project
Gutenberg book, a copy of a PDF), where a newline is a wrap unless the next line starts a list
item, the line ends a sentence well before the margin, or a heading stands on its own line.
The kept breaks become ``LINE_BREAK``, which normalization turns into "\\n"; the text itself is
left untouched.
"""

import re
from collections.abc import Sequence

from quiztonic.ingestion.normalize import LINE_BREAK

# A list item: a bullet glyph (Wingdings/Symbol ones among them, in the private use area), a
# dash or an asterisk, Word's "o" sub-bullet, "1)", "1.", "a)" or "1.2".
_LIST_MARKER = re.compile(
    r"[•●○◦▪■□❏➢►→✓✔❖\uf0a7\uf0b7\uf0d8]"
    r"|(?:[-\u2013\u2014*o]|\d{1,2}[.)]|[a-z]\)|\d{1,2}(?:\.\d{1,2})+\.?)\s"
)
_SENTENCE_END = re.compile(r"[.!?:;…][\"'»)\]]*$")
SHORT_LINE = 0.6  # share of the margin below which a line is short

_NEWLINE = re.compile(r"\r\n|\r|\n")
# Measured on the corpus (docs/ingestion.md#normalization): no wrapped text has lines that long,
# while a text with one paragraph per line has many.
_LONG_LINE = 150  # characters
_LONG_SHARE = 0.2  # share of long lines, among those followed by another line
_WINDOW = 5  # lines on each side whose longest gives the margin
_HYPHENATED = re.compile(r"[^\W\d_]-$")


def starts_list_item(line: str) -> bool:
    return bool(_LIST_MARKER.match(line.lstrip()))


def ends_sentence(line: str) -> bool:
    return bool(_SENTENCE_END.search(line.rstrip()))


def mark_text_line_breaks(raw: str) -> str:
    """``raw`` with each newline that carries structure replaced by ``LINE_BREAK``.

    Blank lines are left as they are: normalization keeps them as paragraph breaks.
    """
    rows = _NEWLINE.split(raw)
    filled = [k for k, row in enumerate(rows) if row.strip()]
    lines = [rows[k].strip() for k in filled]
    # Line j and line j + 1 are adjacent rows: the newline between them is a candidate.
    joined = [j for j in range(len(lines) - 1) if filled[j + 1] == filled[j] + 1]
    if not joined:
        return raw
    if sum(len(lines[j]) > _LONG_LINE for j in joined) >= _LONG_SHARE * len(joined):
        kept = {j for j in joined if not _hyphenated(lines, j)}
    else:
        rules = _WrappedText(lines, set(joined))
        kept = {j for j in joined if rules.carries_structure(j)}
    breaks = {filled[j] for j in kept}  # row index of the line before each kept break
    parts = [rows[0]]
    for k in range(1, len(rows)):
        parts += [LINE_BREAK if k - 1 in breaks else "\n", rows[k]]
    return "".join(parts)


def _hyphenated(lines: Sequence[str], j: int) -> bool:
    """A word cut at the end of line ``j``: normalization joins it again."""
    return bool(_HYPHENATED.search(lines[j])) and lines[j + 1][:1].islower()


class _WrappedText:
    """Which newlines of a text wrapped at a fixed width end their line on purpose.

    A wrapping tool ends a line when the next word does not fit, so a line well short of the
    margin ends on purpose. The margin is local (the longest of the nearby lines), because a
    text may mix widths, and a short line alone is not enough: it must also end a sentence or
    stand on its own as a heading.
    """

    def __init__(self, lines: Sequence[str], joined: set[int]) -> None:
        self.lines = lines
        self.joined = joined  # j such that lines j and j + 1 are adjacent rows
        self.margin = [
            max(len(line) for line in lines[max(0, j - _WINDOW) : j + _WINDOW + 1])
            for j in range(len(lines))
        ]

    def carries_structure(self, j: int) -> bool:
        line = self.lines[j]
        return (
            starts_list_item(self.lines[j + 1])
            or (self._short(j) and ends_sentence(line))
            or self._heading(j)
            or self._heading(j + 1)
        )

    def _short(self, j: int) -> bool:
        return len(self.lines[j]) < SHORT_LINE * self.margin[j]

    def _heading(self, j: int) -> bool:
        """A short line that stands on its own: it starts a paragraph or follows a finished
        sentence, starts with a capital or a digit, ends without punctuation, and the line after
        it also starts with a capital or a digit."""
        if j not in self.joined:
            return False
        line, after = self.lines[j], self.lines[j + 1]
        follows_an_end = j - 1 not in self.joined or ends_sentence(self.lines[j - 1])
        return (
            self._short(j)
            and follows_an_end
            and _capital(line)
            and _capital(after)
            and not ends_sentence(line)
            and not line.endswith(",")
        )


def _capital(line: str) -> bool:
    first = line[:1]
    return first.isupper() or first.isdigit()

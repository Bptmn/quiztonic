"""Text normalization (docs/ingestion.md#normalization) and tolerant quote lookup.

Every source ends as one normalized text (NFKC, straight quotes, no control characters,
wrapped lines joined), the text whose offsets passages and citations point into. Normalizing
once, before segmentation, is what lets a quote the model copies be found again exactly.
"""

import re
import unicodedata
from collections import Counter
from collections.abc import Sequence

from quiztonic.domain.errors import DocumentTooLong

_QUOTE_TABLE = str.maketrans({"\u2019": "'", "\u2018": "'", "\u201c": '"', "\u201d": '"'})
_DEHYPHENATE = re.compile(r"(?<=[^\W\d_])-\n(?=[^\W\d_])")
_BLANK_LINES = re.compile(r"\n{3,}")
_SINGLE_NEWLINE = re.compile(r"(?<!\n)\n(?!\n)")
_SPACES = re.compile(r" {2,}")
_LONE_SURROGATE = re.compile(r"[\ud800-\udfff]")
# The control characters (Unicode category Cc: U+0000-U+001F and U+007F-U+009F) but the newline
# and the tab; a carriage return is already a newline when this runs.
_CONTROLS = re.compile(r"[\x00-\x08\x0b-\x1f\x7f-\x9f]")

# default choice (F-41): a text may hold RAW_FACTOR times the maximum characters before
# normalization, and after its compatibility characters are expanded (NFKC, which makes up to
# 18 characters of one: U+FDFA). Past it, no cleaning brings it back under the maximum, and
# normalizing it costs for nothing: 20 MB of U+FDFA took 36 s and 3 GB.
RAW_FACTOR = 16
_NFKC_MAX_GROWTH = 18

# Unicode's own line and paragraph separators mark the breaks that carry structure (list items,
# headings, paragraphs of a PDF page, docs/ingestion.md#normalization): they survive the joining of
# wrapped lines and become "\n" and "\n\n".
LINE_BREAK = "\u2028"
PARAGRAPH_BREAK = "\u2029"
_SEPARATORS = str.maketrans({LINE_BREAK: "\n", PARAGRAPH_BREAK: "\n\n"})


def _strip_around_newlines(text: str) -> str:
    """Remove the spaces next to every newline, in linear time.

    The regular expression ``[ ]*\\n[ ]*`` does the same, but it retries from each space of a
    run of spaces that no newline ends: quadratic, minutes for a few hundred thousand spaces.
    """
    lines = text.split("\n")
    if len(lines) == 1:
        return text
    first, *middle, last = lines
    stripped = [first.rstrip(" "), *(line.strip(" ") for line in middle), last.lstrip(" ")]
    return "\n".join(stripped)


def check_length_before_normalizing(raw: str, max_chars: int, factor: int = RAW_FACTOR) -> None:
    """A 413 ``document_too_long`` for a text longer than ``factor`` times ``max_chars``, or
    that NFKC would make longer, before ``normalize_text`` runs on it.

    The NFKC length is bounded without normalizing: by the length when the text is ASCII, in
    NFKC already, or too short to pass the limit even at 18 characters each; otherwise by the
    NFKC length of each distinct character times its count (canonical reordering may undo a
    composition, by a character or two at most, never 18 times).
    """
    check_texts_before_normalizing((raw,), max_chars, factor)


def _nfkc_length_bound(text: str) -> int:
    """The length of ``text`` in NFKC, give or take a character or two, without normalizing
    it (``check_length_before_normalizing``)."""
    if text.isascii() or unicodedata.is_normalized("NFKC", text):
        return len(text)
    counts = Counter(text)
    return sum(count * len(unicodedata.normalize("NFKC", char)) for char, count in counts.items())


def check_texts_before_normalizing(
    texts: Sequence[str], max_chars: int, factor: int = RAW_FACTOR, *, what: str = "The text"
) -> None:
    """``check_length_before_normalizing`` for texts normalized one by one into one document
    (the pages of a PDF or of a presentation), bounded together: no number of pages each under
    the limit adds up to more. ``what`` names them in the message."""
    limit = factor * max_chars
    advice = f"{factor} times the maximum of {max_chars} characters of text. Send a part of it."
    length = sum(len(text) for text in texts)
    if length > limit:
        raise DocumentTooLong(
            f"{what} holds more than {limit} characters before cleaning, {advice}"
        )
    if length * _NFKC_MAX_GROWTH <= limit:
        return
    grown = 0
    for text in texts:
        grown += _nfkc_length_bound(text)
        if grown > limit:
            raise DocumentTooLong(
                f"{what} holds more than {limit} characters once its compatibility characters "
                f"(ligatures, ligated words) are expanded, {advice}"
            )


def normalize_text(raw: str, *, keep_line_breaks: bool = False) -> str:
    """Normalize ``raw`` so that quotes can later be matched against it exactly.

    ``keep_line_breaks`` preserves single newlines (Markdown, where line
    structure carries headings, lists and code). Without it, a single newline is a wrapped line
    and becomes a space; ``LINE_BREAK`` and ``PARAGRAPH_BREAK`` are kept in both modes.
    """
    # A JSON "\ud800" escape yields a lone surrogate, which no UTF-8 encoder accepts.
    text = _LONE_SURROGATE.sub("\ufffd", raw)
    text = unicodedata.normalize("NFKC", text).translate(_QUOTE_TABLE)
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = _CONTROLS.sub("", text).replace("\t", " ")
    # Join "word-\nword" only for lowercase letters on both sides, so that
    # "Jean-\nPaul" and real hyphens are left alone.
    text = _DEHYPHENATE.sub(_join_if_lowercase, text)
    text = _strip_around_newlines(text)
    text = _BLANK_LINES.sub("\n\n", text)
    if not keep_line_breaks:
        text = _SINGLE_NEWLINE.sub(" ", text)
    text = text.translate(_SEPARATORS)
    text = _strip_around_newlines(text)
    text = _BLANK_LINES.sub("\n\n", text)
    return _SPACES.sub(" ", text)


def _join_if_lowercase(match: re.Match[str]) -> str:
    start = match.start()
    end = match.end()
    source = match.string
    if source[start - 1].islower() and source[end].islower():
        return ""
    return match.group(0)


def find_quote(haystack: str, quote: str) -> tuple[int, int] | None:
    """Return ``(start, end)`` of the first whitespace/typography-tolerant match, or ``None``."""
    tokens = normalize_text(quote).split()
    if not tokens:
        return None
    pattern = r"\s+".join(re.escape(token) for token in tokens)
    match = re.search(pattern, haystack)
    return (match.start(), match.end()) if match else None

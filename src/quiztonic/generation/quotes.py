"""Widen a resolved quote to whole sentences (docs/verification.md#deterministic-prechecks, C-51).

The generator often quotes a fragment and cuts the words that decide the answer, which sit in
the same sentence or the next one (docs/research/citation-support.md). Once a quote resolves to
absolute offsets, ``sentence_span`` widens it to the sentence(s) it touches, without crossing the
bounds it is given (the passage's section) and never past ``max_chars``.

The splitter is deliberately small and works on French and English text: a sentence ends at
``.``, ``!``, ``?`` or ``…`` (closing quotes and brackets included) followed by a space and a
capital letter or a digit, unless the dot ends a known abbreviation or an initial; at a blank
line; or at a line break, except a wrapped line that goes on in lower case. A decimal number has
no space after its dot and never ends a sentence.

``sentence_cut`` is the careful variant: it adds the next sentence only when the generator cut
its quote in mid-sentence, and never widens a side over layout or markup (``_layout``): a table
row, a code fence, Markdown link syntax, an HTML entity, a formula, a page header or footer, or
a clause that ends on a colon. That side keeps the generator's own edge.
"""

import re
from typing import Literal

QuoteExtension = Literal["off", "sentence", "sentence_next", "sentence_cut"]

# A widened quote stays a quote, not a paragraph: 600 characters is about three sentences, and
# above the longest quote of the 268 questions measured (429 characters).
QUOTE_EXTENSION_MAX_CHARS = 600

# A dot after one of these words (compared in lower case) does not end a sentence.
_ABBREVIATIONS = frozenset(
    {
        # French
        "m",
        "mm",
        "mme",
        "mmes",
        "mlle",
        "mlles",
        "me",
        "mgr",
        "dr",
        "pr",
        "st",
        "ste",
        "cf",
        "p",
        "pp",
        "vol",
        "no",
        "n°",
        "nos",
        "art",
        "chap",
        "ch",
        "fig",
        "éd",
        "env",
        "av",
        "etc",
        "c.-à-d",
        "c-à-d",
        "hab",
        "km",
        "max",
        "min",
        "coll",
        "t",
        "op",
        "cit",
        "ibid",
        "id",
        "réf",
        "sq",
        "suiv",
        "s",
        "ss",
        "bd",
        "j.-c",
        # English
        "mr",
        "mrs",
        "ms",
        "prof",
        "sr",
        "jr",
        "inc",
        "ltd",
        "co",
        "corp",
        "vs",
        "e.g",
        "i.e",
        "approx",
        "al",
        "ed",
        "eds",
        "c",
        "ca",
        "gen",
        "col",
        "lt",
        "capt",
        "sgt",
        "rev",
        "hon",
        "fr",
        "jan",
        "feb",
        "mar",
        "apr",
        "jun",
        "jul",
        "aug",
        "sep",
        "sept",
        "oct",
        "nov",
        "dec",
        "dept",
        "u.s",
        "u.k",
    }
)
_TERMINATOR = re.compile(r"[.!?…]+|\n+")
# Normalized text has no curly quotes, only straight ones and guillemets
# (docs/ingestion.md#normalization).
_CLOSERS = frozenset("»\"')]")
_OPENERS = frozenset("«\"'([-\u2013\u2014•*")
_WORD_BEFORE = re.compile(r"([^\s(\[«\"']+)$")
_SPACE = frozenset(" \n\u00a0\u202f")
_CLAUSE_END = frozenset(".!?…:;»\"')]")
# A bullet, a dash, an arrow, a heading, a table row, a quote block or "1." / "2)" opens a line.
_LIST_MARKER = re.compile("[-*•→\u2013\u2014#|>]|\\d{1,3}[.)]\\s")
# A line shorter than this, ending without a mark, is a title or a list item, not a wrapped line.
_SHORT_LINE = 50
# Leading list marks the widened quote leaves out ("• Le texte" quotes "Le texte").
_BULLETS = frozenset("-*•→\u2013\u2014>")


def _starts_sentence(text: str, at: int, hi: int) -> bool:
    """Whether the text from ``at`` reads as a sentence start: openers, then a capital or digit."""
    while at < hi and (text[at] in _OPENERS or text[at] in _SPACE):
        at += 1
    return at < hi and (text[at].isupper() or text[at].isdigit())


def _first_letter(text: str, at: int, hi: int) -> str:
    """The first character from ``at`` that is neither an opener nor a space ("" at ``hi``)."""
    while at < hi and (text[at] in _OPENERS or text[at] in _SPACE):
        at += 1
    return text[at] if at < hi else ""


def _line_break_ends_sentence(
    text: str, start: int, end: int, after: int, lo: int, hi: int
) -> bool:
    """Whether the newline(s) ``text[start:end]`` end a sentence, ``after`` being the next text.

    A sentence or clause mark before the break, or a list or heading marker after it, ends the
    sentence. Otherwise text going on in lower case is the same sentence (a wrapped line, or a
    PDF page break inside a sentence), and so is a long line broken before a capital (a
    hard-wrapped Markdown paragraph); a short line is a title or a list item on its own.
    """
    before = text[start - 1] if start > lo else ""
    if before in _CLAUSE_END or _LIST_MARKER.match(text, after, hi):
        return True
    if _first_letter(text, after, hi).islower():
        return False
    line_start = text.rfind("\n", lo, start) + 1 or lo
    return end - start > 1 or start - max(line_start, lo) < _SHORT_LINE


def _boundaries(text: str, lo: int, hi: int) -> list[tuple[int, int]]:
    """Sentence boundaries in ``text[lo:hi]``, as ``(end of one sentence, start of the next)``."""
    found: list[tuple[int, int]] = []
    for match in _TERMINATOR.finditer(text, lo, hi):
        start, end = match.start(), match.end()
        if text[start] == "\n":
            after = end
            while after < hi and text[after] in _SPACE:
                after += 1
            if after < hi and not _line_break_ends_sentence(text, start, end, after, lo, hi):
                continue
            found.append((start, after))
            continue
        # Closing quotes and brackets belong to the sentence they end ("…fin. »").
        stop = end
        while stop < hi and (
            text[stop] in _CLOSERS
            or (text[stop] in _SPACE and stop + 1 < hi and text[stop + 1] in _CLOSERS)
        ):
            stop += 1
        if stop < hi and text[stop] not in _SPACE:
            continue  # "3.5", "J.-C", "www.site.fr": no space after the mark
        after = stop
        while after < hi and text[after] in _SPACE:
            after += 1
        if after < hi and not _starts_sentence(text, after, hi):
            continue
        if text[start:end] == ".":
            word = _WORD_BEFORE.search(text, lo, start)
            if word is not None:
                token = word.group(1)
                if token.casefold() in _ABBREVIATIONS or (len(token) == 1 and token.isupper()):
                    continue
        found.append((stop, after))
    return found


_MARKUP = ("|", "```", "](", "{{", "}}", "<", ">")
_ENTITY = re.compile(r"&#?\w+;")
_MATH = frozenset("=⃗∫∑∏√≤≥⇒⇔∂∞±\u00d7÷∇")
# Below this share of letters among visible characters, a long added piece is layout, not prose
# ("2πa (39)", "MIPC -24 (GI-24, GC-24)/ A.U. : 24-25 17").
_MIN_LETTER_SHARE = 0.6
_LETTER_SHARE_FROM = 12


def _layout(piece: str, *, suffix: bool) -> bool:
    """Whether text the widening would add is layout or markup rather than prose."""
    if not piece.strip():
        return False
    if any(mark in piece for mark in _MARKUP) or _ENTITY.search(piece):
        return True
    if any(char in _MATH for char in piece):
        return True
    if suffix and piece.rstrip().endswith(":"):
        return True  # announces a list, a table or a formula that the quote would not hold
    visible = [char for char in piece if not char.isspace()]
    letters = sum(char.isalpha() for char in visible)
    return len(visible) >= _LETTER_SHARE_FROM and letters < _MIN_LETTER_SHARE * len(visible)


def sentence_span(
    text: str,
    start: int,
    end: int,
    *,
    lo: int,
    hi: int,
    mode: QuoteExtension,
    max_chars: int,
) -> tuple[int, int]:
    """``(start, end)`` widened to whole sentences inside ``[lo, hi)``, or unchanged.

    ``sentence`` takes the sentence(s) the quote touches; ``sentence_next`` adds the sentence
    that follows, when it fits; ``sentence_cut`` adds it only when the quote ended in mid-sentence,
    and leaves a side unwidened where it would add layout (``_layout``). The span never shrinks,
    and stays unchanged when the sentence it would become is longer than ``max_chars`` or ends
    beyond what the search window can see.
    """
    if mode == "off" or not lo <= start < end <= hi:
        return start, end
    window_lo, window_hi = max(lo, start - max_chars), min(hi, end + max_chars)
    bounds = _boundaries(text, window_lo, window_hi)
    starts = [after for _, after in bounds if after <= start]
    if starts:
        new_start = max(starts)
    elif window_lo == lo:
        new_start = lo
    else:
        return start, end
    ends = [(stop, after) for stop, after in bounds if stop >= end]
    if ends:
        new_end, next_start = ends[0]
    elif window_hi == hi:
        new_end, next_start = hi, hi
    else:
        return start, end
    while new_start < start and (text[new_start] in _SPACE or text[new_start] in _BULLETS):
        new_start += 1
    while new_end > end and text[new_end - 1] in _SPACE:
        new_end -= 1
    if new_end - new_start > max_chars:
        return start, end
    add_next = mode == "sentence_next"
    if mode == "sentence_cut":
        if _layout(text[new_start:start], suffix=False):
            new_start = start
        cut = any(char.isalnum() for char in text[end:new_end])
        if _layout(text[end:new_end], suffix=True):
            new_end, cut = end, False
        add_next = cut
    if add_next and next_start < hi:
        following = [stop for stop, _ in ends[1:]]
        next_end = following[0] if following else (hi if window_hi == hi else None)
        if next_end is not None:
            while next_end > next_start and text[next_end - 1] in _SPACE:
                next_end -= 1
            fits = next_end - new_start <= max_chars
            clean = mode != "sentence_cut" or not _layout(text[new_end:next_end], suffix=True)
            if fits and clean:
                new_end = next_end
    return new_start, new_end

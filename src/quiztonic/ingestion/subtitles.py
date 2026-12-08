"""Subtitle files read as paragraphs, each cue keeping its time (F-41,
docs/ingestion.md#upload-formats).

A SubRip (SRT) or WebVTT file is a list of cues: an optional number or identifier, a timing line
(``00:01:02,500 --> 00:01:05,000``, hours optional in WebVTT) and one or more lines of text. The
reader keeps the text and the start time of each cue, and drops everything else:

- the WebVTT header (``WEBVTT`` and the metadata lines under it), ``NOTE``, ``STYLE`` and
  ``REGION`` blocks, cue numbers and identifiers, timing lines and cue settings;
- styling tags (``<b>``, ``<i>``, ``<u>``, ``<c.class>``, ``<lang>``, ``<font>``), ruby
  annotations (``<rt>``), timestamps inside a cue (``<00:01:02.500>``) and SSA overrides
  (``{\\an8}``); entities (``&amp;``) are decoded and bidirectional marks dropped;
- a speaker's name repeated cue after cue: from a voice tag (``<v Ana>``), or a leading
  ``Name: `` that starts several cues (automatic transcripts), it is written once, at the
  start of each paragraph;
- a cue repeating the previous one, or the line the previous one ended with (rolling
  captions).

Cues are then joined into paragraphs (``paragraphs``): a new paragraph starts when the speaker
changes, or after a cue that ends a sentence once the paragraph is long enough or a pause
follows; a paragraph without any sentence end is cut at three times that length. Text in a
block without a timing line, after a cue, continues that cue (a blank line typed inside it).

The file is untrusted: it is read line by line in one pass, every pattern runs in linear time
(no ``[^>]*`` that a missing ``>`` would make retry from each ``<``), and with ``max_chars`` the
reading stops with a 413 ``document_too_long`` once the cues' text, or their raw lines (markup
and repeated rolling captions included), pass a multiple of it.
"""

import html
import io
import re
from collections import Counter
from collections.abc import Iterator
from dataclasses import dataclass

from quiztonic.domain.errors import DocumentTooLong

_TIME = r"(?:(\d{1,5}):)?(\d{1,2}):(\d{2})(?:[.,](\d{1,3}))?"
_TIMING = re.compile(rf"^\s*{_TIME}\s*-->\s*{_TIME}(?:\s.*)?$")
_HEADER = re.compile(r"^WEBVTT(?:[ \t].*)?$")
_SKIPPED_BLOCKS = ("NOTE", "STYLE", "REGION")
# A tag's body stops at the next "<" as well as at ">": without it, a line of "<v " or "<b "
# never closed makes each match retry to the end of the line (quadratic).
_VOICE = re.compile(r"<v(?:\.[^\s<>]*)?(?:\s([^<>]*))?>", re.IGNORECASE)
_RUBY_TEXT = re.compile(r"<rt\b[^<>]*>[^<]*(?:<(?!/?rt\b)[^<]*)*</rt\s*>", re.IGNORECASE)
_TAG = re.compile(
    r"</?(?:b|i|u|s|c|v|lang|ruby|rt|font|span)(?:[.\s][^<>]*)?>"
    r"|<\d{1,5}:\d{2}(?::\d{2})?[.,]\d{1,3}>",
    re.IGNORECASE,
)
_SSA_OVERRIDE = re.compile(r"\{\\[^{}]*\}")
# Bidirectional marks and embeddings: LRM, RLM, LRE, RLE, PDF, LRO, RLO (escaped, never raw).
_BIDI_MARKS = str.maketrans("", "", "\u200e\u200f\u202a\u202b\u202c\u202d\u202e")
_SPACES = re.compile(r"\s+")
# A speaker's name before the text: 1 to 4 words, the first capitalized, before ": ".
_SPEAKER = re.compile(r"^([^\W\d_][\w'\u2019.-]*(?: [\w'\u2019.-]+){0,3}):\s+(?=\S)")
_SENTENCE_END = re.compile(r"[.!?…][\"'»”)\]]*$")

# default choice (F-41): a paragraph closes after a cue that ends a sentence when it holds this
# many characters or when a pause of PAUSE_MS follows; it is cut at three times the length
# whatever the punctuation (automatic transcripts have none), and when the speaker changes.
PARAGRAPH_CHARS = 500
PAUSE_MS = 2_000
_HARD_PARAGRAPH_CHARS = 3 * PARAGRAPH_CHARS
# With ``max_chars``: the cues' text may reach twice it, their raw lines sixteen times it (an
# automatic transcript writes each word with its own time and tags, and each line twice).
_TEXT_FACTOR = 2
_RAW_FACTOR = 16
# default choice (F-41): with ``max_chars``, at most one block (cue) per CUE_CHARS characters
# of it, a cue of one word: 50,000 for 250,000 characters. Each cue costs about 8 µs, so
# 250,000 one-letter cues, which the budgets above allow, took about 2 s.
CUE_CHARS = 5


@dataclass(frozen=True)
class Cue:
    """One cue: when it starts and ends (milliseconds), its speaker if known, its text."""

    start_ms: int
    end_ms: int
    text: str
    speaker: str | None = None


def _milliseconds(hours: str | None, minutes: str, seconds: str, fraction: str | None) -> int:
    millis = int((fraction or "0").ljust(3, "0"))
    return ((int(hours or 0) * 60 + int(minutes)) * 60 + int(seconds)) * 1000 + millis


def _timing(line: str) -> tuple[int, int] | None:
    match = _TIMING.match(line)
    if match is None:
        return None
    groups = match.groups()
    return _milliseconds(*groups[:4]), _milliseconds(*groups[4:])


def _unescape(text: str) -> str:
    try:
        return html.unescape(text)
    except ValueError:  # a character reference of thousands of digits: left as written
        return text


def _clean(line: str) -> str:
    line = _RUBY_TEXT.sub("", line)
    line = _TAG.sub("", line)
    line = _SSA_OVERRIDE.sub("", line)
    line = _unescape(line).translate(_BIDI_MARKS)
    return _SPACES.sub(" ", line).strip()


def _voice(lines: list[str]) -> str | None:
    for line in lines:
        if match := _VOICE.search(line):
            name = _SPACES.sub(" ", _unescape(match.group(1) or "")).strip()
            return name or None
    return None


@dataclass
class _Raw:
    start_ms: int
    end_ms: int
    lines: list[str]


def _blocks(text: str) -> Iterator[list[str]]:
    """The file's blocks: runs of non-blank lines, after the byte order mark, one at a time."""
    current: list[str] = []
    lines = io.StringIO(text.lstrip("﻿").replace("\r\n", "\n").replace("\r", "\n"))
    for line in lines:
        line = line.removesuffix("\n")
        if line.strip():
            current.append(line)
        elif current:
            yield current
            current = []
    if current:
        yield current


def _header_end(block: list[str]) -> int:
    """Where the cues start in the header's own block: after the signature and the metadata
    lines (Kind:, Language:); a cue written right under them, without a blank line, is read."""
    at = 1
    while at < len(block) and _timing(block[at]) is None:
        if at + 1 < len(block) and _timing(block[at + 1]) is not None:
            break  # a cue identifier, then its timing line
        at += 1
    return at


def _too_long(what: str, max_chars: int) -> DocumentTooLong:
    return DocumentTooLong(
        f"The subtitles hold {what}, above the maximum of {max_chars} characters of text. "
        "Send a part of them, or a shorter file."
    )


def _raw_cues(text: str, max_chars: int | None) -> Iterator[_Raw]:
    """The cues in file order, a cue's lines once its block ends (a later block without a
    timing line continues it)."""
    pending: _Raw | None = None
    raw_chars = 0
    for index, block in enumerate(_blocks(text)):
        if max_chars is not None:
            if index >= max_chars // CUE_CHARS:
                raise DocumentTooLong(
                    f"The subtitles hold more than {max_chars // CUE_CHARS} cues, the maximum "
                    f"(one per word of a text of {max_chars} characters). Send a part of them, "
                    "or a shorter file."
                )
            raw_chars += sum(len(line) for line in block)
            if raw_chars > _RAW_FACTOR * max_chars:
                raise _too_long(f"more than {_RAW_FACTOR * max_chars} characters", max_chars)
        if index == 0 and _HEADER.match(block[0]):
            block = block[_header_end(block) :]
            if not block:
                continue
        first = block[0].strip()
        if first.split(maxsplit=1)[0] in _SKIPPED_BLOCKS:
            continue
        # The timing line is the first or, after a number or identifier, the second line.
        timings = [
            (at, timing) for at in range(min(2, len(block))) if (timing := _timing(block[at]))
        ]
        if not timings:
            if pending is not None and not (len(block) == 1 and first.isdigit()):
                pending.lines.extend(block)  # a blank line typed inside the previous cue
            continue
        if pending is not None:
            yield pending
        at, (start_ms, end_ms) = timings[0]
        pending = _Raw(start_ms, end_ms, block[at + 1 :])
    if pending is not None:
        yield pending


def read_subtitles(text: str, max_chars: int | None = None) -> list[Cue]:
    """The cues of an SRT or WebVTT file, cleaned, in file order, without empty or repeated
    ones (see the module docstring). With ``max_chars``, a 413 ``document_too_long`` as soon
    as the cues' text passes twice it, their raw lines sixteen times it, or the blocks number
    more than a fifth of it."""
    kept: list[tuple[_Raw, str, str | None]] = []  # (raw cue, text, voice)
    previous_lines: list[str] = []
    kept_chars = 0
    for raw in _raw_cues(text, max_chars):
        voice = _voice(raw.lines)
        lines = [cleaned for line in raw.lines if (cleaned := _clean(line))]
        if previous_lines and lines and lines == previous_lines:
            kept[-1][0].end_ms = max(kept[-1][0].end_ms, raw.end_ms)
            continue
        new_lines = lines[1:] if previous_lines and lines[:1] == previous_lines[-1:] else lines
        previous_lines = lines
        if new_lines:
            kept.append((raw, " ".join(new_lines), voice))
            kept_chars += len(kept[-1][1]) + 1
            if max_chars is not None and kept_chars > _TEXT_FACTOR * max_chars:
                raise _too_long(f"more than {_TEXT_FACTOR * max_chars} characters", max_chars)
    # A leading "Name: " is a speaker's name when several cues start with it.
    prefixes = Counter(
        match.group(1)
        for _, cue_text, voice in kept
        if voice is None and (match := _SPEAKER.match(cue_text))
    )
    cues: list[Cue] = []
    for raw, cue_text, voice in kept:
        speaker = voice
        match = _SPEAKER.match(cue_text) if voice is None else None
        if match is not None and prefixes[match.group(1)] >= 2:
            speaker, cue_text = match.group(1), cue_text[match.end() :]
        cues.append(Cue(raw.start_ms, raw.end_ms, cue_text, speaker))
    return cues


@dataclass(frozen=True)
class Paragraph:
    """Cues read as one paragraph, the speaker's name to write before them (if any)."""

    speaker: str | None
    cues: list[Cue]


def paragraphs(cues: list[Cue]) -> list[Paragraph]:
    """Group cues into paragraphs (see the module docstring)."""
    groups: list[Paragraph] = []
    length = 0
    for cue in cues:
        if groups:
            last = groups[-1].cues[-1]
            changed = cue.speaker is not None and cue.speaker != groups[-1].speaker
            ends = bool(_SENTENCE_END.search(last.text))
            pause = cue.start_ms - last.end_ms >= PAUSE_MS
            if not (
                changed
                or (ends and (length >= PARAGRAPH_CHARS or pause))
                or length >= _HARD_PARAGRAPH_CHARS
            ):
                groups[-1].cues.append(cue)
                length += len(cue.text) + 1
                continue
        groups.append(Paragraph(cue.speaker, [cue]))
        length = len(cue.text)
    return groups

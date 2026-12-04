"""Subtitle files read as paragraphs, each cue keeping its time (F-41, DESIGN section 4.7).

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
"""

import html
import re
from collections import Counter
from dataclasses import dataclass

_TIME = r"(?:(\d{1,5}):)?(\d{1,2}):(\d{2})(?:[.,](\d{1,3}))?"
_TIMING = re.compile(rf"^\s*{_TIME}\s*-->\s*{_TIME}(?:\s.*)?$")
_HEADER = re.compile(r"^WEBVTT(?:[ \t].*)?$")
_SKIPPED_BLOCKS = ("NOTE", "STYLE", "REGION")
_VOICE = re.compile(r"<v(?:\.[^\s>]*)?(?:\s+([^>]*))?>", re.IGNORECASE)
_RUBY_TEXT = re.compile(r"<rt\b[^>]*>.*?</rt\s*>", re.IGNORECASE | re.DOTALL)
_TAG = re.compile(
    r"</?(?:b|i|u|s|c|v|lang|ruby|rt|font|span)(?:[.\s][^>]*)?>"
    r"|<\d{1,5}:\d{2}(?::\d{2})?[.,]\d{1,3}>",
    re.IGNORECASE,
)
_SSA_OVERRIDE = re.compile(r"\{\\[^{}]*\}")
_BIDI_MARKS = str.maketrans("", "", "‎‏‪‫‬‭‮")
_SPACES = re.compile(r"\s+")
# A speaker's name before the text: 1 to 4 words, the first capitalized, before ": ".
_SPEAKER = re.compile(r"^([^\W\d_][\w'\u2019.-]*(?: [\w'\u2019.-]+){0,3}):\s+(?=\S)")
_SENTENCE_END = re.compile(r"[.!?…][\"'»”)\]]*$")

# choix par défaut (F-41): a paragraph closes after a cue that ends a sentence once it holds
# this many characters, or before a pause of PAUSE_MS; it is cut at three times the length when
# no cue ends a sentence (automatic transcripts without punctuation).
PARAGRAPH_CHARS = 500
PAUSE_MS = 2_000
_HARD_PARAGRAPH_CHARS = 3 * PARAGRAPH_CHARS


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


def _clean(line: str) -> str:
    line = _RUBY_TEXT.sub("", line)
    line = _TAG.sub("", line)
    line = _SSA_OVERRIDE.sub("", line)
    line = html.unescape(line).translate(_BIDI_MARKS)
    return _SPACES.sub(" ", line).strip()


def _voice(lines: list[str]) -> str | None:
    for line in lines:
        if match := _VOICE.search(line):
            name = _SPACES.sub(" ", html.unescape(match.group(1) or "")).strip()
            return name or None
    return None


@dataclass
class _Raw:
    start_ms: int
    end_ms: int
    lines: list[str]


def _blocks(text: str) -> list[list[str]]:
    """The file's blocks: runs of non-blank lines, after the byte order mark."""
    blocks: list[list[str]] = []
    current: list[str] = []
    for line in text.lstrip("﻿").replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        if line.strip():
            current.append(line)
        elif current:
            blocks.append(current)
            current = []
    if current:
        blocks.append(current)
    return blocks


def _raw_cues(text: str) -> list[_Raw]:
    raws: list[_Raw] = []
    for index, block in enumerate(_blocks(text)):
        if index == 0 and _HEADER.match(block[0]):
            # The header's own block: the signature and metadata lines (Kind:, Language:).
            # A cue written right under it, without the blank line, is still read.
            block = block[1:]
            while block and _timing(block[0]) is None and (len(block) < 2 or not _timing(block[1])):
                block = block[1:]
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
            if raws and not (len(block) == 1 and first.isdigit()):
                raws[-1].lines.extend(block)  # a blank line typed inside the previous cue
            continue
        at, (start_ms, end_ms) = timings[0]
        raws.append(_Raw(start_ms, end_ms, block[at + 1 :]))
    return raws


def read_subtitles(text: str) -> list[Cue]:
    """The cues of an SRT or WebVTT file, cleaned, in file order, without empty or repeated
    ones (see the module docstring)."""
    kept: list[tuple[_Raw, str, str | None]] = []  # (raw cue, text, voice)
    previous_lines: list[str] = []
    for raw in _raw_cues(text):
        voice = _voice(raw.lines)
        lines = [cleaned for line in raw.lines if (cleaned := _clean(line))]
        if previous_lines and lines and lines == previous_lines:
            kept[-1][0].end_ms = max(kept[-1][0].end_ms, raw.end_ms)
            continue
        new_lines = lines[1:] if previous_lines and lines[:1] == previous_lines[-1:] else lines
        previous_lines = lines
        if new_lines:
            kept.append((raw, " ".join(new_lines), voice))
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

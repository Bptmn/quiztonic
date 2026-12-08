"""Subtitle files read as paragraphs of timed cues (F-41, docs/ingestion.md#upload-formats)."""

import pytest

from quiztonic.config import Limits
from quiztonic.domain.document import format_timestamp
from quiztonic.domain.errors import DocumentTooLong, DocumentTooShort
from quiztonic.ingestion import subtitles
from quiztonic.ingestion.sources import FileSource, build_subtitle_document, ingest
from quiztonic.ingestion.subtitles import Cue, paragraphs, read_subtitles

SRT = """﻿1
00:00:01,000 --> 00:00:03,500
La photosynthèse transforme
la lumière en énergie.

2
00:00:04,000 --> 00:00:06,000
<i>Elle a lieu</i> dans les <b>chloroplastes</b>.

3
00:01:02,250 --> 00:01:05,000
{\\an8}Les feuilles sont vertes &amp; plates.
"""

VTT = """WEBVTT - Cours de biologie
Kind: captions
Language: fr

NOTE Ce bloc est un commentaire
sur deux lignes.

STYLE
::cue { color: yellow }

REGION
id:bas

intro
00:01.000 --> 00:03.000 align:start position:10%
<v Ana>Bonjour à toutes et à tous.</v>

00:00:03.500 --> 00:00:05.000
<v.prof Ana>Aujourd'hui, la <c.mot>cellule</c> et ses <00:00:04.200>organites.

00:05.500 --> 00:07.000
<v Marc>Le noyau contient l'<ruby>ADN<rt>a-dé-èn</rt></ruby>.
"""


def test_srt_cues_keep_text_and_start_time_without_numbers_timings_or_tags() -> None:
    cues = read_subtitles(SRT)
    assert [(c.start_ms, c.end_ms) for c in cues] == [(1000, 3500), (4000, 6000), (62250, 65000)]
    assert [c.text for c in cues] == [
        "La photosynthèse transforme la lumière en énergie.",
        "Elle a lieu dans les chloroplastes.",
        "Les feuilles sont vertes & plates.",
    ]
    assert all(c.speaker is None for c in cues)


def test_webvtt_header_notes_styles_regions_and_cue_settings_are_left_out() -> None:
    cues = read_subtitles(VTT)
    assert [c.text for c in cues] == [
        "Bonjour à toutes et à tous.",
        "Aujourd'hui, la cellule et ses organites.",
        "Le noyau contient l'ADN.",
    ]
    assert [c.speaker for c in cues] == ["Ana", "Ana", "Marc"]
    assert [c.start_ms for c in cues] == [1000, 3500, 5500]


def test_a_cue_right_under_the_header_and_crlf_line_ends_are_read() -> None:
    text = "WEBVTT\r\n00:00.000 --> 00:01.000\r\nPremière réplique.\r\n\r\n"
    assert [c.text for c in read_subtitles(text)] == ["Première réplique."]
    assert read_subtitles("WEBVTT\n\n") == []


def test_hours_with_more_digits_and_dots_or_commas_are_read() -> None:
    cues = read_subtitles("1\n100:00:00.5 --> 100:00:01,250\nTrès long film.\n")
    assert (cues[0].start_ms, cues[0].end_ms) == (360_000_500, 360_001_250)
    assert format_timestamp(cues[0].start_ms) == "100:00:00.500"


def test_rolling_captions_and_repeated_cues_are_written_once() -> None:
    text = (
        "00:00:01.000 --> 00:00:02.000\nla cellule est l'unité\n\n"
        "00:00:02.000 --> 00:00:03.000\nla cellule est l'unité\ndu vivant\n\n"
        "00:00:03.000 --> 00:00:04.000\ndu vivant\nqui se divise\n\n"
        "00:00:04.000 --> 00:00:05.000\ndu vivant\nqui se divise\n"
    )
    cues = read_subtitles(text)
    assert [c.text for c in cues] == ["la cellule est l'unité", "du vivant", "qui se divise"]
    assert cues[-1].end_ms == 5000  # the repeated cue extends the one it repeats


def test_speaker_prefix_repeated_in_cues_becomes_the_speaker_but_a_single_one_does_not() -> None:
    text = (
        "00:00:01.000 --> 00:00:02.000\nAna Diaz: Bonjour.\n\n"
        "00:00:02.000 --> 00:00:03.000\nMarc: Salut.\n\n"
        "00:00:03.000 --> 00:00:04.000\nAna Diaz: Commençons.\n\n"
        "00:00:04.000 --> 00:00:05.000\nMarc: D'accord.\n\n"
        "00:00:05.000 --> 00:00:06.000\nAttention: ceci est une définition.\n"
    )
    cues = read_subtitles(text)
    assert [(c.speaker, c.text) for c in cues] == [
        ("Ana Diaz", "Bonjour."),
        ("Marc", "Salut."),
        ("Ana Diaz", "Commençons."),
        ("Marc", "D'accord."),
        (None, "Attention: ceci est une définition."),
    ]


def test_text_after_a_blank_line_inside_a_cue_continues_it_but_a_lone_number_does_not() -> None:
    text = (
        "1\n00:00:01,000 --> 00:00:02,000\nPremière ligne.\n\nSuite tapée après un blanc.\n\n"
        "2\n\n00:00:03,000 --> 00:00:04,000\nDeuxième.\n"
    )
    assert [c.text for c in read_subtitles(text)] == [
        "Première ligne. Suite tapée après un blanc.",
        "Deuxième.",
    ]


def test_text_without_any_cue_gives_nothing() -> None:
    assert read_subtitles("NOTE seulement une note\n\nSans minutage.\n") == []


def _cue(start_s: float, text: str, speaker: str | None = None, length_s: float = 1) -> Cue:
    return Cue(int(start_s * 1000), int((start_s + length_s) * 1000), text, speaker)


def test_paragraphs_close_on_speaker_change_long_sentence_end_or_pause() -> None:
    long = "Une phrase assez longue pour remplir le paragraphe. " * 10
    cues = [
        _cue(0, "Bonjour.", "Ana"),
        _cue(1, "Je continue.", "Ana"),
        _cue(2, "À mon tour.", "Marc"),
        _cue(3, long.strip()),  # same speaker (None keeps the current one)
        _cue(4, "Après une phrase longue."),
        _cue(5, "Sans point"),
        _cue(9, "après une pause mais sans fin de phrase."),
        _cue(20, "Après une pause et une fin de phrase."),
    ]
    groups = paragraphs(cues)
    assert [[c.text[:12] for c in g.cues] for g in groups] == [
        ["Bonjour.", "Je continue."],
        ["À mon tour.", long[:12]],
        ["Après une ph", "Sans point", "après une pa"],
        ["Après une pa"],
    ]
    assert [g.speaker for g in groups] == ["Ana", "Marc", None, None]


def test_a_paragraph_without_sentence_end_is_cut_at_three_times_the_length() -> None:
    cues = [_cue(i, "mot " * 50) for i in range(20)]  # automatic transcript, no punctuation
    groups = paragraphs(cues)
    assert len(groups) > 1
    assert all(sum(len(c.text) + 1 for c in g.cues) <= 1700 for g in groups)


def test_document_offsets_of_every_cue_are_exact_and_citations_say_when() -> None:
    document = build_subtitle_document(VTT, "f", Limits(min_chars=10))
    assert document.source_type == "subtitles" and document.pages == []
    assert document.text == (
        "Ana: Bonjour à toutes et à tous. Aujourd'hui, la cellule et ses organites.\n\n"
        "Marc: Le noyau contient l'ADN."
    )
    assert [document.text[c.start : c.end] for c in document.cues] == [
        "Ana: Bonjour à toutes et à tous.",
        "Aujourd'hui, la cellule et ses organites.",
        "Marc: Le noyau contient l'ADN.",
    ]
    assert document.timestamp_at(document.text.index("cellule")) == "00:00:03.500"
    assert document.timestamp_at(document.text.index("noyau")) == "00:00:05.500"
    assert document.timestamp_at(0) == "00:00:01.000"
    assert document.chapter_at(0) is None


def test_cue_text_is_normalized_one_cue_at_a_time() -> None:
    # NFKC turns the ligature into two letters: the spans still match the text.
    text = "00:00:01.000 --> 00:00:02.000\nLa ﬁbre.\n\n00:00:02.000 --> 00:00:03.000\nSuite.\n"
    document = build_subtitle_document(text, "f", Limits(min_chars=1))
    assert document.text == "La fibre. Suite."
    assert [document.text[c.start : c.end] for c in document.cues] == ["La fibre.", "Suite."]


def test_uploaded_subtitles_are_ingested_whatever_the_name() -> None:
    lines = "".join(
        f"{i}\n00:00:{i:02d},000 --> 00:00:{i:02d},900\n"
        f"La mitochondrie produit l'énergie de la cellule, phrase {i}.\n\n"
        for i in range(1, 20)
    )
    for name in ("cours.srt", "cours.txt", None):
        document = ingest(FileSource(data=lines.encode(), filename=name), Limits())
        assert document.source_type == "subtitles"
        assert len(document.cues) == 19 and document.language == "fr"
        assert document.timestamp_at(document.text.index("phrase 7")) == "00:00:07.000"


@pytest.mark.parametrize("data", [b"WEBVTT\n\n", b"WEBVTT\n\nNOTE rien\n"])
def test_subtitles_without_text_are_too_short(data: bytes) -> None:
    with pytest.raises(DocumentTooShort):
        ingest(FileSource(data=data, filename="vide.vtt"), Limits())


def test_a_huge_file_of_tiny_cues_reads_in_linear_time() -> None:
    cue = "00:00:01.000 --> 00:00:01.500\nmot.\n\n"
    cues = read_subtitles("WEBVTT\n\n" + cue * 50_000)
    assert len(cues) == 1  # identical cues are one, extended


CUE_LINE = "00:00:01.000 --> 00:00:02.000\n"


@pytest.mark.parametrize(
    "line",
    ["<v " * 20_000, "<b " * 20_000, "<rt>" * 20_000, "<rt " * 20_000, "{\\" * 20_000],
    ids=["voice", "tag", "ruby", "ruby-open", "ssa"],
)
def test_unclosed_tags_are_read_in_linear_time(line: str) -> None:
    # Each pattern stops at the next "<": these lines took seconds each before the security
    # review of 2026-12-04, and grew with the square of their length.
    cues = read_subtitles(f"WEBVTT\n\n{CUE_LINE}{line}x\n\n{CUE_LINE}Suite.\n")
    assert cues[-1].text == "Suite."


def test_a_header_of_many_metadata_lines_and_a_huge_character_reference_are_read() -> None:
    header = "WEBVTT\n" + "Kind: captions\n" * 50_000
    assert [c.text for c in read_subtitles(header + CUE_LINE + "Bonjour.\n")] == ["Bonjour."]
    huge = "&#" + "9" * 5_000 + ";"
    assert read_subtitles(f"{CUE_LINE}{huge} fin\n")[0].text == f"{huge} fin"


def test_reading_stops_once_the_text_or_the_raw_lines_pass_a_multiple_of_the_maximum() -> None:
    distinct = "".join(f"{CUE_LINE}Phrase numéro {i} du texte.\n\n" for i in range(150))
    with pytest.raises(DocumentTooLong, match="subtitles hold more than 2000 characters"):
        read_subtitles(distinct, max_chars=1_000)
    line = "Toujours la même phrase, " * 5
    repeated = f"{CUE_LINE}{line}\n\n" * 150  # one cue once deduplicated
    with pytest.raises(DocumentTooLong, match="subtitles hold more than 16000 characters"):
        read_subtitles(repeated, max_chars=1_000)
    assert len(read_subtitles(repeated)) == 1
    with pytest.raises(DocumentTooLong):
        ingest(
            FileSource(data=b"WEBVTT\n\n" + distinct.encode() * 30, filename="long.vtt"),
            Limits(max_chars=10_000),
        )


def test_a_file_of_more_cues_than_a_fifth_of_the_maximum_is_413_at_once() -> None:
    # 250,000 one-letter cues fit the text and raw budgets, and took about 2 s to read.
    letters = "".join(f"0:00-->0:00\n{'ab'[i % 2]}\n\n" for i in range(250_000))
    with pytest.raises(DocumentTooLong, match="more than 50000 cues"):
        read_subtitles(letters, max_chars=250_000)
    at_the_cap = "".join(f"0:00-->0:00\n{'ab'[i % 2]}\n\n" for i in range(200))
    assert len(read_subtitles(at_the_cap, max_chars=1_000)) == 200
    with pytest.raises(DocumentTooLong, match="more than 200 cues"):
        read_subtitles(at_the_cap + "0:00-->0:00\nc\n", max_chars=1_000)


def test_cues_whose_compatibility_characters_expand_past_the_budget_are_413() -> None:
    # U+FDFA becomes 18 characters under NFKC: 450,000 of them made 8 million characters,
    # normalized cue by cue in 2 s, before the length check refused them.
    cues = "".join(f"0:00-->0:00\n{'\ufdfa' * 9_000}{i}\n\n" for i in range(50))
    with pytest.raises(DocumentTooLong, match="compatibility characters"):
        ingest(FileSource(data=b"WEBVTT\n\n" + cues.encode(), filename="a.vtt"), Limits())


def test_the_bidi_marks_removed_are_exactly_the_seven_directional_controls() -> None:
    # Written as escapes in the source (Trojan-source safe); the table must not have changed.
    marks = [0x200E, 0x200F, 0x202A, 0x202B, 0x202C, 0x202D, 0x202E]
    assert dict.fromkeys(marks) == subtitles._BIDI_MARKS

"""HTML to Markdown: the main text of a web page, or of HTML pasted as text (F-6,
docs/ingestion.md#web-pages).

trafilatura finds the main content and writes it as Markdown (headings, lists, tables), without
menus, banners, sidebars and footers. It only ever extracts from the HTML given here: the page is
fetched by ``ingestion/web.py`` behind its SSRF guards, never by trafilatura's own client.

A cleaning pass runs first, on the lxml tree: it removes what a reader never sees (scripts,
templates, elements marked ``hidden`` or ``aria-hidden``, inline ``display: none``), the hidden
block being the most discreet carrier of a prompt injection (F-30), as hidden text is in a Word
file. Content hidden by a style sheet class stays: the prompt treats the document as data.

The HTML is untrusted (a fetched page, pasted text, a book's chapter), so nothing here may cost
more than linear time in its size. libxml2's HTML tree builder walks a tag's attributes to add
each new one: a page of tags with thousands of distinct attributes takes minutes to parse, so
``parse_html`` counts them first with libxml2's own tokenizer, which is linear, and refuses such
a page (``count_markup``). The cleaning pass reads every text once and sets each text of the
tree once, never growing a string piece by piece. trafilatura is neither linear nor frugal: a
page reaches it only if its elements, its elements and attributes together, and the depths of
its elements added up stay within ``PAGE_MAX_ELEMENTS``, ``PAGE_MAX_NODES`` and
``PAGE_MAX_DEPTHS``, counted by the same tokenizer before the tree.
"""

import codecs
import contextlib
import copy
import re
import warnings
from collections.abc import Callable, Iterator
from typing import NamedTuple

import charset_normalizer
import lxml.html
from lxml import etree

from quiztonic.domain.errors import PayloadTooLarge

with warnings.catch_warnings():
    # trafilatura imports urllib3, whose SOCKS module warns that PySocks is missing. Neither is
    # used: trafilatura never fetches anything here.
    warnings.filterwarnings("ignore", message="SOCKS support in urllib3")
    import trafilatura

_STYLE_HIDDEN = re.compile(r"display\s*:\s*none|visibility\s*:\s*hidden", re.IGNORECASE)
# Never text a reader sees: code, embedded documents, form controls.
_DROPPED_TAGS = frozenset(
    {
        "script",
        "style",
        "template",
        "noscript",
        "iframe",
        "frame",
        "object",
        "embed",
        "svg",
        "math",
        "button",
        "form",
        "input",
        "select",
        "textarea",
    }
)
# Wikipedia's edit links, footnote calls and list of references, navigation boxes, maintenance
# banners, authority links and print-hidden blocks: the encyclopedia is the commonest page a
# course is made from, and these would become questions about bibliographic records.
_DROPPED_CLASSES = frozenset(
    {
        "mw-editsection",
        "reference",
        "references",
        "mw-references-wrap",
        "reflist",
        "mw-cite-backlink",
        "navbox",
        "metadata",
        "wd_identifiers",
        "noprint",
        "mw-jump-link",
    }
)
_RAW_TEXT_TAGS = frozenset({"pre", "code"})
# Runs of white space become one space; a single space is left as is, so that a text without
# anything to change comes back as the same object (``_final``).
_SPACES = re.compile(r"\s{2,}|[^\S ]")
_NUMBER = re.compile(r"[-\u2212+]?\d+")
_XML_DECLARATION = re.compile(r"^\s*<\?xml[^>]*\?>", re.IGNORECASE)
_SPACE_RUN = re.compile(r"\s+")

# The attributes a tag may have before its pairs are counted, and the pairs allowed in all: one
# tag of 2,048 attributes, or 4,096 tags of 32, a few milliseconds of tree building. No real
# page comes near (the corpus' widest tag holds 12). libxml2 (2.14 and 2.15 alike) appends each
# attribute after walking the tag's others: one tag of 200,000 distinct attributes, 1.5 MB,
# took 35 s to parse into a tree, while its tokenizer alone read it in 0.03 s.
_FEW_ATTRIBUTES = 32
_ATTRIBUTE_PAIRS = 1 << 22
# default choice: the elements of a page trafilatura may read, and its elements and attributes
# together, counted by libxml2's tokenizer before the tree is built (``count_markup``).
# trafilatura's time grows with the elements, faster than linearly on a flood of paragraphs (its
# readability fallback and an XPath over the text of every paragraph): 100,000 short paragraphs,
# 2 MB, took 14 s on a laptop of 2026, and a 5 MB page of them would take minutes. Its memory
# grows with the attributes too, which it copies and serializes: a 5 MB page of tags of 31
# attributes, under the pair budget above, took 2 GB. The largest real pages measured
# (Wikipedia's "Paris" and "France", 3 MB) hold 28,000 elements and 102,000 elements and
# attributes, read in 0.9 s with 86 MB. At these caps, the page shapes measured (paragraphs,
# links, tables, headings, lists) read in 3 to 7 s, and the most attributes take about 230 MB.
# trafilatura's time grows with the depth of the elements too, as it weighs each block by its
# descendants: 40,000 paragraphs inside 250 nested blocks took 13 s, 40,000 links inside 100
# nested blocks 18 s. The cost follows the depths of the elements added up (each element counts
# its ancestors and itself), about 1 µs per level for a paragraph and 4 µs for a link. The real
# pages measured reach 460,000 (Wikipedia's "Paris", 28,000 elements nested 16 deep on average)
# and 36 levels; at the cap, 50,000 elements nested 20 deep on average, links read in 6 s.
PAGE_MAX_ELEMENTS = 50_000
PAGE_MAX_NODES = 200_000
PAGE_MAX_DEPTHS = 1_000_000
_DOCUMENT_TAG = re.compile(r"<(?:html|body)[\s>]", re.IGNORECASE)

# Markdown escapes trafilatura writes before punctuation (``\[1\]``): the text is read by a
# model and quoted in citations, so the plain character is kept. ``#`` stays escaped at the
# start of a line, where it would become a heading.
_ESCAPE = re.compile(r"\\([\[\]()*_`{}<>|~!.+\-])")
_HEADING_EMPHASIS = re.compile(r"^(#{1,6} .*)$", re.MULTILINE)
_HEADING = re.compile(r"^(#{1,6}) ")
_EMPHASIS_MARKS = re.compile(r"\*\*|__")


_BYTE_ORDER_MARKS = (
    (codecs.BOM_UTF8, "utf-8"),
    (codecs.BOM_UTF16_LE, "utf-16-le"),
    (codecs.BOM_UTF16_BE, "utf-16-be"),
)
_META_CHARSET = re.compile(rb"""<meta[^>]+?charset\s*=\s*["']?\s*([a-z0-9_.:-]+)""", re.IGNORECASE)
# The labels of the WHATWG Encoding Standard, the ones browsers read, each with the Python codec
# that decodes it as the standard says: latin1 and ascii as windows-1252, iso-8859-9 and latin5
# as windows-1254, tis-620 as windows-874, gb2312 as gb18030, euc-kr as windows-949, shift_jis
# as windows-31j, big5 with its Hong Kong extension. Its "replacement" labels (ISO-2022-KR,
# HZ-GB-2312, ISO-2022-CN), encodings that can hide markup, and x-user-defined are left out:
# such a label is unknown. Python also knows codecs that are no charset of a page, some of them
# slow on hostile bytes (punycode rebuilds its text at each character: 80,000 bytes took 0.15 s,
# 5 MB would take minutes) or able to hide markup (UTF-7 writes "<" as "+ADw-"): no label leads
# to them. From https://encoding.spec.whatwg.org/encodings.json (2026-12).
_WHATWG_LABELS: tuple[tuple[str, str], ...] = (
    ("utf-8", "unicode-1-1-utf-8 unicode11utf8 unicode20utf8 utf-8 utf8 x-unicode20utf8"),
    ("cp866", "866 cp866 csibm866 ibm866"),
    (
        "iso8859-2",
        "csisolatin2 iso-8859-2 iso-ir-101 iso8859-2 iso88592 iso_8859-2 iso_8859-2:1987 l2 "
        "latin2"
    ),
    (
        "iso8859-3",
        "csisolatin3 iso-8859-3 iso-ir-109 iso8859-3 iso88593 iso_8859-3 iso_8859-3:1988 l3 "
        "latin3"
    ),
    (
        "iso8859-4",
        "csisolatin4 iso-8859-4 iso-ir-110 iso8859-4 iso88594 iso_8859-4 iso_8859-4:1988 l4 "
        "latin4"
    ),
    (
        "iso8859-5",
        "csisolatincyrillic cyrillic iso-8859-5 iso-ir-144 iso8859-5 iso88595 iso_8859-5 "
        "iso_8859-5:1988"
    ),
    (
        "iso8859-6",
        "arabic asmo-708 csiso88596e csiso88596i csisolatinarabic ecma-114 iso-8859-6 "
        "iso-8859-6-e iso-8859-6-i iso-ir-127 iso8859-6 iso88596 iso_8859-6 iso_8859-6:1987"
    ),
    (
        "iso8859-7",
        "csisolatingreek ecma-118 elot_928 greek greek8 iso-8859-7 iso-ir-126 iso8859-7 "
        "iso88597 iso_8859-7 iso_8859-7:1987 sun_eu_greek"
    ),
    (
        "iso8859-8",
        "csiso88598e csisolatinhebrew hebrew iso-8859-8 iso-8859-8-e iso-ir-138 iso8859-8 "
        "iso88598 iso_8859-8 iso_8859-8:1988 visual"
    ),
    ("iso8859-8", "csiso88598i iso-8859-8-i logical"),
    ("iso8859-10", "csisolatin6 iso-8859-10 iso-ir-157 iso8859-10 iso885910 l6 latin6"),
    ("iso8859-13", "iso-8859-13 iso8859-13 iso885913"),
    ("iso8859-14", "iso-8859-14 iso8859-14 iso885914"),
    ("iso8859-15", "csisolatin9 iso-8859-15 iso8859-15 iso885915 iso_8859-15 l9"),
    ("iso8859-16", "iso-8859-16"),
    ("koi8-r", "cskoi8r koi koi8 koi8-r koi8_r"),
    ("koi8-u", "koi8-ru koi8-u"),
    ("mac-roman", "csmacintosh mac macintosh x-mac-roman"),
    ("cp874", "dos-874 iso-8859-11 iso8859-11 iso885911 tis-620 windows-874"),
    ("cp1250", "cp1250 windows-1250 x-cp1250"),
    ("cp1251", "cp1251 windows-1251 x-cp1251"),
    (
        "cp1252",
        "ansi_x3.4-1968 ascii cp1252 cp819 csisolatin1 ibm819 iso-8859-1 iso-ir-100 iso8859-1 "
        "iso88591 iso_8859-1 iso_8859-1:1987 l1 latin1 us-ascii windows-1252 x-cp1252"
    ),
    ("cp1253", "cp1253 windows-1253 x-cp1253"),
    (
        "cp1254",
        "cp1254 csisolatin5 iso-8859-9 iso-ir-148 iso8859-9 iso88599 iso_8859-9 iso_8859-9:1989 "
        "l5 latin5 windows-1254 x-cp1254"
    ),
    ("cp1255", "cp1255 windows-1255 x-cp1255"),
    ("cp1256", "cp1256 windows-1256 x-cp1256"),
    ("cp1257", "cp1257 windows-1257 x-cp1257"),
    ("cp1258", "cp1258 windows-1258 x-cp1258"),
    ("mac-cyrillic", "x-mac-cyrillic x-mac-ukrainian"),
    ("gb18030", "chinese csgb2312 csiso58gb231280 gb2312 gb_2312 gb_2312-80 gbk iso-ir-58 x-gbk"),
    ("gb18030", "gb18030"),
    ("big5hkscs", "big5 big5-hkscs cn-big5 csbig5 x-x-big5"),
    ("euc-jp", "cseucpkdfmtjapanese euc-jp x-euc-jp"),
    ("iso2022-jp", "csiso2022jp iso-2022-jp"),
    ("cp932", "csshiftjis ms932 ms_kanji shift-jis shift_jis sjis windows-31j x-sjis"),
    (
        "cp949",
        "cseuckr csksc56011987 euc-kr iso-ir-149 korean ks_c_5601-1987 ks_c_5601-1989 ksc5601 "
        "ksc_5601 windows-949"
    ),
    ("utf-16-be", "unicodefffe utf-16be"),
    ("utf-16-le", "csunicode iso-10646-ucs-2 ucs-2 unicode unicodefeff utf-16 utf-16le"),
)  # fmt: skip


def _python_codec(label: str) -> str | None:
    """The name of the Python codec a label names; None if Python knows none (a NUL in the label
    raises ValueError, not LookupError)."""
    try:
        return codecs.lookup(label).name
    except LookupError, ValueError:
        return None


_CODEC_OF_LABEL = {
    label: codecs.lookup(codec).name for codec, labels in _WHATWG_LABELS for label in labels.split()
}
# A label outside the table that Python knows (an alias such as "latin-1", a guess of
# charset-normalizer such as "iso8859_9") reads as the labels of the table that name the same
# Python codec; the Windows code page of Big5 and UTF-8 with a byte order mark are added.
_CODEC_OF_PYTHON_CODEC = {
    python: codec
    for label, codec in _CODEC_OF_LABEL.items()
    for python in (_python_codec(label), codec)
    if python is not None
} | {"cp950": "cp950", "utf-8-sig": "utf-8"}


def _codec(label: str | None, *, from_meta: bool = False) -> str | None:
    """The Python codec a declared charset label names, as the WHATWG Encoding Standard reads it
    (``_WHATWG_LABELS``, then ``_CODEC_OF_PYTHON_CODEC``); None for any other label: unknown, a
    codec that is not a text encoding (``zlib``, ``base64``, ``hex``, ``rot13``...), which
    ``bytes.decode`` would refuse, or one that no page is written in (``punycode``, ``utf-7``,
    ``unicode_escape``...)."""
    if not label:
        return None
    name = label.strip(" \t\n\f\r").lower()
    codec = _CODEC_OF_LABEL.get(name)
    if codec is None:
        python = _python_codec(name)
        codec = _CODEC_OF_PYTHON_CODEC.get(python) if python is not None else None
    if codec is None:
        return None
    if from_meta and codec.startswith("utf-16"):
        return "utf-8"  # a page whose <meta> is readable as ASCII is not UTF-16 (HTML standard)
    return codec


def guess_codec(body: bytes) -> str:
    """The best guess of charset-normalizer for bytes that declare no encoding and are not
    UTF-8, if it is a readable encoding (``_codec``); windows-1252 otherwise."""
    guess = charset_normalizer.from_bytes(body).best()
    return (_codec(guess.encoding) if guess is not None else None) or "cp1252"


def decode_html(
    body: bytes, charset: str | None = None, *, guess: Callable[[bytes], str] = guess_codec
) -> str:
    """The text of a page: byte order mark, then the ``Content-Type`` charset, then the
    ``<meta>`` charset in the first 4 KiB, then UTF-8 if the bytes are valid UTF-8, then the
    codec ``guess`` names (charset-normalizer by default). Undecodable bytes become U+FFFD."""
    for mark, bom_codec in _BYTE_ORDER_MARKS:
        if body.startswith(mark):
            return body[len(mark) :].decode(bom_codec, errors="replace")
    meta = _META_CHARSET.search(body[:4096])
    meta_label = meta.group(1).decode("ascii") if meta else None
    declared = _codec(charset) or _codec(meta_label, from_meta=True)
    if declared is not None:
        return body.decode(declared, errors="replace")
    try:
        return body.decode("utf-8")
    except UnicodeDecodeError:
        pass
    return body.decode(guess(body), errors="replace")


def _hidden(element: lxml.html.HtmlElement) -> bool:
    if element.tag in _DROPPED_TAGS:
        return True
    if not element.keys():  # most elements have no attribute: four lookups saved
        return False
    if element.get("hidden") is not None:
        return True
    if (element.get("aria-hidden") or "").strip().lower() == "true":
        return True
    if _STYLE_HIDDEN.search(element.get("style") or ""):
        return True
    return bool(_DROPPED_CLASSES.intersection((element.get("class") or "").split()))


def _footnote_call(element: lxml.html.HtmlElement) -> bool:
    """``<sup><a href="#note-1">[1]</a></sup>``: a call to a note, not text."""
    return (
        element.tag == "sup"
        and len(element) == 1
        and element[0].tag == "a"
        and (element[0].get("href") or "").startswith("#")
    )


def count_visible(text: str) -> int:
    """The characters of ``text`` that are not white space, without a list of them."""
    return len(_SPACE_RUN.sub("", text))


class MarkupCount(NamedTuple):
    """The elements of an HTML text, the attributes of their tags, and the depths of the
    elements added up (the root's is 1, its children's 2), as libxml2 builds them."""

    elements: int
    attributes: int
    depths: int


_SEND_TEXT = "Send its text as plain text or Markdown."


class _MarkupCounter:
    """A parser target: libxml2 tokenizes the page and reports each element it would build, with
    its attributes, duplicates already merged, without building the tree. Past a maximum, it
    raises at once: the parser stops there, and the rest of the page is never read."""

    __slots__ = (
        "attributes",
        "depth",
        "depths",
        "elements",
        "max_depths",
        "max_elements",
        "max_nodes",
        "pairs",
    )

    def __init__(
        self, max_elements: int | None, max_nodes: int | None, max_depths: int | None
    ) -> None:
        self.elements = 0
        self.attributes = 0
        self.depth = 0  # the elements open, the one starting included
        self.depths = 0
        self.pairs = 0  # the squares of the attribute counts of tags of 32 and more
        self.max_elements = max_elements
        self.max_nodes = max_nodes
        self.max_depths = max_depths

    def start(self, tag: str, attrib: dict[str, str]) -> None:
        count = len(attrib)
        self.elements += 1
        self.attributes += count
        self.depth += 1
        self.depths += self.depth
        if count >= _FEW_ATTRIBUTES:
            self.pairs += count * count
            if self.pairs > _ATTRIBUTE_PAIRS:
                raise PayloadTooLarge(
                    f"The HTML holds tags with too many attributes (more than {_FEW_ATTRIBUTES} "
                    f"each, and far more in all than any real page). {_SEND_TEXT}"
                )
        if self.max_elements is not None and self.elements > self.max_elements:
            raise PayloadTooLarge(
                f"The page holds more than {self.max_elements} HTML elements, the maximum (the "
                "largest real pages hold about 30000): finding its main text would take too "
                f"long. {_SEND_TEXT}"
            )
        if self.max_nodes is not None and self.elements + self.attributes > self.max_nodes:
            raise PayloadTooLarge(
                f"The page holds more than {self.max_nodes} HTML elements and attributes, the "
                "maximum (the largest real pages hold about 100000): reading it would take too "
                f"much memory. {_SEND_TEXT}"
            )
        if self.max_depths is not None and self.depths > self.max_depths:
            raise PayloadTooLarge(
                "The page nests its HTML elements too deeply: their depths add up to more than "
                f"{self.max_depths}, the maximum (the largest real pages reach about 460000), "
                f"and finding its main text would take too long. {_SEND_TEXT}"
            )

    def end(self, tag: str) -> None:
        self.depth -= 1

    def close(self) -> None:
        return None


def count_markup(
    html: str,
    *,
    max_elements: int | None = None,
    max_nodes: int | None = None,
    max_depths: int | None = None,
) -> MarkupCount:
    """The elements and attributes of ``html``, as libxml2's HTML parser builds them: counted by
    its own tokenizer, without the tree, in linear time, so that no comment, raw text or quote
    can hide a tag from the count. A 413 ``payload_too_large`` for HTML whose tags hold so many
    attributes that building the tree would take long, that holds more than ``max_elements``
    elements or ``max_nodes`` elements and attributes, or whose elements' depths add up to more
    than ``max_depths``: the count stops there.
    """
    count = _MarkupCounter(max_elements, max_nodes, max_depths)
    parser = etree.HTMLParser(target=count, no_network=True)
    # An empty document has nothing to count.
    with contextlib.suppress(etree.ParserError, etree.XMLSyntaxError):
        etree.fromstring(_XML_DECLARATION.sub("", html, count=1), parser)
    return MarkupCount(count.elements, count.attributes, count.depths)


def count_attributes(html: str) -> int:
    """The attributes of the tags of ``html`` (``count_markup``)."""
    return count_markup(html).attributes


def parse_html(html: str, *, counted: bool = False) -> lxml.html.HtmlElement | None:
    """The page as an lxml tree, without comments or processing instructions; None if empty.

    The libxml2 HTML parser reads no external entity and opens no network connection. HTML whose
    tags hold too many attributes is refused before it (``count_markup``), unless the caller
    counted this very text (``counted``).
    """
    if not counted:
        count_markup(html)
    parser = lxml.html.HTMLParser(remove_comments=True, remove_pis=True, no_network=True)
    try:
        return lxml.html.document_fromstring(_XML_DECLARATION.sub("", html, count=1), parser)
    except etree.ParserError:  # an empty document
        return None


class _Kept:
    """An element that stays, while ``clean`` walks the tree: the pieces of its final text and
    tail, and the last characters written into it so far."""

    __slots__ = ("child_last", "element", "last", "raw", "sink", "sink_last", "tail", "text")

    def __init__(self, element: lxml.html.HtmlElement, raw: bool) -> None:
        self.element = element
        self.raw = raw  # inside pre or code: white space kept
        self.text: list[str] = []
        self.tail: list[str] = []
        self.sink = self.text  # where its next text goes: its text, or its last child's tail
        self.sink_last = ""  # the last character written into the sink
        self.child_last = ""  # the last character of its last child's content
        self.last = ""  # the last character of its content so far

    def write(self, piece: str) -> int:
        """Add ``piece`` to the sink, even empty; return its place there."""
        self.sink.append(piece)
        if piece:
            self.sink_last = self.last = piece[-1]
        return len(self.sink) - 1

    def adopt(self, child: _Kept) -> None:
        """The next text after ``child`` is its tail."""
        self.sink = child.tail
        self.sink_last = self.child_last = ""


class _Unwrapped:
    """A superscript or subscript unwrapped into the element that stays above it: where its
    text went, whether a digit comes right before it, and its text up to the length of a
    number (None past it: it can no longer be a number, and never will)."""

    __slots__ = ("content", "digit_before", "element", "index", "pieces")

    def __init__(self, element: lxml.html.HtmlElement, above: _Kept) -> None:
        self.element = element
        before = above.sink_last or above.child_last
        self.digit_before = before.isdigit()
        text = element.text or ""
        self.pieces = above.sink
        self.index = above.write(text)
        self.content: str | None = text if len(text) <= _NUMBER_MAX else None

    def add(self, piece: str) -> bool:
        """Add ``piece`` to the content; False once it is too long to be a number."""
        if self.content is not None:
            self.content += piece
            if len(self.content) > _NUMBER_MAX:
                self.content = None
        return self.content is not None

    def finish(self) -> None:
        """``10<sup>6</sup>`` is ``10^6``: a number raised right after a digit."""
        if (
            self.element.tag == "sup"
            and self.digit_before
            and self.content is not None
            and _NUMBER.fullmatch(self.content)
        ):
            self.pieces[self.index] = "^" + self.pieces[self.index]


_NUMBER_MAX = 32  # a superscript longer than this is not a number


class _Open:
    """The superscripts open around the walk that may still be numbers, outermost first. Each
    text read inside them is added to each; one that grows past a number leaves for good, so
    that every text costs at most 33 additions per superscript, whatever the nesting."""

    __slots__ = ("live",)

    def __init__(self) -> None:
        self.live: list[_Unwrapped] = []

    def add(self, piece: str | None) -> None:
        if piece and self.live:
            self.live = [unwrapped for unwrapped in self.live if unwrapped.add(piece)]

    def enter(self, unwrapped: _Unwrapped) -> None:
        if unwrapped.content is not None:
            self.live.append(unwrapped)

    def leave(self, unwrapped: _Unwrapped) -> None:
        """Every superscript inside it has left already: if still live, it is the last."""
        if self.live and self.live[-1] is unwrapped:
            self.live.pop()


# Children still to walk: the element that stays above them, their iterator, and whose
# children they are with the element that stays above it.
_Frame = tuple[_Kept, Iterator[lxml.html.HtmlElement], "_Kept | _Unwrapped | None", _Kept]


def _end(element: lxml.html.HtmlElement, above: _Kept, opened: _Open) -> None:
    """The text after an element goes where the text before it went."""
    tail = element.tail or ""
    above.write(tail)
    opened.add(tail)


def clean(root: lxml.html.HtmlElement) -> lxml.html.HtmlElement:
    """Remove, in place, what a reader never sees, and the noise listed above; return ``root``.

    Superscripts and subscripts are joined to their word (``XIX<sup>e</sup>`` is ``XIXe``,
    ``H<sub>2</sub>O`` is ``H2O``, ``10<sup>6</sup>`` is ``10^6``), and runs of white space in
    running text become one space: a line break in the source of a paragraph is not a line
    break on the page.

    One walk in document order gathers, for each element that stays, the pieces of its final
    text and tail: the tail of a removed element and the text of an unwrapped superscript go
    where lxml's ``drop_tree`` and ``drop_tag`` put them, to the text written just before.
    Removing the elements, unwrapping the tags (``etree.strip_tags``, in libxml2) and setting
    each changed text once then cost linear time. ``drop_tree`` and ``drop_tag`` copied the
    whole text gathered so far at each call: 8 s for a page of 20,000 hidden elements.
    """
    top = _Kept(root, root.tag in _RAW_TEXT_TAGS)
    top.write(root.text or "")
    kept = [top]
    removed: list[lxml.html.HtmlElement] = []
    opened = _Open()
    stack: list[_Frame] = [(top, iter(root), None, top)]
    while stack:
        above, children, owner, owner_above = stack[-1]
        element = next(children, None)
        if element is None:
            stack.pop()
            if isinstance(owner, _Unwrapped):
                owner.finish()
                opened.leave(owner)
                _end(owner.element, owner_above, opened)  # its tail is not its content
            elif owner is not None:
                if owner.last:
                    owner_above.child_last = owner_above.last = owner.last
                _end(owner.element, owner_above, opened)
            continue
        tag = element.tag
        if isinstance(tag, str) and (
            _hidden(element) or (tag == "sup" and _footnote_call(element))
        ):
            removed.append(element)  # with its subtree; its tail goes to the text before it
            _end(element, above, opened)
            continue
        if tag == "sup" or tag == "sub":
            unwrapped = _Unwrapped(element, above)
            opened.add(element.text)
            opened.enter(unwrapped)
            stack.append((above, iter(element), unwrapped, above))
            continue
        # A comment or processing instruction (the parser drops them) is left as is.
        is_element = isinstance(tag, str)
        record = _Kept(element, above.raw or tag in _RAW_TEXT_TAGS or not is_element)
        kept.append(record)
        if is_element:
            text = element.text or ""
            record.write(text)
            opened.add(text)
        above.adopt(record)
        if len(element):
            stack.append((record, iter(element), record, above))
        else:  # a leaf ends here
            if record.last:
                above.child_last = above.last = record.last
            _end(element, above, opened)
    for element in removed:
        element.getparent().remove(element)  # takes its tail along: it is written elsewhere
    etree.strip_tags(root, "sup", "sub")
    for record in kept:  # each text set once, and only if it changed
        element = record.element
        if isinstance(element.tag, str) and (text := _final(record.text, record.raw)):
            element.text = text[0]
        if record is not top and (tail := _final(record.tail, record.raw)):
            element.tail = tail[0]
    return root


def _final(pieces: list[str], raw: bool) -> tuple[str | None] | None:
    """The final value of a text made of ``pieces``, or None if it is the text the element
    already has (one piece, nothing to collapse)."""
    text = pieces[0] if len(pieces) == 1 else "".join(pieces)
    if not raw:
        text = _SPACES.sub(" ", text)
    if len(pieces) == 1 and text is pieces[0]:
        return None
    return (text or None,)


def _extract(root: lxml.html.HtmlElement, *, favor_precision: bool) -> str:
    # trafilatura changes the tree it is given: each extraction gets its own copy.
    text = trafilatura.extract(
        copy.deepcopy(root),
        output_format="markdown",
        include_tables=True,
        include_links=False,
        include_images=False,
        include_comments=False,
        favor_precision=favor_precision,
        with_metadata=False,
    )
    return text or ""


def _headings(markdown: str) -> int:
    return sum(1 for line in markdown.splitlines() if line.startswith("#"))


def _without_empty_headings(markdown: str) -> str:
    """Drop the headings left with nothing under them (no text before the next heading of the
    same or a higher level), such as "Notes et références" once the references are gone."""
    lines = markdown.split("\n")
    fenced = [False] * len(lines)
    inside = False
    for number, line in enumerate(lines):
        if line.startswith(("```", "~~~")):
            inside = not inside
        fenced[number] = inside or line.startswith(("```", "~~~"))
    # has_text[level]: some text lies between this point and the next heading of that level or
    # a higher one, scanning from the end.
    has_text = [False] * 7
    kept: list[str] = []
    for number in range(len(lines) - 1, -1, -1):
        line = lines[number]
        heading = None if fenced[number] else _HEADING.match(line)
        if heading is None:
            if line.strip():
                has_text = [True] * 7
            kept.append(line)
            continue
        level = len(heading.group(1))
        if has_text[level]:
            kept.append(line)
        for deeper in range(level, 7):
            has_text[deeper] = False
    return "\n".join(reversed(kept))


def _tidy(markdown: str) -> str:
    """Bold markers out of headings (``## **Title**``), Markdown escapes out of the text, and
    the headings left empty out."""
    markdown = _HEADING_EMPHASIS.sub(lambda m: _EMPHASIS_MARKS.sub("", m.group(1)), markdown)
    return _without_empty_headings(_ESCAPE.sub(r"\1", markdown))


def html_to_markdown(html: str) -> str:
    """The main text of an HTML page or fragment, as Markdown; empty if there is none.

    trafilatura runs twice, in its default mode and in its precision mode, and the result with
    more headings wins, the default one on a tie. Neither mode suits every page: on the corpus
    pages, the default mode dropped the section headings and part of a list of a blog post,
    which the precision mode kept, while the precision mode dropped every heading of the
    Wikipedia article. Headings make the sections of the document
    (docs/ingestion.md#sections-and-passages). Each pass takes about 0.1 s on the 290 KB Wikipedia
    page.

    A fragment (no ``<html>`` or ``<body>`` tag, as HTML pasted from an editor) is read as one
    article: it has no menu or footer to sort out, and left to itself trafilatura dropped the
    headings and a list of the corpus fragment.

    A page of more than ``PAGE_MAX_ELEMENTS`` elements, or ``PAGE_MAX_NODES`` elements and
    attributes, or whose elements' depths add up to more than ``PAGE_MAX_DEPTHS``, is a 413
    ``payload_too_large`` before its tree is built.
    """
    if not _DOCUMENT_TAG.search(html):
        html = f"<html><body><article>{html}</article></body></html>"
    count_markup(
        html,
        max_elements=PAGE_MAX_ELEMENTS,
        max_nodes=PAGE_MAX_NODES,
        max_depths=PAGE_MAX_DEPTHS,
    )
    root = parse_html(html, counted=True)
    if root is None:
        return ""
    clean(root)
    default = _extract(root, favor_precision=False)
    precise = _extract(root, favor_precision=True)
    best = precise if _headings(precise) > _headings(default) else default
    return _tidy(best).strip()


# Pasted HTML (docs/ingestion.md#upload-formats): a text that starts like an HTML document, or that
# holds at least five tags making up a tenth of its characters outside code. On the corpus and the
# quality bench, the HTML pasted from a learning platform is at 22 %; every other text or Markdown
# file is at 0.3 % at most (a Markdown file quoting HTML in its prose).
HTML_DOCUMENT = re.compile(r"^\s*(?:<!doctype\s+html|<html[\s>])", re.IGNORECASE)
_HTML_TAG = re.compile(
    r"</?(?:a|abbr|article|aside|b|blockquote|body|br|caption|center|cite|code|dd|del|div|dl|"
    r"dt|em|figcaption|figure|font|footer|h[1-6]|head|header|hr|html|i|img|ins|li|main|mark|"
    r"meta|nav|ol|p|pre|q|s|section|small|span|strong|sub|sup|table|tbody|td|tfoot|th|thead|"
    r"title|tr|u|ul)(?:\s[^<>]*)?/?>",
    re.IGNORECASE,
)
_FENCED_CODE = re.compile(r"^(```|~~~).*?^\1", re.DOTALL | re.MULTILINE)
_INLINE_CODE = re.compile(r"`[^`\n]+`")
PASTED_HTML_MIN_SHARE = 0.10
PASTED_HTML_MIN_TAGS = 5


def tag_share(text: str) -> tuple[int, float]:
    """The HTML tags of ``text`` outside Markdown code, and their share of its visible
    characters (white space left out)."""
    prose = _INLINE_CODE.sub("", _FENCED_CODE.sub("", text))
    tags = _HTML_TAG.findall(prose)
    visible = count_visible(prose)
    if not visible:
        return 0, 0.0
    return len(tags), sum(count_visible(tag) for tag in tags) / visible


def looks_like_html(text: str) -> bool:
    """Whether a text sent as plain text or Markdown is in fact HTML (``html_converted``)."""
    if HTML_DOCUMENT.match(text[:4096]):
        return True
    count, share = tag_share(text)
    return count >= PASTED_HTML_MIN_TAGS and share >= PASTED_HTML_MIN_SHARE

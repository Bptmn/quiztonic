"""HTML to Markdown: the main text of a web page, or of HTML pasted as text (F-6, DESIGN 4.8).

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
a page (``count_attributes``). The cleaning pass reads every text once and sets each text of the
tree once, never growing a string piece by piece.
"""

import codecs
import contextlib
import copy
import re
import warnings
from collections.abc import Callable, Iterator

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
# The HTML standard reads these labels as windows-1252, a superset that browsers always use.
_AS_WINDOWS_1252 = frozenset({"latin-1", "iso8859-1", "ascii"})
# The encodings a page or a book may declare: those of the WHATWG Encoding Standard, which
# browsers read, and the Windows code pages of its CJK encodings. Any other label is unknown:
# Python also knows codecs that are no charset of a page, some of them slow on hostile bytes
# (punycode rebuilds its text at each character: 80,000 bytes took 0.15 s, 5 MB would take
# minutes) or able to hide markup (UTF-7 writes "<" as "+ADw-").
_READABLE_CODECS = frozenset(
    codecs.lookup(label).name
    for label in (
        "utf-8", "utf-16", "utf-16-le", "utf-16-be", "ibm866",
        *(f"iso-8859-{n}" for n in (2, 3, 4, 5, 6, 7, 8, 10, 13, 14, 15, 16)),
        "koi8-r", "koi8-u", "mac-roman", "mac-cyrillic", "cp874",
        *(f"cp125{n}" for n in range(9)),
        "gb2312", "gbk", "gb18030", "big5", "big5hkscs", "cp950",
        "euc-jp", "iso-2022-jp", "shift_jis", "cp932", "euc-kr", "cp949",
    )
)  # fmt: skip


def _codec(label: str | None, *, from_meta: bool = False) -> str | None:
    """The text encoding a declared label names; None for an unknown label, or for one outside
    ``_READABLE_CODECS``: a codec that is not a text encoding (``zlib``, ``base64``, ``hex``,
    ``rot13``...), which ``bytes.decode`` would refuse, or one that no page is written in
    (``punycode``, ``utf-7``, ``unicode_escape``...)."""
    if not label:
        return None
    try:
        info = codecs.lookup(label.strip())
    except LookupError:
        return None
    if not getattr(info, "_is_text_encoding", True):
        return None
    codec = info.name
    if codec in _AS_WINDOWS_1252:
        return "cp1252"
    if codec not in _READABLE_CODECS:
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


class _AttributeCount:
    """A parser target: libxml2 tokenizes the page and reports each start tag with its
    attributes, duplicates already merged, without building the tree."""

    __slots__ = ("attributes", "pairs")

    def __init__(self) -> None:
        self.attributes = 0
        self.pairs = 0  # the squares of the attribute counts of tags of 32 and more

    def start(self, tag: str, attrib: dict[str, str]) -> None:
        count = len(attrib)
        self.attributes += count
        if count >= _FEW_ATTRIBUTES:
            self.pairs += count * count

    def close(self) -> None:
        return None


def count_attributes(html: str) -> int:
    """The attributes of the tags of ``html``, as libxml2's HTML parser reads them: counted by
    its own tokenizer, without the tree, in linear time, so that no comment, raw text or quote
    can hide a tag from the count. HTML whose tags hold so many attributes that building the
    tree would take long is a 413 ``payload_too_large``."""
    count = _AttributeCount()
    parser = etree.HTMLParser(target=count, no_network=True)
    # An empty document has nothing to count.
    with contextlib.suppress(etree.ParserError, etree.XMLSyntaxError):
        etree.fromstring(_XML_DECLARATION.sub("", html, count=1), parser)
    if count.pairs > _ATTRIBUTE_PAIRS:
        raise PayloadTooLarge(
            f"The HTML holds tags with too many attributes (more than {_FEW_ATTRIBUTES} each, "
            "and far more in all than any real page). Send its text as plain text or Markdown."
        )
    return count.attributes


def parse_html(html: str, *, counted: bool = False) -> lxml.html.HtmlElement | None:
    """The page as an lxml tree, without comments or processing instructions; None if empty.

    The libxml2 HTML parser reads no external entity and opens no network connection. HTML whose
    tags hold too many attributes is refused before it (``count_attributes``), unless the caller
    ran ``count_attributes`` on this very text (``counted``).
    """
    if not counted:
        count_attributes(html)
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
    Wikipedia article. Headings make the sections of the document (DESIGN 4.4). Each pass takes
    about 0.1 s on the 290 KB Wikipedia page.

    A fragment (no ``<html>`` or ``<body>`` tag, as HTML pasted from an editor) is read as one
    article: it has no menu or footer to sort out, and left to itself trafilatura dropped the
    headings and a list of the corpus fragment.
    """
    if not _DOCUMENT_TAG.search(html):
        html = f"<html><body><article>{html}</article></body></html>"
    root = parse_html(html)
    if root is None:
        return ""
    clean(root)
    default = _extract(root, favor_precision=False)
    precise = _extract(root, favor_precision=True)
    best = precise if _headings(precise) > _headings(default) else default
    return _tidy(best).strip()


# Pasted HTML (DESIGN 4.7): a text that starts like an HTML document, or whose tags make up a
# tenth of its characters outside code. On the corpus and the quality bench, the HTML pasted
# from a learning platform is at 22 %; every other text or Markdown file is at 0.3 % at most
# (a Markdown file quoting HTML in its prose).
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

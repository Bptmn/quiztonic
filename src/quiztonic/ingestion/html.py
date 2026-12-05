"""HTML to Markdown: the main text of a web page, or of HTML pasted as text (F-6, DESIGN 4.8).

trafilatura finds the main content and writes it as Markdown (headings, lists, tables), without
menus, banners, sidebars and footers. It only ever extracts from the HTML given here: the page is
fetched by ``ingestion/web.py`` behind its SSRF guards, never by trafilatura's own client.

A cleaning pass runs first, on the lxml tree: it removes what a reader never sees (scripts,
templates, elements marked ``hidden`` or ``aria-hidden``, inline ``display: none``), the hidden
block being the most discreet carrier of a prompt injection (F-30), as hidden text is in a Word
file. Content hidden by a style sheet class stays: the prompt treats the document as data.

The HTML is untrusted (a fetched page, pasted text, a book's chapter), so nothing here may cost
more than linear time in its size. libxml2's HTML parser compares each attribute of a tag with
the ones before it: a page of tags with thousands of distinct attributes takes minutes to parse,
so ``parse_html`` refuses one first (``check_attributes``). The cleaning pass reads every text
once and sets each text of the tree once, never growing a string piece by piece.
"""

import codecs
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

# Start tags as the HTML5 tokenizer of libxml2 (2.14) reads them: a name after "<" and a letter,
# then attributes separated by white space or "/", a value only after "=", quoted or not; the
# tag ends at the first ">" outside a quoted value. Script and style contents are raw text,
# where libxml2 reads no tag; they end here at the first "</script" or "</style", never later
# than for libxml2, so that a tag libxml2 reads is never skipped. The quantifiers are possessive
# and every regular expression matches in linear time.
_WS = "\t\n\f\r "
_ATTRIBUTE_SOURCE = (
    rf"[{_WS}/]*+(?>[^{_WS}/>][^{_WS}/>=]*+"
    rf"(?:[{_WS}]*+=[{_WS}]*+(?:\"[^\"]*+\"|'[^']*+'|[^{_WS}>]*+))?+)"
)
_TAG_NAME = rf"<[A-Za-z][^{_WS}/>]*+"
_TAG_END = rf"[{_WS}/]*+(?:>|\Z)"
_RAW_START = rf"<(?i:script|style)(?=[{_WS}/>]|\Z)"
_RAW_TEXT = r"(?:[^<]++|<(?!/(?i:script|style)))*+"
ATTRIBUTE = re.compile(_ATTRIBUTE_SOURCE)
# One start tag, its attributes in a group, and the raw text after a script or style tag.
START_TAG = re.compile(
    rf"{_RAW_START}(?P<raw>(?:{_ATTRIBUTE_SOURCE})*+){_TAG_END}{_RAW_TEXT}"
    rf"|{_TAG_NAME}(?P<plain>(?:{_ATTRIBUTE_SOURCE})*+){_TAG_END}"
)
# The pairs of attributes libxml2 may compare are counted for the tags of 32 attributes and
# more, up to 2^22 in all (one tag of 2,048 attributes, or 4,096 tags of 32): a few
# milliseconds of parsing. No real page comes near; below 32, a tag costs at most about a
# microsecond. Measured: one tag of 200,000 distinct attributes, 1.5 MB, took 35 s to parse.
_FEW_ATTRIBUTES = 32
_ATTRIBUTE_PAIRS = 1 << 22
_FEW = f"{{0,{_FEW_ATTRIBUTES - 1}}}+"
_UNTIL_MANY_ATTRIBUTES = re.compile(
    rf"(?:[^<]++|{_RAW_START}(?:{_ATTRIBUTE_SOURCE}){_FEW}{_TAG_END}{_RAW_TEXT}"
    rf"|{_TAG_NAME}(?:{_ATTRIBUTE_SOURCE}){_FEW}{_TAG_END}|<(?![A-Za-z]))*+"
)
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


def _codec(label: str | None, *, from_meta: bool = False) -> str | None:
    """The text encoding a declared label names; None for an unknown label, or one that names
    a codec that is not a text encoding (``zlib``, ``base64``, ``hex``, ``rot13``...), which
    ``bytes.decode`` would refuse: a hostile page must not turn into a 500."""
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
    if from_meta and codec.startswith("utf-16"):
        return "utf-8"  # a page whose <meta> is readable as ASCII is not UTF-16 (HTML standard)
    return codec


def guess_codec(body: bytes) -> str:
    """The best guess of charset-normalizer for bytes that declare no encoding and are not
    UTF-8; windows-1252 when it has none."""
    guess = charset_normalizer.from_bytes(body).best()
    return guess.encoding if guess is not None else "cp1252"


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


def tag_attributes(tag: re.Match[str]) -> int:
    """The attributes of a ``START_TAG`` match."""
    attributes = tag.group("raw") or tag.group("plain")
    return len(ATTRIBUTE.findall(attributes)) if attributes else 0


def check_attributes(html: str) -> None:
    """Refuse HTML whose tags have so many attributes that libxml2 would take long to compare
    them (413 ``payload_too_large``). One pass over the tags of fewer than 32 attributes, which
    stops at each tag of more; those are counted one by one."""
    position = pairs = 0
    while True:
        position = _UNTIL_MANY_ATTRIBUTES.match(html, position).end()  # type: ignore[union-attr]
        if position >= len(html):
            return
        tag = START_TAG.match(html, position)
        if tag is None:  # never: a "<" and a letter always start a tag
            return
        pairs += tag_attributes(tag) ** 2
        if pairs > _ATTRIBUTE_PAIRS:
            raise PayloadTooLarge(
                f"The HTML holds tags with too many attributes (more than {_FEW_ATTRIBUTES} "
                "each, and far more in all than any real page). Send its text as plain text or "
                "Markdown."
            )
        position = tag.end()


def parse_html(html: str) -> lxml.html.HtmlElement | None:
    """The page as an lxml tree, without comments or processing instructions; None if empty.

    The libxml2 HTML parser reads no external entity and opens no network connection. HTML whose
    tags hold too many attributes is refused before it (``check_attributes``).
    """
    check_attributes(html)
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
    number."""

    __slots__ = ("content", "digit_before", "element", "index", "pieces")

    def __init__(self, element: lxml.html.HtmlElement, above: _Kept) -> None:
        self.element = element
        before = above.sink_last or above.child_last
        self.digit_before = before.isdigit()
        text = element.text or ""
        self.pieces = above.sink
        self.index = above.write(text)
        self.content: str | None = text if len(text) <= _NUMBER_MAX else None

    def add(self, piece: str | None) -> None:
        if piece and self.content is not None:
            self.content += piece
            if len(self.content) > _NUMBER_MAX:
                self.content = None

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
# Children still to walk: the element that stays above them, their iterator, the superscripts
# open around them, and whose children they are with the element that stays above it.
_Frame = tuple[
    _Kept,
    Iterator[lxml.html.HtmlElement],
    tuple[_Unwrapped, ...],
    "_Kept | _Unwrapped | None",
    _Kept,
]


def _end(element: lxml.html.HtmlElement, above: _Kept, opened: tuple[_Unwrapped, ...]) -> None:
    """The text after an element goes where the text before it went."""
    tail = element.tail or ""
    above.write(tail)
    for unwrapped in opened:
        unwrapped.add(tail)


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
    stack: list[_Frame] = [(top, iter(root), (), None, top)]
    while stack:
        above, children, opened, owner, owner_above = stack[-1]
        element = next(children, None)
        if element is None:
            stack.pop()
            if isinstance(owner, _Unwrapped):
                owner.finish()
                _end(owner.element, owner_above, opened[:-1])  # its tail is not its content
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
            for outer in opened:
                outer.add(element.text)
            stack.append((above, iter(element), (*opened, unwrapped), unwrapped, above))
            continue
        # A comment or processing instruction (the parser drops them) is left as is.
        is_element = isinstance(tag, str)
        record = _Kept(element, above.raw or tag in _RAW_TEXT_TAGS or not is_element)
        kept.append(record)
        if is_element:
            text = element.text or ""
            record.write(text)
            for outer in opened:
                outer.add(text)
        above.adopt(record)
        if len(element):
            stack.append((record, iter(element), opened, record, above))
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

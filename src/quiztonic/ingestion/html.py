"""HTML to Markdown: the main text of a web page, or of HTML pasted as text (F-6, DESIGN 4.8).

trafilatura finds the main content and writes it as Markdown (headings, lists, tables), without
menus, banners, sidebars and footers. It only ever extracts from the HTML given here: the page is
fetched by ``ingestion/web.py`` behind its SSRF guards, never by trafilatura's own client.

A cleaning pass runs first, on the lxml tree: it removes what a reader never sees (scripts,
templates, elements marked ``hidden`` or ``aria-hidden``, inline ``display: none``), the hidden
block being the most discreet carrier of a prompt injection (F-30), as hidden text is in a Word
file. Content hidden by a style sheet class stays: the prompt treats the document as data.
"""

import codecs
import copy
import re
import warnings

import charset_normalizer
import lxml.html
from lxml import etree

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
_SPACES = re.compile(r"\s+")
_NUMBER = re.compile(r"[-\u2212+]?\d+")
_XML_DECLARATION = re.compile(r"^\s*<\?xml[^>]*\?>", re.IGNORECASE)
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


def decode_html(body: bytes, charset: str | None = None) -> str:
    """The text of a page: byte order mark, then the ``Content-Type`` charset, then the
    ``<meta>`` charset in the first 4 KiB, then UTF-8 if the bytes are valid UTF-8, then the
    best guess of charset-normalizer. Undecodable bytes become U+FFFD."""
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
    guess = charset_normalizer.from_bytes(body).best()
    return str(guess) if guess is not None else body.decode("cp1252", errors="replace")


def _hidden(element: lxml.html.HtmlElement) -> bool:
    if element.tag in _DROPPED_TAGS or element.get("hidden") is not None:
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


def _exponent(element: lxml.html.HtmlElement) -> bool:
    """A number raised after a digit (``10<sup>6</sup>``), kept as ``10^6`` rather than ``106``;
    any other superscript is joined to its word (``XIX<sup>e</sup>``, ``km<sup>3</sup>``)."""
    previous = element.getprevious()
    if previous is not None:  # its tail, or its own text (``<span>10</span><sup>6</sup>``)
        before = previous.tail or previous.text_content()
    else:
        parent = element.getparent()
        before = (parent.text if parent is not None else None) or ""
    return bool(before and before[-1].isdigit() and _NUMBER.fullmatch(element.text_content()))


def parse_html(html: str) -> lxml.html.HtmlElement | None:
    """The page as an lxml tree, without comments or processing instructions; None if empty.

    The libxml2 HTML parser reads no external entity and opens no network connection.
    """
    parser = lxml.html.HTMLParser(remove_comments=True, remove_pis=True, no_network=True)
    try:
        return lxml.html.document_fromstring(_XML_DECLARATION.sub("", html, count=1), parser)
    except etree.ParserError:  # an empty document
        return None


def clean(root: lxml.html.HtmlElement) -> lxml.html.HtmlElement:
    """Remove, in place, what a reader never sees, and the noise listed above; return ``root``.

    Superscripts and subscripts are joined to their word (``XIX<sup>e</sup>`` is ``XIXe``,
    ``H<sub>2</sub>O`` is ``H2O``), and runs of white space in running text become one space:
    a line break in the source of a paragraph is not a line break on the page.
    """
    dropped = [
        element
        for element in root.iter()
        if isinstance(element.tag, str) and (_hidden(element) or _footnote_call(element))
    ]
    for element in dropped:
        if element.getparent() is not None:  # not already inside a dropped element
            element.drop_tree()
    for element in list(root.iter("sup", "sub")):
        if element.tag == "sup" and _exponent(element):
            element.text = "^" + (element.text or "")
        element.drop_tag()
    # One walk that carries "inside pre or code" down the tree: looking up each element's
    # ancestors would cost elements x depth (a book nests markup 255 levels deep).
    stack: list[tuple[lxml.html.HtmlElement, bool]] = [(root, False)]
    while stack:
        element, raw = stack.pop()
        if not isinstance(element.tag, str):
            continue
        raw = raw or element.tag in _RAW_TEXT_TAGS
        if not raw:
            if element.text:
                element.text = _SPACES.sub(" ", element.text)
            if element.tail:
                element.tail = _SPACES.sub(" ", element.tail)
        stack.extend((child, raw) for child in element)
    return root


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
_NON_SPACE = re.compile(r"\S")
PASTED_HTML_MIN_SHARE = 0.10
PASTED_HTML_MIN_TAGS = 5


def tag_share(text: str) -> tuple[int, float]:
    """The HTML tags of ``text`` outside Markdown code, and their share of its visible
    characters (white space left out)."""
    prose = _INLINE_CODE.sub("", _FENCED_CODE.sub("", text))
    tags = _HTML_TAG.findall(prose)
    visible = len(_NON_SPACE.findall(prose))
    if not visible:
        return 0, 0.0
    return len(tags), sum(len(_NON_SPACE.findall(tag)) for tag in tags) / visible


def looks_like_html(text: str) -> bool:
    """Whether a text sent as plain text or Markdown is in fact HTML (``html_converted``)."""
    if HTML_DOCUMENT.match(text[:4096]):
        return True
    count, share = tag_share(text)
    return count >= PASTED_HTML_MIN_TAGS and share >= PASTED_HTML_MIN_SHARE

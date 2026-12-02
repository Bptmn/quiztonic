"""Write the OCR ground truth of the corpus from proofread Wikisource pages (N-2).

    uv run python -I evals/corpus/ocr_truth.py [--only ID ...] [--discover]

Every manifest entry with a ``ground_truth`` file and ``params.wikisource_page`` names a
``Page:`` of Wikisource, whose scan (a page of a DjVu or PDF on Commons) is downloaded by
``fetch.py`` and whose proofread transcription becomes the expected text of that page. The
transcription is read at the revision pinned in ``params.revid`` and written as plain text
(``ocr_truth/<id>.txt``). ``--discover`` also prints, for each page, its current revision,
proofreading level and scan URL, to fill the manifest.

Conventions of the text, to keep in mind when computing a CER: running heads, page numbers
and footnotes are kept as printed; footnote call markers are dropped; formulas are LaTeX
between ``$``; table cells are separated by spaces; Wikisource modernizes the long s
(U+017F becomes ``s``) and joins nothing across lines, so compare after normalizing whitespace.

Network: Wikimedia APIs only, sequential, a generic User-Agent without name or email, and the
``Retry-After`` of a 429 is honoured.
"""

import argparse
import re
import sys
import time
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit, urlunsplit

import httpx

if __package__ in (None, ""):  # run by path under ``python -I``: import this repository
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from evals.corpus.manifest import CORPUS_DIR, Entry, load_manifest

USER_AGENT = "corpus-fetch-bot/1.0 (test corpus builder; low volume, sequential) python-httpx"
PAUSE_S = 3.0
THUMB_WIDTH = 1280  # a standard Wikimedia thumbnail width, about the resolution of the scans

_BLOCK_TAGS = {
    "p",
    "div",
    "br",
    "tr",
    "li",
    "table",
    "h1",
    "h2",
    "h3",
    "h4",
    "h5",
    "h6",
    "dd",
    "dt",
    "center",
    "blockquote",
    "pre",
    "ol",
    "ul",
    "dl",
    "hr",
}
_CELL_TAGS = {"td", "th"}
_SKIP_CLASSES = {"prp-page-qualityheader", "mw-editsection", "reference", "noprint"}
_VOID_TAGS = {"br", "img", "hr", "meta", "link", "input", "wbr", "area", "col", "source"}
# Notes that Wikisource adds to a page and that are not printed on the scan.
_EDITORIAL_LINES = (re.compile(r"Les corrections sont expliquées en page de discussion\.?"),)
# Back-links of footnotes (``↑``, ``↑ a, b et c``), which are not printed either.
_FOOTNOTE_BACKLINK = re.compile(r"^↑ (?:[a-z](?:, [a-z])* (?:et|and) [a-z] )?")


class _TranscriptionParser(HTMLParser):
    """Visible text of a rendered ``Page:``, line by line."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self._skip_depth = 0  # > 0 inside a skipped element

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = {name: value or "" for name, value in attrs}
        if self._skip_depth:
            if tag not in _VOID_TAGS:
                self._skip_depth += 1
            return
        classes = set(attributes.get("class", "").split())
        hidden = "display:none" in attributes.get("style", "").replace(" ", "")
        if tag in ("style", "script") or hidden or classes & _SKIP_CLASSES:
            if tag not in _VOID_TAGS:
                self._skip_depth = 1
            return
        if tag == "img" and any(c.startswith("mwe-math-fallback") for c in classes):
            self.parts.append(f" ${self._latex(attributes.get('alt', ''))}$ ")
        elif tag in _BLOCK_TAGS:
            self.parts.append("\n")
        elif tag in _CELL_TAGS:
            self.parts.append(" ")

    def handle_endtag(self, tag: str) -> None:
        if self._skip_depth:
            self._skip_depth -= 1
            return
        if tag in _BLOCK_TAGS:
            self.parts.append("\n")

    def handle_data(self, data: str) -> None:
        if not self._skip_depth:
            self.parts.append(data)

    @staticmethod
    def _latex(alt: str) -> str:
        match = re.fullmatch(r"\s*\{\\displaystyle\s*(.*)\}\s*", alt, flags=re.DOTALL)
        return (match.group(1) if match else alt).strip()


def clean_text(text: str) -> str:
    """Normalize spaces, drop Wikisource notes and footnote back-links, keep single blank lines.

    Idempotent, so it can be applied again to a file it already wrote.
    """
    text = text.replace("\xa0", " ").replace("\u202f", " ")
    out: list[str] = []
    for raw in text.split("\n"):
        line = _FOOTNOTE_BACKLINK.sub("", re.sub(r"[ \t]+", " ", raw).strip())
        if any(pattern.fullmatch(line) for pattern in _EDITORIAL_LINES):
            continue
        if line or (out and out[-1]):
            out.append(line)
    return "\n".join(out).strip() + "\n"


def html_to_text(html: str) -> str:
    parser = _TranscriptionParser()
    parser.feed(html)
    parser.close()
    return clean_text("".join(parser.parts))


def _get(client: httpx.Client, host: str, **params: str) -> dict[str, Any]:
    params |= {"format": "json", "formatversion": "2"}
    for _ in range(5):
        response = client.get(f"https://{host}/w/api.php", params=params)
        if response.status_code == 429:
            wait = int(response.headers.get("retry-after", "30")) + 2
            print(f"  429 from {host}, waiting {wait} s", file=sys.stderr)
            time.sleep(wait)
            continue
        response.raise_for_status()
        time.sleep(PAUSE_S)
        payload: dict[str, Any] = response.json()
        if "error" in payload:
            raise RuntimeError(f"{host}: {payload['error']}")
        return payload
    raise RuntimeError(f"{host} kept answering 429")


def _strip_query(url: str) -> str:
    parts = urlsplit(url)
    return urlunsplit((parts.scheme, parts.netloc, parts.path, "", ""))


def _scan_of(page_title: str) -> tuple[str, int]:
    """``Page:Book.djvu/12`` -> (``File:Book.djvu``, 12); a single-page file has page 1."""
    name = page_title.split(":", 1)[1]
    match = re.fullmatch(r"(.+\.(?:djvu|pdf))/(\d+)", name)
    if match:
        return f"File:{match.group(1)}", int(match.group(2))
    return f"File:{name}", 1


def discover(client: httpx.Client, entry: Entry) -> dict[str, Any]:
    host, title = entry.params["wiki"], entry.params["wikisource_page"]
    info = _get(
        client,
        host,
        action="query",
        prop="revisions|proofread",
        titles=title,
        rvprop="ids|timestamp",
    )
    page = info["query"]["pages"][0]
    file_title, number = _scan_of(title)
    image = _get(
        client,
        host,
        action="query",
        prop="imageinfo",
        titles=file_title,
        iiprop="url|size|mime|extmetadata",
        iiurlparam=f"page{number}-{THUMB_WIDTH}px",
        iiextmetadatafilter="LicenseShortName",
    )
    imageinfo = image["query"]["pages"][0]["imageinfo"][0]
    return {
        "id": entry.id,
        "revid": page["revisions"][0]["revid"],
        "timestamp": page["revisions"][0]["timestamp"],
        "quality": page.get("proofread", {}).get("quality"),
        "scan_page": number,
        # The API sometimes names a smaller standard width than asked; the asked one is served.
        "thumb_url": re.sub(
            r"/page\d+-\d+px-",
            f"/page{number}-{THUMB_WIDTH}px-",
            _strip_query(imageinfo["thumburl"]),
        ),
        "file_page": imageinfo["descriptionurl"],
        "file_license": imageinfo.get("extmetadata", {}).get("LicenseShortName", {}).get("value"),
    }


def transcription(client: httpx.Client, entry: Entry, revid: int) -> str:
    parsed = _get(
        client,
        entry.params["wiki"],
        action="parse",
        oldid=str(revid),
        prop="text",
        disablelimitreport="1",
        disableeditsection="1",
    )
    return html_to_text(parsed["parse"]["text"])


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--only", nargs="*", default=None, help="entry ids to process")
    parser.add_argument("--discover", action="store_true", help="print current page metadata")
    args = parser.parse_args()
    entries = [
        e
        for e in load_manifest()
        if e.ground_truth and "wikisource_page" in e.params and (not args.only or e.id in args.only)
    ]
    with httpx.Client(headers={"User-Agent": USER_AGENT}, timeout=40) as client:
        for entry in entries:
            if args.discover:
                found = discover(client, entry)
                print("  ".join(f"{key}={value}" for key, value in found.items()))
                revid = int(found["revid"])
            else:
                revid = int(entry.params["revid"])
            if entry.ground_truth is None:  # filtered above, for the type checker
                continue
            target = CORPUS_DIR / entry.ground_truth
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(transcription(client, entry, revid), encoding="utf-8")
            print(f"{entry.id}: {target.relative_to(CORPUS_DIR)} (revision {revid})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""The landing page in site/, published by GitHub Pages (C-65): static, self-contained."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SITE = ROOT / "site"
PAGE = SITE / "index.html"
API_FONTS = ROOT / "src" / "quiztonic" / "api" / "static" / "fonts"


# The one script from another site: the GoatCounter visit counter (C-76).
COUNTER = (
    '<script data-goatcounter="https://bvelabs.goatcounter.com/count" async'
    ' src="https://gc.zgo.at/count.js"></script>'
)
COUNTER_PATH = (
    "<script>window.goatcounter = {path: function (p) { return location.host + p }}</script>"
)


def test_landing_page_loads_nothing_from_another_site() -> None:
    page = PAGE.read_text(encoding="utf-8")
    # Only the visit counter's two scripts; no third-party stylesheet or font: links to GitHub
    # are plain anchors.
    assert page.count(COUNTER) == 1
    assert page.count(COUNTER_PATH) == 1
    assert page.count("<script") == 2
    assert '<link rel="stylesheet"' not in page
    assert "fonts.googleapis.com" not in page
    for url in re.findall(r"url\(\"?([^\")]+)\"?\)", page):
        assert not url.startswith(("http:", "https:", "//")), url


def test_landing_page_fonts_are_next_to_it() -> None:
    page = PAGE.read_text(encoding="utf-8")
    fonts = re.findall(r'url\("(fonts/[^"]+)"\)', page)
    assert fonts
    for font in fonts:
        assert (SITE / font).is_file(), font


def test_landing_page_fonts_match_the_web_app() -> None:
    # One typeface set for the product: the site keeps a copy because Pages serves site/ alone.
    for font in API_FONTS.iterdir():
        copy = SITE / "fonts" / font.name
        assert copy.is_file(), font.name
        assert copy.read_bytes() == font.read_bytes(), font.name


def test_landing_page_images_are_next_to_it() -> None:
    # The demo GIF (scripts/record_demo.py) and any other image: in site/, served with the page.
    page = PAGE.read_text(encoding="utf-8")
    images = re.findall(r'<img [^>]*src="([^"]+)"', page)
    assert "demo.gif" in images
    for image in images:
        assert not image.startswith(("http:", "https:", "//")), image
        assert (SITE / image).is_file(), image


def test_link_preview_image_is_served_with_the_declared_size() -> None:
    # Link previews (Open Graph, X card) need an absolute URL to a file Pages serves from site/.
    page = PAGE.read_text(encoding="utf-8")
    meta = dict(re.findall(r'<meta (?:property|name)="([^"]+)" content="([^"]*)">', page))
    base = "https://quiztonic.bvelabs.dev/"
    assert meta["og:url"] == base
    assert meta["twitter:card"] == "summary_large_image"
    for tag in ("og:image", "twitter:image"):
        assert meta[tag].startswith(base), meta[tag]
    image = SITE / meta["og:image"].removeprefix(base)
    header = image.read_bytes()[:24]
    assert header.startswith(b"\x89PNG\r\n\x1a\n")
    size = (int.from_bytes(header[16:20], "big"), int.from_bytes(header[20:24], "big"))
    assert size == (int(meta["og:image:width"]), int(meta["og:image:height"]))

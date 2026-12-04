"""Small OpenDocument files and EPUB books for the tests, written from XML (F-41).

Each helper writes a complete package around the few elements a test needs: the ``mimetype``
entry first, as both formats require, then the manifest and the content parts.
"""

from urllib.parse import quote

from evals.corpus.ooxml import write_zip

ODF_TEXT = "application/vnd.oasis.opendocument.text"
ODF_PRESENTATION = "application/vnd.oasis.opendocument.presentation"
_DECL = '<?xml version="1.0" encoding="UTF-8"?>\n'
ODF_NAMESPACES = (
    'xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" '
    'xmlns:style="urn:oasis:names:tc:opendocument:xmlns:style:1.0" '
    'xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0" '
    'xmlns:table="urn:oasis:names:tc:opendocument:xmlns:table:1.0" '
    'xmlns:draw="urn:oasis:names:tc:opendocument:xmlns:drawing:1.0" '
    'xmlns:presentation="urn:oasis:names:tc:opendocument:xmlns:presentation:1.0" '
    'xmlns:fo="urn:oasis:names:tc:opendocument:xmlns:xsl-fo-compatible:1.0" '
    'xmlns:svg="urn:oasis:names:tc:opendocument:xmlns:svg-compatible:1.0" '
    'xmlns:xlink="http://www.w3.org/1999/xlink"'
)
_MANIFEST_NS = "urn:oasis:names:tc:opendocument:xmlns:manifest:1.0"


def p(text: str, style: str | None = None) -> str:
    attribute = f' text:style-name="{style}"' if style else ""
    return f"<text:p{attribute}>{text}</text:p>"


def h(text: str, level: int = 1) -> str:
    return f'<text:h text:outline-level="{level}">{text}</text:h>'


def odf_package(
    mimetype: str,
    body: str,
    *,
    automatic_styles: str = "",
    styles: str = "",
    encrypted: bool = False,
    extra: dict[str, bytes] | None = None,
) -> bytes:
    """An OpenDocument package: ``body`` inside ``office:text`` or ``office:presentation``."""
    kind = "text" if mimetype == ODF_TEXT else "presentation"
    content = (
        f'{_DECL}<office:document-content {ODF_NAMESPACES} office:version="1.3">'
        f"<office:automatic-styles>{automatic_styles}</office:automatic-styles>"
        f"<office:body><office:{kind}>{body}</office:{kind}></office:body>"
        "</office:document-content>"
    )
    styles_xml = (
        f'{_DECL}<office:document-styles {ODF_NAMESPACES} office:version="1.3">'
        f"<office:styles>{styles}</office:styles></office:document-styles>"
    )
    encryption = (
        '<manifest:encryption-data manifest:checksum-type="SHA1/1K" manifest:checksum="x">'
        '<manifest:algorithm manifest:algorithm-name="Blowfish CFB"/>'
        "</manifest:encryption-data>"
        if encrypted
        else ""
    )
    manifest = (
        f'{_DECL}<manifest:manifest xmlns:manifest="{_MANIFEST_NS}" manifest:version="1.3">'
        f'<manifest:file-entry manifest:full-path="/" manifest:media-type="{mimetype}"/>'
        '<manifest:file-entry manifest:full-path="content.xml" manifest:media-type="text/xml">'
        f"{encryption}</manifest:file-entry>"
        '<manifest:file-entry manifest:full-path="styles.xml" manifest:media-type="text/xml"/>'
        "</manifest:manifest>"
    )
    parts = {
        "mimetype": mimetype.encode(),
        "META-INF/manifest.xml": manifest.encode(),
        "content.xml": content.encode(),
        "styles.xml": styles_xml.encode(),
    }
    parts.update(extra or {})
    return write_zip(parts)


def odt(
    body: str,
    *,
    automatic_styles: str = "",
    styles: str = "",
    encrypted: bool = False,
    extra: dict[str, bytes] | None = None,
) -> bytes:
    return odf_package(
        ODF_TEXT,
        body,
        automatic_styles=automatic_styles,
        styles=styles,
        encrypted=encrypted,
        extra=extra,
    )


def frame(content: str, presentation_class: str | None = None) -> str:
    attribute = f' presentation:class="{presentation_class}"' if presentation_class else ""
    return f"<draw:frame{attribute}><draw:text-box>{content}</draw:text-box></draw:frame>"


def slide(*shapes: str, notes: str = "") -> str:
    if notes and not notes.startswith("<"):
        notes = p(notes)
    notes_xml = f"<presentation:notes>{frame(notes, 'notes')}</presentation:notes>" if notes else ""
    return f'<draw:page draw:name="s">{"".join(shapes)}{notes_xml}</draw:page>'


def odp(*slides: str, encrypted: bool = False, extra: dict[str, bytes] | None = None) -> bytes:
    return odf_package(ODF_PRESENTATION, "".join(slides), encrypted=encrypted, extra=extra)


# --- EPUB -----------------------------------------------------------------------------------

_CONTAINER = (
    f'{_DECL}<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">'
    '<rootfiles><rootfile full-path="{path}" media-type="application/oebps-package+xml"/>'
    "</rootfiles></container>"
)


def xhtml(body: str, title: str = "Chapitre") -> str:
    return (
        f"{_DECL}<!DOCTYPE html>\n"
        '<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops">'
        f'<head><title>{title}</title><link rel="stylesheet" href="style.css"/></head>'
        f"<body>{body}</body></html>"
    )


def epub(
    documents: dict[str, str],
    *,
    spine: list[str] | None = None,
    manifest: str = "",
    spine_attributes: dict[str, str] | None = None,
    guide: str = "",
    package_path: str = "OEBPS/content.opf",
    extra: dict[str, bytes] | None = None,
) -> bytes:
    """An EPUB 3 book: each document (name -> XHTML body or whole file) in the manifest, its
    href escaped as a URL path, the spine in the given order (default: the documents')."""
    folder = package_path.rsplit("/", 1)[0] + "/" if "/" in package_path else ""
    items = []
    parts: dict[str, bytes] = {}
    for index, (name, html) in enumerate(documents.items()):
        items.append(
            f'<item id="d{index}" href="{quote(name)}" media-type="application/xhtml+xml"/>'
        )
        parts[folder + name] = (html if html.startswith("<?xml") else xhtml(html)).encode()
    ids = {name: f"d{index}" for index, name in enumerate(documents)}
    order = spine if spine is not None else list(documents)
    attributes = spine_attributes or {}
    itemrefs = "".join(
        f'<itemref idref="{ids.get(name, name)}"{attributes.get(name, "")}/>' for name in order
    )
    opf = (
        f'{_DECL}<package xmlns="http://www.idpf.org/2007/opf" version="3.0" '
        'unique-identifier="id"><metadata xmlns:dc="http://purl.org/dc/elements/1.1/">'
        '<dc:identifier id="id">urn:uuid:test</dc:identifier><dc:title>Livre</dc:title>'
        "<dc:language>fr</dc:language></metadata>"
        f"<manifest>{''.join(items)}{manifest}</manifest>"
        f"<spine>{itemrefs}</spine>{guide}</package>"
    )
    package = {
        "mimetype": b"application/epub+zip",
        "META-INF/container.xml": _CONTAINER.replace("{path}", package_path).encode(),
        package_path: opf.encode(),
    }
    package.update(parts)
    package.update(extra or {})
    return write_zip(package)

"""Ingestion: any accepted source turned into a normalized, segmented ``Document``.

``sources.ingest`` is the entry point: it detects an upload's format from its content
(``detect.py``), reads it with that format's adapter (PDF, Word, PowerPoint, OpenDocument,
EPUB, subtitles, images, HTML, plain text or Markdown), normalizes the text (``normalize.py``),
cuts it into sections and passages with absolute offsets (``segment.py``) and detects its
language (``language.py``). OCR of pages without a text layer is added by the service, which
calls ``read_pages`` and ``build_paged_document`` itself (F-35); a web page is fetched by
``web.py`` and read by ``ingest_page`` (F-6).

Every input is untrusted: each adapter bounds its work (size, entries, markup, pixels) before
parsing, and a refusal is a domain error with a stable code. A value marked "default choice"
is a reasoned default that no benchmark has tuned yet; it may move once measured.
"""

"""Domain errors, one per problem code of docs/api.md#errors.

Each class carries a stable machine ``code`` and an HTTP ``status``; the API turns any of them
into an RFC 9457 problem (``api/problems.py``). The ``detail`` is shown to the client: it never
holds document content, an upstream message or a secret.
"""

from typing import ClassVar


class QuizTonicError(Exception):
    """Base class: carries the problem ``code``, HTTP ``status`` and a human ``detail``."""

    code: ClassVar[str]
    status: ClassVar[int]

    def __init__(self, detail: str) -> None:
        super().__init__(detail)
        self.detail = detail


class InvalidRequest(QuizTonicError):
    code = "invalid_request"
    status = 400


class PayloadTooLarge(QuizTonicError):
    code = "payload_too_large"
    status = 413


class TooManyPages(QuizTonicError):
    code = "too_many_pages"
    status = 413


class DocumentTooLong(QuizTonicError):
    code = "document_too_long"
    status = 413


class UnsupportedMediaType(QuizTonicError):
    code = "unsupported_media_type"
    status = 415


class DocumentTooShort(QuizTonicError):
    code = "document_too_short"
    status = 422


class PdfNoTextLayer(QuizTonicError):
    """Too little of a PDF could be read: no usable text layer, and OCR off, failed or empty."""

    code = "pdf_no_text_layer"
    status = 422


class NoTextDetected(QuizTonicError):
    """No slide of a presentation holds readable text, or an image holds none (F-36)."""

    code = "no_text_detected"
    status = 422


class PdfUnreadable(QuizTonicError):
    code = "pdf_unreadable"
    status = 422


class DocumentUnreadable(QuizTonicError):
    """An uploaded file (Word, PowerPoint, OpenDocument, EPUB, image...) that is damaged, or built
    in a way refused for safety; or HTML (a web page, pasted HTML) that the decoder or the
    extractor cannot read."""

    code = "document_unreadable"
    status = 422


class UrlNotAllowed(QuizTonicError):
    """A web page address refused before any request: syntax, scheme, port, or a host that is
    not on the public web (F-6). The message never says which address a name resolved to."""

    code = "url_not_allowed"
    status = 422


class FocusEmpty(QuizTonicError):
    """The requested pages or sections hold no passage."""

    code = "focus_empty"
    status = 422


class NoValidQuestion(QuizTonicError):
    """No question passed verification, within the attempt budget or before the deadline."""

    code = "no_valid_question"
    status = 422


class UpstreamUnavailable(QuizTonicError):
    """A model provider failed; ``upstream_status`` is its HTTP status, ``None`` without one."""

    code = "upstream_unavailable"
    status = 503

    def __init__(self, detail: str, *, upstream_status: int | None = None) -> None:
        super().__init__(detail)
        self.upstream_status = upstream_status

    @property
    def transient(self) -> bool:
        """Worth one more try: rate limit, provider error, timeout, or no HTTP answer at all."""
        status = self.upstream_status
        return status is None or status in (408, 429) or status >= 500


class UrlFetchFailed(QuizTonicError):
    """The web page could not be fetched: no answer, an HTTP error, too many redirects (F-6)."""

    code = "url_fetch_failed"
    status = 502


class UrlTimeout(QuizTonicError):
    """The web page did not arrive within the total time limit (F-6)."""

    code = "url_timeout"
    status = 504


class CreditLimitReached(QuizTonicError):
    """The OpenRouter key ran out of credit or hit its spending limit: retrying cannot help."""

    code = "credit_limit_reached"
    status = 503


class QuizNotFound(QuizTonicError):
    """No stored quiz with this id for this client key: never stored, deleted, expired, or
    another key's (docs/api.md#quiz-memory)."""

    code = "quiz_not_found"
    status = 404


class MemoryDisabled(QuizTonicError):
    """The server keeps no quizzes (``QUIZTONIC_MEMORY__ENABLED=false``)."""

    code = "memory_disabled"
    status = 404


class CrossOrigin(QuizTonicError):
    """A change (anything but reading) made with the browser session from a page that is not
    this server's own (docs/api.md#browser-sessions)."""

    code = "cross_origin"
    status = 403


class TooManyAttempts(QuizTonicError):
    """Too many sign-in attempts in the last minute (docs/api.md#browser-sessions)."""

    code = "too_many_attempts"
    status = 429


class DemoReadOnly(QuizTonicError):
    """The public demo instance (C-72) refuses what would cost money or change what every
    visitor sees: generating a quiz, deleting quizzes. Retaking a quiz stays allowed."""

    code = "demo_read_only"
    status = 403

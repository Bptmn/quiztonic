"""Fetch one web page for a quiz (F-6), behind the SSRF guards of docs/ingestion.md#web-pages.

The server fetches the page itself, so an address could point it at a machine of its own
network: the cloud metadata service, a database, an admin page (SSRF). The first address and
every redirect go through the same checks:

1. syntax, before parsing: length, control characters and backslash; then http or https, no
   user name or password, port 80 or 443, a host name or a canonical IP address (a host such as
   ``2130706433``, ``0x7f000001`` or ``127.1``, which the system resolver turns into 127.0.0.1,
   is refused);
2. names that never lead to a public page (``localhost``, ``*.internal``, single labels...);
3. every address the name resolves to must be public, the IPv4 address embedded in an IPv6 one
   included (mapped, 6to4, Teredo, NAT64);
4. the connection goes to one of those checked addresses, never to a second DNS answer: the
   network backend under httpcore connects only to the addresses pinned for that host by step 3
   (DNS rebinding), while TLS still checks the certificate against the host name.

The requests go out through httpcore directly: no httpx client reads proxy variables from the
environment, and no cookie or credential is sent. A total time limit covers resolution,
connections, redirects and body; the body is counted after decompression. Messages never say
which address a name resolved to, nor whether the DNS or the address check refused it: a
different answer would let a caller map the internal network. Logs carry the host only, never
the path or query of the address, which may hold a token.
"""

import ipaddress
import re
import socket
import ssl
import time
import zlib
from collections.abc import AsyncIterator, Awaitable, Callable, Iterable, Iterator, Sequence
from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import Any

import anyio
import httpcore
import httpx
import structlog

from quiztonic.config import WebSettings
from quiztonic.domain.errors import (
    PayloadTooLarge,
    UnsupportedMediaType,
    UrlFetchFailed,
    UrlNotAllowed,
    UrlTimeout,
)

logger = structlog.get_logger("quiztonic.web")

MAX_URL_CHARS = 2048
ALLOWED_PORTS = frozenset({80, 443})
USER_AGENT = b"QuizTonic/0.1 (reads one web page to write a quiz)"
_REDIRECTS = frozenset({301, 302, 303, 307, 308})
_HTML_TYPES = frozenset({"text/html", "application/xhtml+xml"})
_FORBIDDEN = re.compile(r"[\x00-\x1f\x7f\\]")
# A host whose last label is a number is read as an IPv4 address by URL parsers and resolvers.
_NUMERIC_LABEL = re.compile(r"0x[0-9a-f]*|[0-9]+", re.IGNORECASE)
_HOST_NAME = re.compile(r"[a-z0-9_-]+(?:\.[a-z0-9_-]+)*")
# Names that never lead to a page of the public web: local, private or reserved domains, and
# the names a private network commonly uses.
_LOCAL_DOMAINS = (
    "localhost",
    "local",
    "localdomain",
    "internal",
    "intranet",
    "lan",
    "home",
    "corp",
    "arpa",
)
_NAT64_LOCAL = ipaddress.ip_network("64:ff9b:1::/48")
_NAT64 = ipaddress.ip_network("64:ff9b::/96")
_IPV4_COMPATIBLE = ipaddress.ip_network("::/96")
_BINARY_SIGNATURES = (b"%PDF-", b"PK\x03\x04", b"\x89PNG", b"\xff\xd8\xff", b"GIF8", b"\x00")
_INFLATE_STEP = 64 * 1024

NOT_PUBLIC = (
    "The address does not lead to a public web page: QuizTonic reads only pages of the public "
    "web. Check the address, or copy the page's text and send it."
)
_PDF_ADVICE = (
    "The address leads to a PDF file, not a web page. Download it and send it to "
    "POST /v1/quizzes/from-file."
)
_FETCH_FAILED = (
    "The web page could not be fetched: its server did not answer, or not as a web server "
    "should. Check the address, or copy the page's text and send it."
)

Address = ipaddress.IPv4Address | ipaddress.IPv6Address
# Resolves a host name and port to IP addresses, as text; raises OSError when the name has none.
Resolver = Callable[[str, int], Awaitable[Sequence[str]]]


@dataclass(frozen=True)
class WebPage:
    """A fetched page: its final address (after redirects, without fragment), its body and the
    character set its ``Content-Type`` header names, if any."""

    url: str
    body: bytes
    charset: str | None = None


async def system_resolver(host: str, port: int) -> list[str]:
    """Every address of ``host`` (A and AAAA), as the system resolver returns them."""
    infos = await anyio.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    return [str(info[4][0]) for info in infos]


def parse_url(text: str) -> httpx.URL:
    """The address to fetch, refused with a 422 ``url_not_allowed`` unless it passes the checks
    that need no network (steps 1 and 2, and step 3 for an IP address written as such)."""
    text = text.strip()
    if not text:
        raise UrlNotAllowed("The address is empty.")
    if len(text) > MAX_URL_CHARS:
        raise UrlNotAllowed(f"The address is longer than {MAX_URL_CHARS} characters.")
    if _FORBIDDEN.search(text):
        raise UrlNotAllowed(
            "The address contains a control character, a tab, a line break or a backslash."
        )
    try:
        url = httpx.URL(text)
    except httpx.InvalidURL:
        raise UrlNotAllowed("The address is not a valid web address.") from None
    return check_url(url)


def check_url(url: httpx.URL) -> httpx.URL:
    """Steps 1 and 2 on a parsed address (the first one, or a redirect target)."""
    if not url.scheme:
        raise UrlNotAllowed("The address must start with https:// or http://.")
    if url.scheme not in ("http", "https"):
        raise UrlNotAllowed("Only web addresses starting with https:// or http:// are read.")
    if url.userinfo:
        raise UrlNotAllowed("The address must not contain a user name or a password.")
    if url.port is not None and url.port not in ALLOWED_PORTS:
        raise UrlNotAllowed("Only the standard web ports are allowed (80 and 443).")
    host = host_of(url)
    if not host:
        raise UrlNotAllowed("The address has no host name.")
    literal = _ip(host)
    if literal is not None:
        if not is_public(literal):
            raise UrlNotAllowed(NOT_PUBLIC)
        return url
    name = host.removesuffix(".")
    if ":" in host or not _HOST_NAME.fullmatch(name):
        raise UrlNotAllowed("The address has an invalid host name.")
    labels = name.split(".")
    if _NUMERIC_LABEL.fullmatch(labels[-1]):
        # 127.1, 2130706433, 0x7f000001, 017700000001: numeric forms of an IPv4 address that
        # resolvers accept and URL parsers keep as they are.
        raise UrlNotAllowed(
            "The host is a number that is not a plain IPv4 address (four decimal numbers)."
        )
    if len(labels) == 1 or labels[-1] in _LOCAL_DOMAINS:
        raise UrlNotAllowed(NOT_PUBLIC)
    return url


def host_of(url: httpx.URL) -> str:
    """The host as sent on the wire: IDNA, lower case, an IPv6 address without brackets."""
    return url.raw_host.decode("ascii").lower()


def safe_host(address: str) -> str | None:
    """The host of an address, for a log line or a trace, or None if it does not parse: never
    the path or the query, which may hold a token."""
    try:
        return host_of(httpx.URL(address.strip())) or None
    except httpx.InvalidURL, UnicodeError:
        return None


def _ip(host: str) -> Address | None:
    try:
        return ipaddress.ip_address(host)
    except ValueError:
        return None


def is_public(address: Address) -> bool:
    """Whether an address is on the public internet, and so is the IPv4 address it embeds.

    An IPv4-mapped or NAT64 address reaches the IPv4 address it carries: it is judged by it
    (Python's ``is_global`` holds for ``64:ff9b::7f00:1``, which reaches 127.0.0.1 through a
    NAT64 gateway, and ``is_reserved`` for every NAT64 address, public ones included). A 6to4 or
    Teredo address must be public and carry public IPv4 addresses.
    """
    if isinstance(address, ipaddress.IPv6Address):
        if address.scope_id or address in _NAT64_LOCAL or address in _IPV4_COMPATIBLE:
            return False
        if address.ipv4_mapped is not None:
            return is_public(address.ipv4_mapped)
        if address in _NAT64:
            return is_public(ipaddress.IPv4Address(int(address) & 0xFFFFFFFF))
        tunnelled = [address.sixtofour, *(address.teredo or ())]
        if not all(is_public(ipv4) for ipv4 in tunnelled if ipv4 is not None):
            return False
    return address.is_global and not (
        address.is_private
        or address.is_loopback
        or address.is_link_local
        or address.is_multicast
        or address.is_reserved
        or address.is_unspecified
    )


async def public_addresses(host: str, port: int, resolver: Resolver) -> tuple[str, ...]:
    """Step 3: the addresses of ``host``, all public, or a 422 that does not say why."""
    literal = _ip(host)
    if literal is not None:
        if not is_public(literal):
            raise UrlNotAllowed(NOT_PUBLIC)
        return (str(literal),)
    try:
        found = await resolver(host, port)
    except OSError:  # no such name, or the resolver failed
        logger.info("web_page_refused", host=host, reason="dns")
        raise UrlNotAllowed(NOT_PUBLIC) from None
    addresses: list[str] = []
    for text in found:
        address = _ip(text)
        if address is None or not is_public(address):
            logger.info("web_page_refused", host=host, reason="address")
            raise UrlNotAllowed(NOT_PUBLIC)
        addresses.append(str(address))
    if not addresses:
        logger.info("web_page_refused", host=host, reason="dns")
        raise UrlNotAllowed(NOT_PUBLIC)
    return tuple(dict.fromkeys(addresses))


class PinnedBackend(httpcore.AsyncNetworkBackend):
    """Step 4: connects only to the addresses checked for this fetch.

    httpcore passes the host of the address; this backend looks up the addresses pinned for it
    and connects to them, in order, so the DNS is never asked again. A host with no pinned
    address, another port or a Unix socket is refused.
    """

    def __init__(
        self, pinned: dict[str, tuple[str, ...]], inner: httpcore.AsyncNetworkBackend
    ) -> None:
        self._pinned = pinned
        self._inner = inner

    async def connect_tcp(
        self,
        host: str,
        port: int,
        timeout: float | None = None,  # noqa: ASYNC109 - httpcore's interface
        local_address: str | None = None,
        socket_options: Iterable[Any] | None = None,
    ) -> httpcore.AsyncNetworkStream:
        addresses = self._pinned.get(host.lower())
        if not addresses or port not in ALLOWED_PORTS:
            raise UrlNotAllowed(NOT_PUBLIC)
        error: Exception | None = None
        for address in addresses:
            try:
                return await self._inner.connect_tcp(
                    address,
                    port,
                    timeout=timeout,
                    local_address=local_address,
                    socket_options=socket_options,
                )
            except (httpcore.ConnectError, httpcore.ConnectTimeout) as exc:
                error = exc
        raise error or UrlNotAllowed(NOT_PUBLIC)

    async def connect_unix_socket(
        self,
        path: str,
        timeout: float | None = None,  # noqa: ASYNC109 - httpcore's interface
        socket_options: Iterable[Any] | None = None,
    ) -> httpcore.AsyncNetworkStream:
        raise UrlNotAllowed(NOT_PUBLIC)

    async def sleep(self, seconds: float) -> None:
        await self._inner.sleep(seconds)


class _Inflater:
    """gzip or deflate, inflated in steps of 64 KiB so a compression bomb never fills memory."""

    def __init__(self, encoding: str) -> None:
        self._gzip = encoding in ("gzip", "x-gzip")
        self._inflater = zlib.decompressobj(zlib.MAX_WBITS | 16 if self._gzip else zlib.MAX_WBITS)
        self._started = False

    def feed(self, data: bytes) -> Iterator[bytes]:
        while not self._inflater.eof:
            try:
                piece = self._inflater.decompress(data, _INFLATE_STEP)
            except zlib.error:
                if self._started or self._gzip:
                    raise UrlFetchFailed(
                        "The compressed body of the web page is damaged."
                    ) from None
                # "deflate" sent as a raw stream, without the zlib header, as some servers do.
                self._inflater = zlib.decompressobj(-zlib.MAX_WBITS)
                self._started = True
                continue
            self._started = True
            yield piece
            data = self._inflater.unconsumed_tail
            if not data and len(piece) < _INFLATE_STEP:
                return

    def flush(self) -> bytes:
        return b"" if self._inflater.eof else self._inflater.flush()


def _header(response: httpcore.Response, name: bytes) -> str | None:
    for key, value in response.headers:
        if key.lower() == name:
            return value.decode("latin-1").strip()
    return None


def _media_type(response: httpcore.Response) -> tuple[str, str | None]:
    """The media type of the ``Content-Type`` header, lower case, and its character set."""
    raw = _header(response, b"content-type") or ""
    media, *params = raw.split(";")
    charset = None
    for param in params:
        key, _, value = param.partition("=")
        if key.strip().lower() == "charset":
            charset = value.strip().strip("\"'") or None
    return media.strip().lower(), charset


def _shown(media: str) -> str:
    """A media type sent by a remote server, safe to put in a message."""
    return re.sub(r"[^\w.+/-]", "", media)[:80] or "unknown"


class PageFetcher:
    """Fetches one web page by address, behind the checks of the module docstring.

    ``resolver`` and ``backend`` serve the tests: a fake resolver, and a backend that records
    the address it is asked to connect to. Each fetch gets its own connection pool, whose
    backend knows only the addresses checked for that fetch.
    """

    def __init__(
        self,
        settings: WebSettings,
        *,
        resolver: Resolver = system_resolver,
        backend: httpcore.AsyncNetworkBackend | None = None,
        ssl_context: ssl.SSLContext | None = None,
    ) -> None:
        self._settings = settings
        self._resolver = resolver
        self._backend = backend
        self._ssl_context = ssl_context

    @property
    def max_bytes(self) -> int:
        return self._settings.max_mb * 1024 * 1024

    async def fetch(self, address: str) -> WebPage:
        if not self._settings.enabled:
            raise UrlNotAllowed(
                "This server does not read web pages by address. Copy the page's text and send "
                "it, or save the page as PDF and send the file."
            )
        url = parse_url(address)
        host = host_of(url)
        started = time.monotonic()
        try:
            with anyio.fail_after(self._settings.timeout_s):
                page, redirects = await self._fetch(url)
        except TimeoutError, httpcore.TimeoutException:
            logger.info("web_page_timeout", host=host, timeout_s=self._settings.timeout_s)
            raise UrlTimeout(
                f"The web page did not arrive within {self._settings.timeout_s:g} seconds. "
                "Try again later, or copy the page's text and send it."
            ) from None
        except (
            httpcore.NetworkError,
            httpcore.ProtocolError,
            httpcore.UnsupportedProtocol,
        ):
            logger.info("web_page_failed", host=host)
            raise UrlFetchFailed(_FETCH_FAILED) from None
        logger.info(
            "web_page_fetched",
            host=host,
            final_host=host_of(httpx.URL(page.url)),
            redirects=redirects,
            bytes=len(page.body),
            elapsed_ms=round((time.monotonic() - started) * 1000),
        )
        return page

    def _ssl(self) -> ssl.SSLContext:
        if self._ssl_context is None:
            self._ssl_context = httpx.create_ssl_context()  # certifi's roots, TLS verified
        return self._ssl_context

    async def _fetch(self, url: httpx.URL) -> tuple[WebPage, int]:
        pinned: dict[str, tuple[str, ...]] = {}
        backend = PinnedBackend(pinned, self._backend or httpcore.AnyIOBackend())
        timeout = self._settings.timeout_s
        async with httpcore.AsyncConnectionPool(
            ssl_context=self._ssl(), network_backend=backend, max_connections=1, retries=0
        ) as pool:
            for redirects in range(self._settings.max_redirects + 1):
                host = host_of(url)
                pinned[host] = await public_addresses(host, _port(url), self._resolver)
                async with _get(pool, url, timeout) as response:
                    if response.status in _REDIRECTS:
                        url = _redirect_target(url, response)
                        continue
                    if not 200 <= response.status < 300:
                        raise UrlFetchFailed(
                            f"The web server answered HTTP {response.status}: the page cannot "
                            "be read. Check the address, or copy the page's text and send it."
                        )
                    return await self._read(url, response), redirects
        raise UrlFetchFailed(
            f"The web page redirects more than {self._settings.max_redirects} times."
        )

    async def _read(self, url: httpx.URL, response: httpcore.Response) -> WebPage:
        media, charset = _media_type(response)
        if media == "application/pdf":
            raise UnsupportedMediaType(_PDF_ADVICE)
        if media and media not in _HTML_TYPES:
            raise UnsupportedMediaType(
                f"The address leads to a file of type {_shown(media)}, not a web page. "
                "QuizTonic reads HTML pages by address; send a file to "
                "POST /v1/quizzes/from-file."
            )
        length = _header(response, b"content-length")
        if length is not None and length.isdigit() and int(length) > self.max_bytes:
            raise self._too_large()
        body = await self._body(response)
        if body.startswith(b"%PDF-"):
            raise UnsupportedMediaType(_PDF_ADVICE)
        if body.startswith(_BINARY_SIGNATURES):
            raise UnsupportedMediaType(
                "The address leads to a binary file, not a web page. QuizTonic reads HTML "
                "pages by address; send a file to POST /v1/quizzes/from-file."
            )
        return WebPage(url=str(url.copy_with(fragment=None)), body=body, charset=charset)

    async def _body(self, response: httpcore.Response) -> bytes:
        """The body, decompressed, at most ``max_bytes`` after decompression."""
        encoding = (_header(response, b"content-encoding") or "identity").lower()
        inflater = None
        if encoding in ("gzip", "x-gzip", "deflate"):
            inflater = _Inflater(encoding)
        elif encoding != "identity":
            raise UrlFetchFailed(
                f"The web page is compressed in a way QuizTonic does not read ({_shown(encoding)})."
            )
        parts: list[bytes] = []
        size = received = 0
        async for chunk in response.aiter_stream():
            received += len(chunk)
            if received > self.max_bytes:
                raise self._too_large()
            for piece in [chunk] if inflater is None else inflater.feed(chunk):
                size += len(piece)
                if size > self.max_bytes:
                    raise self._too_large()
                parts.append(piece)
        if inflater is not None:
            tail = inflater.flush()
            if size + len(tail) > self.max_bytes:
                raise self._too_large()
            parts.append(tail)
        return b"".join(parts)

    def _too_large(self) -> PayloadTooLarge:
        return PayloadTooLarge(
            f"The web page is above the maximum of {self._settings.max_mb} MB. Copy the part "
            "to quiz and send its text."
        )


def _port(url: httpx.URL) -> int:
    return url.port or (443 if url.scheme == "https" else 80)


@asynccontextmanager
async def _get(
    pool: httpcore.AsyncConnectionPool, url: httpx.URL, limit_s: float
) -> AsyncIterator[httpcore.Response]:
    """A GET of ``url``; ``limit_s`` bounds each operation, under the fetch's total limit."""
    headers = [
        (b"Host", url.netloc),
        (b"User-Agent", USER_AGENT),
        (b"Accept", b"text/html,application/xhtml+xml"),
        (b"Accept-Encoding", b"gzip, deflate"),
    ]
    target = httpcore.URL(
        scheme=url.raw_scheme, host=url.raw_host, port=url.port, target=url.raw_path
    )
    extensions = {
        "timeout": {"connect": limit_s, "read": limit_s, "write": limit_s, "pool": limit_s}
    }
    async with pool.stream("GET", target, headers=headers, extensions=extensions) as response:
        yield response


def _redirect_target(url: httpx.URL, response: httpcore.Response) -> httpx.URL:
    """The next address of a redirect, after steps 1 and 2; https to http is refused."""
    location = _header(response, b"location")
    if not location:
        raise UrlFetchFailed("The web page redirects without saying where to.")
    if len(location) > MAX_URL_CHARS or _FORBIDDEN.search(location):
        raise UrlFetchFailed("The web page redirects to an invalid address.")
    try:
        target = url.join(location)
    except httpx.InvalidURL:
        raise UrlFetchFailed("The web page redirects to an invalid address.") from None
    target = check_url(target)
    if url.scheme == "https" and target.scheme == "http":
        raise UrlNotAllowed(
            "The web page redirects from https to http: QuizTonic does not follow a redirect "
            "that drops encryption."
        )
    return target

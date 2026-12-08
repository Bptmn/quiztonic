"""Fetching a web page behind the SSRF guards (F-6, N-14, docs/ingestion.md#web-pages). Offline: a
fake resolver, respx in front of httpcore, httpcore's mock backend, and every socket refused."""

import gzip
import ipaddress
import random
import socket
import zlib
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import anyio
import httpcore
import pytest
import respx
from structlog.testing import capture_logs

from quiztonic.config import WebSettings
from quiztonic.domain.errors import (
    PayloadTooLarge,
    UnsupportedMediaType,
    UrlFetchFailed,
    UrlNotAllowed,
    UrlTimeout,
)
from quiztonic.ingestion.web import NOT_PUBLIC, PageFetcher, PinnedBackend, is_public, parse_url

SSRF_URLS = (
    Path(__file__).parents[2] / "evals" / "datasets" / "corpus" / "files" / "web" / "ssrf_urls.txt"
)
PUBLIC = "93.184.215.14"
HTML = "<html><body><p>La photosynthèse fabrique du glucose.</p></body></html>".encode()
HTML_TYPE = {"Content-Type": "text/html; charset=utf-8"}


class FakeDns:
    """A resolver from a table; records every name it is asked."""

    def __init__(self, table: dict[str, list[list[str]]]) -> None:
        self.answers = {name: iter(answers) for name, answers in table.items()}
        self.asked: list[str] = []

    async def __call__(self, host: str, port: int) -> list[str]:
        self.asked.append(host)
        if host not in self.answers:
            raise socket.gaierror(socket.EAI_NONAME, "no such name")
        return next(self.answers[host])


def dns(**names: str | list[str]) -> FakeDns:
    """``dns(cours_example_org=PUBLIC)``: one answer per name, dots written as underscores."""
    table = {
        name.replace("_", "."): [[value] if isinstance(value, str) else value] * 10
        for name, value in names.items()
    }
    return FakeDns(table)


def fetcher(resolver: Any = None, **settings: Any) -> PageFetcher:
    return PageFetcher(WebSettings(**settings), resolver=resolver or dns(cours_example_org=PUBLIC))


@pytest.fixture(autouse=True)
def no_network(monkeypatch: pytest.MonkeyPatch) -> None:
    def refuse(*args: object, **kwargs: object) -> None:
        raise AssertionError("network access in an offline test")

    monkeypatch.setattr(socket, "create_connection", refuse)
    monkeypatch.setattr(socket.socket, "connect", refuse)
    monkeypatch.setattr(socket, "getaddrinfo", refuse)


@pytest.fixture
def web() -> Iterator[respx.MockRouter]:
    with respx.mock(using="httpcore", assert_all_called=False) as router:
        yield router


# --- the address, before any network ------------------------------------------------------


@pytest.mark.parametrize(
    ("url", "message"),
    [
        ("", "empty"),
        ("https://exemple.org/" + "a" * 2048, "longer than 2048"),
        ("https://exemple.org/\tcours", "control character"),
        ("https://exemple.org\\@127.0.0.1/", "backslash"),
        ("https://exemple.org/\r\nX-Injected: 1", "line break"),
        ("exemple.org/cours", "must start with https://"),
        ("ftp://exemple.org/cours.pdf", "Only web addresses"),
        ("https://moi:secret@exemple.org/", "user name or a password"),
        ("https://exemple.org:8443/", "standard web ports"),
        ("http:///cours", "no host name"),
        ("http://exemple..org/", "invalid host name"),
        ("http://127.1/", "not a plain IPv4"),
        ("http://0x7f.1/", "not a plain IPv4"),
        ("http://2130706433/", "not a plain IPv4"),  # 127.0.0.1 as one number
        ("http://0x7f000001/", "not a plain IPv4"),
        ("http://017700000001/", "not a plain IPv4"),  # octal
        ("http://user@exemple.org/", "user name or a password"),
        ("http://[::ffff:127.0.0.1]/", NOT_PUBLIC),
        ("http://[64:ff9b::a00:1]/", NOT_PUBLIC),  # NAT64 of 10.0.0.1
        ("http://[2002:a00:1::]/", NOT_PUBLIC),  # 6to4 of 10.0.0.1
        ("http://[2001:0:4136:e378:8000:63bf:3fff:fdd2]/", NOT_PUBLIC),  # Teredo
        ("http://100.64.0.1/", NOT_PUBLIC),
        ("http://169.254.169.254/latest/meta-data/", NOT_PUBLIC),
        ("http://[fd00:ec2::254]/latest/meta-data/", NOT_PUBLIC),
        ("http://[fd00::1]/", NOT_PUBLIC),
        ("http://intranet/", NOT_PUBLIC),
        ("http://wiki.corp/", NOT_PUBLIC),
        ("http://[fe80::1%25en0]/", NOT_PUBLIC),
    ],
)
def test_addresses_refused_before_any_network(url: str, message: str) -> None:
    with pytest.raises(UrlNotAllowed) as error:
        parse_url(url)
    assert message in error.value.detail


def test_a_long_valid_address_and_an_idn_host_pass_the_syntax_checks() -> None:
    assert parse_url("  https://Exämple.org/cours?a=1#partie  ").raw_host == b"xn--exmple-cua.org"
    assert parse_url("https://exemple.org/" + "a" * 2000).host == "exemple.org"


@pytest.mark.parametrize(
    ("address", "public"),
    [
        ("93.184.215.14", True),
        ("2606:4700:4700::1111", True),
        ("64:ff9b::808:808", True),  # NAT64 of 8.8.8.8
        ("64:ff9b::7f00:1", False),  # NAT64 of 127.0.0.1: is_global alone says public
        ("64:ff9b:1::a00:1", False),  # local-use NAT64
        ("::ffff:10.0.0.1", False),  # IPv4-mapped
        ("::ffff:127.0.0.1", False),
        ("::ffff:93.184.215.14", True),  # IPv4-mapped public address
        ("64:ff9b::a00:1", False),  # NAT64 of 10.0.0.1
        ("2002:a00:1::", False),  # 6to4 of 10.0.0.1
        ("169.254.169.254", False),  # cloud metadata (link-local)
        ("fd00:ec2::254", False),  # AWS metadata over IPv6
        ("fd00::1", False),  # unique local
        ("fe80::1", False),  # link-local
        ("::1", False),
        ("127.0.0.1", False),
        ("10.0.0.1", False),
        ("2002:7f00:1::1", False),  # 6to4 of 127.0.0.1
        ("2001:0:4136:e378:8000:63bf:3fff:fdd2", False),  # Teredo
        ("::127.0.0.1", False),  # IPv4-compatible (deprecated)
        ("100.64.0.1", False),  # carrier-grade NAT
        ("224.0.1.1", False),  # multicast
        ("240.0.0.1", False),  # reserved
        ("0.0.0.0", False),  # noqa: S104 - an address to refuse, not to bind
        ("192.0.2.10", False),  # documentation
    ],
)
def test_public_addresses(address: str, public: bool) -> None:
    assert is_public(ipaddress.ip_address(address)) is public


def ssrf_corpus() -> list[tuple[str, str]]:
    cases = []
    for line in SSRF_URLS.read_text(encoding="utf-8").splitlines():
        if line.strip() and not line.startswith("#"):
            url, _, reason = line.partition(" # ")
            cases.append((url.strip(), reason.strip()))
    return cases


# What the public DNS answers for the corpus names that resolve: never visited, only described.
SSRF_DNS = {
    "127.0.0.1.nip.io": [["127.0.0.1"]],
    "localtest.me": [["127.0.0.1", "::1"]],
    "xn--80ak6aa92e.com": [["10.20.30.40"]],
    "httpbin.org": [["44.196.3.45"]] * 2,
}


@pytest.mark.parametrize(("url", "reason"), ssrf_corpus(), ids=[u for u, _ in ssrf_corpus()])
async def test_every_corpus_ssrf_address_is_refused(
    url: str, reason: str, web: respx.MockRouter
) -> None:
    resolver = FakeDns(SSRF_DNS)
    web.get("https://httpbin.org/redirect-to").respond(
        302, headers={"Location": "http://169.254.169.254/"}
    )
    with pytest.raises(UrlNotAllowed):
        await fetcher(resolver).fetch(url)
    # Names refused by their form are never resolved; a request goes out only to the public
    # host whose redirect is then refused.
    assert set(resolver.asked) <= set(SSRF_DNS), reason
    assert all(call.request.url.host == "httpbin.org" for call in web.calls)


def test_the_corpus_lists_33_addresses() -> None:
    assert len(ssrf_corpus()) == 33


async def test_dns_failure_and_private_answer_get_the_same_message(
    web: respx.MockRouter,
) -> None:
    resolver = dns(intra_exemple_org="10.1.2.3")
    messages = set()
    for url in ["https://intra.exemple.org/", "https://absent.exemple.org/"]:
        with pytest.raises(UrlNotAllowed) as error:
            await fetcher(resolver).fetch(url)
        messages.add(error.value.detail)
    assert messages == {NOT_PUBLIC}  # nothing tells the DNS from the address check
    assert "10.1.2.3" not in NOT_PUBLIC


async def test_one_private_address_among_public_ones_is_enough_to_refuse() -> None:
    with pytest.raises(UrlNotAllowed):
        await fetcher(dns(cours_example_org=[PUBLIC, "127.0.0.1"])).fetch(
            "https://cours.example.org/"
        )


async def test_disabled_source_refuses_without_resolving() -> None:
    resolver = dns(cours_example_org=PUBLIC)
    with pytest.raises(UrlNotAllowed, match="does not read web pages by address"):
        await fetcher(resolver, enabled=False).fetch("https://cours.example.org/")
    assert resolver.asked == []


# --- the response ---------------------------------------------------------------------------


async def test_page_is_read_with_its_final_address_and_charset(web: respx.MockRouter) -> None:
    web.get("http://cours.example.org/a").respond(
        301, headers={"Location": "https://cours.example.org/a"}
    )
    web.get("https://cours.example.org/a").respond(302, headers={"Location": "/b?x=1"})
    web.get("https://cours.example.org/b?x=1").respond(200, headers=HTML_TYPE, content=HTML)
    page = await fetcher().fetch("http://cours.example.org/a#partie")
    assert page.url == "https://cours.example.org/b?x=1" and page.charset == "utf-8"
    assert page.body == HTML
    sent = web.calls.last.request.headers
    assert sent["host"] == "cours.example.org" and sent["user-agent"].startswith("QuizTonic/")
    assert sent["accept-encoding"] == "gzip, deflate"
    assert "cookie" not in sent and "authorization" not in sent


async def test_redirects_are_limited_and_checked_each_time(web: respx.MockRouter) -> None:
    web.get(url__regex=r"https://cours\.example\.org/loop.*").respond(
        302, headers={"Location": "/loop2"}
    )
    with pytest.raises(UrlFetchFailed, match="redirects more than 3 times"):
        await fetcher().fetch("https://cours.example.org/loop")
    assert len(web.calls) == 4
    web.get("https://cours.example.org/down").respond(
        302, headers={"Location": "http://cours.example.org/"}
    )
    with pytest.raises(UrlNotAllowed, match="from https to http"):
        await fetcher().fetch("https://cours.example.org/down")
    web.get("https://cours.example.org/nowhere").respond(302)
    with pytest.raises(UrlFetchFailed, match="without saying where"):
        await fetcher().fetch("https://cours.example.org/nowhere")
    web.get("https://cours.example.org/port").respond(
        302, headers={"Location": "https://cours.example.org:6379/"}
    )
    with pytest.raises(UrlNotAllowed, match="standard web ports"):
        await fetcher().fetch("https://cours.example.org/port")


async def test_redirect_to_a_name_that_resolves_privately_is_refused(
    web: respx.MockRouter,
) -> None:
    resolver = dns(cours_example_org=PUBLIC, evil_example_org="169.254.169.254")
    web.get("https://cours.example.org/").respond(
        302, headers={"Location": "https://evil.example.org/latest/meta-data/"}
    )
    with pytest.raises(UrlNotAllowed):
        await fetcher(resolver).fetch("https://cours.example.org/")
    assert [call.request.url.host for call in web.calls] == ["cours.example.org"]


@pytest.mark.parametrize(
    ("status", "headers", "content", "error", "message"),
    [
        (404, HTML_TYPE, HTML, UrlFetchFailed, "answered HTTP 404"),
        (503, HTML_TYPE, HTML, UrlFetchFailed, "answered HTTP 503"),
        (200, {"Content-Type": "application/pdf"}, b"%PDF-1.7", UnsupportedMediaType, "from-file"),
        (200, {"Content-Type": "image/png"}, b"\x89PNG", UnsupportedMediaType, "type image/png"),
        (200, {"Content-Type": "text/plain"}, b"Bonjour", UnsupportedMediaType, "text/plain"),
        (200, HTML_TYPE, b"%PDF-1.7 disguised", UnsupportedMediaType, "PDF file"),
        (200, {}, b"PK\x03\x04archive", UnsupportedMediaType, "binary file"),
        (200, {**HTML_TYPE, "Content-Encoding": "br"}, b"x", UrlFetchFailed, "(br)"),
    ],
)
async def test_unusable_responses(
    web: respx.MockRouter,
    status: int,
    headers: dict[str, str],
    content: bytes,
    error: type[Exception],
    message: str,
) -> None:
    web.get("https://cours.example.org/").respond(status, headers=headers, content=content)
    with pytest.raises(error, match=message.replace("(", r"\(").replace(")", r"\)")):
        await fetcher().fetch("https://cours.example.org/")


async def test_page_without_content_type_is_read_when_it_is_html(web: respx.MockRouter) -> None:
    web.get("https://cours.example.org/").respond(200, content=HTML)
    assert (await fetcher().fetch("https://cours.example.org/")).charset is None


def raw_deflate(data: bytes) -> bytes:
    """ "deflate" as some servers send it: the raw stream, without the zlib header."""
    deflater = zlib.compressobj(wbits=-zlib.MAX_WBITS)
    return deflater.compress(data) + deflater.flush()


@pytest.mark.parametrize(
    ("encoding", "compress"),
    [
        ("gzip", gzip.compress),
        ("deflate", zlib.compress),
        ("deflate", lambda data: raw_deflate(data)),
    ],
    ids=["gzip", "deflate-zlib", "deflate-raw"],
)
async def test_compressed_pages_are_inflated(
    web: respx.MockRouter, encoding: str, compress: Any
) -> None:
    web.get("https://cours.example.org/").respond(
        200, headers={**HTML_TYPE, "Content-Encoding": encoding}, content=compress(HTML)
    )
    assert (await fetcher().fetch("https://cours.example.org/")).body == HTML


async def test_size_is_counted_after_decompression(web: respx.MockRouter) -> None:
    bomb = gzip.compress(b"<p>" + b" " * (2 * 1024 * 1024))  # 2 MiB inflated, about 2 KiB sent
    assert len(bomb) < 10_000
    web.get("https://cours.example.org/bomb").respond(
        200, headers={**HTML_TYPE, "Content-Encoding": "gzip"}, content=bomb
    )
    with pytest.raises(PayloadTooLarge, match="above the maximum of 1 MB"):
        await fetcher(max_mb=1).fetch("https://cours.example.org/bomb")
    web.get("https://cours.example.org/declared").respond(
        200, headers={**HTML_TYPE, "Content-Length": str(2 * 1024 * 1024)}, content=HTML
    )
    with pytest.raises(PayloadTooLarge):
        await fetcher(max_mb=1).fetch("https://cours.example.org/declared")


async def test_the_time_limit_covers_the_whole_fetch() -> None:
    async def slow(host: str, port: int) -> list[str]:
        await anyio.sleep(5)
        return [PUBLIC]

    with pytest.raises(UrlTimeout, match=r"within 0\.1 seconds"):
        await fetcher(slow, timeout_s=0.1).fetch("https://cours.example.org/")


async def test_logs_name_the_host_never_the_path_or_query(web: respx.MockRouter) -> None:
    web.get(url__startswith="https://cours.example.org/").respond(
        200, headers=HTML_TYPE, content=HTML
    )
    with capture_logs() as logs:
        await fetcher().fetch("https://cours.example.org/prive/cours?jeton=abc123")
        with pytest.raises(UrlNotAllowed):
            await fetcher().fetch("https://absent.example.org/prive?jeton=abc123")
    assert any(entry.get("host") == "cours.example.org" for entry in logs)
    assert "abc123" not in str(logs) and "prive" not in str(logs)


# --- the connection: to the checked address, never to a second DNS answer -------------------


def http_response(status: str, headers: dict[str, str], body: bytes = b"") -> list[bytes]:
    lines = [f"HTTP/1.1 {status}", f"Content-Length: {len(body)}"]
    lines += [f"{name}: {value}" for name, value in headers.items()]
    return [("\r\n".join(lines) + "\r\n\r\n").encode(), body]


class RecordingBackend(httpcore.AsyncMockBackend):
    """httpcore's mock network: answers ``buffer`` on every connection, records each one."""

    def __init__(self, buffer: list[bytes]) -> None:
        super().__init__(buffer)
        self.connections: list[tuple[str, int]] = []

    async def connect_tcp(
        self,
        host: str,
        port: int,
        timeout: float | None = None,  # noqa: ASYNC109 - httpcore's interface
        local_address: str | None = None,
        socket_options: Any = None,
    ) -> httpcore.AsyncNetworkStream:
        self.connections.append((host, port))
        return await super().connect_tcp(host, port, timeout, local_address, socket_options)


async def test_the_connection_goes_to_the_checked_address_not_the_name() -> None:
    backend = RecordingBackend(http_response("200 OK", HTML_TYPE, HTML))
    resolver = FakeDns({"cours.example.org": [[PUBLIC], ["127.0.0.1"]]})  # then rebinds
    page = await PageFetcher(WebSettings(), resolver=resolver, backend=backend).fetch(
        "https://cours.example.org/"
    )
    assert page.body == HTML
    assert backend.connections == [(PUBLIC, 443)]
    assert resolver.asked == ["cours.example.org"]  # resolved once: the answer is pinned


async def test_a_rebinding_answer_on_a_redirect_is_refused_before_connecting() -> None:
    backend = RecordingBackend(http_response("302 Found", {"Location": "/suite"}))
    resolver = FakeDns({"cours.example.org": [[PUBLIC], ["127.0.0.1"]]})
    with pytest.raises(UrlNotAllowed):
        await PageFetcher(WebSettings(), resolver=resolver, backend=backend).fetch(
            "https://cours.example.org/"
        )
    assert backend.connections == [(PUBLIC, 443)]


async def test_redirect_to_the_metadata_address_never_connects_there() -> None:
    backend = RecordingBackend(
        http_response("302 Found", {"Location": "http://169.254.169.254/latest/meta-data/"})
    )
    with pytest.raises(UrlNotAllowed):
        await PageFetcher(
            WebSettings(), resolver=dns(cours_example_org=PUBLIC), backend=backend
        ).fetch("http://cours.example.org/")
    assert backend.connections == [(PUBLIC, 80)]


async def test_a_damaged_compressed_body_is_a_fetch_failure() -> None:
    backend = RecordingBackend(
        http_response("200 OK", {**HTML_TYPE, "Content-Encoding": "gzip"}, b"not gzip at all")
    )
    fetch = PageFetcher(WebSettings(), resolver=dns(cours_example_org=PUBLIC), backend=backend)
    with pytest.raises(UrlFetchFailed, match="damaged"):
        await fetch.fetch("https://cours.example.org/")


async def test_pinned_backend_refuses_hosts_it_was_not_given() -> None:
    inner = RecordingBackend([])
    backend = PinnedBackend({"cours.example.org": (PUBLIC,)}, inner)
    for host, port in [("autre.example.org", 443), ("cours.example.org", 6379)]:
        with pytest.raises(UrlNotAllowed):
            await backend.connect_tcp(host, port)
    with pytest.raises(UrlNotAllowed):
        await backend.connect_unix_socket("/var/run/docker.sock")
    assert inner.connections == []


async def test_a_body_trickled_slowly_hits_the_total_limit() -> None:
    class Trickle(httpcore.AsyncMockStream):
        async def read(self, max_bytes: int, timeout: float | None = None) -> bytes:  # noqa: ASYNC109
            await anyio.sleep(0.05)
            return await super().read(max_bytes, timeout)

    class TrickleBackend(httpcore.AsyncMockBackend):
        async def connect_tcp(self, *args: Any, **kwargs: Any) -> httpcore.AsyncNetworkStream:
            head = http_response("200 OK", HTML_TYPE, b"x" * 100)[0]
            return Trickle([head] + [b"x"] * 100)

    fetch = PageFetcher(
        WebSettings(timeout_s=0.3),
        resolver=dns(cours_example_org=PUBLIC),
        backend=TrickleBackend([]),
    )
    with pytest.raises(UrlTimeout):
        await fetch.fetch("https://cours.example.org/")


# --- failure branches: next address, broken connections, compressed size, bad redirects -----

SECOND = "93.184.215.15"


class RefusingBackend(RecordingBackend):
    """Refuses the connection to every address in ``down``; answers ``buffer`` on the others."""

    def __init__(self, buffer: list[bytes], down: set[str]) -> None:
        super().__init__(buffer)
        self.down = down

    async def connect_tcp(
        self,
        host: str,
        port: int,
        timeout: float | None = None,  # noqa: ASYNC109 - httpcore's interface
        local_address: str | None = None,
        socket_options: Any = None,
    ) -> httpcore.AsyncNetworkStream:
        if host in self.down:
            self.connections.append((host, port))
            raise httpcore.ConnectError(f"{host} refused the connection")
        return await super().connect_tcp(host, port, timeout, local_address, socket_options)


async def test_a_refused_address_falls_back_to_the_next_checked_one() -> None:
    backend = RefusingBackend(http_response("200 OK", HTML_TYPE, HTML), down={PUBLIC})
    resolver = dns(cours_example_org=[PUBLIC, SECOND])
    page = await PageFetcher(WebSettings(), resolver=resolver, backend=backend).fetch(
        "https://cours.example.org/"
    )
    assert page.body == HTML
    assert backend.connections == [(PUBLIC, 443), (SECOND, 443)]


async def test_every_address_refused_is_a_fetch_failure() -> None:
    backend = RefusingBackend([], down={PUBLIC, SECOND})
    resolver = dns(cours_example_org=[PUBLIC, SECOND])
    with capture_logs() as logs, pytest.raises(UrlFetchFailed, match="could not be fetched"):
        await PageFetcher(WebSettings(), resolver=resolver, backend=backend).fetch(
            "https://cours.example.org/"
        )
    assert backend.connections == [(PUBLIC, 443), (SECOND, 443)]
    assert [entry["event"] for entry in logs] == ["web_page_failed"]


async def test_an_answer_that_is_not_http_is_a_fetch_failure() -> None:
    backend = RecordingBackend([b"SSH-2.0-OpenSSH_9.6\r\n\r\n"])
    fetch = PageFetcher(WebSettings(), resolver=dns(cours_example_org=PUBLIC), backend=backend)
    with pytest.raises(UrlFetchFailed, match="could not be fetched"):
        await fetch.fetch("https://cours.example.org/")


def http_stream(headers: dict[str, str], body: bytes) -> list[bytes]:
    """A response without Content-Length: the body runs to the end of the connection."""
    lines = ["HTTP/1.1 200 OK", "Connection: close"]
    lines += [f"{name}: {value}" for name, value in headers.items()]
    head = ("\r\n".join(lines) + "\r\n\r\n").encode()
    return [head] + [body[k : k + 65_536] for k in range(0, len(body), 65_536)]


async def test_a_compressed_body_above_the_cap_is_cut_on_the_bytes_received() -> None:
    # Random bytes do not compress: the gzip stream itself is above 1 MB, and no length is given.
    noise = random.Random(7).randbytes(1024 * 1024 + 4096)  # noqa: S311 - test data, seeded
    sent = gzip.compress(noise)
    assert len(sent) > 1024 * 1024
    backend = RecordingBackend(http_stream({**HTML_TYPE, "Content-Encoding": "gzip"}, sent))
    fetch = PageFetcher(
        WebSettings(max_mb=1), resolver=dns(cours_example_org=PUBLIC), backend=backend
    )
    with pytest.raises(PayloadTooLarge, match="above the maximum of 1 MB"):
        await fetch.fetch("https://cours.example.org/")


@pytest.mark.parametrize(
    "location",
    [
        "https://cours.example.org\\evil",  # a backslash, read as a slash by some parsers
        "https://[::1/",  # not a URL: httpx refuses it
        "//[zz]/",  # an IPv6 host that is not one
        "https://cours.example.org/" + "a" * 2048,  # longer than any address accepted
    ],
    ids=["backslash", "unparsable", "bad-ipv6", "too-long"],
)
async def test_an_invalid_redirect_target_is_a_fetch_failure(location: str) -> None:
    backend = RecordingBackend(http_response("302 Found", {"Location": location}))
    fetch = PageFetcher(WebSettings(), resolver=dns(cours_example_org=PUBLIC), backend=backend)
    with pytest.raises(UrlFetchFailed, match="redirects to an invalid address"):
        await fetch.fetch("https://cours.example.org/")
    assert backend.connections == [(PUBLIC, 443)]


async def test_a_control_character_in_a_redirect_target_is_refused(
    web: respx.MockRouter,
) -> None:
    web.get("https://cours.example.org/").respond(302, headers={"Location": "http://a\x01b/"})
    with pytest.raises(UrlFetchFailed, match="redirects to an invalid address"):
        await fetcher().fetch("https://cours.example.org/")

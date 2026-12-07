# Proposal: quiz from a web page (F-6)

> **Status as of 2026-12-04:** decisions taken by the maintainer (all proposals accepted) and implementation delivered in DESIGN 0.35 (former §4.8, C-42), PRD 0.26. Differences from this document: the corpus list has 33 URLs to refuse, not 43; an lxml cleanup also removes Wikipedia's apparatus (notes, "edit" links); the requirement for an egress firewall before public opening is written in [ingestion.md](../ingestion.md#web-pages) and [operations.md](../operations.md).

| | |
|---|---|
| **Date** | 2026-12-04 |
| **Basis** | PRD 0.24 (F-6, N-14), DESIGN 0.33 (§4.1, §4.7, §19), [formats.md](formats.md) §6.5, [ingestion-oss.md](ingestion-oss.md) §3.3 and §3.5, corpus `evals/datasets/corpus/` (web pages and `files/web/ssrf_urls.txt`) |
| **Spend** | $0.00: no paid measurement; versions and licences read on PyPI on 2026-12-04 |

## In short

- **What it brings:** pasting the address of a page (a Wikipedia article, a course page, documentation) instead of uploading a file.
- **First risk, security.** The server fetches the page itself. A malicious user can give it the address of an internal machine, for example the service that hands out the server's credentials in the cloud. This is the attack known as SSRF. The defence: check the real address of every connection, redirects included, and connect to that checked address, not to a second DNS answer.
- **Second risk, quality.** A web page contains menus, banners and footers. Only the main text must be kept, with its headings to make the sections.
- **Recommendation:**
  - for security, an in-house client built on httpx and httpcore, already installed, so no new dependency;
  - for the text, the **trafilatura** library (Apache-2.0 licence, the strongest of the open-source libraries at this job).
- **Effort:** 2 to 3 days. Offline tests, $0.

## 1. What is already decided or ready

- **F-6** ([product.md](../product.md)): refusal of private, local and metadata addresses, including after a redirect; size, duration and number of redirects capped; non-HTML types refused; main content without navigation or footer; URL kept in the citations; the same extractor converts HTML pasted in the text field (warning `html_converted`, [ingestion.md](../ingestion.md#upload-formats)).
- **Former [development](../development.md#p1-anchor-points)** ([development.md](../development.md)): `UrlSource` in the sum type of sources, an httpx client that validates the resolved IPs at every redirect.
- **[formats.md](formats.md) §6.5:** proposed caps (3 redirects, 5 MB read as a stream, 10 s, HTML or text only, proxies from environment variables ignored).
- **[ingestion-oss.md](ingestion-oss.md):** two additions taken from Open WebUI:
  - count bytes after decompression;
  - refuse `\`, tab, CR and LF in the URL before parsing it.
- **Corpus:**
  - 3 recorded HTML pages (including a trapped page with a hidden block);
  - 6 real URLs;
  - 33 URLs to refuse in `files/web/ssrf_urls.txt`, which must never be visited.

## 2. Protection against internal requests (SSRF)

### 2.1 Path of a request

`POST /v1/quizzes` with `{"source": {"type": "url", "url": "https://…"}}`. A single page is read, without following its links, images, frames or stylesheets. The call stays behind the client key and the existing rate limits.

### 2.2 The checks, in order

1. **Syntax, before any parsing.**
   - 2,048 characters at most; no control character, `\`, tab, CR or LF.
   - `http` or `https` only; no credentials (`user@host`); port 80 or 443, or implicit port.
   - Host name converted to IDNA.
2. **Misleading numeric forms.** httpx keeps a host such as `2130706433`, `0x7f000001` or `127.1` as is, and the system resolver turns it into 127.0.0.1 (checked on httpx 0.29). Any numeric host that is not an IPv4 in canonical dotted notation or an IPv6 in brackets is refused. The names `localhost`, `*.localhost`, `*.local`, `*.internal` and `*.home.arpa` are also refused before DNS.
3. **All resolved addresses.** The name is resolved (A and AAAA, `loop.getaddrinfo`), and the request is refused if a single one of the addresses is not public (`ipaddress.is_global` false). Two cases need an explicit check, because Python 3.14 considers them public:
   - the NAT64 prefix `64:ff9b::/96` (and `64:ff9b:1::/48`): `64:ff9b::7f00:1`, which reaches 127.0.0.1 through a NAT64 gateway, is `is_global` true;
   - more generally, any IPv6 that embeds an IPv4 (mapped `::ffff:0:0/96`, 6to4, Teredo, NAT64): the extracted IPv4 is checked in turn.
4. **Connection to the checked address.** An in-house httpcore network backend (`AsyncNetworkBackend`, documented public API of httpcore 1.0) does the resolution and the check in `connect_tcp`, then opens the socket to the validated IP.
   - Check and connection use the same DNS answer. An answer that changes between the two (DNS rebinding) therefore does not get through.
   - TLS keeps the host name (`server_hostname`), so the certificate is verified against the requested name.
   - The httpx client receives this backend through a small `httpx.AsyncBaseTransport` transport around `httpcore.AsyncConnectionPool(network_backend=…)`, without touching httpx's private attributes.
5. **Client closed to the outside.**
   - `trust_env=False`: otherwise an `HTTP_PROXY` from the environment would have the proxy resolve the name, outside our checks.
   - No cookies, no authentication header, no relayed client header.
   - A generic `User-Agent` that names QuizTonic, with no personal data.
6. **Redirects followed by hand** (`follow_redirects=False`), 3 at most. Each `Location` goes through all the checks above again. Going from `https` to `http` is refused *(default choice)*.
7. **Size and duration.**
   - `Accept-Encoding: gzip, deflate`. A `Content-Length` beyond the cap is refused before any read.
   - The body is read as a stream and its bytes are counted **after decompression**: 5 MB at most.
   - A **total** timeout of 10 s (`anyio.fail_after`) covers DNS, connections, redirects and body. httpx timeouts apply per operation, so a server that sends one byte per second gets around them.
8. **Content type.**
   - `text/html` or `application/xhtml+xml` in the header, and a body that does not start with a binary signature (`%PDF-`, `PK`…).
   - A PDF by URL gets a 415 that invites the user to upload it instead (corpus target `url-en-acl-bert-pdf`).
   - Character set: header, then `<meta>` tag, then charset-normalizer (already installed).

### 2.3 Errors and logs

- **Errors.**
  - 422 `url_not_allowed`: syntax, scheme, port, host or address refused.
  - 502 `url_fetch_failed`: page unreachable, 4xx or 5xx response, too many redirects.
  - 504 `url_timeout`: total timeout exceeded.
  - The existing 413 and 415 for size and type.
  - The message **never** says which IP address was found, nor whether the refusal came from DNS or from the address check. A different response would serve as a probe to map the internal network.
- **Logs:** the host only, never the path or query of the URL, which may carry a token, and never the content.

### 2.4 Tests, offline

- **The 33 URLs of `ssrf_urls.txt`.** Each must be refused by an injected fake resolver. A guard test makes any network access fatal (socket replaced), as for the external relationships of DOCX files.
- **The backend.** It is tested with `httpcore.AsyncMockBackend`:
  - the connection targets the validated IP, not the name;
  - a second, different resolution (rebinding) is never used;
  - a redirect to `169.254.169.254` is refused.
- **The rest with respx:** redirects, caps, content type, total timeout.

### 2.5 Second line, before public opening

The check in the code may have a hole. Before phase 4, all of the container's network egress should also go through a filter outside the code:

- either an egress proxy that refuses private networks, such as Squid at Dify ([ingestion-oss.md](ingestion-oss.md) §3.5) or Smokescreen;
- or firewall rules.

It is the same principle as the isolated subprocess of N-14.

## 3. Extracting the main text

### 3.1 Candidates

Versions and licences read on PyPI on 2026-12-04.

| Library | Version (date) | Licence | What it does | Verdict |
|---|---|---|---|---|
| **trafilatura** | 2.4.0 (2026-11-23) | Apache-2.0 since 1.8 | Main content and Markdown output (headings, lists, tables), removes menus and footers; among the best scores in public extraction comparisons | **Recommended** |
| readability-lxml | 0.9 (2026-08-27) | Apache-2.0 | Port of Readability (Arc90); returns cleaned HTML, to be converted afterwards | Plan B, with markdownify |
| markdownify | 1.2.4 (2026-11-18) | MIT | HTML to Markdown, without sorting the content | Only with readability-lxml |
| jusText | 4.0.1 (2026-12-03) | BSD-2-Clause | Paragraph sorting, loses headings and tables | Set aside: no sections |
| resiliparse | 2.1.0 (2026-11-27) | Apache-2.0 | Very fast C++ extraction, plain text | Set aside: poor structure, native binary |
| inscriptis | 2.8.0 (2026-12-04) | Apache-2.0 | Faithful text rendering (tables), without sorting the content; pulls in `requests` | Set aside |
| MarkItDown | 0.1.10 (2026-12-03) | MIT | Broad converter (markdownify, magika, requests), without main-content extraction | Set aside: heavy, not the right tool |
| newspaper4k, goose3 | 0.9.6.1, 3.1.22 | MIT, Apache | Designed for news articles; pull in Pillow, requests and others | Set aside |
| html2text | 2025.4.15 | GPL-3.0 | HTML to text | **Excluded** (licence) |
| Mozilla's Readability | — | Apache-2.0 | The reference, but in JavaScript | Excluded: would require Node |

### 3.2 How to plug in trafilatura

- **Extraction only.** Call `trafilatura.extract(html, output_format="markdown", include_tables=True, include_links=False, include_images=False)` on the bytes our client has read. **Never** `trafilatura.fetch_url`: its own client (urllib3) would bypass all of section 2. A test makes the network fatal during extraction.
- **Hidden content removed before extraction.** An lxml pass (already installed) removes `<template>`, `hidden` and `aria-hidden="true"` elements, and inline styles `display:none` or `visibility:hidden`. This is the rule for hidden text in DOCX files, and the corpus target for the trapped page. Content hidden by a CSS class is still read (the stylesheet would have to be evaluated): F-30 treats these injections like the rest of the document.
- **Sections and citations.** The Markdown produced follows the existing Markdown path: sections taken from `#` headings, passages, citations. The `Document` gains the source URL, which citations point back to (F-6). `source_type` gains `html`. The fingerprint is the SHA-256 of the HTML read.
- **Pages that require JavaScript** (web applications that build the page in the browser): extraction returns too little text, hence a 422 `document_too_short` that advises copying the text or printing the page to PDF. No headless browser: too heavy, and a much larger attack surface.
- **Pasted HTML** in the text field ([ingestion.md](../ingestion.md#upload-formats)): same pass, same extractor, warning `html_converted`.

### 3.3 Added dependencies

trafilatura pulls in certifi, charset-normalizer, lxml and urllib3 (already installed), and **8 new ones**:

| Package | Licence |
|---|---|
| courlan | Apache-2.0 |
| htmldate | Apache-2.0 |
| dateparser | BSD-3-Clause |
| python-dateutil | BSD-3-Clause |
| pytz | MIT |
| regex | Apache-2.0 and CNRI-Python |
| tzlocal | MIT |
| tzdata | Apache-2.0 |

All are permissive; none is GPL or AGPL.

### 3.4 Measurement, free

The reading bench already reads the corpus's recorded pages. The work is to add a ground truth for each one and derive three measurements from it:

- the character error rate of the extracted text;
- the sections found;
- the absence of the menu, the footer and the hidden block.

trafilatura must pass these targets before the PR, otherwise we switch to plan B (readability-lxml and markdownify). No model is called.

## 4. Expected decisions

1. **Extraction library:** accept trafilatura (Apache-2.0) and its 8 indirect dependencies, all permissive?
2. **Default caps:** 5 MB read, 10 s in total, 3 redirects, ports 80 and 443, no fallback from `https` to `http`, HTML only (a PDF by URL is refused with an invitation to upload it)?
3. **Pages built in JavaScript:** not supported in v1, with a message that says what to do?
4. **Phase 4:** add an egress proxy or firewall to the deployment, as a second line, before public opening?

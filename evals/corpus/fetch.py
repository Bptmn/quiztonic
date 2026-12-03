"""Download the corpus files that are not committed, and check their SHA-256.

    uv run python -I evals/corpus/fetch.py [--only ID ...] [--record] [--force]

Every manifest entry with ``origin: download`` names a URL and the SHA-256 of the file. The
file is written to ``downloads/<id>/`` (git-ignored) and checked against that hash; a file
already there with the right hash is not downloaded again. ``--record`` writes the hash and
size of a new file into the manifest when the entry has ``sha256: null``, which is how an
entry is added: list it with a null hash, fetch it once with ``--record``, review the file.

The files are untrusted data. The script only downloads, from an allowlist of hosts (every
redirect is checked against it too), one file at a time, with a generic User-Agent; it stops a
file at 20 MB and the whole run at 200 MB, and refuses a file whose first bytes do not match
its declared format. It never opens a file with a tool that could run code.
"""

import argparse
import re
import sys
import time
from pathlib import Path
from urllib.parse import urljoin, urlsplit

import httpx

if __package__ in (None, ""):  # run by path under ``python -I``: import this repository
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from evals.corpus.manifest import (
    CORPUS_DIR,
    DOWNLOADS_DIR,
    MANIFEST_PATH,
    Entry,
    load_manifest,
    sha256_file,
)

USER_AGENT = "corpus-fetch-bot/1.0 (test corpus builder; low volume, sequential) python-httpx"
MAX_FILE_BYTES = 20 * 1024 * 1024
MAX_RUN_BYTES = 200 * 1024 * 1024
MAX_REDIRECTS = 5
MAX_RETRIES = 3  # after a 429, honouring Retry-After
PAUSE_S = {"wikimedia": 3.0, "other": 1.0}
ALLOWED_HOSTS = frozenset(
    {
        "upload.wikimedia.org",
        "thumb.wikimedia.org",
        "commons.wikimedia.org",
        "fr.wikisource.org",
        "en.wikisource.org",
        "fr.wikipedia.org",
        "en.wikipedia.org",
        "zenodo.org",
        "static.data.gouv.fr",
        "hal.science",
        "dumas.ccsd.cnrs.fr",
        "aclanthology.org",
        "nvlpubs.nist.gov",
        "raw.githubusercontent.com",
    }
)
_ZIP = (b"PK\x03\x04",)
_SIGNATURES: dict[str, tuple[bytes, ...]] = {
    "pdf": (b"%PDF-",),
    "docx": _ZIP,
    "pptx": _ZIP,
    "xlsx": _ZIP,
    "epub": _ZIP,
    "odt": _ZIP,
    "odp": _ZIP,
    "jpeg": (b"\xff\xd8\xff",),
    "png": (b"\x89PNG\r\n\x1a\n",),
    "gif": (b"GIF87a", b"GIF89a"),
}
_TEXT_FORMATS = frozenset({"text", "markdown", "html", "srt", "vtt"})


class FetchError(Exception):
    """A file that cannot be downloaded or does not match the manifest."""


def _pause(host: str) -> None:
    wikimedia = host.endswith((".wikimedia.org", ".wikisource.org", ".wikipedia.org"))
    time.sleep(PAUSE_S["wikimedia" if wikimedia else "other"])


def check_format(label: str, fmt: str, head: bytes) -> None:
    """Refuse a file whose first bytes do not match its declared format ``fmt``."""
    if fmt in _SIGNATURES:
        if not head.startswith(_SIGNATURES[fmt]):
            raise FetchError(f"{label}: not a {fmt} file (starts with {head[:8]!r})")
    elif fmt == "webp":
        if not (head.startswith(b"RIFF") and head[8:12] == b"WEBP"):
            raise FetchError(f"{label}: not a WebP file")
    elif fmt in _TEXT_FORMATS:
        if b"\x00" in head:
            raise FetchError(f"{label}: a {fmt} file with NUL bytes")
    else:
        raise FetchError(f"{label}: no download rule for format {fmt}")


def check_signature(entry: Entry, head: bytes) -> None:
    """Refuse a file whose first bytes do not match the format the manifest declares."""
    check_format(entry.id, entry.format, head)


def _download(client: httpx.Client, entry: Entry, target: Path, budget: int) -> int:
    """Stream the file of ``entry`` to ``target``; returns its size."""
    if entry.download is None:
        raise FetchError(f"{entry.id}: no download block")
    return download_file(
        client,
        label=entry.id,
        url=entry.download.url,
        fmt=entry.format,
        target=target,
        budget=budget,
    )


def download_file(
    client: httpx.Client,
    *,
    label: str,
    url: str,
    fmt: str,
    target: Path,
    budget: int,
    allowed_hosts: frozenset[str] = ALLOWED_HOSTS,
) -> int:
    """Stream ``url`` to ``target``; returns its size. Every redirect is checked by hand."""
    retries = 0
    for _ in range(MAX_REDIRECTS + MAX_RETRIES + 1):
        host = urlsplit(url).hostname or ""
        if urlsplit(url).scheme != "https" or host not in allowed_hosts:
            raise FetchError(f"{label}: host not allowed: {url}")
        with client.stream("GET", url) as response:
            if response.is_redirect:
                url = urljoin(url, response.headers["location"])
                _pause(host)
                continue
            if response.status_code == 429 and retries < MAX_RETRIES:
                retries += 1
                wait = min(int(response.headers.get("retry-after", "30")), 300) + 2
                print(f"  429 from {host}, waiting {wait} s", file=sys.stderr)
                time.sleep(wait)
                continue
            response.raise_for_status()
            declared = int(response.headers.get("content-length", "0"))
            if declared > min(MAX_FILE_BYTES, budget):
                raise FetchError(f"{label}: {declared} bytes announced, above the cap")
            size = 0
            partial = target.with_name(target.name + ".part")
            with partial.open("wb") as out:
                for chunk in response.iter_bytes():
                    if size == 0:
                        check_format(label, fmt, chunk[:16])
                    size += len(chunk)
                    if size > min(MAX_FILE_BYTES, budget):
                        out.close()
                        partial.unlink()
                        raise FetchError(f"{label}: above the cap after {size} bytes")
                    out.write(chunk)
            partial.replace(target)
            _pause(host)
            return size
    raise FetchError(f"{label}: too many redirects or 429 answers")


def record(entry_id: str, sha256: str, size: int, manifest: Path = MANIFEST_PATH) -> None:
    """Write ``sha256`` and ``bytes`` into the ``download`` line of an entry with a null hash."""
    lines = manifest.read_text(encoding="utf-8").split("\n")
    current = None
    for index, line in enumerate(lines):
        if line.startswith("- id: "):
            current = line[len("- id: ") :].strip()
        elif current == entry_id and line.lstrip().startswith("download: {"):
            lines[index] = re.sub(r"sha256: null", f"sha256: {sha256}, bytes: {size}", line)
            manifest.write_text("\n".join(lines), encoding="utf-8")
            return
    raise FetchError(f"{entry_id}: no download line to record")


def fetch(entries: list[Entry], *, write_record: bool, force: bool) -> int:
    """Download every entry; returns the number of failures."""
    failures = 0
    spent = 0
    with httpx.Client(headers={"User-Agent": USER_AGENT}, timeout=60) as client:
        for entry in entries:
            if entry.download is None:
                raise FetchError(f"{entry.id}: no download block")
            target = entry.file()
            if DOWNLOADS_DIR.resolve() not in target.parents:
                print(f"FAIL {entry.id}: path outside downloads/", file=sys.stderr)
                failures += 1
                continue
            expected = entry.download.sha256
            if (
                target.exists()
                and not force
                and (expected is None or sha256_file(target) == expected)
            ):
                print(f"ok   {entry.id} (already there)")
                if expected is None and write_record:
                    record(entry.id, sha256_file(target), target.stat().st_size)
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            try:
                size = _download(client, entry, target, MAX_RUN_BYTES - spent)
            except (FetchError, httpx.HTTPError) as exc:
                print(f"FAIL {entry.id}: {exc}", file=sys.stderr)
                failures += 1
                continue
            spent += size
            digest = sha256_file(target)
            if expected is None:
                print(f"new  {entry.id}: {size} bytes, sha256 {digest}")
                if write_record:
                    record(entry.id, digest, size)
            elif digest != expected:
                target.unlink()
                print(f"FAIL {entry.id}: sha256 {digest}, expected {expected}", file=sys.stderr)
                failures += 1
            else:
                print(f"ok   {entry.id}: {size} bytes")
    print(f"{spent / 1e6:.1f} MB downloaded, {failures} failure(s)")
    return failures


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--only", nargs="*", default=None, help="entry ids to download")
    parser.add_argument("--record", action="store_true", help="write new hashes to the manifest")
    parser.add_argument("--force", action="store_true", help="download again files already there")
    args = parser.parse_args()
    entries = [
        e
        for e in load_manifest()
        if e.origin == "download" and (not args.only or e.id in args.only)
    ]
    print(f"{len(entries)} file(s) to check in {CORPUS_DIR.relative_to(CORPUS_DIR.parents[2])}")
    return 1 if fetch(entries, write_record=args.record, force=args.force) else 0


if __name__ == "__main__":
    raise SystemExit(main())

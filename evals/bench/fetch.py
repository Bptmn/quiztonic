"""Download the files of a benchmark version that are not committed, and check their SHA-256.

The order of sources for each file: already there with the right hash; the same file in the
corpus downloads (``make reading-fetch``), copied; the archive of a GitHub release of the repository
when ``release`` is given (the immutable copy, DESIGN C-25); the original URL, through the
corpus downloader (allowlisted hosts, size caps, signature check, redirects checked one by
one). A file is kept only if its SHA-256 matches the manifest. Downloads are data: nothing here
opens them with a tool that could run code.
"""

import shutil
import subprocess
import tarfile
import tempfile
from dataclasses import dataclass
from pathlib import Path

import httpx
import yaml

from evals.bench.manifest import DOWNLOADS, Benchmark, sha256_file
from evals.corpus import fetch as corpus_fetch
from evals.corpus.manifest import load_manifest as load_corpus_manifest

# The corpus hosts, plus the HAL portals that serve some of the benchmark's lecture notes
# (hal.science redirects there: shs.hal.science for the humanities, hal.inrae.fr for INRAE).
ALLOWED_HOSTS = corpus_fetch.ALLOWED_HOSTS | {
    "shs.hal.science",
    "hal.inrae.fr",
    "messervices.cyber.gouv.fr",
    "www.numerique.gouv.fr",
    # numerique.gouv.fr serves its documents through a presigned link to this object storage;
    # the SHA-256 of the manifest still decides what is kept.
    "s3.eu-west-par.io.cloud.ovh.net",
    "ec.europa.eu",
}
ARCHIVE_SUFFIX = "-downloads.tar"


@dataclass(frozen=True)
class Download:
    """A file of the version that is not committed: where it goes, where it comes from."""

    path: str
    url: str
    format: str
    sha256: str


def downloads(bench: Benchmark) -> list[Download]:
    """Every downloaded file: the documents' files, then the page images of the OCR component
    (Wikimedia renders those thumbnails on demand, so the release archive keeps a copy)."""
    found = [
        Download(f.path, f.url, f.format, f.sha256)
        for d in bench.manifest.documents
        for f in d.files
        if f.url is not None
    ]
    component = bench.manifest.components.get("ocr")
    pages_path = (
        bench.folder / component.path / "pages.yaml" if component and component.path else None
    )
    if pages_path is not None and pages_path.exists():
        for page in yaml.safe_load(pages_path.read_text(encoding="utf-8"))["pages"]:
            image = page["image"]
            path = f"{DOWNLOADS}/ocr/{page['id']}.{image['format']}"
            found.append(Download(path, image["url"], image["format"], image["sha256"]))
    return found


@dataclass(frozen=True)
class Outcome:
    path: str
    status: str  # present | copied | release | downloaded | failed
    detail: str = ""


def _corpus_copies() -> dict[str, Path]:
    """SHA-256 → file of the corpus downloads already on disk."""
    copies = {}
    for entry in load_corpus_manifest():
        if entry.download is not None and entry.download.sha256 and entry.file().exists():
            copies[entry.download.sha256] = entry.file()
    return copies


def _extract_release(bench: Benchmark, tag: str, workdir: Path) -> Path:
    """Download and unpack the release archive into ``workdir``; returns the extracted root."""
    asset = f"{bench.name}{ARCHIVE_SUFFIX}"
    subprocess.run(  # noqa: S603 - fixed argv, no shell
        ["gh", "release", "download", tag, "--pattern", asset, "--dir", str(workdir)],  # noqa: S607
        check=True,
    )
    root = workdir / "extracted"
    with tarfile.open(workdir / asset) as archive:
        archive.extractall(root, filter="data")  # refuses absolute paths, links out, devices
    return root


def fetch(bench: Benchmark, *, release: str | None = None) -> list[Outcome]:
    """Bring every downloaded file of the manifest to ``downloads/``; returns one outcome each."""
    files = downloads(bench)
    copies = _corpus_copies()
    outcomes: list[Outcome] = []
    spent = 0
    with (
        tempfile.TemporaryDirectory() as tmp,
        httpx.Client(headers={"User-Agent": corpus_fetch.USER_AGENT}, timeout=60) as client,
    ):
        released = _extract_release(bench, release, Path(tmp)) if release else None
        for file in files:
            target = bench.folder / file.path
            if (bench.folder / DOWNLOADS).resolve() not in target.resolve().parents:
                outcomes.append(Outcome(file.path, "failed", "path outside downloads/"))
                continue
            if target.exists() and sha256_file(target) == file.sha256:
                outcomes.append(Outcome(file.path, "present"))
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            candidate = released / file.path if released else None
            if file.sha256 in copies:
                shutil.copyfile(copies[file.sha256], target)
                status = "copied"
            elif candidate is not None and candidate.is_file():
                shutil.copyfile(candidate, target)
                status = "release"
            else:
                try:
                    spent += corpus_fetch.download_file(
                        client,
                        label=file.path,
                        url=file.url,
                        fmt=file.format,
                        target=target,
                        budget=corpus_fetch.MAX_RUN_BYTES - spent,
                        allowed_hosts=ALLOWED_HOSTS,
                    )
                except (corpus_fetch.FetchError, httpx.HTTPError) as exc:
                    outcomes.append(Outcome(file.path, "failed", str(exc)))
                    continue
                status = "downloaded"
            digest = sha256_file(target)
            if digest != file.sha256:
                target.unlink()
                outcomes.append(Outcome(file.path, "failed", f"sha256 {digest} differs"))
                continue
            outcomes.append(Outcome(file.path, status))
    return outcomes


def pack(bench: Benchmark, out_dir: Path) -> Path:
    """Write ``<name>-downloads.tar`` with every downloaded file, for the release asset.

    ``LICENSE.md`` goes first: the archive redistributes the files on its own, so it carries
    their licences and attributions.
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    archive_path = out_dir / f"{bench.name}{ARCHIVE_SUFFIX}"
    with tarfile.open(archive_path, "w") as archive:
        members = [(bench.folder / "LICENSE.md", "LICENSE.md")]
        for file in downloads(bench):
            path = bench.folder / file.path
            if sha256_file(path) != file.sha256:
                raise RuntimeError(f"{file.path}: SHA-256 differs from the manifest")
            members.append((path, file.path))
        for path, name in members:
            info = archive.gettarinfo(str(path), arcname=name)
            info.mtime, info.uid, info.gid, info.uname, info.gname = 0, 0, 0, "", ""
            with path.open("rb") as handle:
                archive.addfile(info, handle)
    return archive_path

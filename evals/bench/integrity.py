"""Integrity of a benchmark version: SHA256SUMS, the core digest and file checks.

Two pins guard a version (``tests/unit/test_bench_freeze.py``):

* the SHA-256 of ``SHA256SUMS``, per released version: any change to a committed file, even a
  README, needs a new MINOR or PATCH version and a CHANGELOG entry;
* the core digest, per MAJOR: what a run measures (documents, splits, options, the SHA-256 of
  the files that run, tiers and gates). It never changes inside a MAJOR; a change there is a new
  folder ``bench-v<MAJOR+1>``, bridged by replaying the reference configuration on both.
"""

import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path

from evals.bench.manifest import DOWNLOADS, SUMS_NAME, Benchmark, sha256_file

_IGNORED_NAMES = frozenset({".DS_Store", "__pycache__"})


def committed_files(folder: Path) -> list[Path]:
    """Every file of the folder that belongs in git: not downloads/, not SHA256SUMS itself."""
    files = []
    for path in sorted(folder.rglob("*")):
        relative = path.relative_to(folder)
        if not path.is_file() or relative.parts[0] == DOWNLOADS or relative.name == SUMS_NAME:
            continue
        if _IGNORED_NAMES & set(relative.parts) or path.name.endswith((".part", ".pyc")):
            continue
        files.append(path)
    return files


def compute_sums(folder: Path) -> str:
    """The content of SHA256SUMS: ``<sha256>  <path>`` per committed file, sorted by path."""
    lines = [
        f"{sha256_file(p)}  {p.relative_to(folder).as_posix()}" for p in committed_files(folder)
    ]
    return "\n".join(lines) + "\n"


def parse_sums(text: str) -> dict[str, str]:
    sums = {}
    for line in text.splitlines():
        match = re.fullmatch(r"([0-9a-f]{64})  (\S.*)", line)
        if not match:
            raise ValueError(f"malformed SHA256SUMS line: {line!r}")
        sums[match.group(2)] = match.group(1)
    return sums


def sums_digest(folder: Path) -> str:
    return sha256_file(folder / SUMS_NAME)


def core_digest(bench: Benchmark) -> str:
    """SHA-256 of what a run measures; descriptive fields (titles, notes, licences) excluded."""
    manifest = bench.manifest
    payload = {
        "documents": [
            {
                "id": d.id,
                "split": d.split,
                "language": d.language,
                "main": {"path": d.main.path, "format": d.main.format, "sha256": d.main.sha256},
                "options": d.options.model_dump(mode="json"),
            }
            for d in manifest.documents
        ],
        "tiers": manifest.tiers,
        "gates": manifest.gates.model_dump(mode="json"),
        "default_seed": manifest.default_seed,
    }
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()


@dataclass(frozen=True)
class Problem:
    path: str
    message: str
    blocking: bool = True


def verify(bench: Benchmark, *, require_downloads: bool = False) -> list[Problem]:
    """Every difference between the folder, its SHA256SUMS and its manifest.

    A missing download is reported as non-blocking unless ``require_downloads``; a download
    present with another hash is always blocking.
    """
    folder = bench.folder
    problems: list[Problem] = []
    sums_path = folder / SUMS_NAME
    if not sums_path.exists():
        problems.append(Problem(SUMS_NAME, "missing: the version is not sealed"))
        recorded: dict[str, str] = {}
    else:
        recorded = parse_sums(sums_path.read_text(encoding="utf-8"))
    actual = {p.relative_to(folder).as_posix(): p for p in committed_files(folder)}
    for path in sorted(set(recorded) - set(actual)):
        problems.append(Problem(path, "listed in SHA256SUMS but missing"))
    for path in sorted(set(actual) - set(recorded)):
        if recorded:
            problems.append(Problem(path, "not listed in SHA256SUMS"))
    for path in sorted(set(actual) & set(recorded)):
        if sha256_file(actual[path]) != recorded[path]:
            problems.append(Problem(path, "content differs from SHA256SUMS"))
    for document in bench.manifest.documents:
        for file in document.files:
            for relative in (file.path, file.truth):
                committed = relative is not None and not relative.startswith(f"{DOWNLOADS}/")
                if committed and relative not in actual:
                    problems.append(Problem(str(relative), f"{document.id}: file missing"))
            target = bench.path(file)
            if not target.exists():
                if not file.committed:
                    problems.append(
                        Problem(
                            file.path,
                            f"{document.id}: not downloaded (make quality-fetch)",
                            blocking=require_downloads,
                        )
                    )
                continue
            if sha256_file(target) != file.sha256:
                problems.append(Problem(file.path, f"{document.id}: SHA-256 differs from manifest"))
            elif target.stat().st_size != file.bytes:
                problems.append(Problem(file.path, f"{document.id}: size differs from manifest"))
    return problems


def record(bench: Benchmark) -> list[str]:
    """Write the real SHA-256 and size of every present file into the manifest's file lines.

    For building a version, before it is sealed: refuses once SHA256SUMS exists. Each file is
    a one-line flow mapping that starts with ``{path: <path>,``; returns the paths updated.
    """
    if (bench.folder / SUMS_NAME).exists():
        raise RuntimeError(f"{bench.name} is sealed: create a new version instead")
    text = bench.manifest_path.read_text(encoding="utf-8")
    updated = []
    for document in bench.manifest.documents:
        for file in document.files:
            target = bench.path(file)
            if not target.exists():
                continue
            digest, size = sha256_file(target), target.stat().st_size
            if digest == file.sha256 and size == file.bytes:
                continue
            pattern = re.compile(
                r"(\{path: " + re.escape(file.path) + r",.*?sha256: )[0-9a-f]{64}(, bytes: )\d+"
            )
            text, count = pattern.subn(rf"\g<1>{digest}\g<2>{size}", text)
            if count != 1:
                raise RuntimeError(f"{file.path}: expected one manifest line, found {count}")
            updated.append(file.path)
    bench.manifest_path.write_text(text, encoding="utf-8")
    return updated


def seal(bench: Benchmark) -> str:
    """Write SHA256SUMS and return its digest (to pin in the freeze test)."""
    sums_path = bench.folder / SUMS_NAME
    if sums_path.exists():
        raise RuntimeError(f"{bench.name} is already sealed")
    sums_path.write_text(compute_sums(bench.folder), encoding="utf-8")
    return sums_digest(bench.folder)

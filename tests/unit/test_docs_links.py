"""Every relative link and #anchor in the repository's Markdown resolves (GitHub-style slugs).

Free and offline: it reads the files only. Frozen datasets, virtual environments and other
worktrees are skipped; links to web addresses are not followed.
"""

import re
import unicodedata
from collections.abc import Iterator
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EXCLUDED_DIRS = {".git", ".venv", "node_modules", ".cache", ".pytest_cache", ".mypy_cache"}
EXCLUDED_PREFIXES = ("evals/datasets/", ".claude/worktrees/")

LINK = re.compile(
    r'(?<!!)\[(?P<text>(?:[^\[\]]|\[[^\]]*\])*)\]\((?P<url><[^>]+>|[^)\s]+)(?:\s+"[^"]*")?\)'
)
IMAGE = re.compile(r"!\[[^\]]*\]\((?P<url>[^)\s]+)")
REF_DEF = re.compile(r"^\s*\[[^\]]+\]:\s*(?P<url>\S+)", re.MULTILINE)
FENCE = re.compile(r"^(```|~~~).*?^\1", re.MULTILINE | re.DOTALL)
INLINE_CODE = re.compile(r"`[^`\n]*`")
HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$", re.MULTILINE)
HTML_ID = re.compile(r'<a\s+(?:name|id)="([^"]+)"', re.IGNORECASE)
SCHEME = re.compile(r"^[a-z][a-z0-9+.-]*:", re.IGNORECASE)


def _slug(title: str) -> str:
    text = re.sub(r"<[^>]+>", "", title)
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)
    text = text.replace("`", "").strip().lower()
    out = []
    for ch in text:
        category = unicodedata.category(ch)
        if ch == " ":
            out.append("-")
        elif ch in "-_" or category[0] in "LN" or category == "Mn":
            out.append(ch)
    return "".join(out)


_anchors: dict[Path, set[str]] = {}


def _anchors_of(path: Path) -> set[str]:
    if path not in _anchors:
        text = FENCE.sub("", path.read_text(encoding="utf-8", errors="replace"))
        seen: dict[str, int] = {}
        found = set(HTML_ID.findall(text))
        for _, title in HEADING.findall(text):
            slug = _slug(title)
            count = seen.get(slug, 0)
            found.add(slug if count == 0 else f"{slug}-{count}")
            seen[slug] = count + 1
        _anchors[path] = found
    return _anchors[path]


def _markdown_files() -> Iterator[Path]:
    for path in sorted(ROOT.rglob("*.md")):
        rel = path.relative_to(ROOT)
        if EXCLUDED_DIRS.intersection(rel.parts):
            continue
        if rel.as_posix().startswith(EXCLUDED_PREFIXES):
            continue
        yield path


def _broken_links(path: Path) -> Iterator[str]:
    raw = path.read_text(encoding="utf-8", errors="replace")
    body = INLINE_CODE.sub("", FENCE.sub(lambda m: "\n" * m.group(0).count("\n"), raw))
    found = [(m.group("url"), m.start()) for m in LINK.finditer(body)]
    found += [(m.group("url"), m.start()) for m in IMAGE.finditer(body)]
    found += [(m.group("url"), m.start()) for m in REF_DEF.finditer(body)]
    rel = path.relative_to(ROOT).as_posix()
    for url, position in found:
        url = url.strip("<>")
        if SCHEME.match(url) or url.startswith("//"):
            continue
        line = body.count("\n", 0, position) + 1
        target, _, fragment = url.partition("#")
        target_path = path if not target else (path.parent / target).resolve()
        if not target_path.exists():
            yield f"{rel}:{line} -> {url} (no such file)"
        elif fragment and target_path.is_file() and target_path.suffix == ".md":
            anchors = _anchors_of(target_path)
            if fragment not in anchors and fragment.lower() not in anchors:
                yield f"{rel}:{line} -> {url} (no such anchor)"


def test_slug_follows_github() -> None:
    assert _slug("Routing per task") == "routing-per-task"
    assert _slug("12. Open questions") == "12-open-questions"
    assert _slug("`QUIZTONIC_X` and [a link](x.md)") == "quiztonic_x-and-a-link"


def test_markdown_links_resolve() -> None:
    broken = [problem for path in _markdown_files() for problem in _broken_links(path)]
    assert not broken, "broken Markdown links:\n" + "\n".join(broken)

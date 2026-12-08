from pathlib import Path

import pytest
import yaml

from tests.support.course import SECTIONS, markdown_course


@pytest.fixture
def datasets(tmp_path: Path) -> Path:
    """A one-document ``mini`` suite built from the fixture course."""
    suite_dir = tmp_path / "datasets" / "mini"
    suite_dir.mkdir(parents=True)
    (suite_dir / "course.md").write_text(markdown_course(SECTIONS), encoding="utf-8")
    manifest = [
        {
            "id": "course-fr",
            "path": "course.md",
            "format": "markdown",
            "language": "fr",
            "license": "CC0-1.0 (written for QuizTonic)",
            "source_url": None,
            "options": {"count": 2, "types": {"single": 0.5, "multiple": 0.5}},
        }
    ]
    (suite_dir / "manifest.yaml").write_text(yaml.safe_dump(manifest), encoding="utf-8")
    return tmp_path / "datasets"

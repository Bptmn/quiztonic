"""Graph fixtures: the 12-passage course (tests/support/course.py), a controllable clock and
``run`` (tests/support/graph.py)."""

import pytest

from quiztonic.domain.document import Document
from quiztonic.retrieval.index import PassageIndex
from tests.support.course import SECTIONS, FakeClock, ingest_markdown, markdown_course
from tests.support.fakes import FakeEmbeddings
from tests.support.graph import GraphRunner


@pytest.fixture
def document() -> Document:
    return ingest_markdown(markdown_course(SECTIONS))


@pytest.fixture
def two_passage_doc() -> Document:
    return ingest_markdown(markdown_course(SECTIONS[:2]))


@pytest.fixture
async def index(document: Document) -> PassageIndex:
    return await PassageIndex.build(document, FakeEmbeddings())


@pytest.fixture
def run(document: Document) -> GraphRunner:
    return GraphRunner(document)


@pytest.fixture
def clock() -> FakeClock:
    return FakeClock()

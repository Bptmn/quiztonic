"""Quotes widened to whole sentences before delivery (DESIGN C-new)."""

from collections.abc import Sequence

from langchain_core.messages import BaseMessage
from pydantic import BaseModel

from tests.graph.conftest import GraphRunner
from tests.graph.test_graph import Outcome, always_pass, valid


def _fragment(
    schema: type[BaseModel], messages: Sequence[BaseMessage], tags: Sequence[str]
) -> Outcome:
    """The fake generator's quote (a whole sentence) cut to three words before its last one."""
    candidate = valid(messages, tags)
    citations = [
        c.model_copy(update={"quote": " ".join(c.quote.split()[-4:-1])})
        for c in candidate.citations
    ]
    return candidate.model_copy(update={"citations": citations})


async def test_quotes_are_delivered_as_cut_by_default(run: GraphRunner) -> None:
    r = await run(gen=_fragment, ver=always_pass, count=2)
    assert all(len(c.quote.split()) == 3 for q in r.quiz.questions for c in q.citations)


async def test_quote_extension_delivers_the_whole_sentence(run: GraphRunner) -> None:
    whole = await run(gen=lambda s, m, t: valid(m, t), ver=always_pass, count=2)
    widened = await run(gen=_fragment, ver=always_pass, count=2, quote_extension="sentence")
    assert widened.report.delivered == 2
    pairs = zip(
        [c.quote for q in whole.quiz.questions for c in q.citations],
        [c.quote for q in widened.quiz.questions for c in q.citations],
        strict=True,
    )
    for sentence, quote in pairs:
        assert len(quote.split()) > 3 and quote.endswith(".")
        assert sentence.endswith(quote)  # the last sentence of the whole quote

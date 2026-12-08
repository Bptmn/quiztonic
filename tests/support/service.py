"""Builders of a ``QuizService`` wired with scripted models and fake embeddings."""

from collections.abc import Sequence
from typing import Self

from langchain_core.callbacks import BaseCallbackManager
from langchain_core.messages import BaseMessage
from langchain_core.runnables import RunnableLambda
from langchain_core.runnables.config import var_child_runnable_config
from pydantic import BaseModel

from quiztonic.config import Settings
from quiztonic.ingestion.web import PageFetcher
from quiztonic.llm.costs import CostTracker
from quiztonic.llm.port import ModelSet
from quiztonic.service import QuizService
from tests.support.fakes import (
    FakeEmbeddings,
    Script,
    ScriptedStructuredModel,
    ScriptedVisionModel,
)
from tests.support.graph import always_pass, always_valid, blind_none_defensible


def _request_tracker() -> CostTracker | None:
    """The request's ``CostTracker``, found in the config of the running graph node."""
    config = var_child_runnable_config.get() or {}
    callbacks = config.get("callbacks")
    if isinstance(callbacks, BaseCallbackManager):
        handlers = callbacks.handlers
    else:
        handlers = list(callbacks or [])
    return next((h for h in handlers if isinstance(h, CostTracker)), None)


class CostedModel(ScriptedStructuredModel):
    """Scripted model that reports a fixed cost per call, like the OpenRouter adapter does."""

    def __init__(self, model_id: str, script: Script, task: str) -> None:
        super().__init__(model_id, script)
        self._task = task

    async def ainvoke[T: BaseModel](
        self,
        messages: Sequence[BaseMessage],
        schema: type[T],
        *,
        timeout_s: float,
        tags: Sequence[str],
    ) -> T:
        result = await super().ainvoke(messages, schema, timeout_s=timeout_s, tags=tags)
        if (tracker := _request_tracker()) is not None:
            tracker.record(self._task, 0.001, 100, 50)
        return result


class TracedModel(CostedModel):
    """Scripted model called through a LangChain runnable, as the OpenRouter adapter calls
    ``ChatOpenRouter``: LangSmith records one run per call, nested wherever the call happens."""

    async def ainvoke[T: BaseModel](
        self,
        messages: Sequence[BaseMessage],
        schema: type[T],
        *,
        timeout_s: float,
        tags: Sequence[str],
    ) -> T:
        async def call(_: object) -> T:
            return await CostedModel.ainvoke(self, messages, schema, timeout_s=timeout_s, tags=tags)

        runnable = RunnableLambda(call, name=self.model_id)
        result: T = await runnable.ainvoke(list(messages), config={"tags": list(tags)})
        return result


class CostedEmbeddings(FakeEmbeddings):
    """Fake embeddings that record one embeddings call per batch on the request's tracker."""

    def __init__(self, tracker: CostTracker | None = None) -> None:
        self._tracker = tracker

    def with_tracker(self, tracker: CostTracker | None) -> Self:
        return type(self)(tracker)

    async def aembed_documents(self, texts: list[str]) -> list[list[float]]:
        if self._tracker is not None:
            self._tracker.record("embeddings", 0.0001, len(texts), 0)
        return await super().aembed_documents(texts)


def build_service(
    settings: Settings,
    *,
    gen: Script = always_valid,
    ver: Script = always_pass,
    blind: Script = blind_none_defensible,
    traced: bool = False,
    ocr: ScriptedVisionModel | None = None,
    embeddings: CostedEmbeddings | None = None,
    fetcher: PageFetcher | None = None,
) -> QuizService:
    """``traced=True`` routes each model call through a LangChain runnable (``TracedModel``).

    Without ``ocr``, the service has no vision model and reads PDFs without OCR. ``fetcher``
    fetches web pages (a fake resolver, with respx in front of httpcore).
    """
    model = TracedModel if traced else CostedModel
    verifier = model("test/verifier", ver, "verification")
    return QuizService(
        settings=settings,
        models=ModelSet(
            generation=model("test/generator", gen, "generation"),
            verification=verifier,
            judge=verifier,
            blind=model("test/blind", blind, "blind"),
            ocr=ocr,
        ),
        embeddings=embeddings or CostedEmbeddings(),
        fetcher=fetcher,
    )

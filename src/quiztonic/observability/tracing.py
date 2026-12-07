"""LangSmith trace metadata, content masking and LangGraph run configuration (DESIGN section 14,
PRD N-18, F-31)."""

import dataclasses
from collections.abc import Iterable, Mapping
from typing import Any, get_args

import langsmith
import langsmith.run_trees as run_trees
from langchain_core.runnables import RunnableConfig
from pydantic import BaseModel

from quiztonic import __version__
from quiztonic.config import ModelSettings, ReasoningSettings, Settings
from quiztonic.domain.document import Document, Language, TextOrigin
from quiztonic.domain.options import Difficulty, QuestionType, QuizOptions
from quiztonic.domain.report import PartialReason
from quiztonic.generation.checks import FailureCode
from quiztonic.generation.generator import rubric_version
from quiztonic.generation.nodes import SlotRoute, VerifiedRoute
from quiztonic.llm.costs import CostTracker
from quiztonic.llm.prompts import prompt_version

TAGS = ["quiztonic", f"v{__version__}"]

# Masking (PRD F-31). A string survives only under a key that names structure (message type and
# role, model, ids, codes) or when it is a value of the pipeline's own vocabulary (difficulty,
# question type, verdict, failure code); every other string may come from the document and
# becomes its length. Dict keys, numbers, booleans and None always survive: they carry the
# structure, the verdicts (``passed``, option indices) and the token counts.
_KEPT_KEYS = frozenset(
    {
        "type",
        "role",
        "name",
        "id",
        "lc",
        "model",
        "model_name",
        "model_provider",
        "ls_provider",
        "ls_model_name",
        "ls_model_type",
        "finish_reason",
        "native_finish_reason",
        "system_fingerprint",
        "service_tier",
        "status",
        "code",
        "codes",
        "difficulty",
        "language",
        "route",
        "origin",
        "format",
        "fingerprint",
    }
)
_KEPT_SUFFIXES = ("_id", "_ids", "_code", "_codes", "_reason", "_type")
_VOCABULARY = frozenset(
    {
        *get_args(Difficulty),
        *get_args(QuestionType),
        *get_args(FailureCode),
        *get_args(PartialReason),
        "correct",
        "incorrect",
        "not_determinable",
        "undeterminable",
        "accepted",
        "failed",
        *get_args(TextOrigin),
        *get_args(Language),
        # The graph's node names: a routing function's output is the next node.
        *get_args(SlotRoute),
        *get_args(VerifiedRoute),
        *(
            "generate",
            "precheck",
            "verify",
            "blind_check",
            "accept",
            "give_up",
            "plan",
            "solve_slot",
            "replan",
            "finalize",
        ),
    }
)
_MAX_DEPTH = 32


def _kept(key: str | None) -> bool:
    return key is not None and (key in _KEPT_KEYS or key.endswith(_KEPT_SUFFIXES))


def _mask(value: Any, key: str | None, depth: int = 0) -> Any:
    if depth > _MAX_DEPTH:  # a cycle or an absurdly deep object: say what it was, not more
        return f"<masked: {type(value).__name__}>"
    if isinstance(value, str):
        if _kept(key) or value in _VOCABULARY:
            return value
        return f"<masked: {len(value)} chars>"
    if value is None or isinstance(value, bool | int | float):
        return value
    if isinstance(value, Mapping):
        return {name: _mask(item, str(name), depth + 1) for name, item in value.items()}
    if isinstance(value, list | tuple):
        return [_mask(item, key, depth + 1) for item in value]
    # @traceable runs receive objects, not their JSON. Read their fields, never serialize them:
    # model_dump() of a LangChain object can consume an iterator it holds.
    if isinstance(value, BaseModel):
        names: Iterable[str] = type(value).model_fields
    elif dataclasses.is_dataclass(value) and not isinstance(value, type):
        names = (field.name for field in dataclasses.fields(value))
    else:
        return f"<masked: {type(value).__name__}>"  # anything else the SDK would send as its repr
    return {name: _mask(getattr(value, name), name, depth + 1) for name in names}


def mask_content(data: Mapping[str, Any]) -> dict[str, Any]:
    """Run inputs or outputs without the text that may come from the document (PRD F-31)."""
    return {name: _mask(item, str(name)) for name, item in data.items()}


class MaskingClient(langsmith.Client):
    """LangSmith client that masks the inputs and outputs of every run it sends."""

    def __init__(self, **kwargs: Any) -> None:
        super().__init__(hide_inputs=mask_content, hide_outputs=mask_content, **kwargs)


def install_trace_masking(settings: Settings) -> None:
    """Make the masking client the process's default LangSmith client, unless content is full.

    Every run without an explicit client resolves to the SDK's cached default client: the
    ``@traceable`` roots, and the LangChain tracer of model calls (it takes its parent's client,
    which is that root's). Replacing that one client therefore masks every run of a quiz, of the
    API and of the measurement commands alike. A client of another class, installed on purpose
    (a test's recorder), is left alone. Idempotent.
    """
    current = run_trees._CLIENT
    if settings.trace_content == "full" or (
        current is not None and type(current) is not langsmith.Client
    ):
        return
    run_trees._CLIENT = MaskingClient()  # the SDK's own cache, read by get_cached_client()


def trace_metadata(
    *,
    request_id: str,
    api_key_id: str,
    document: Document,
    options: QuizOptions,
    models: ModelSettings,
    reasoning: ReasoningSettings,
    seed: int,
) -> dict[str, Any]:
    """Filterable metadata of the root run. Never contains document text or secrets."""
    return {
        "request_id": request_id,
        "api_key_id": api_key_id,
        "document_fingerprint": document.fingerprint,
        "document_source_type": document.source_type,
        "document_language": document.language,
        "options": options.model_dump(mode="json", by_alias=True),
        "models": models.model_dump(),
        "reasoning": reasoning.model_dump(),
        "seed": seed,
        "app_version": __version__,
        "prompt_versions": {
            **{name: prompt_version(name) for name in ("generation", "verification", "judge")},
            "difficulty_rubric": rubric_version(),
        },
    }


def graph_config(*, tracker: CostTracker, max_concurrency: int) -> RunnableConfig:
    return {
        "run_name": "quiz_graph",
        "callbacks": [tracker],
        "tags": ["quiztonic"],
        "max_concurrency": max_concurrency,
    }

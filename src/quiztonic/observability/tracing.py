"""LangSmith trace metadata, content masking and LangGraph run configuration
(docs/operations.md#5-langsmith-traces, N-18, F-31)."""

import dataclasses
import hashlib
import json
import re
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
PROMPTS = ("generation", "verification", "judge")


def prompt_versions() -> dict[str, str]:
    """Versions of the prompt templates and of the difficulty rubric injected into them."""
    return {
        **{name: prompt_version(name) for name in PROMPTS},
        "difficulty_rubric": rubric_version(),
    }


# The OCR route (model, effort) changes the text read, not the quiz pipeline: the ingestion pin
# of a benchmark run carries it (``evals.bench.ingestion.run_pin``), so earlier hashes stay valid.
_NOT_HASHED = {"ocr"}


def config_hash(settings: Settings) -> str:
    """First 8 hex characters of the SHA-256 of the sorted model ids and prompt versions.

    The reasoning settings and each optional lever (C-38, C-43, C-50, C-51, C-53, C-55, C-61,
    and the C-54 verification hedge) join the payload, with their prompt fragment's version when
    they have one, only when they are on: turning a lever on changes the hash, and earlier hashes
    stay valid. Levers on by default (prompt cache, deciding quotes, hedge) are therefore in the
    default hash.
    """
    models = settings.models.model_dump(exclude=_NOT_HASHED)
    payload: dict[str, Any] = {
        "models": sorted(models.values()),
        "prompts": sorted(f"{name}={version}" for name, version in prompt_versions().items()),
    }
    reasoning = settings.reasoning.model_dump(exclude=_NOT_HASHED)
    if any(value is not None for value in reasoning.values()):
        payload["reasoning"] = reasoning  # absent when unset, so earlier hashes stay valid
    generation = settings.generation
    if generation.prompt_cache or generation.batch_size > 1:  # C-38
        payload["cost_levers"] = {
            "prompt_cache": generation.prompt_cache,
            "batch_size": generation.batch_size,
        }
        if generation.batch_size > 1:
            payload["prompts"].append(f"generation_batch={prompt_version('generation_batch')}")
    if generation.easy_distractors or generation.key_length_check:  # C-43
        payload["distractor_levers"] = {
            "easy_distractors": generation.easy_distractors,
            "key_length_check": generation.key_length_check,
        }
        if generation.easy_distractors:
            payload["prompts"].append(f"easy_distractors={prompt_version('easy_distractors')}")
    if generation.hard_grid:  # C-53
        payload["hard_levers"] = {"hard_grid": True}
        payload["prompts"].append(f"hard_grid={prompt_version('hard_grid')}")
    if generation.deciding_quotes:  # C-55
        payload["quote_rules"] = {"deciding_quotes": True}
        payload["prompts"].append(f"deciding_quotes={prompt_version('deciding_quotes')}")
    if generation.guess_resistance:  # C-61
        payload["guess_levers"] = {"guess_resistance": True}
        payload["prompts"].append(f"guess_resistance={prompt_version('guess_resistance')}")
    if generation.quote_faithfulness:  # C-50
        payload["verifier_levers"] = {"quote_faithfulness": True}
        payload["prompts"].append(f"verification_quotes={prompt_version('verification_quotes')}")
    if generation.quote_extension != "off":  # C-51
        payload["quote_levers"] = {"quote_extension": generation.quote_extension}
    # C-52, C-54: on by default (C-54), so the default hash carries it; 0 drops it.
    if generation.verification_hedge_s > 0:
        payload["latency_levers"] = {"verification_hedge_s": generation.verification_hedge_s}
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()[:8]


# Masking (F-31). A string survives only under a key that names structure (message type and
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
    """Run inputs or outputs without the text that may come from the document (F-31)."""
    return {name: _mask(item, str(name)) for name, item in data.items()}


# An exception class at the start of a line of the error the SDK sends: ``repr(exc)``
# (``Name(...)``) or a traceback's last line (``module.Name: message``). Only names that end like
# an exception class: a message's continuation line (``Question: ...``) is document text.
_ERROR_CLASS = re.compile(
    r"^([A-Za-z_][\w.]*(?:Error|Exception|Exit|Interrupt|Warning|Cancelled|Timeout|Group))[(:]",
    re.MULTILINE,
)


def mask_error(error: str) -> str:
    """A run's error without its messages: a parser error quotes the model's answer, so the
    document (F-31). Keeps the exception class names, in order, and the length."""
    names = dict.fromkeys(match.rsplit(".", 1)[-1] for match in _ERROR_CLASS.findall(error))
    return f"<masked: {', '.join(names) or 'error'}; {len(error)} chars>"


class MaskingClient(langsmith.Client):
    """LangSmith client that masks the inputs, outputs and errors of every run it sends."""

    def __init__(self, **kwargs: Any) -> None:
        super().__init__(hide_inputs=mask_content, hide_outputs=mask_content, **kwargs)

    def _hide_run_error(self, error: Any) -> Any:
        """Every run error goes through here, on run creation and on run update alike.

        A private SDK hook (langsmith ``Client._hide_run_error``), so the tests of
        ``test_trace_masking.py`` pin it on both paths.
        """
        error = super()._hide_run_error(error)
        return None if error is None else mask_error(str(error))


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
    config: str,
) -> dict[str, Any]:
    """Filterable metadata of the root run. Never contains document text or secrets.

    ``config`` is ``config_hash(settings)``, the configuration fingerprint that names quality
    bench runs: a quiz of the API can be matched with the runs that measured its configuration.
    """
    return {
        "request_id": request_id,
        "config_hash": config,
        "api_key_id": api_key_id,
        "document_fingerprint": document.fingerprint,
        "document_source_type": document.source_type,
        "document_language": document.language,
        "options": options.model_dump(mode="json", by_alias=True),
        "models": models.model_dump(),
        "reasoning": reasoning.model_dump(),
        "seed": seed,
        "app_version": __version__,
        "prompt_versions": prompt_versions(),
    }


def outcome_metadata(
    *, delivered: int, requested: int, latency_ms: int, first_pass_rejections: int
) -> dict[str, Any]:
    """Numbers of the finished quiz, for filters and charts: LangSmith compares numbers only in
    metadata (``metadata.latency_s:>90``)."""
    return {
        "delivered": delivered,
        "delivery_rate": round(delivered / requested, 4) if requested else 0.0,
        "latency_s": round(latency_ms / 1000, 2),
        "first_pass_rejections": first_pass_rejections,
    }


def graph_config(*, tracker: CostTracker, max_concurrency: int, config: str) -> RunnableConfig:
    """Run configuration of the graph. LangSmith does not copy the root run's metadata to its
    children, but LangChain passes this ``metadata`` down to every runnable and model call of
    the graph: charts of the model calls can then be grouped by configuration too."""
    return {
        "run_name": "quiz_graph",
        "callbacks": [tracker],
        "tags": ["quiztonic"],
        "metadata": {"config_hash": config},
        "max_concurrency": max_concurrency,
    }

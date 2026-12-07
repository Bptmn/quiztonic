"""LangSmith trace metadata and LangGraph run configuration (DESIGN section 14, PRD N-18)."""

import hashlib
import json
from typing import Any

from langchain_core.runnables import RunnableConfig

from quiztonic import __version__
from quiztonic.config import ModelSettings, ReasoningSettings, Settings
from quiztonic.domain.document import Document
from quiztonic.domain.options import QuizOptions
from quiztonic.generation.generator import rubric_version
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

    The reasoning settings join the payload only when at least one is set, and the cost levers
    of DESIGN C-38 (with the batch prompt's version) only when one is on: the prompt cache is on by
    default since DESIGN 0.29, whose generation prompt changed anyway. The distractor levers
    (DESIGN C-43, with the easy-distractor fragment's version) join it only when one is on, and so
    does the quote-faithfulness lever of the verifier (DESIGN C-50, with its fragment's version),
    and the widening of quotes to whole sentences (DESIGN C-51).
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
    if generation.prompt_cache or generation.batch_size > 1:  # DESIGN C-38
        payload["cost_levers"] = {
            "prompt_cache": generation.prompt_cache,
            "batch_size": generation.batch_size,
        }
        if generation.batch_size > 1:
            payload["prompts"].append(f"generation_batch={prompt_version('generation_batch')}")
    if generation.easy_distractors or generation.key_length_check:  # DESIGN C-43
        payload["distractor_levers"] = {
            "easy_distractors": generation.easy_distractors,
            "key_length_check": generation.key_length_check,
        }
        if generation.easy_distractors:
            payload["prompts"].append(f"easy_distractors={prompt_version('easy_distractors')}")
    if generation.hard_grid:  # DESIGN C-53
        payload["hard_levers"] = {"hard_grid": True}
        payload["prompts"].append(f"hard_grid={prompt_version('hard_grid')}")
    if generation.deciding_quotes:  # DESIGN C-55
        payload["quote_rules"] = {"deciding_quotes": True}
        payload["prompts"].append(f"deciding_quotes={prompt_version('deciding_quotes')}")
    if generation.quote_faithfulness:  # DESIGN C-50
        payload["verifier_levers"] = {"quote_faithfulness": True}
        payload["prompts"].append(f"verification_quotes={prompt_version('verification_quotes')}")
    if generation.quote_extension != "off":  # DESIGN C-51
        payload["quote_levers"] = {"quote_extension": generation.quote_extension}
    # DESIGN C-52, C-54: on by default since C-54, so the default hash carries it; 0 drops it.
    if generation.verification_hedge_s > 0:
        payload["latency_levers"] = {"verification_hedge_s": generation.verification_hedge_s}
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()[:8]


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

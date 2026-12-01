"""LangSmith trace metadata and LangGraph run configuration (DESIGN section 14, PRD N-18)."""

from typing import Any

from langchain_core.runnables import RunnableConfig

from quiztonic import __version__
from quiztonic.config import ModelSettings, ReasoningSettings
from quiztonic.domain.document import Document
from quiztonic.domain.options import QuizOptions
from quiztonic.generation.generator import rubric_version
from quiztonic.llm.costs import CostTracker
from quiztonic.llm.prompts import prompt_version

TAGS = ["quiztonic", f"v{__version__}"]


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

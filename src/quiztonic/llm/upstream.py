"""OpenRouter status rules shared by the chat and embeddings adapters
(docs/models-and-costs.md#model-port-and-implementation)."""

import json
import re

# OpenRouter answers 403 both for a spent key ("Key limit exceeded") and for other refusals
# (moderation, for instance): only the message tells a credit limit apart. A false positive
# stops the whole quiz, so "limit" or "credit" alone (a rate limit, a context length
# limit, a credit card check) is not enough: the message must name a key or credit limit, or
# insufficient credits.
_CREDIT_LIMIT_HINT = re.compile(
    r"\b(?:key|credit)s?\s+limit|\binsufficient\s+credits?\b", re.IGNORECASE
)


def is_credit_limit(status: int, message: str) -> bool:
    """HTTP 402 always; HTTP 403 only when ``message`` names a key or credit limit."""
    if status == 402:
        return True
    return status == 403 and _CREDIT_LIMIT_HINT.search(message) is not None


def error_message(body: str) -> str:
    """The ``error.message`` of an OpenRouter error body; empty when the body is not one.

    Only this field is read: a moderation refusal also echoes the flagged input in
    ``error.metadata``, document text that must not decide the error's class.
    """
    try:
        parsed = json.loads(body)
    except ValueError:
        return ""
    error = parsed.get("error") if isinstance(parsed, dict) else None
    message = error.get("message") if isinstance(error, dict) else None
    return message if isinstance(message, str) else ""

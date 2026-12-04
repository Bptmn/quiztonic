"""OpenRouter status rules shared by the chat and embeddings adapters (DESIGN section 10.1)."""

import re

# OpenRouter answers 403 both for a spent key ("Key limit exceeded") and for other refusals
# (moderation, for instance): only the message tells a credit limit apart (Ruling R29).
_CREDIT_LIMIT_HINT = re.compile(r"credit|limit", re.IGNORECASE)


def is_credit_limit(status: int, message: str) -> bool:
    """HTTP 402 always; HTTP 403 only when ``message`` mentions a key or credit limit."""
    if status == 402:
        return True
    return status == 403 and _CREDIT_LIMIT_HINT.search(message) is not None

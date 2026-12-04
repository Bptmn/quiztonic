"""Client API keys (DESIGN section 12.5): only their SHA-256 is ever configured or compared.

Used by the API to authenticate a request and by ``quiztonic hash-key`` to create a key.
"""

import hashlib
import hmac
import secrets
from collections.abc import Sequence


def hash_api_key(key: str) -> str:
    return hashlib.sha256(key.encode()).hexdigest()


def generate_api_key() -> str:
    return "qt_" + secrets.token_urlsafe(32)


def key_id(key_hash: str) -> str:
    return key_hash[:8]


def verify_api_key(key: str, hashes: Sequence[str]) -> str | None:
    """Return the key id of the matching hash, or None. Compares against every hash."""
    presented = hash_api_key(key)
    matched: str | None = None
    for known in hashes:
        if hmac.compare_digest(presented, known) and matched is None:
            matched = key_id(known)
    return matched

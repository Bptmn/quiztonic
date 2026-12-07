"""Client API keys (docs/api.md#authentication): only their SHA-256 is ever configured or compared.

Used by the API to authenticate a request and by ``quiztonic hash-key`` to create a key.
"""

import hashlib
import hmac
import secrets
from collections.abc import Sequence


def hash_api_key(key: str) -> str:
    """SHA-256 hex digest of a client key, the form ``QUIZTONIC_API_KEY_HASHES`` holds."""
    return hashlib.sha256(key.encode()).hexdigest()


def generate_api_key() -> str:
    """A new random client key (256 bits), prefixed ``qt_`` so that it is recognisable."""
    return "qt_" + secrets.token_urlsafe(32)


def key_id(key_hash: str) -> str:
    """Short, loggable id of a key: the first 8 hex digits of its hash, never the key."""
    return key_hash[:8]


def verify_api_key(key: str, hashes: Sequence[str]) -> str | None:
    """Return the key id of the matching hash, or None.

    Every hash is compared, in constant time, even after a match: the time taken does not tell
    which configured key matched, or whether one did early in the list.
    """
    presented = hash_api_key(key)
    matched: str | None = None
    for known in hashes:
        if hmac.compare_digest(presented, known) and matched is None:
            matched = key_id(known)
    return matched

"""API key authentication (DESIGN section 12.5)."""

import hashlib
import hmac
import secrets
from collections.abc import Sequence
from typing import Annotated

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from quiztonic.api.deps import SettingsDep

_bearer = HTTPBearer(auto_error=False)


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


async def require_api_key(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
    settings: SettingsDep,
) -> str:
    """The key id (8 characters of the key's hash) of a valid bearer key, else a 401."""
    if credentials is not None:
        matched = verify_api_key(credentials.credentials, settings.api_key_hashes)
        if matched is not None:
            return matched
    raise HTTPException(status_code=401, headers={"WWW-Authenticate": "Bearer"})

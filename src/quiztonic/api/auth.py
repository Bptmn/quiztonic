"""API key authentication (docs/api.md#authentication)."""

from typing import Annotated

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from quiztonic.api.deps import SettingsDep
from quiztonic.domain.api_keys import verify_api_key

_bearer = HTTPBearer(auto_error=False)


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

import json
import os
from pathlib import Path

from quiztonic.api.app import create_app
from quiztonic.config import Settings

SNAPSHOT = Path(__file__).parent / "openapi.snapshot.json"


def test_openapi_matches_snapshot() -> None:
    settings = Settings(_env_file=None, openrouter_api_key="sk-or-test", api_key_hashes=["0" * 64])
    schema = create_app(settings).openapi()
    if os.environ.get("UPDATE_SNAPSHOT") == "1":
        SNAPSHOT.write_text(json.dumps(schema, indent=2, sort_keys=True) + "\n")
    # Compare parsed JSON: key order and formatting are irrelevant.
    assert schema == json.loads(SNAPSHOT.read_text()), (
        "OpenAPI contract changed; if intended: "
        "UPDATE_SNAPSHOT=1 uv run pytest tests/api/test_openapi_contract.py"
    )

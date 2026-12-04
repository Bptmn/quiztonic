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


def test_error_responses_are_declared_with_the_media_type_they_are_sent_with() -> None:
    settings = Settings(_env_file=None, openrouter_api_key="sk-or-test", api_key_hashes=["0" * 64])
    app = create_app(settings)
    schema = app.openapi()
    errors = [
        (path, status, set(response["content"]))
        for path, operations in schema["paths"].items()
        for operation in operations.values()
        for status, response in operation["responses"].items()
        if status[0] in "45"
    ]
    assert errors and all(types == {"application/problem+json"} for _, _, types in errors)
    assert app.openapi() is schema  # built and patched once
    # A JSON body cannot be "not a PDF": only the upload declares a 415.
    assert "415" not in schema["paths"]["/v1/quizzes"]["post"]["responses"]
    assert "415" in schema["paths"]["/v1/quizzes/from-file"]["post"]["responses"]

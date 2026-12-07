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
    # Both declare a 415: an upload in a refused format, or an address that leads to a file
    # that is not a web page (F-6). Only the JSON route fetches, so only it declares 502 and 504.
    text_route = schema["paths"]["/v1/quizzes"]["post"]["responses"]
    file_route = schema["paths"]["/v1/quizzes/from-file"]["post"]["responses"]
    assert "415" in text_route and "415" in file_route
    assert {"502", "504"} <= set(text_route) and not {"502", "504"} & set(file_route)

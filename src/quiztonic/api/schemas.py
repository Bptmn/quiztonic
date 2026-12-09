"""Request and error DTOs of the public API (the success response is ``QuizResult``)."""

from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from quiztonic.domain.options import QuizOptions


class TextSourceIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: Literal["text", "markdown"]
    text: str


class UrlSourceIn(BaseModel):
    """A public web page, fetched by the server (F-6)."""

    model_config = ConfigDict(extra="forbid")

    type: Literal["url"]
    url: str = Field(
        max_length=2048,
        description="Address of a public web page, starting with https:// or http://. Only its "
        "main text is read, without menus, banners or footer; pages built by JavaScript in the "
        "browser are not supported.",
    )


class QuizFromTextRequest(BaseModel):
    # Unknown fields are rejected with a 422 (N-14), at every level of the request.
    model_config = ConfigDict(extra="forbid")

    source: Annotated[TextSourceIn | UrlSourceIn, Field(discriminator="type")]
    options: QuizOptions = QuizOptions()


class Problem(BaseModel):
    """RFC 9457 problem document (``application/problem+json``)."""

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "type": "urn:quiztonic:problem:no_valid_question",
                "title": "No valid question",
                "status": 422,
                "detail": "No question passed verification after 20 attempts.",
                "instance": "req_0123456789abcdef",
                "code": "no_valid_question",
            }
        }
    )

    type: str
    title: str
    status: int
    detail: str
    instance: str
    code: str


def problem_responses(descriptions: dict[int, str]) -> dict[int | str, dict[str, Any]]:
    """The ``responses`` of a route: each status code with its description and the Problem model."""
    return {code: {"model": Problem, "description": text} for code, text in descriptions.items()}

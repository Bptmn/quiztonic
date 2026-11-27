"""Request and error DTOs of the public API (the success response is ``QuizResult``)."""

from typing import Literal

from pydantic import BaseModel, ConfigDict

from quiztonic.domain.options import QuizOptions


class TextSourceIn(BaseModel):
    type: Literal["text", "markdown"]
    text: str


class QuizFromTextRequest(BaseModel):
    source: TextSourceIn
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

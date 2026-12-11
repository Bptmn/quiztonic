"""Quiz memory routes: list, read, delete the stored quizzes, and record attempts at them
(docs/api.md#quiz-memory, C-66).

Every route takes the client key: with ``QUIZTONIC_MEMORY__SCOPE=key`` a key reaches only the
quizzes it made, and another key's quiz answers 404 ``quiz_not_found``, exactly as a missing
one, so a client cannot learn which ids exist. Routes only translate HTTP; the store applies
scope and retention (``storage/quizzes.py``).
"""

from typing import Annotated

from fastapi import APIRouter, Path, Query, Response
from fastapi.exceptions import RequestValidationError

from quiztonic.api.auth import ApiKeyId
from quiztonic.api.demo import NotInDemo
from quiztonic.api.deps import StoreDep
from quiztonic.api.schemas import problem_responses
from quiztonic.domain.errors import QuizNotFound
from quiztonic.domain.memory import (
    Attempt,
    AttemptIn,
    QuizPage,
    StoredQuiz,
    UnknownQuestion,
)

router = APIRouter(prefix="/quizzes", tags=["quiz memory"])

# Every route lists the client key before the store: FastAPI resolves dependencies in that order,
# so a request without a valid key gets its 401 before a 404 memory_disabled could tell it that the
# server keeps no quizzes.

QuizId = Annotated[str, Path(max_length=64, description="The id returned with the quiz.")]


_UNAUTHORIZED = {401: "Missing or invalid API key."}
_OFF = "the server keeps no quizzes (memory_disabled)"
_MISSING = f"No quiz with this id for this key (quiz_not_found), or {_OFF}."
_LIST_PROBLEMS = problem_responses(
    {**_UNAUTHORIZED, 404: f"Off: {_OFF}.", 422: "Invalid query parameters."}
)
_ONE_PROBLEMS = problem_responses({**_UNAUTHORIZED, 404: _MISSING})
_DEMO = {403: "Refused on the public demo instance (demo_read_only)."}
_DELETE_ALL_PROBLEMS = problem_responses({**_UNAUTHORIZED, **_DEMO, 404: f"Off: {_OFF}."})
_DELETE_ONE_PROBLEMS = problem_responses({**_UNAUTHORIZED, **_DEMO, 404: _MISSING})
_ATTEMPT_PROBLEMS = problem_responses(
    {
        **_UNAUTHORIZED,
        **_DEMO,
        404: _MISSING,
        413: "Request body above the limit.",
        422: "Invalid answers, or an answer to a question the quiz does not have.",
    }
)


def _not_found() -> QuizNotFound:
    return QuizNotFound("No stored quiz with this id for this key: deleted, expired or never kept.")


@router.get("", responses=_LIST_PROBLEMS)
async def list_quizzes(
    api_key_id: ApiKeyId,
    store: StoreDep,
    limit: Annotated[int, Query(ge=1, le=100, description="Quizzes per page.")] = 50,
    cursor: Annotated[
        str | None, Query(max_length=64, description="The previous page's next_cursor.")
    ] = None,
) -> QuizPage:
    """The stored quizzes, newest first, without their questions."""
    return await store.page(owner=api_key_id, limit=limit, cursor=cursor)


@router.delete("", status_code=204, responses=_DELETE_ALL_PROBLEMS)
async def delete_all_quizzes(_demo: NotInDemo, api_key_id: ApiKeyId, store: StoreDep) -> Response:
    """Delete every stored quiz this key can see, and their attempts."""
    await store.delete_all(owner=api_key_id)
    return Response(status_code=204)


@router.get("/{quiz_id}", responses=_ONE_PROBLEMS)
async def get_quiz(api_key_id: ApiKeyId, quiz_id: QuizId, store: StoreDep) -> StoredQuiz:
    """A stored quiz in full, as it was delivered, with its attempts."""
    stored = await store.get(quiz_id, owner=api_key_id)
    if stored is None:
        raise _not_found()
    return stored


@router.delete("/{quiz_id}", status_code=204, responses=_DELETE_ONE_PROBLEMS)
async def delete_quiz(
    _demo: NotInDemo, api_key_id: ApiKeyId, quiz_id: QuizId, store: StoreDep
) -> Response:
    """Delete a stored quiz and its attempts."""
    if not await store.delete(quiz_id, owner=api_key_id):
        raise _not_found()
    return Response(status_code=204)


@router.post("/{quiz_id}/attempts", status_code=201, responses=_ATTEMPT_PROBLEMS)
async def add_attempt(
    _demo: NotInDemo, api_key_id: ApiKeyId, quiz_id: QuizId, body: AttemptIn, store: StoreDep
) -> Attempt:
    """Record an attempt at a stored quiz; the server scores it against the right answers."""
    try:
        attempt = await store.add_attempt(quiz_id, body, owner=api_key_id)
    except UnknownQuestion:
        raise RequestValidationError(
            [
                {
                    "loc": ("body", "answers"),
                    "msg": "An answer names a question this quiz does not have.",
                    "type": "value_error",
                }
            ]
        ) from None
    if attempt is None:
        raise _not_found()
    return attempt

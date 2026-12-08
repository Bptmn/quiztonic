"""Stop a quiz whose client has gone (docs/api.md#endpoints, C-new).

Starlette does not cancel a route when its client disconnects: the generation would run, and
pay for model calls, up to its deadline for nobody. Once the route has read the body, the only
message left for it on ``receive`` is ``http.disconnect``, sent by the server when the client
closes the connection or when the response is complete. ``until_disconnect`` waits for it
beside the work and cancels the work if it comes first.
"""

import asyncio
from collections.abc import Coroutine
from typing import Any

import structlog
from starlette.types import Receive

logger = structlog.get_logger("quiztonic.api")


class ClientDisconnected(Exception):
    """The client closed the connection before the response; nobody reads the answer."""


async def _disconnected(receive: Receive) -> None:
    while (await receive())["type"] != "http.disconnect":
        pass


async def until_disconnect[T](receive: Receive, work: Coroutine[Any, Any, T]) -> T:
    """The result of ``work``, or ``ClientDisconnected`` once ``work`` is cancelled because the
    client went away first. Call it only after the body has been read in full."""
    task = asyncio.ensure_future(work)
    watcher = asyncio.ensure_future(_disconnected(receive))
    try:
        await asyncio.wait((task, watcher), return_when=asyncio.FIRST_COMPLETED)
        if task.done():
            return task.result()
        logger.info("client_disconnected")
        task.cancel()
        await asyncio.wait((task,))  # the service logs the quiz as cancelled, with its cost
        if not task.cancelled():
            task.exception()  # finished or failed meanwhile: the outcome is dropped, unread
        raise ClientDisconnected
    finally:
        # Also when this route is itself cancelled (shutdown): neither task outlives it.
        for pending in (task, watcher):
            pending.cancel()
        await asyncio.gather(task, watcher, return_exceptions=True)

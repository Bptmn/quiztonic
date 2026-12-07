"""structlog configuration: JSON or aligned console lines, with request and trace ids.

Log lines never carry document content or keys; tests check this.
"""

import logging
import os
import sys
from typing import Literal

import structlog
from structlog.typing import Processor

LogFormat = Literal["auto", "console", "json"]


def configure_logging(log_format: LogFormat = "auto") -> None:
    """Configure structlog on stdout, merging contextvars.

    ``auto`` follows structlog's logging best practices: aligned, human-readable lines when
    stdout is a terminal, JSON otherwise (Docker, files, log collectors). ``console`` forces the
    human-readable form, for a log file streamed to a terminal (``start_demo.sh``); ``json``
    forces JSON. Colors follow the ``NO_COLOR`` convention.
    """
    console = log_format == "console" or (log_format == "auto" and sys.stdout.isatty())
    processors: list[Processor] = [
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
    ]
    if console:
        processors += [
            structlog.processors.TimeStamper(fmt="%Y-%m-%d %H:%M:%S", utc=False),
            structlog.dev.ConsoleRenderer(
                colors=not os.environ.get("NO_COLOR"),
                # The default (rich) formatter prints every frame's local variables, which hold
                # the document text and the ASGI scope with the client's Authorization header.
                exception_formatter=structlog.dev.plain_traceback,
            ),
        ]
    else:
        processors += [
            structlog.processors.TimeStamper(fmt="iso", utc=True),
            structlog.processors.format_exc_info,
            structlog.processors.JSONRenderer(),
        ]
    structlog.configure(
        processors=processors,
        wrapper_class=structlog.make_filtering_bound_logger(logging.INFO),
        logger_factory=structlog.PrintLoggerFactory(file=sys.stdout),
        cache_logger_on_first_use=False,
    )

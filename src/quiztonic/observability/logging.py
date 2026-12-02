import logging
import os
import sys
from typing import Literal

import structlog
from structlog.typing import Processor

LogFormat = Literal["auto", "console", "json"]


def configure_logging(level: str = "INFO", log_format: LogFormat = "auto") -> None:
    """Configure structlog on stdout, merging contextvars.

    ``auto`` follows structlog's logging best practices: aligned, human-readable lines when
    stdout is a terminal, JSON otherwise (Docker, files, log collectors). ``console`` forces the
    human-readable form, for a log file streamed to a terminal (``start_demo.sh``); ``json``
    forces JSON. Colors follow the ``NO_COLOR`` convention.
    """
    numeric = logging.getLevelNamesMapping().get(level.upper(), logging.INFO)
    console = log_format == "console" or (log_format == "auto" and sys.stdout.isatty())
    processors: list[Processor] = [
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
    ]
    if console:
        processors += [
            structlog.processors.TimeStamper(fmt="%Y-%m-%d %H:%M:%S", utc=False),
            structlog.dev.ConsoleRenderer(colors=not os.environ.get("NO_COLOR")),
        ]
    else:
        processors += [
            structlog.processors.TimeStamper(fmt="iso", utc=True),
            structlog.processors.format_exc_info,
            structlog.processors.JSONRenderer(),
        ]
    structlog.configure(
        processors=processors,
        wrapper_class=structlog.make_filtering_bound_logger(numeric),
        logger_factory=structlog.PrintLoggerFactory(file=sys.stdout),
        cache_logger_on_first_use=False,
    )

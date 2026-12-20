"""Structured logging to stderr, with secrets scrubbed (architecture §4.9).

Usage:  log = get_logger(__name__);  log.info("llm.call", task="demo", cost_eur="0.01")

- Event names are dotted (`llm.call`, `agent.run`, `approval.decision`): grep-friendly.
- Default level WARNING keeps CLI output clean; `dk -v` = INFO, `dk -vv` = DEBUG.
- Never log prompt or document text (privacy). Log ids, counts, costs and decisions.
- The scrubber masks values of keys that look secret and any string that looks like an API key
  or a URL token, as a last line of defence.
"""

from __future__ import annotations

import logging
import re
import sys
from collections.abc import MutableMapping
from typing import Any

import structlog

_SECRET_KEYS = re.compile(r"(?i)(api[_-]?key|token|secret|password|authorization)")
_SECRET_VALUES = re.compile(r"(sk-ant-[\w-]+|([?&](t|token)=)[^&\s]+)")


def _scrub(_: Any, __: str, event: MutableMapping[str, Any]) -> MutableMapping[str, Any]:
    for key, value in list(event.items()):
        if _SECRET_KEYS.search(key):
            event[key] = "***"
        elif isinstance(value, str):
            event[key] = _SECRET_VALUES.sub(lambda m: (m.group(2) or "") + "***", value)
    return event


def configure(verbosity: int = 0, *, json: bool = False) -> None:
    """Call once from the CLI entry point. verbosity: 0 = WARNING, 1 = INFO, 2+ = DEBUG."""
    level = {0: logging.WARNING, 1: logging.INFO}.get(verbosity, logging.DEBUG)
    renderer: Any = (
        structlog.processors.JSONRenderer() if json else structlog.dev.ConsoleRenderer(colors=False)
    )
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso", utc=True),
            _scrub,
            renderer,
        ],
        wrapper_class=structlog.make_filtering_bound_logger(level),
        logger_factory=structlog.PrintLoggerFactory(file=sys.stderr),
        cache_logger_on_first_use=False,
    )


def get_logger(name: str) -> Any:
    return structlog.get_logger(name)

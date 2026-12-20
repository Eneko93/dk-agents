"""Small helpers every `dk` command uses: safe Typer apps and friendly error handling."""

from __future__ import annotations

import functools
import os
from collections.abc import Callable

import typer

from dk_agents.errors import DkError


def new_app(help_text: str) -> typer.Typer:
    """A Typer app that never prints local variables in tracebacks.

    Typer's default rich tracebacks show locals, which could put document text or names on
    screen, or into an agent's context if an agent ran the command.
    """
    return typer.Typer(help=help_text, no_args_is_help=True, pretty_exceptions_show_locals=False)


def friendly_errors[**P, R](fn: Callable[P, R]) -> Callable[P, R]:
    """Turn expected `DkError`s into a one-line message and exit code 1.

    Set DK_DEBUG=1 (or run `dk --debug ...`) to see the full traceback instead.
    """

    @functools.wraps(fn)
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
        try:
            return fn(*args, **kwargs)
        except DkError as e:
            if os.environ.get("DK_DEBUG") == "1":
                raise
            typer.echo(f"Error: {e}", err=True)
            raise typer.Exit(code=1) from e

    return wrapper

"""One base class for every error this project raises on purpose.

The CLI turns any `DkError` into a one-line message and exit code 1 (`--debug` shows the
traceback). Anything that isn't a `DkError` is a bug and keeps its full traceback.
"""


class DkError(Exception):
    """An expected, explainable failure (refusal, missing config, failed check)."""

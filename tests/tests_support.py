"""Test helpers shared across test files (not collected as tests)."""

from types import SimpleNamespace


class FakeMessages:
    def __init__(self, text: str = "ok", input_tokens: int = 1000, output_tokens: int = 50):
        self.calls: list[dict] = []
        self._text, self._in, self._out = text, input_tokens, output_tokens

    def create(self, **kwargs):
        self.calls.append(kwargs)
        return SimpleNamespace(
            content=[SimpleNamespace(type="text", text=self._text)],
            usage=SimpleNamespace(
                input_tokens=self._in,
                output_tokens=self._out,
                cache_read_input_tokens=0,
                cache_creation_input_tokens=0,
            ),
        )

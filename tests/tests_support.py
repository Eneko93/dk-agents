"""Test helpers shared across test files (not collected as tests)."""

from pathlib import Path
from types import SimpleNamespace

import pymupdf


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


def make_pdf(path: Path, pages: list[list[str]]) -> Path:
    """Write a simple PDF: one inner list of lines per page; an empty list = blank page."""
    doc = pymupdf.open()
    for lines in pages:
        page = doc.new_page()
        for i, text in enumerate(lines):
            page.insert_text((72, 72 + 16 * i), text, fontsize=11)
    doc.save(path)
    doc.close()
    return path

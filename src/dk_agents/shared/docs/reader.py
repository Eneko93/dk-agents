"""PDF → per-page, per-line text, locally (ADR-0018).

Personal documents never go to a model as PDF or images. This module extracts text with
PyMuPDF, keeps line coordinates, and gives every line a block id `p{page}:l{line}` that
extraction prompts and citations refer to.

Pages without a text layer (scans) are OCR'd locally with `ocrmypdf -l dan` when it's installed.
If it isn't, those pages are marked `needs_ocr` and never guessed at (rule A1.7).
"""

from __future__ import annotations

import hashlib
import shutil
import subprocess
import tempfile
import unicodedata
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Literal

import pymupdf

PageStatus = Literal["text", "ocr", "needs_ocr"]
MIN_CHARS_PER_PAGE = 25


@dataclass(frozen=True)
class Line:
    page: int  # 1-based
    line: int  # 1-based within the page
    text: str
    bbox: tuple[float, float, float, float]

    @property
    def block_id(self) -> str:
        return f"p{self.page}:l{self.line}"


@dataclass(frozen=True)
class PageText:
    page: int
    lines: tuple[Line, ...]
    status: PageStatus
    note: str = ""


@dataclass(frozen=True)
class DocumentText:
    doc_sha256: str
    source_name: str
    pages: tuple[PageText, ...]

    def lines(self) -> list[Line]:
        return [ln for p in self.pages for ln in p.lines]

    def needs_ocr(self) -> list[int]:
        return [p.page for p in self.pages if p.status == "needs_ocr"]


def _normalise(text: str) -> str:
    return " ".join(unicodedata.normalize("NFKC", text).split())


def _page_lines(page: pymupdf.Page, page_no: int) -> list[Line]:
    data = page.get_text("dict", sort=True)
    out: list[Line] = []
    for block in data.get("blocks", []):
        if block.get("type") != 0:  # 0 = text block
            continue
        for ln in block.get("lines", []):
            text = _normalise("".join(span.get("text", "") for span in ln.get("spans", [])))
            if text:
                x0, y0, x1, y1 = ln["bbox"]
                out.append(Line(page_no, len(out) + 1, text, (x0, y0, x1, y1)))
    return out


def _run_ocr(path: Path, workdir: Path) -> Path | None:
    """OCR a copy of the PDF locally into `workdir`; None if ocrmypdf fails."""
    exe = shutil.which("ocrmypdf")
    if exe is None:
        return None
    out = workdir / "ocr.pdf"
    proc = subprocess.run(  # noqa: S603  fixed executable, our own arguments
        [exe, "--skip-text", "-l", "dan", "--quiet", str(path), str(out)],
        capture_output=True,
        text=True,
        check=False,
    )
    return out if proc.returncode == 0 and out.exists() else None


def _lines_from_pdf(data: bytes) -> list[list[Line]]:
    with pymupdf.open(stream=data, filetype="pdf") as doc:
        return [_page_lines(page, i) for i, page in enumerate(doc, start=1)]


def extract_document(
    path: Path, *, ocr: bool = True, min_chars: int = MIN_CHARS_PER_PAGE
) -> DocumentText:
    """Read a PDF into line records. Pages with too little text are OCR'd or flagged."""
    data = path.read_bytes()
    pages_lines = _lines_from_pdf(data)
    has_text = [sum(len(ln.text) for ln in lines) >= min_chars for lines in pages_lines]
    pages = [
        PageText(i, tuple(lines), "text" if ok else "needs_ocr")
        for i, (lines, ok) in enumerate(zip(pages_lines, has_text, strict=True), start=1)
    ]

    scanned = [p.page for p in pages if p.status == "needs_ocr"]
    if scanned:
        pages = _ocr_pages(path, pages, scanned, ocr=ocr, min_chars=min_chars)
    return DocumentText(
        doc_sha256=hashlib.sha256(data).hexdigest(), source_name=path.name, pages=tuple(pages)
    )


def _ocr_pages(
    path: Path, pages: list[PageText], scanned: list[int], *, ocr: bool, min_chars: int
) -> list[PageText]:
    """Replace scanned pages with OCR text, or mark why they couldn't be read."""
    if not ocr:
        reason = "OCR disabled"
    elif shutil.which("ocrmypdf") is None:
        reason = "ocrmypdf not installed"
    else:
        with tempfile.TemporaryDirectory(prefix="dk-ocr-") as tmp:
            ocr_path = _run_ocr(path, Path(tmp))
            if ocr_path is not None:
                ocr_lines = _lines_from_pdf(ocr_path.read_bytes())
                for n in scanned:
                    lines = ocr_lines[n - 1]
                    readable = sum(len(ln.text) for ln in lines) >= min_chars
                    pages[n - 1] = (
                        PageText(n, tuple(lines), "ocr")
                        if readable
                        else replace(pages[n - 1], note="OCR produced too little text")
                    )
                return pages
        reason = "OCR failed"
    return [replace(p, note=reason) if p.status == "needs_ocr" else p for p in pages]

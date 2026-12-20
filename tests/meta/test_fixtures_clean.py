"""Governance: no CPR-like numbers or real-looking e-mails in tracked text files (rule A2.6).

Files that deliberately contain synthetic values must say so with the marker `synthetic-pii-ok`.
E-mails must use reserved domains (.invalid, .example, example.com/.org) unless marked.
"""

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCAN = ["src", "tests", "eval", "docs"]
TEXT_SUFFIXES = {".py", ".md", ".json", ".yaml", ".yml", ".toml", ".csv", ".txt"}
MARKER = "synthetic-pii-ok"
CPR = re.compile(r"\b(\d{2})(\d{2})\d{2}-?\d{4}\b")
# The domain may not start with a digit, so version tags like "ruleset@2026.1" aren't e-mails
EMAIL = re.compile(r"\b[\w.+-]+@((?!\d)[\w-]+(?:\.[\w-]+)*\.[A-Za-z]{2,})\b")
RESERVED = (".invalid", ".example", "example.com", "example.org", "anthropic.com")
# Public institutional addresses that may appear in docs (not personal data)
PUBLIC_EMAILS = {"emo-info@ens.dk", "sik@sik.dk"}


def _files() -> list[Path]:
    out = []
    for top in SCAN:
        base = ROOT / top
        if base.exists():
            out += [p for p in base.rglob("*") if p.is_file() and p.suffix in TEXT_SUFFIXES]
    return out


@pytest.mark.parametrize("path", _files(), ids=lambda p: str(p.relative_to(ROOT)))
def test_no_unmarked_personal_identifiers(path: Path) -> None:
    text = path.read_text(encoding="utf-8", errors="ignore")
    if MARKER in text:
        return
    cprs = [m.group(0) for m in CPR.finditer(text) if 1 <= int(m[1]) <= 31 and 1 <= int(m[2]) <= 12]
    emails = [
        m.group(0)
        for m in EMAIL.finditer(text)
        if not m.group(1).endswith(RESERVED) and m.group(0) not in PUBLIC_EMAILS
    ]
    assert not cprs, f"CPR-like values (add '{MARKER}' if synthetic): {cprs}"
    assert not emails, f"Non-reserved e-mails: {emails}"

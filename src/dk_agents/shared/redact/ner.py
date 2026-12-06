"""Optional local Danish NER for names (rule A2.2). Install with:  uv sync --extra ner

DaCy (spaCy-based, runs locally) is preferred; a plain spaCy Danish model is the fallback.
Neither is required: without NER, regex + role heuristics + the known-names list still run,
and the redaction diff warns that names may be missed, so a human checks before sending.

Model names are configurable (`ner_model` in config.toml). VERIFY the exact DaCy model name
for the installed DaCy version (e.g. via `dacy.models()`), since names change between releases.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass
class SpacyNameDetector:
    nlp: Any
    name: str

    def find_people(self, text: str) -> list[tuple[int, int]]:
        doc = self.nlp(text)
        return [(e.start_char, e.end_char) for e in doc.ents if e.label_ in ("PER", "PERSON")]


def load_detector(model: str = "medium") -> tuple[SpacyNameDetector | None, str]:
    """Return (detector or None, status message). Never raises: NER is optional, and any
    load failure (missing package, missing model, download error) falls back gracefully."""
    try:
        import dacy

        return SpacyNameDetector(dacy.load(model), f"dacy:{model}"), f"DaCy model '{model}' loaded"
    except Exception as dacy_error:  # noqa: BLE001
        try:
            import spacy

            return SpacyNameDetector(spacy.load("da_core_news_md"), "spacy:da_core_news_md"), (
                f"DaCy unavailable ({type(dacy_error).__name__}); using spaCy da_core_news_md"
            )
        except Exception:  # noqa: BLE001
            return None, (
                "No NER installed (uv sync --extra ner). Names are caught only by role "
                "heuristics and your known-names list: check the diff carefully."
            )

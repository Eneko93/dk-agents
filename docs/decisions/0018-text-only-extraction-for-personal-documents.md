# ADR-0018 — Personal documents reach a model only as redacted text, never as PDF or images

**Status** Accepted · **Date** 2026-12-05 · **Accepted by Eneko on** 2026-12-06

**Eneko's reason:** Privacy first, token cost second. Nothing personal goes to Claude; I'd rather do extra local work (OCR, redaction, diff sign-off) than lose privacy.

## Context
Claude can read PDFs natively and via vision. That path sends **page images**, so names, CPR numbers and addresses in the pixels reach the API even if our text redaction worked perfectly. Citations also only work on extractable text: Claude can't cite a scanned PDF with no text layer. Listing documents contain third parties' personal data (sellers, board members, agents).

## Decision
1. **Local extraction:** pymupdf per page with line coordinates; pages without a text layer go through `ocrmypdf -l dan` (Tesseract) locally. Low-confidence pages are marked "not extracted", never guessed.
2. Store per-line records `(doc_sha, page, line, text, bbox)` in the raw store.
3. **Redact locally:** regex (CPR, e-mail, phone, account numbers) + DaCy NER + an allowlist of public entities. Before the first API call per document, Eneko signs off a **redaction diff** (approval type `redaction_diff`).
4. Send **text only**, as a custom-content document with one block per line (`p{page}:l{line}`), through the gateway (`RedactedText` only).
5. Docling (local, MIT) only if regnskab/budget tables come out garbled: 2 h time-box.
6. Cloud OCR (Mistral OCR, Azure Document Intelligence) **only on public documents** (eval set, Microsoft demo).

## Alternatives
- *Native PDF to Claude*: best layout understanding; rejected for personal documents because it bypasses redaction.
- *Cloud OCR on real documents*: better table accuracy in benchmarks (English-heavy); rejected on privacy grounds.
- *Local LLM for redaction (Ollama)*: setup cost with no clear accuracy gain over NER + regex + human diff.

## Consequences
- ✅ Closes the biggest privacy hole; the redaction diff is a visible human-oversight step.
- ✅ Line blocks give precise, checkable citations for every extracted field.
- ⚠️ Layout-heavy tables may extract worse than with vision; mitigated by the Docling time-box and "not extracted" flags.
- ⚠️ DaCy adds a sizeable dependency (spaCy models); pin the version.

## Revisit if
Text extraction fails on more than ~20 % of pages in real listings, or a local vision model becomes practical for redacting images.

from dk_agents.shared.docs import reader
from dk_agents.shared.docs.reader import extract_document
from tests_support import make_pdf


def test_text_pages_get_line_block_ids(tmp_path) -> None:
    pdf = make_pdf(
        tmp_path / "salg.pdf",
        [
            [
                "Salgsopstilling (syntetisk)",
                "Kontantpris: 3.450.000 kr.",
                "Ejerudgift: 2.875 kr./md.",
            ]
        ],
    )
    doc = extract_document(pdf)
    [page] = doc.pages
    assert page.status == "text"
    assert [ln.block_id for ln in page.lines] == ["p1:l1", "p1:l2", "p1:l3"]
    assert page.lines[1].text == "Kontantpris: 3.450.000 kr."
    assert len(doc.doc_sha256) == 64


def test_blank_page_is_flagged_not_guessed(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(reader.shutil, "which", lambda _: None)  # no ocrmypdf available
    pdf = make_pdf(tmp_path / "scan.pdf", [["Side 1 med nok tekst til at tælle som tekst."], []])
    doc = extract_document(pdf)
    assert [p.status for p in doc.pages] == ["text", "needs_ocr"]
    assert doc.needs_ocr() == [2]
    assert "ocrmypdf not installed" in doc.pages[1].note


def test_same_bytes_same_sha(tmp_path) -> None:
    pdf = make_pdf(tmp_path / "a.pdf", [["Energimærke: C"]])
    assert extract_document(pdf).doc_sha256 == extract_document(pdf).doc_sha256


def test_ocr_disabled_is_reported(tmp_path) -> None:
    pdf = make_pdf(tmp_path / "scan.pdf", [[]])
    doc = extract_document(pdf, ocr=False)
    assert doc.pages[0].status == "needs_ocr"
    assert doc.pages[0].note == "OCR disabled"

from rag import ingestion


class FakePage:
    def __init__(self, text: str) -> None:
        self.text = text

    def extract_text(self) -> str:
        return self.text


class FakeReader:
    pages = [FakePage(" Roof age: 17 years.\n\n"), FakePage("   ")]


def test_pdf_ingestion_preserves_filename_and_page(monkeypatch) -> None:
    monkeypatch.setattr(ingestion, "PdfReader", lambda _: FakeReader())
    pages = ingestion.extract_pdf_pages("Home_Inspection.pdf", b"pdf")
    assert len(pages) == 1
    assert pages[0].metadata == {
        "source": "Home_Inspection.pdf",
        "page": 1,
        "document_type": "inspection_report",
    }
    assert pages[0].page_content == "Roof age: 17 years."


def test_empty_pdf_is_rejected() -> None:
    try:
        ingestion.extract_pdf_pages("empty.pdf", b"")
    except ingestion.PDFIngestionError as exc:
        assert "empty" in str(exc)
    else:
        raise AssertionError("Expected PDFIngestionError")

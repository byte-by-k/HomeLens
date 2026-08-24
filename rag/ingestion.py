"""PDF extraction and conservative text cleaning."""

from __future__ import annotations

import re
from io import BytesIO

from langchain_core.documents import Document
from pypdf import PdfReader


class PDFIngestionError(ValueError):
    """Raised when an uploaded PDF cannot be processed safely."""


def clean_page_text(text: str) -> str:
    """Remove empty/obvious formatting noise without rewriting document content."""
    text = text.replace("\x00", "").replace("\r\n", "\n").replace("\r", "\n")
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in text.splitlines()]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()


def infer_document_type(filename: str) -> str:
    lowered = filename.lower()
    categories = {
        "inspection": "inspection_report",
        "disclosure": "seller_disclosure",
        "hoa": "hoa_document",
        "tax": "tax_assessment",
        "listing": "property_listing",
        "school": "school_information",
    }
    return next(
        (document_type for keyword, document_type in categories.items() if keyword in lowered),
        "property_document",
    )


def extract_pdf_pages(filename: str, data: bytes) -> list[Document]:
    """Extract non-empty pages and retain filename and one-based page metadata."""
    if not data:
        raise PDFIngestionError(f"{filename} is empty.")
    try:
        reader = PdfReader(BytesIO(data))
    except Exception as exc:
        raise PDFIngestionError(f"Could not read {filename} as a PDF.") from exc

    documents: list[Document] = []
    for page_number, page in enumerate(reader.pages, start=1):
        try:
            text = clean_page_text(page.extract_text() or "")
        except Exception as exc:
            raise PDFIngestionError(
                f"Could not extract page {page_number} from {filename}."
            ) from exc
        if text:
            documents.append(
                Document(
                    page_content=text,
                    metadata={
                        "source": filename,
                        "page": page_number,
                        "document_type": infer_document_type(filename),
                    },
                )
            )
    if not documents:
        raise PDFIngestionError(
            f"No searchable text was found in {filename}. Scanned PDFs require OCR."
        )
    return documents

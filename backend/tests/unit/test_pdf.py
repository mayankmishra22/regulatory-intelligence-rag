import io

import pytest
from reportlab.pdfgen import canvas

from app.core.errors import DocumentError
from app.ingestion.pdf import extract_pdf


def make_pdf() -> bytes:
    buffer = io.BytesIO()
    document = canvas.Canvas(buffer)
    document.drawString(70, 740, "Regulatory circular: acknowledge within three working days.")
    document.showPage()
    document.save()
    return buffer.getvalue()


def test_extract_preserves_physical_page_number():
    pages = extract_pdf(make_pdf())
    assert len(pages) == 1
    assert pages[0].page_number == 1
    assert "three working days" in pages[0].content


def test_rejects_non_pdf():
    with pytest.raises(DocumentError, match="signature"):
        extract_pdf(b"not a PDF")


def test_rejects_oversized_page_count():
    with pytest.raises(DocumentError, match="between"):
        extract_pdf(make_pdf(), max_pages=0)

import io
import re
from dataclasses import dataclass

import pypdfium2 as pdfium

from app.core.errors import DocumentError


@dataclass(frozen=True)
class ExtractedPage:
    page_number: int
    content: str


def normalize_text(text: str) -> str:
    text = text.replace("\u00a0", " ").replace("\u200b", "")
    text = re.sub(r"(?<=\w)-\s*\n\s*(?=\w)", "", text)
    text = re.sub(r"[\t ]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def extract_pdf(payload: bytes, max_pages: int = 150) -> list[ExtractedPage]:
    if not payload.startswith(b"%PDF-"):
        raise DocumentError("File signature is not a PDF")
    try:
        pdf = pdfium.PdfDocument(io.BytesIO(payload))
        if len(pdf) == 0 or len(pdf) > max_pages:
            raise DocumentError(f"PDF must have between 1 and {max_pages} pages")
        pages = []
        for index in range(len(pdf)):
            page = pdf[index]
            textpage = page.get_textpage()
            text = normalize_text(textpage.get_text_range())
            pages.append(ExtractedPage(page_number=index + 1, content=text))
            textpage.close()
            page.close()
        pdf.close()
    except DocumentError:
        raise
    except Exception as exc:
        raise DocumentError("Unreadable, damaged or protected PDF") from exc
    if sum(len(page.content) for page in pages) < 40:
        raise DocumentError("No usable text; scanned PDFs require OCR (not supported yet)")
    return pages

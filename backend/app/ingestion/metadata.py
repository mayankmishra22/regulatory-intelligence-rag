"""Conservative, rule-based metadata extraction.

These are heuristics only: avoid inventing issuer/date when the document does not
unambiguously provide one. The original extracted page remains authoritative.
"""
import re
from dataclasses import dataclass
from datetime import date, datetime

from app.ingestion.pdf import ExtractedPage

REFERENCE = re.compile(r"\b[A-Z][A-Z0-9]{1,18}(?:/[A-Z0-9_.-]+){2,}\b")
ISSUERS = (
    "Securities and Exchange Board of India",
    "Reserve Bank of India",
    "Insurance Regulatory and Development Authority of India",
)
DATE = re.compile(r"\b(?:issued|dated|date)\s*:?\s*(\d{1,2}\s+[A-Za-z]+\s+\d{4})\b", re.I)


@dataclass(frozen=True)
class DocumentMetadata:
    title: str | None
    issuer: str | None
    reference_number: str | None
    publication_date: date | None


def extract_metadata(pages: list[ExtractedPage]) -> DocumentMetadata:
    if not pages:
        return DocumentMetadata(None, None, None, None)
    first = pages[0].content[:5000]
    lines = [line.strip() for line in first.splitlines() if line.strip()]
    title = next((line[:255] for line in lines[:5] if 6 < len(line) <= 255), None)
    issuer = next((name for name in ISSUERS if name.lower() in first.lower()), None)
    ref = REFERENCE.search(first)
    matched = DATE.search(first)
    published = None
    if matched:
        try:
            published = datetime.strptime(matched.group(1), "%d %B %Y").date()
        except ValueError:
            published = None
    return DocumentMetadata(title, issuer, ref.group(0) if ref else None, published)

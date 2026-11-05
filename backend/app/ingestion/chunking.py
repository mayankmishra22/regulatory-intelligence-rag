import re
from dataclasses import dataclass

from app.ingestion.pdf import ExtractedPage


@dataclass(frozen=True)
class TextChunk:
    page_number: int
    ordinal: int
    content: str
    heading: str | None


def _guess_heading(text: str) -> str | None:
    for line in text.splitlines():
        candidate = line.strip()
        if 5 <= len(candidate) <= 110 and (
            candidate.isupper() or re.match(r"^(?:\d+(?:\.\d+)*[.)]?|section)\s+", candidate, re.I)
        ):
            return candidate[:110]
    return None


def split_pages(
    pages: list[ExtractedPage], chunk_words: int = 450, overlap_words: int = 60
) -> list[TextChunk]:
    if chunk_words < 1 or overlap_words < 0 or overlap_words >= chunk_words:
        raise ValueError("chunking requires 0 <= overlap_words < chunk_words")
    chunks: list[TextChunk] = []
    ordinal = 0
    step = chunk_words - overlap_words
    for page in pages:
        words = page.content.split()
        heading = _guess_heading(page.content)
        for start in range(0, len(words), step):
            segment = words[start : start + chunk_words]
            if not segment:
                break
            chunks.append(TextChunk(page.page_number, ordinal, " ".join(segment), heading))
            ordinal += 1
            if start + chunk_words >= len(words):
                break
    return chunks

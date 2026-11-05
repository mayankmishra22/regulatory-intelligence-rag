import pytest

from app.ingestion.chunking import split_pages
from app.ingestion.pdf import ExtractedPage, normalize_text


def test_chunks_have_page_numbers_and_overlap():
    pages = [ExtractedPage(1, " ".join(f"w{i}" for i in range(100))),
             ExtractedPage(2, "short page data")]
    chunks = split_pages(pages, chunk_words=40, overlap_words=10)
    assert [c.page_number for c in chunks] == [1, 1, 1, 2]
    assert chunks[0].content.split()[-10:] == chunks[1].content.split()[:10]
    assert [c.ordinal for c in chunks] == [0, 1, 2, 3]


def test_invalid_overlap_rejected():
    with pytest.raises(ValueError):
        split_pages([], chunk_words=40, overlap_words=40)


def test_normalization_preserves_paragraphs_and_dehyphenates():
    assert normalize_text("a  b\ninter-\nnational\n\n\ntext") == "a b\ninternational\n\ntext"

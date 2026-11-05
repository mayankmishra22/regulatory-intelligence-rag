from datetime import date

from app.ingestion.metadata import extract_metadata
from app.ingestion.pdf import ExtractedPage


def test_extracts_only_seen_reference_date_and_known_issuer():
    page = ExtractedPage(1, "Reserve Bank of India\nCircular ABC/FIN/2025/03\nIssued: 10 January 2025")
    result = extract_metadata([page])
    assert result.issuer == "Reserve Bank of India"
    assert result.reference_number == "ABC/FIN/2025/03"
    assert result.publication_date == date(2025, 1, 10)


def test_unknown_metadata_remains_empty():
    result = extract_metadata([ExtractedPage(1, "tiny")])
    assert result.reference_number is None
    assert result.issuer is None
    assert result.publication_date is None


def test_empty_page_set_is_safe():
    assert extract_metadata([]).title is None

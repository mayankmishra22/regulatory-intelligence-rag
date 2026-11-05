from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "evaluation"))

from metrics import mean, precision_at_k, recall_at_k, reciprocal_rank  # noqa: E402


def test_metrics_with_two_relevant_documents():
    predictions = ["A", "C", "B", "D"]
    expected = {"A", "B"}
    assert precision_at_k(predictions, expected, 2) == 0.5
    assert recall_at_k(predictions, expected, 2) == 0.5
    assert reciprocal_rank(predictions, expected) == 1.0
    assert mean([1.0, 0.0]) == 0.5


def test_metrics_empty_expected():
    assert recall_at_k([], set(), 3) == 1.0
    assert reciprocal_rank(["A"], set()) == 0.0

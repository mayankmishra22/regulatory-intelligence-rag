"""Deterministic information-retrieval metrics (no LLM judge or paid service)."""
from collections.abc import Iterable


def precision_at_k(predictions: list[str], expected: set[str], k: int) -> float:
    if k <= 0:
        raise ValueError("k must be positive")
    return sum(item in expected for item in predictions[:k]) / k


def recall_at_k(predictions: list[str], expected: set[str], k: int) -> float:
    if k <= 0:
        raise ValueError("k must be positive")
    if not expected:
        return 1.0 if not predictions[:k] else 0.0
    return len(set(predictions[:k]) & expected) / len(expected)


def reciprocal_rank(predictions: list[str], expected: set[str]) -> float:
    return next((1.0 / (i + 1) for i, item in enumerate(predictions) if item in expected), 0.0)


def mean(values: Iterable[float]) -> float:
    values = list(values)
    return sum(values) / len(values) if values else 0.0

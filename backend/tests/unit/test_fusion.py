import uuid

from app.retrieval.fusion import Passage, reciprocal_rank_fusion


def passage(identifier: int) -> Passage:
    return Passage(uuid.UUID(int=identifier), uuid.UUID(int=9), "document", 1, "evidence")


def test_rrf_rewards_multi_list_evidence():
    a, b, c = passage(1), passage(2), passage(3)
    results = reciprocal_rank_fusion([[a, b], [c, a]])
    assert results[0].chunk_id == a.chunk_id
    assert len(results) == 3
    assert results[0].score > results[1].score


def test_rrf_deduplicates_repeated_item_within_list():
    a = passage(1)
    results = reciprocal_rank_fusion([[a, a]])
    assert len(results) == 1
    assert results[0].score == 1 / 61

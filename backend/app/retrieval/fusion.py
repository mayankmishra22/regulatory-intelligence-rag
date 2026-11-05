from dataclasses import dataclass
from uuid import UUID


@dataclass(frozen=True)
class Passage:
    chunk_id: UUID
    document_id: UUID
    document_title: str
    page_number: int
    content: str
    score: float = 0.0


def reciprocal_rank_fusion(
    ranked_lists: list[list[Passage]], k: int = 60
) -> list[Passage]:
    """Score only by rank; raw lexical and cosine scores are incomparable."""
    scores: dict[UUID, float] = {}
    passages: dict[UUID, Passage] = {}
    for ranked in ranked_lists:
        seen: set[UUID] = set()
        for position, passage in enumerate(ranked, start=1):
            if passage.chunk_id in seen:
                continue
            seen.add(passage.chunk_id)
            passages[passage.chunk_id] = passage
            scores[passage.chunk_id] = scores.get(passage.chunk_id, 0.0) + 1.0 / (k + position)
    return [
        Passage(
            passage.chunk_id, passage.document_id, passage.document_title,
            passage.page_number, passage.content, scores[chunk_id],
        )
        for chunk_id, passage in sorted(scores.items(), key=lambda p: (-p[1], str(p[0])))
        for passage in [passages[chunk_id]]
    ]

"""Hybrid search helpers. Step 1: Reciprocal Rank Fusion only."""

RRF_K = 60


def rrf_fuse(rankings, k: int = RRF_K, n: int | None = None) -> list[tuple[str, float]]:
    """Combine ranked lists of chunk ids with Reciprocal Rank Fusion.

    rankings: a list of ranked lists, best first. Each item is a chunk_id string,
              or a tuple whose first element is the chunk_id (extra values are ignored).
    Each list gives a chunk 1 / (k + rank) points (rank starts at 1). Points add up.
    A chunk id repeated inside one list is counted only once (its best position).
    Returns (chunk_id, rrf_score) pairs, best first. Ties are ordered by chunk_id.
    Returns up to n pairs (all of them if n is None).
    """
    scores: dict[str, float] = {}
    for ranking in rankings:
        seen = set()
        position = 0
        for item in ranking:
            cid = item[0] if isinstance(item, (tuple, list)) else item
            if cid in seen:
                continue
            seen.add(cid)
            position += 1
            scores[cid] = scores.get(cid, 0.0) + 1.0 / (k + position)
    ordered = sorted(scores.items(), key=lambda p: (-p[1], p[0]))
    return ordered if n is None else ordered[:n]

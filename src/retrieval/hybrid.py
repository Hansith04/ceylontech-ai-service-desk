"""Hybrid search: BM25 + dense search, combined with Reciprocal Rank Fusion."""
import json
from pathlib import Path

from src.retrieval.bm25 import BM25Index
from src.retrieval.build_index import (
    CHROMA_DIR_NAME,
    CHUNKS_COPY_NAME,
    DEFAULT_INDEX_DIR,
    INFO_NAME,
)
from src.retrieval.dense import dense_search

RRF_K = 60
CANDIDATES = 20  # how many results each search method gives to the fusion step

_cache: dict = {}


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


def _load_index(index_dir: Path) -> dict:
    """Load the saved chunks and build the BM25 index. Refuses a missing or unfinished index."""
    info_path = index_dir / INFO_NAME
    chunks_path = index_dir / CHUNKS_COPY_NAME
    if not info_path.is_file() or not chunks_path.is_file():
        raise RuntimeError(
            "Search index not found. Build it with: python -m src.retrieval.build_index"
        )
    info = json.loads(info_path.read_text(encoding="utf-8"))
    if info.get("status") != "complete":
        raise RuntimeError(
            "Search index is incomplete. Rebuild it with: python -m src.retrieval.build_index"
        )
    key = (str(index_dir.resolve()), info.get("input_sha256"), info.get("built_at_utc"))
    if key not in _cache:
        lines = chunks_path.read_text(encoding="utf-8").splitlines()
        chunks = [json.loads(line) for line in lines if line.strip()]
        _cache.clear()  # keep only the newest index in memory
        _cache[key] = {
            "by_id": {c["chunk_id"]: c for c in chunks},
            "bm25": BM25Index(chunks),
        }
    return _cache[key]


def search(query: str, k: int = 5, index_dir=DEFAULT_INDEX_DIR) -> list[dict]:
    """Return up to k ordered hits. Each hit has all chunk keys plus score and rank.

    score = RRF score (float). rank = 1-based position.
    A blank or invalid query (or an invalid k) returns [].
    A missing or unfinished index raises RuntimeError.
    """
    if not isinstance(query, str) or not query.strip():
        return []
    if isinstance(k, bool) or not isinstance(k, int) or k < 1:
        return []
    index_dir = Path(index_dir)
    loaded = _load_index(index_dir)

    keyword = loaded["bm25"].search(query, n=CANDIDATES)
    semantic = dense_search(query, index_dir / CHROMA_DIR_NAME, n=CANDIDATES)
    fused = rrf_fuse([keyword, semantic], k=RRF_K, n=k)

    hits = []
    for rank, (chunk_id, score) in enumerate(fused, start=1):
        chunk = loaded["by_id"].get(chunk_id)
        if chunk is None:
            raise RuntimeError(
                "Index files do not match each other. "
                "Rebuild with: python -m src.retrieval.build_index"
            )
        hit = dict(chunk)
        hit["score"] = float(score)
        hit["rank"] = rank
        hits.append(hit)
    return hits



def _to_hits(pairs, loaded, k, dense=False):
    """Turn (chunk_id, value) pairs into hits with all chunk keys plus score and rank."""
    hits = []
    for rank, (chunk_id, value) in enumerate(pairs[:k], start=1):
        chunk = loaded["by_id"].get(chunk_id)
        if chunk is None:
            raise RuntimeError(
                "Index files do not match each other. "
                "Rebuild with: python -m src.retrieval.build_index"
            )
        hit = dict(chunk)
        hit["score"] = float(-value if dense else value)  # dense: smaller distance = better
        hit["rank"] = rank
        hits.append(hit)
    return hits


def _valid_request(query, k) -> bool:
    if not isinstance(query, str) or not query.strip():
        return False
    return isinstance(k, int) and not isinstance(k, bool) and k >= 1


def keyword_search(query: str, k: int = 5, index_dir=DEFAULT_INDEX_DIR) -> list[dict]:
    """BM25 only. Same hit format as search(). score = raw BM25 score (not comparable with other methods)."""
    if not _valid_request(query, k):
        return []
    loaded = _load_index(Path(index_dir))
    return _to_hits(loaded["bm25"].search(query, n=k), loaded, k)


def dense_only_search(query: str, k: int = 5, index_dir=DEFAULT_INDEX_DIR) -> list[dict]:
    """Dense (meaning) search only. Same hit format as search(). score = negative distance, higher is better."""
    if not _valid_request(query, k):
        return []
    index_dir = Path(index_dir)
    loaded = _load_index(index_dir)
    pairs = dense_search(query, index_dir / CHROMA_DIR_NAME, n=k)
    return _to_hits(pairs, loaded, k, dense=True)
"""Tests for retrieval. Uses small inline chunks, not real documents."""
from src.retrieval.bm25 import BM25Index, tokenize


def _chunks():
    return [
        {"chunk_id": "T_001", "text": "The error AUTH_FAILED means the password was rejected."},
        {"chunk_id": "T_002", "text": "Check the outgoing server smtp.example.com on port 587."},
        {"chunk_id": "T_003", "text": "Restart the printer and clear the print queue."},
    ]


def test_tokenize_keeps_identifier_and_parts():
    tokens = tokenize("AUTH_FAILED on smtp.example.com")
    assert "auth_failed" in tokens
    assert "auth" in tokens
    assert "smtp.example.com" in tokens
    assert "smtp" in tokens


def test_tokenize_bad_input_returns_empty_list():
    assert tokenize("") == []
    assert tokenize(None) == []
    assert tokenize(123) == []


def test_bm25_exact_identifier_ranks_first():
    hits = BM25Index(_chunks()).search("AUTH_FAILED", n=3)
    assert hits[0][0] == "T_001"


def test_bm25_empty_or_unmatched_query_returns_empty_list():
    index = BM25Index(_chunks())
    assert index.search("") == []
    assert index.search("zzzunknown") == []


def test_bm25_ties_are_ordered_by_chunk_id():
    # "router" must appear in fewer than half of the chunks, otherwise BM25
    # gives it a score of zero or below and it is (correctly) dropped.
    chunks = [
        {"chunk_id": "B_002", "text": "restart the router"},
        {"chunk_id": "A_001", "text": "restart the router"},
        {"chunk_id": "C_003", "text": "clear the print queue"},
        {"chunk_id": "D_004", "text": "update the browser extensions"},
        {"chunk_id": "E_005", "text": "check the mailbox size"},
    ]
    hits = BM25Index(chunks).search("router", n=5)
    assert [h[0] for h in hits] == ["A_001", "B_002"]


def test_bm25_returns_at_most_n_results():
    hits = BM25Index(_chunks()).search("the", n=1)
    assert len(hits) <= 1


# ---- RRF fusion tests ----
from src.retrieval.hybrid import rrf_fuse


def test_rrf_chunk_in_both_lists_ranks_first():
    fused = rrf_fuse([["A", "B"], ["B", "C"]])
    assert [cid for cid, _ in fused] == ["B", "A", "C"]
    assert abs(fused[0][1] - (1 / 62 + 1 / 61)) < 1e-9


def test_rrf_duplicate_in_one_list_counts_once():
    fused = rrf_fuse([["A", "A", "A", "B"]])
    ids = [cid for cid, _ in fused]
    assert ids == ["A", "B"]
    assert abs(fused[0][1] - 1 / 61) < 1e-9
    assert abs(fused[1][1] - 1 / 62) < 1e-9


def test_rrf_ties_are_ordered_by_chunk_id():
    fused = rrf_fuse([["Z_1"], ["A_1"]])
    assert [cid for cid, _ in fused] == ["A_1", "Z_1"]


def test_rrf_accepts_pairs_and_limits_results():
    fused = rrf_fuse([[("A", 9.9), ("B", 5.0)], [("B", 0.1), ("C", 0.2)]], n=2)
    assert len(fused) == 2
    assert fused[0][0] == "B"


def test_rrf_empty_and_short_inputs():
    assert rrf_fuse([]) == []
    assert rrf_fuse([[], []]) == []
    assert [cid for cid, _ in rrf_fuse([["A"]], n=5)] == ["A"]

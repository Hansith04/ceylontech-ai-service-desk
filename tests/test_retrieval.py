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

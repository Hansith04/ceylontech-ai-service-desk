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



# ---- Index builder and search() tests (fake embedder, no model download) ----
import hashlib
import json
import zlib

import pytest

from src.retrieval import dense
from src.retrieval.build_index import build_index, load_chunks
from src.retrieval.hybrid import search

CHUNK_KEYS = [
    "chunk_id", "document_id", "title", "source_url", "service", "format",
    "section", "page", "text", "license_status", "source_sha256",
]


def _fake_embed(texts):
    """Test-only embedder: hashes words into 32 slots. Same text -> same vector."""
    vectors = []
    for text in texts:
        vec = [0.0] * 32
        for token in tokenize(text):
            vec[zlib.crc32(token.encode("utf-8")) % 32] += 1.0
        vec[0] += 0.001  # never an all-zero vector
        norm = sum(v * v for v in vec) ** 0.5
        vectors.append([v / norm for v in vec])
    return vectors


@pytest.fixture
def fake_embedder(monkeypatch):
    monkeypatch.setattr(dense, "_embed", _fake_embed)


def _make_chunk(chunk_id, text, page=None):
    return {
        "chunk_id": chunk_id,
        "document_id": "TESTDOC",
        "title": "TEST title",
        "source_url": "https://example.invalid/test",
        "service": "email",
        "format": "pdf",
        "section": None,
        "page": page,
        "text": text,
        "license_status": "sample",
        "source_sha256": "0" * 64,
    }


def _corpus():
    return [
        _make_chunk("C_001", "The error AUTH_FAILED means the password was rejected."),
        _make_chunk("C_002", "Check the outgoing server smtp.example.com on port 587."),
        _make_chunk("C_003", "Clear the print queue and restart the cups service."),
        _make_chunk("C_004", "When the VPN is connected check the routes and dns settings."),
        _make_chunk("C_005", "If firefox shows a blank page use troubleshoot mode."),
        _make_chunk("C_006", "A full mailbox stops the incoming imap server."),
    ]


def _write_chunks(path, chunks):
    path.write_text("\n".join(json.dumps(c) for c in chunks) + "\n", encoding="utf-8")


@pytest.fixture
def built_index(tmp_path, fake_embedder):
    chunks_file = tmp_path / "chunks.jsonl"
    _write_chunks(chunks_file, _corpus())
    index_dir = tmp_path / "index"
    build_index(chunks_file, index_dir)
    return index_dir


def test_build_index_writes_info_and_copy(tmp_path, fake_embedder):
    chunks_file = tmp_path / "chunks.jsonl"
    _write_chunks(chunks_file, _corpus())
    index_dir = tmp_path / "index"
    info = build_index(chunks_file, index_dir)
    saved = json.loads((index_dir / "index_info.json").read_text(encoding="utf-8"))
    assert saved["status"] == "complete"
    assert saved["chunk_count"] == 6
    assert saved["input_sha256"] == hashlib.sha256(chunks_file.read_bytes()).hexdigest()
    assert info["embedding_model"] == dense.MODEL_NAME
    assert (index_dir / "chunks.jsonl").is_file()
    assert (index_dir / "chroma").is_dir()


def test_load_chunks_rejects_missing_keys(tmp_path):
    bad = _make_chunk("C_001", "some text")
    del bad["text"]
    path = tmp_path / "chunks.jsonl"
    _write_chunks(path, [bad])
    with pytest.raises(ValueError, match="missing keys"):
        load_chunks(path)


def test_load_chunks_rejects_bad_page(tmp_path):
    path = tmp_path / "chunks.jsonl"
    _write_chunks(path, [_make_chunk("C_001", "some text", page=0)])
    with pytest.raises(ValueError, match="page"):
        load_chunks(path)


def test_build_index_refuses_to_delete_unknown_folder(tmp_path, fake_embedder):
    chunks_file = tmp_path / "chunks.jsonl"
    _write_chunks(chunks_file, _corpus())
    other = tmp_path / "other"
    other.mkdir()
    (other / "keep.txt").write_text("do not delete", encoding="utf-8")
    with pytest.raises(ValueError, match="not a search index"):
        build_index(chunks_file, other)
    assert (other / "keep.txt").is_file()


def test_rebuild_removes_stale_chunks(tmp_path, fake_embedder):
    chunks_file = tmp_path / "chunks.jsonl"
    index_dir = tmp_path / "index"
    _write_chunks(chunks_file, _corpus())
    build_index(chunks_file, index_dir)
    assert "C_003" in [h["chunk_id"] for h in search("print queue cups", 5, index_dir)]

    _write_chunks(chunks_file, _corpus()[:2])  # C_003 is removed from the data
    build_index(chunks_file, index_dir)
    ids = [h["chunk_id"] for h in search("print queue cups", 5, index_dir)]
    assert "C_003" not in ids


def test_search_hit_structure(built_index):
    hits = search("AUTH_FAILED", 5, built_index)
    assert 1 <= len(hits) <= 5
    assert hits[0]["chunk_id"] == "C_001"
    for hit in hits:
        assert set(CHUNK_KEYS) | {"score", "rank"} <= set(hit)
        assert isinstance(hit["score"], float)
    assert [h["rank"] for h in hits] == list(range(1, len(hits) + 1))
    ids = [h["chunk_id"] for h in hits]
    assert len(ids) == len(set(ids))
    scores = [h["score"] for h in hits]
    assert scores == sorted(scores, reverse=True)


def test_search_returns_fewer_than_k_when_index_is_small(tmp_path, fake_embedder):
    chunks_file = tmp_path / "chunks.jsonl"
    _write_chunks(chunks_file, _corpus()[:3])
    index_dir = tmp_path / "index"
    build_index(chunks_file, index_dir)
    hits = search("AUTH_FAILED", 5, index_dir)
    assert len(hits) == 3


def test_search_blank_or_invalid_input_returns_empty_list(tmp_path):
    missing = tmp_path / "no_index_needed"
    assert search("", 5, missing) == []
    assert search("   ", 5, missing) == []
    assert search(None, 5, missing) == []
    assert search("vpn", 0, missing) == []
    assert search("vpn", True, missing) == []


def test_search_missing_index_raises_clear_error(tmp_path):
    with pytest.raises(RuntimeError, match="not found"):
        search("vpn", 5, tmp_path / "no_such_index")


def test_search_incomplete_index_raises_clear_error(tmp_path):
    index_dir = tmp_path / "index"
    index_dir.mkdir()
    (index_dir / "index_info.json").write_text(json.dumps({"status": "building"}), encoding="utf-8")
    (index_dir / "chunks.jsonl").write_text("", encoding="utf-8")
    with pytest.raises(RuntimeError, match="incomplete"):
        search("vpn", 5, index_dir)

        

# ---- keyword-only and dense-only search tests ----
from src.retrieval.hybrid import dense_only_search, keyword_search


def test_keyword_search_structure(built_index):
    hits = keyword_search("AUTH_FAILED", 3, built_index)
    assert hits and hits[0]["chunk_id"] == "C_001"
    assert len(hits) <= 3
    for hit in hits:
        assert set(CHUNK_KEYS) | {"score", "rank"} <= set(hit)
    assert [h["rank"] for h in hits] == list(range(1, len(hits) + 1))


def test_dense_only_search_structure(built_index):
    hits = dense_only_search("print queue", 4, built_index)
    assert 1 <= len(hits) <= 4
    for hit in hits:
        assert set(CHUNK_KEYS) | {"score", "rank"} <= set(hit)
    scores = [h["score"] for h in hits]
    assert scores == sorted(scores, reverse=True)
    assert len({h["chunk_id"] for h in hits}) == len(hits)


def test_single_method_searches_handle_bad_input(tmp_path):
    missing = tmp_path / "no_index_needed"
    for func in (keyword_search, dense_only_search):
        assert func("", 5, missing) == []
        assert func(None, 5, missing) == []
        assert func("vpn", 0, missing) == []
        
def test_tokenize_handles_pdf_ligatures():
    assert "configured" in tokenize("conﬁgured")
    assert "first" in tokenize("ﬁrst")
    assert "offline" in tokenize("Ofﬂine")
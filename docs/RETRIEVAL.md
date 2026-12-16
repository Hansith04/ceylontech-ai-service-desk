# Hybrid Retrieval (BM25 + dense + RRF)

Owner: Chamupa. Code: `src/retrieval/`. Tests: `tests/test_retrieval.py`.

## What it does

`search(query, k=5)` in `src/retrieval/hybrid.py` finds the best chunks for a question:

1. BM25 keyword search returns its top 20 chunks.
2. Dense (meaning) search returns its top 20 chunks.
3. Reciprocal Rank Fusion (RRF) joins the two lists by chunk ID and keeps the top `k`.

Each hit has all 11 chunk keys plus `score` (RRF score, float) and `rank` (1-based).

## Settings

| Setting | Value |
|---|---|
| Embedding model | `sentence-transformers/all-MiniLM-L6-v2` (free, runs locally, no training) |
| Vector store | ChromaDB, persistent, local folder |
| Embeddings | 384 numbers per chunk, normalized; same model for chunks and queries |
| Keyword search | `rank-bm25` (BM25Okapi) |
| Tokenizer | Lowercase, keeps technical identifiers whole and also adds their parts (`smtp.example.com` gives `smtp.example.com`, `smtp`, `example`, `com`); PDF ligatures are normalized (NFKC) |
| Candidates per method | 20 |
| RRF constant | k = 60 |
| Ties | Ordered by `chunk_id`, so results are repeatable |
| Default result count | 5 |
| Tested with | Python 3.12.7; versions are pinned in `requirements.txt` |

## Build the index

Run from the repo root:

```
python -m src.retrieval.build_index
```

- Reads `data/processed/chunks.jsonl` and writes the index to `data/processed/index/`.
- Checks every chunk (all 11 keys, unique `chunk_id`, non-empty text, `page` is a positive integer or null) before it deletes anything.
- Deletes the old index on purpose, so removed chunks cannot come back. It only deletes a folder that already contains `index_info.json`.
- Saves a copy of the chunks inside the index folder, so BM25 and dense search use the same data.
- Records the input file SHA-256, the model, the chunk count and a status in `index_info.json`.

Options: `--chunks PATH` and `--index-dir PATH`.

## Use it

```python
from src.retrieval.hybrid import search
hits = search("cannot send email", k=5)
```

- A blank or invalid query, or `k < 1`, returns `[]`.
- A missing or unfinished index raises `RuntimeError` with a clear message. It never returns fake results.
- `keyword_search()` (BM25 only) and `dense_only_search()` (meaning only) return the same hit format, for comparison and baselines. Their scores are not comparable with each other, only the ranks.

## Known limits

- `search()` has no relevance cut-off. Dense search always returns its nearest chunks, so five hits does not mean five good hits.
- BM25 does not remove common words, so words like "to" and "in" can match.
- Keyword search needs matching words, and dense search can drift to unrelated chunks.
- The first run downloads the model (about 90 MB). With no internet, the download check retries for a while; after the model is cached, set `HF_HUB_OFFLINE=1` to skip it.
- So far it has been tested only on the labelled sample fixtures. No retrieval quality has been measured on real chunks.

## Tests

```
python -m pytest tests/test_retrieval.py
```

The tests use a fake embedder, so they run fast and need no model download. The real model was checked by hand.
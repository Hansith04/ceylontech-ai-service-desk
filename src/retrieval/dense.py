
"""Dense (semantic) search over chunks using ChromaDB and Sentence Transformers."""

from pathlib import Path

import chromadb

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
COLLECTION_NAME = "chunks"

_model = None


def get_model():
    """Load the embedding model once. The same model is used for chunks and queries."""
    global _model
    if _model is None:
        from sentence_transformers import SentenceTransformer

        _model = SentenceTransformer(MODEL_NAME)
    return _model


def release_clients() -> None:
    """Release ChromaDB cached connections so the index folder can be deleted."""
    import gc

    try:
        from chromadb.api.client import SharedSystemClient

        SharedSystemClient.clear_system_cache()
    except Exception:
        pass

    gc.collect()


def _embed(texts: list[str]) -> list[list[float]]:
    """Generate normalized embeddings for the supplied texts."""
    vectors = get_model().encode(texts, normalize_embeddings=True)
    return vectors.tolist()


def validate_chunks(chunks: list[dict]) -> None:
    """Raise ValueError if IDs are missing or duplicated, or text is empty."""
    seen = set()

    for chunk in chunks:
        cid = chunk.get("chunk_id")

        if not isinstance(cid, str) or not cid:
            raise ValueError("Every chunk needs a non-empty string chunk_id")

        if cid in seen:
            raise ValueError(f"Duplicate chunk_id: {cid}")

        seen.add(cid)

        text = chunk.get("text")

        if not isinstance(text, str) or not text.strip():
            raise ValueError(f"Chunk {cid} has empty text")


def build_dense_index(chunks: list[dict], index_dir) -> int:
    """Delete any old collection, embed all chunks, and store them."""
    validate_chunks(chunks)

    client = chromadb.PersistentClient(path=str(Path(index_dir)))

    existing = [
        c.name if hasattr(c, "name") else c
        for c in client.list_collections()
    ]

    if COLLECTION_NAME in existing:
        client.delete_collection(COLLECTION_NAME)

    collection = client.create_collection(COLLECTION_NAME)

    if not chunks:
        return 0

    collection.add(
        ids=[chunk["chunk_id"] for chunk in chunks],
        documents=[chunk["text"] for chunk in chunks],
        embeddings=_embed([chunk["text"] for chunk in chunks]),
        metadatas=[
            {
                "document_id": str(chunk.get("document_id", "")),
                "service": str(chunk.get("service", "")),
            }
            for chunk in chunks
        ],
    )

    return len(chunks)


def dense_search(
    query: str,
    index_dir,
    n: int = 20,
) -> list[tuple[str, float]]:
    """Return up to n (chunk_id, distance) pairs.

    Smaller distance means closer semantic similarity.
    Ties are ordered by chunk_id.
    Blank queries return [].
    Missing indexes raise RuntimeError.
    """
    if not isinstance(query, str) or not query.strip():
        return []

    client = chromadb.PersistentClient(path=str(Path(index_dir)))

    try:
        collection = client.get_collection(COLLECTION_NAME)
    except Exception as exc:
        raise RuntimeError(
            "Dense index not found. Build it with: "
            "python -m src.retrieval.build_index"
        ) from exc

    total = collection.count()

    if total == 0:
        return []

    result = collection.query(
        query_embeddings=_embed([query]),
        n_results=min(n, total),
    )

    pairs = list(zip(result["ids"][0], result["distances"][0]))
    pairs.sort(key=lambda pair: (pair[1], pair[0]))

    return [
        (chunk_id, float(distance))
        for chunk_id, distance in pairs
    ]

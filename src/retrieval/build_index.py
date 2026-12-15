"""Build the hybrid search index from a chunks JSONL file.

Run from the repo root:  python -m src.retrieval.build_index
"""
import argparse
import hashlib
import json
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

from src.retrieval.dense import MODEL_NAME, build_dense_index, release_clients, validate_chunks

DEFAULT_CHUNKS = Path("data/processed/chunks.jsonl")
DEFAULT_INDEX_DIR = Path("data/processed/index")
INFO_NAME = "index_info.json"
CHUNKS_COPY_NAME = "chunks.jsonl"
CHROMA_DIR_NAME = "chroma"
REQUIRED_KEYS = [
    "chunk_id", "document_id", "title", "source_url", "service", "format",
    "section", "page", "text", "license_status", "source_sha256",
]


def load_chunks(path) -> tuple[list[dict], str]:
    """Read a chunks JSONL file. Returns (chunks, sha256 of the file bytes)."""
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(
            f"Chunks file not found: {path}. Run the ingestion step first."
        )
    raw = path.read_bytes()
    sha = hashlib.sha256(raw).hexdigest()
    chunks = []
    for number, line in enumerate(raw.decode("utf-8-sig").split("\n"), start=1):
        if not line.strip():
            continue
        try:
            chunk = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ValueError(f"Line {number}: not valid JSON ({exc.msg})") from exc
        if not isinstance(chunk, dict):
            raise ValueError(f"Line {number}: expected a JSON object")
        missing = [k for k in REQUIRED_KEYS if k not in chunk]
        if missing:
            raise ValueError(f"Line {number}: missing keys {missing}")
        page = chunk["page"]
        if page is not None and (isinstance(page, bool) or not isinstance(page, int) or page < 1):
            raise ValueError(f"Line {number}: page must be a positive integer or null")
        chunks.append(chunk)
    return chunks, sha


def _clear_old_index(index_dir: Path) -> None:
    """Delete an old index on purpose. Refuses to delete any other folder."""
    if not index_dir.exists():
        return
    if not index_dir.is_dir():
        raise ValueError(f"{index_dir} is not a folder")
    if any(index_dir.iterdir()):
        if not (index_dir / INFO_NAME).is_file():
            raise ValueError(
                f"{index_dir} is not a search index folder, refusing to delete it"
            )
        release_clients()
        shutil.rmtree(index_dir)


def build_index(chunks_path=DEFAULT_CHUNKS, index_dir=DEFAULT_INDEX_DIR) -> dict:
    """Rebuild the whole index from a chunks file. Returns the info dict."""
    chunks, sha = load_chunks(chunks_path)
    if not chunks:
        raise ValueError("The chunks file has no chunks")
    validate_chunks(chunks)  # duplicate ids or empty text stop us before anything is deleted

    index_dir = Path(index_dir)
    _clear_old_index(index_dir)
    index_dir.mkdir(parents=True, exist_ok=True)

    info = {
        "status": "building",
        "input_path": str(chunks_path),
        "input_sha256": sha,
        "chunk_count": len(chunks),
        "embedding_model": MODEL_NAME,
        "vector_store": "chromadb",
        "built_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    info_path = index_dir / INFO_NAME
    info_path.write_text(json.dumps(info, indent=2), encoding="utf-8")

    with open(index_dir / CHUNKS_COPY_NAME, "w", encoding="utf-8", newline="\n") as f:
        for chunk in chunks:
            f.write(json.dumps(chunk, ensure_ascii=False) + "\n")

    build_dense_index(chunks, index_dir / CHROMA_DIR_NAME)

    info["status"] = "complete"
    info_path.write_text(json.dumps(info, indent=2), encoding="utf-8")
    return info


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Rebuild the hybrid search index.")
    parser.add_argument("--chunks", default=str(DEFAULT_CHUNKS))
    parser.add_argument("--index-dir", default=str(DEFAULT_INDEX_DIR))
    args = parser.parse_args(argv)
    try:
        info = build_index(args.chunks, args.index_dir)
    except (FileNotFoundError, ValueError) as exc:
        print(f"Index build failed: {exc}", file=sys.stderr)
        return 1
    print(f"Indexed {info['chunk_count']} chunks with {info['embedding_model']}")
    print(f"Input SHA-256: {info['input_sha256']}")
    print(f"Index folder: {args.index_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
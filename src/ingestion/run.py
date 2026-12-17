"""Run the whole ingestion pipeline with one command.

    python -m src.ingestion.run

Steps: registers -> approved manifest -> read each available file ->
extract -> clean -> chunk -> validate -> write outputs.

Outputs (all in data/processed/, which Git ignores):
    documents.jsonl    approved documents (contract manifest fields)
    chunks.jsonl       contract chunk records for retrieval
    ingest_report.csv  one row per register row: ingested / missing / skipped / failed
"""

import argparse
import csv
import hashlib
import json
import sys
import time
from pathlib import Path

from src.ingestion.chunk import CHUNK_OVERLAP, CHUNK_SIZE, make_chunks, validate_settings
from src.ingestion.clean import clean_text, remove_repeated_lines
from src.ingestion.extract import ExtractionError, extract
from src.ingestion.manifest import (MANIFEST_PATH, build_manifest, read_registers,
                                    write_jsonl)

OUT_DIR = Path("data/processed")
CHUNKS_PATH = OUT_DIR / "chunks.jsonl"
REPORT_PATH = OUT_DIR / "ingest_report.csv"
REPORT_COLUMNS = ["document_id", "register", "service", "format", "status", "reason",
                  "local_path", "license_status", "units", "chunks", "characters",
                  "source_sha256"]
CHUNK_KEYS = ["chunk_id", "document_id", "title", "source_url", "service", "format",
              "section", "page", "text", "license_status", "source_sha256"]


def validate_chunks(chunks: list[dict]) -> list[str]:
    """Return a list of problems; an empty list means the chunks follow the contract."""
    problems, ids = [], set()
    for c in chunks:
        cid = c.get("chunk_id")
        if list(c) != CHUNK_KEYS:
            problems.append(f"{cid}: keys do not match the contract")
        if cid in ids:
            problems.append(f"{cid}: duplicate chunk_id")
        ids.add(cid)
        if not str(c.get("text", "")).strip():
            problems.append(f"{cid}: empty text")
        if c.get("format") == "pdf":
            if not (isinstance(c.get("page"), int) and c["page"] >= 1):
                problems.append(f"{cid}: PDF chunk needs a positive page number")
        elif c.get("page") is not None:
            problems.append(f"{cid}: page must be null for non-PDF formats")
        if c.get("license_status") != "approved":
            problems.append(f"{cid}: license_status must be approved")
        if not c.get("source_url", "").startswith("http"):
            problems.append(f"{cid}: source_url is not a URL")
    return problems


def ingest_document(doc: dict, root: Path, size: int, overlap: int) -> tuple[list[dict], dict]:
    """Process one approved document. Returns (chunks, report row fields)."""
    path = root / doc["local_path"]
    if not path.is_file():
        return [], {"status": "missing", "reason": "file not on this machine (Git-excluded or not shared)"}
    raw = path.read_bytes()
    sha = hashlib.sha256(raw).hexdigest()
    try:
        units = extract(path, doc["format"])
    except ExtractionError as exc:
        return [], {"status": "failed", "reason": str(exc), "source_sha256": sha}
    if doc["format"] == "pdf":
        units = remove_repeated_lines(units)
    units = [{**u, "text": clean_text(u["text"])} for u in units]
    chunks = make_chunks(doc, units, sha, size, overlap)
    if not chunks:
        return [], {"status": "failed", "reason": "no text left after cleaning", "source_sha256": sha}
    return chunks, {"status": "ingested", "reason": "", "units": len(units),
                    "chunks": len(chunks), "characters": sum(len(c["text"]) for c in chunks),
                    "source_sha256": sha}


def write_report(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=REPORT_COLUMNS, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def run(root: Path = Path("."), size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP,
        services: set[str] | None = None) -> dict:
    validate_settings(size, overlap)  # fail fast, before any file is read or written
    started = time.perf_counter()
    rows = read_registers(root / "data/registers")
    documents, skipped = build_manifest(rows)
    write_jsonl(root / MANIFEST_PATH, documents)
    register_of = {r.get("document_id"): r["_register"] for r in rows}

    report = [{**s, "status": "skipped", "license_status": s["review_status"]} for s in skipped]
    all_chunks = []
    for doc in documents:
        base = {"document_id": doc["document_id"], "register": register_of.get(doc["document_id"], ""),
                "service": doc["service"], "format": doc["format"], "local_path": doc["local_path"],
                "license_status": doc["license_status"]}
        if services and doc["service"] not in services:
            report.append({**base, "status": "skipped", "reason": "service not selected for this run"})
            continue
        print(f"  {doc['document_id']:<14}", end=" ", flush=True)
        chunks, result = ingest_document(doc, root, size, overlap)
        print(result["status"], result.get("chunks", ""), result.get("reason", ""))
        all_chunks.extend(chunks)
        report.append({**base, **result})

    if not all_chunks:
        problems = ["no chunks were produced: no approved document was found and read "
                    "(check that files exist at their register local_path; see the report)"]
    else:
        problems = validate_chunks(all_chunks)
    if problems:
        print("\nINGESTION FAILED - chunks.jsonl was not written or updated:")
        for p in problems[:20]:
            print("  " + p)
        write_report(root / REPORT_PATH, report)
        return {"ok": False, "problems": problems}

    write_jsonl(root / CHUNKS_PATH, all_chunks)
    write_report(root / REPORT_PATH, report)
    counts = {}
    for r in report:
        counts[r["status"]] = counts.get(r["status"], 0) + 1
    return {"ok": True, "register_rows": len(rows), "approved": len(documents),
            "status_counts": counts, "chunks": len(all_chunks),
            "seconds": round(time.perf_counter() - started, 1)}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Build chunks.jsonl from approved source documents.")
    parser.add_argument("--chunk-size", type=int, default=CHUNK_SIZE)
    parser.add_argument("--overlap", type=int, default=CHUNK_OVERLAP)
    parser.add_argument("--services", help="comma-separated, e.g. email,browser (default: all)")
    args = parser.parse_args(argv)
    services = set(args.services.split(",")) if args.services else None

    try:
        validate_settings(args.chunk_size, args.overlap)
    except ValueError as exc:
        print(f"Invalid settings: {exc}")
        return 2

    print("Ingesting approved documents...")
    summary = run(size=args.chunk_size, overlap=args.overlap, services=services)
    if not summary["ok"]:
        return 1
    print(f"\nRegister rows:   {summary['register_rows']}")
    print(f"Approved:        {summary['approved']}")
    for status, n in sorted(summary["status_counts"].items()):
        print(f"  {status:<9} {n}")
    print(f"Chunks written:  {summary['chunks']} -> {CHUNKS_PATH}")
    print(f"Report:          {REPORT_PATH}")
    print(f"Time:            {summary['seconds']} s")
    return 0


if __name__ == "__main__":
    sys.exit(main())

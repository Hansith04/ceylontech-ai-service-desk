"""Tests for the ingestion pipeline (Rusandu)."""

import csv

from src.ingestion.manifest import (
    build_manifest,
    find_missing_files,
    read_registers,
    service_for,
)

COLUMNS = ["document_id", "title", "source_url", "publisher", "category", "product",
           "format", "product_version", "license", "license_url", "collected_date",
           "published_date", "local_path", "collected_by", "review_status"]


def make_row(**overrides):
    row = {c: "" for c in COLUMNS}
    row.update({
        "document_id": "EMAIL_001", "title": "Cannot send messages",
        "source_url": "https://example.invalid/doc", "format": "PDF",
        "license": "CC BY-SA 3.0 or later", "license_url": "https://example.invalid/licence",
        "collected_date": "2026-12-05", "local_path": "data/raw/x.pdf",
        "review_status": "approved", "_register": "test.csv",
    })
    row.update(overrides)
    return row


def test_service_mapping_handles_dash_and_underscore_ids():
    assert service_for("BROWSER-001") == "browser"
    assert service_for("EMAIL_001") == "email"
    assert service_for("WRT-003") == "office"
    assert service_for("NET_010") == "network"
    assert service_for("UNKNOWN-1") == "other"


def test_only_approved_rows_enter_manifest():
    rows = [make_row(document_id="EMAIL_001"),
            make_row(document_id="EMAIL_002", review_status="pending"),
            make_row(document_id="EMAIL_003", review_status="rejected")]
    documents, skipped = build_manifest(rows)
    assert [d["document_id"] for d in documents] == ["EMAIL_001"]
    assert {s["document_id"] for s in skipped} == {"EMAIL_002", "EMAIL_003"}


def test_manifest_fields_match_contract():
    documents, _ = build_manifest([make_row()])
    doc = documents[0]
    assert list(doc) == ["document_id", "title", "source_url", "service", "format",
                         "local_path", "license_status", "license_evidence", "date_collected"]
    assert doc["format"] == "pdf"
    assert doc["service"] == "email"
    assert doc["license_status"] == "approved"
    assert doc["license_evidence"] == "CC BY-SA 3.0 or later | https://example.invalid/licence"


def test_invalid_rows_are_skipped_with_reason():
    rows = [make_row(document_id="EMAIL_001"),
            make_row(document_id="EMAIL_001"),                      # duplicate
            make_row(document_id="EMAIL_002", local_path=""),       # no path
            make_row(document_id="EMAIL_003", format="DOCX")]       # unsupported
    documents, skipped = build_manifest(rows)
    assert len(documents) == 1
    reasons = {s["document_id"] + ":" + s["reason"] for s in skipped}
    assert any("duplicate" in r for r in reasons)
    assert any("local_path" in r for r in reasons)
    assert any("unsupported format" in r for r in reasons)


def test_unknown_prefix_and_missing_licence_are_skipped():
    rows = [make_row(document_id="ABC-001"),
            make_row(document_id="EMAIL_004", license_url="")]
    documents, skipped = build_manifest(rows)
    assert documents == []
    reasons = {s["document_id"]: s["reason"] for s in skipped}
    assert "unknown document ID prefix" in reasons["ABC-001"]
    assert "licence evidence" in reasons["EMAIL_004"]


def test_missing_files_are_reported(tmp_path):
    (tmp_path / "present.pdf").write_bytes(b"%PDF-1.4")
    documents, _ = build_manifest([make_row(document_id="EMAIL_001", local_path="present.pdf"),
                                   make_row(document_id="EMAIL_002", local_path="absent.pdf")])
    missing = find_missing_files(documents, root=tmp_path)
    assert [d["document_id"] for d in missing] == ["EMAIL_002"]


def test_read_registers_handles_excel_bom(tmp_path):
    path = tmp_path / "member.csv"
    with path.open("w", encoding="utf-8-sig", newline="") as f:   # BOM like Excel
        writer = csv.DictWriter(f, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerow({k: v for k, v in make_row().items() if k in COLUMNS})
    rows = read_registers(tmp_path)
    assert rows[0]["document_id"] == "EMAIL_001"
    assert rows[0]["_register"] == "member.csv"


# ---------- extract / clean / chunk / run ----------

import json  # noqa: E402

import pytest  # noqa: E402

from src.ingestion.chunk import make_chunks, split_text  # noqa: E402
from src.ingestion.clean import clean_text, remove_repeated_lines  # noqa: E402
from src.ingestion.extract import ExtractionError, extract  # noqa: E402
from src.ingestion.run import run, validate_chunks  # noqa: E402

DOC = {"document_id": "BROWSER-099", "title": "Test page", "source_url": "https://example.invalid/t",
       "service": "browser", "format": "html"}


def test_clean_keeps_technical_content():
    raw = "Run\u00a0 `ipconfig /flushdns`\r\nDo not\u200b delete C:\\Users\\x\n\n\n\nError 0x80070005 con\ufb01guration"
    out = clean_text(raw)
    assert "ipconfig /flushdns" in out
    assert "Do not delete C:\\Users\\x" in out
    assert "0x80070005" in out
    assert "configuration" in out          # ligature fixed
    assert "\n\n\n" not in out and "\r" not in out


def test_repeated_pdf_headers_and_page_numbers_removed():
    units = [{"section": None, "page": i, "text": f"Ubuntu Server docs\nReal content {i}\n{i}"}
             for i in range(1, 6)]
    out = remove_repeated_lines(units)
    assert all("Ubuntu Server docs" not in u["text"] for u in out)
    assert out[2]["text"] == "Real content 3"


def test_split_text_overlap_and_size():
    text = " ".join(f"word{i}" for i in range(600))   # about 4,000 characters
    pieces = split_text(text, size=1500, overlap=200)
    assert len(pieces) >= 3
    assert all(len(p) <= 1500 for p in pieces)
    tail = pieces[0][-100:].split()[-1]                # last word of chunk 1 ...
    assert tail in pieces[1][:300]                     # ... is repeated at the start of chunk 2
    assert all(not p.startswith("ord") for p in pieces)  # never starts mid-word


def test_chunk_ids_are_stable_unique_and_four_digits():
    units = [{"section": "Intro", "page": None, "text": "A" * 40 + " " + "b " * 1000}]
    first = make_chunks(DOC, units, "abc")
    second = make_chunks(DOC, units, "abc")
    assert [c["chunk_id"] for c in first] == [c["chunk_id"] for c in second]
    assert first[0]["chunk_id"] == "BROWSER-099_CH0001"
    assert len({c["chunk_id"] for c in first}) == len(first)
    assert validate_chunks(first) == []


def test_html_extraction_keeps_sections_and_drops_boilerplate(tmp_path):
    page = tmp_path / "p.html"
    page.write_text("<html><head><title>T</title><script>x=1</script></head><body>"
                    "<nav>Menu Home</nav><article><h2>Clear the cache</h2>"
                    "<p>Open Settings and do not close Firefox.</p><pre>about:cache\n  line2</pre>"
                    "</article><footer>Footer text</footer></body></html>", encoding="utf-8")
    units = extract(page, "html")
    assert units[0]["section"] == "Clear the cache"
    assert "do not close Firefox" in units[0]["text"]
    assert "about:cache\n  line2" in units[0]["text"]   # <pre> line breaks kept
    text = " ".join(u["text"] for u in units)
    assert "Menu" not in text and "Footer" not in text and "x=1" not in text


def test_invalid_inputs_raise_clear_errors(tmp_path):
    broken = tmp_path / "broken.pdf"
    broken.write_bytes(b"this is not a pdf")
    with pytest.raises(ExtractionError):
        extract(broken, "pdf")
    with pytest.raises(ExtractionError):
        extract(broken, "docx")
    with pytest.raises(ValueError):
        split_text("abc", size=100, overlap=100)


def test_run_end_to_end_reports_missing_and_writes_valid_chunks(tmp_path):
    (tmp_path / "data/registers").mkdir(parents=True)
    (tmp_path / "data/raw").mkdir(parents=True)
    (tmp_path / "data/raw/a.html").write_text(
        "<html><body><article><h2>Fix</h2><p>" + "Restart Firefox and try again. " * 80 +
        "</p></article></body></html>", encoding="utf-8")
    with (tmp_path / "data/registers/t.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS)
        w.writeheader()
        for doc_id, path in [("BROWSER-001", "data/raw/a.html"), ("BROWSER-002", "data/raw/gone.html")]:
            w.writerow({k: v for k, v in make_row(document_id=doc_id, format="HTML",
                                                  local_path=path).items() if k in COLUMNS})
    summary = run(root=tmp_path)
    assert summary["ok"] and summary["status_counts"] == {"ingested": 1, "missing": 1}
    chunks = [json.loads(line) for line in (tmp_path / "data/processed/chunks.jsonl").open()]
    assert chunks and validate_chunks(chunks) == []
    assert chunks[0]["section"] == "Fix" and chunks[0]["page"] is None
    report = list(csv.DictReader((tmp_path / "data/processed/ingest_report.csv").open()))
    assert {r["document_id"]: r["status"] for r in report} == {"BROWSER-001": "ingested",
                                                                 "BROWSER-002": "missing"}

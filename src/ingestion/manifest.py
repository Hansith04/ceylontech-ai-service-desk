"""Build the document manifest from the team's source registers.

Reads every data/registers/*.csv file, keeps only rows whose review_status
is "approved", converts them to the manifest fields in the Checkpoint 1
contract, and reports which approved files are missing on this machine.

Run from the repository root:
    python -m src.ingestion.manifest
"""

import csv
import json
import re
from pathlib import Path

REGISTER_DIR = Path("data/registers")
MANIFEST_PATH = Path("data/processed/documents.jsonl")

# Register ID prefix -> contract service name.
SERVICE_BY_PREFIX = {
    "VPN": "vpn",
    "EMAIL": "email",
    "BROWSER": "browser",
    "PRINTER": "printer",
    "OFFICE": "office",
    "WRT": "office",  # LibreOffice Writer
    "NET": "network",
}
SUPPORTED_FORMATS = {"pdf", "html", "rst", "txt"}
REQUIRED_COLUMNS = ["document_id", "title", "source_url", "format", "local_path"]


def service_for(document_id: str) -> str:
    """Map an ID such as 'BROWSER-001' or 'EMAIL_001' to its service."""
    prefix = re.split(r"[-_]", document_id.strip(), maxsplit=1)[0].upper()
    return SERVICE_BY_PREFIX.get(prefix, "other")


def read_registers(register_dir: Path = REGISTER_DIR) -> list[dict]:
    """Read all register CSV files; remember which file each row came from."""
    rows = []
    for path in sorted(register_dir.glob("*.csv")):
        # utf-8-sig also handles files saved by Excel with a BOM.
        with path.open(encoding="utf-8-sig", newline="") as f:
            for row in csv.DictReader(f):
                row = {k.strip(): (v or "").strip() for k, v in row.items() if k}
                row["_register"] = path.name
                rows.append(row)
    return rows


def to_document(row: dict) -> dict:
    """Convert one register row to the contract's 9 manifest fields."""
    evidence = " | ".join(p for p in (row.get("license", ""), row.get("license_url", "")) if p)
    return {
        "document_id": row["document_id"],
        "title": row["title"],
        "source_url": row["source_url"],
        "service": service_for(row["document_id"]),
        "format": row["format"].lower(),
        "local_path": row["local_path"],
        "license_status": row.get("review_status", "").lower(),
        "license_evidence": evidence,
        "date_collected": row.get("collected_date", ""),
    }


def build_manifest(rows: list[dict]) -> tuple[list[dict], list[dict]]:
    """Return (approved documents, skipped rows with a reason)."""
    documents, skipped, seen = [], [], set()
    for row in rows:
        doc_id = row.get("document_id", "")
        status = row.get("review_status", "").lower()

        def skip(reason: str) -> None:
            skipped.append({"document_id": doc_id, "register": row["_register"],
                            "review_status": status, "reason": reason})

        missing_cols = [c for c in REQUIRED_COLUMNS if not row.get(c)]
        if status != "approved":
            skip(f"review_status is '{status or 'blank'}', not approved")
        elif missing_cols:
            skip("missing register value(s): " + ", ".join(missing_cols))
        elif service_for(doc_id) == "other":
            skip("unknown document ID prefix; needs review before ingestion")
        elif not row.get("license") or not row.get("license_url"):
            skip("missing licence evidence (license or license_url)")
        elif row["format"].lower() not in SUPPORTED_FORMATS:
            skip(f"unsupported format '{row['format']}'")
        elif doc_id in seen:
            skip("duplicate document_id")
        else:
            seen.add(doc_id)
            documents.append(to_document(row))
    return documents, skipped


def find_missing_files(documents: list[dict], root: Path = Path(".")) -> list[dict]:
    """Approved documents whose local file is not on this machine."""
    return [d for d in documents if not (root / d["local_path"]).is_file()]


def write_jsonl(path: Path, records: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as f:
        for record in records:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")


def main() -> None:
    rows = read_registers()
    documents, skipped = build_manifest(rows)
    missing = find_missing_files(documents)
    write_jsonl(MANIFEST_PATH, documents)

    print(f"Register rows read:      {len(rows)}")
    print(f"Approved documents:      {len(documents)}  -> {MANIFEST_PATH}")
    print(f"Skipped (not approved):  {len(skipped)}")
    print(f"Approved but file missing on this machine: {len(missing)}")
    print(f"Approved and file present: {len(documents) - len(missing)}")
    by_service: dict[str, list[int]] = {}
    for d in documents:
        present = d not in missing
        counts = by_service.setdefault(d["service"], [0, 0])
        counts[0] += 1
        counts[1] += present
    print("\nservice   approved  present")
    for service, (approved, present) in sorted(by_service.items()):
        print(f"{service:<9} {approved:>8}  {present:>7}")
    if skipped:
        print("\nSkipped rows:")
        for s in skipped:
            print(f"  {s['document_id']:<14} {s['register']:<15} {s['reason']}")


if __name__ == "__main__":
    main()

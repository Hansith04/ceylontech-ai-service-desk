"""Merge the per-author evaluation contributions into one consolidated CSV.

Run from the repository root:
    python -m evaluation.merge_cases
"""
from __future__ import annotations

import csv
from pathlib import Path

CONTRIBUTIONS_DIR = Path("evaluation/contributions")
OUTPUT_PATH = Path("evaluation/test_cases.csv")

# The Checkpoint 1 evaluation contract header, in order.
HEADER = [
    "qid",
    "type",
    "question",
    "history_json",
    "expected_answer",
    "expected_document_ids",
    "expected_source_urls",
    "expected_action",
    "author",
    "notes",
]

# Cases are written out in contract order, not in file-name order.
TYPE_ORDER = {"normal": 0, "multi_hop": 1, "unanswerable": 2, "tool": 3, "follow_up": 4}


def read_contribution(path: Path) -> list[dict[str, str]]:
    """Read one contribution file and refuse it if its header is not the contract header."""
    # utf-8-sig tolerates a byte order mark if an editor added one.
    with path.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames != HEADER:
            raise SystemExit(
                f"{path}: header does not match the contract header.\n"
                f"  expected: {HEADER}\n"
                f"  found:    {reader.fieldnames}"
            )
        return list(reader)


def main() -> None:
    rows: list[dict[str, str]] = []
    for path in sorted(CONTRIBUTIONS_DIR.glob("*.csv")):
        part = read_contribution(path)
        print(f"{path.name}: {len(part)} cases")
        rows.extend(part)

    # Stop on a duplicate id instead of silently losing one of the two cases.
    seen: set[str] = set()
    for row in rows:
        qid = row["qid"]
        if qid in seen:
            raise SystemExit(f"duplicate qid: {qid}")
        seen.add(qid)

    rows.sort(key=lambda row: (TYPE_ORDER.get(row["type"], 99), row["qid"]))

    with OUTPUT_PATH.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=HEADER)
        writer.writeheader()
        writer.writerows(rows)

    print(f"wrote {len(rows)} cases to {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
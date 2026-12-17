"""Validate the consolidated Checkpoint 1 evaluation dataset.

Run from the repository root:
    python -m evaluation.validate_cases

Exits with status 1 if any error is found, so it can be used in a check.
"""
from __future__ import annotations

import csv
import json
import re
import sys
from collections import Counter
from pathlib import Path

CASES_PATH = Path("evaluation/test_cases.csv")
REGISTERS_DIR = Path("data/registers")

# The approved Checkpoint 1 evaluation contract header, in order.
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

# The refusal wording fixed by the answer contract.
REFUSAL = "I could not find enough information in the available documents."

# R7 requires exactly these counts.
EXPECTED_COUNTS = {
    "normal": 10,
    "multi_hop": 5,
    "unanswerable": 5,
    "tool": 5,
    "follow_up": 5,
}

# Each type owns its own id range, so a mistyped id cannot hide in another block.
QID_PATTERNS = {
    "normal": re.compile(r"^N(0[1-9]|10)$"),
    "multi_hop": re.compile(r"^M0[1-5]$"),
    "unanswerable": re.compile(r"^U0[1-5]$"),
    "tool": re.compile(r"^T0[1-5]$"),
    "follow_up": re.compile(r"^F0[1-5]$"),
}

DOCUMENT_ID_PATTERN = re.compile(r"^[A-Z]+[-_]\d+$")

# Contributions written before the contract settled leave this blank instead of "none".
NO_ACTION = {"", "none"}

LIST_SEPARATOR = "|"


def load_cases(path: Path = CASES_PATH) -> list[dict[str, str]]:
    """Read the dataset, refusing a file whose header is not the contract header."""
    with path.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames != HEADER:
            raise SystemExit(
                f"{path}: header does not match the contract header.\n"
                f"  expected: {HEADER}\n"
                f"  found:    {reader.fieldnames}"
            )
        return list(reader)


def load_register_status(directory: Path = REGISTERS_DIR) -> dict[str, dict[str, str]]:
    """Map every document id in the registers to its review status and source url."""
    register: dict[str, dict[str, str]] = {}
    for path in sorted(directory.glob("*.csv")):
        with path.open(newline="", encoding="utf-8-sig") as handle:
            for row in csv.DictReader(handle):
                document_id = (row.get("document_id") or "").strip()
                if document_id:
                    register[document_id] = {
                        "review_status": (row.get("review_status") or "").strip(),
                        "source_url": (row.get("source_url") or "").strip(),
                    }
    return register


def split_list(value: str) -> list[str]:
    """Split a pipe separated field, dropping empty pieces."""
    return [piece.strip() for piece in value.split(LIST_SEPARATOR) if piece.strip()]


def normalise_url(url: str) -> str:
    """Compare urls without being thrown by a trailing slash or letter case."""
    return url.strip().rstrip("/").lower()


def check_history(row, where, errors):
    """Check that history_json parses and that a follow-up carries prior dialogue."""
    try:
        history = json.loads(row["history_json"] or "[]")
    except json.JSONDecodeError as exc:
        errors.append(f"{where}: history_json is not valid JSON ({exc.msg})")
        return

    if not isinstance(history, list):
        errors.append(f"{where}: history_json is not a JSON array")
        return

    for index, turn in enumerate(history, start=1):
        if not isinstance(turn, dict):
            errors.append(f"{where}: history turn {index} is not an object")
            continue
        if turn.get("role") not in {"user", "assistant"}:
            errors.append(f"{where}: history turn {index} has an invalid role")
        if not str(turn.get("content", "")).strip():
            errors.append(f"{where}: history turn {index} has empty content")

    if row["type"].strip() == "follow_up" and not history:
        errors.append(f"{where}: a follow-up case must carry prior dialogue")


def check_evidence(row, where, register, errors, warnings):
    """Check expected documents and urls against the source registers."""
    case_type = row["type"].strip()
    document_ids = split_list(row["expected_document_ids"])
    source_urls = split_list(row["expected_source_urls"])

    if case_type == "unanswerable":
        if row["expected_answer"].strip() != REFUSAL:
            errors.append(f"{where}: expected_answer must be the exact refusal wording")
        if document_ids or source_urls:
            errors.append(f"{where}: an unanswerable case must have no expected sources")
    elif case_type in {"normal", "multi_hop", "follow_up"}:
        if not document_ids:
            errors.append(f"{where}: expected_document_ids is empty")
        if not source_urls:
            errors.append(f"{where}: expected_source_urls is empty")
        if document_ids and source_urls and len(document_ids) != len(source_urls):
            warnings.append(
                f"{where}: {len(document_ids)} document ids "
                f"but {len(source_urls)} source urls"
            )

    if case_type == "multi_hop" and len(document_ids) < 2:
        errors.append(f"{where}: a multi-hop case needs at least two expected documents")

    for document_id in document_ids:
        if not DOCUMENT_ID_PATTERN.match(document_id):
            errors.append(f"{where}: malformed document id {document_id}")
        elif document_id not in register:
            errors.append(f"{where}: {document_id} is in no source register")
        elif register[document_id]["review_status"] != "approved":
            errors.append(
                f"{where}: {document_id} has review status "
                f"'{register[document_id]['review_status']}', "
                f"so it cannot be expected evidence"
            )

    for url in source_urls:
        if not url.startswith("https://"):
            errors.append(f"{where}: source url is not an https link: {url}")

    # A correct id beside the wrong url still sends the reader to the wrong page,
    # so check the pair rather than the id alone.
    if len(document_ids) == len(source_urls):
        for document_id, url in zip(document_ids, source_urls):
            entry = register.get(document_id)
            if entry is None:
                continue
            if normalise_url(entry["source_url"]) != normalise_url(url):
                errors.append(
                    f"{where}: {document_id} is registered as "
                    f"{entry['source_url']} but the case cites {url}"
                )


def validate(rows, register):
    """Return (errors, warnings). Errors mean the dataset is not fit to evaluate with."""
    errors = []
    warnings = []

    counts = Counter(row["type"] for row in rows)
    for case_type, expected in EXPECTED_COUNTS.items():
        if counts[case_type] != expected:
            errors.append(
                f"type {case_type}: expected {expected} cases, found {counts[case_type]}"
            )
    for case_type in counts:
        if case_type not in EXPECTED_COUNTS:
            errors.append(f"unknown type: {case_type}")

    seen = set()
    for row in rows:
        qid = row["qid"].strip()
        case_type = row["type"].strip()
        where = qid or "(blank qid)"

        if not qid:
            errors.append("a row has a blank qid")
        elif qid in seen:
            errors.append(f"{where}: duplicate qid")
        seen.add(qid)

        pattern = QID_PATTERNS.get(case_type)
        if pattern and not pattern.match(qid):
            errors.append(f"{where}: id does not match the range for type {case_type}")

        for field in ("question", "expected_answer", "author"):
            if not row[field].strip():
                errors.append(f"{where}: {field} is blank")

        check_history(row, where, errors)
        check_evidence(row, where, register, errors, warnings)

        action = row["expected_action"].strip()
        if case_type == "tool":
            if action.lower() in NO_ACTION:
                errors.append(f"{where}: a tool case must state its expected action")
            if "not run" not in row["notes"].lower():
                warnings.append(f"{where}: tool case is not marked as planned/not run")
        elif action.lower() not in NO_ACTION:
            errors.append(
                f"{where}: only tool cases may set expected_action (found '{action}')"
            )

    return errors, warnings


def main() -> None:
    rows = load_cases()
    register = load_register_status()
    errors, warnings = validate(rows, register)

    print(f"{CASES_PATH}: {len(rows)} cases, {len(register)} documents in the registers")
    for warning in warnings:
        print(f"WARNING {warning}")
    for error in errors:
        print(f"ERROR   {error}")

    if errors:
        print()
        print(f"FAILED with {len(errors)} error(s) and {len(warnings)} warning(s)")
        sys.exit(1)

    print()
    print(f"OK with {len(warnings)} warning(s)")


if __name__ == "__main__":
    main()
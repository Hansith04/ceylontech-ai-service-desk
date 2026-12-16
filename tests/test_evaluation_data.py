"""Schema tests for the Checkpoint 1 evaluation dataset.

Run from the repository root:
    python -m pytest tests/test_evaluation_data.py
"""
from __future__ import annotations

import copy
import json

import pytest

from evaluation.validate_cases import (
    EXPECTED_COUNTS,
    REFUSAL,
    load_cases,
    load_register_status,
    validate,
)


@pytest.fixture(scope="module")
def rows():
    return load_cases()


@pytest.fixture(scope="module")
def register():
    return load_register_status()


def test_dataset_has_no_validation_errors(rows, register):
    errors, _ = validate(rows, register)
    assert errors == []


def test_type_counts_match_the_requirement(rows):
    for case_type, expected in EXPECTED_COUNTS.items():
        found = [row for row in rows if row["type"] == case_type]
        assert len(found) == expected


def test_qids_are_unique(rows):
    qids = [row["qid"] for row in rows]
    assert len(qids) == len(set(qids))


def test_follow_up_cases_carry_prior_dialogue(rows):
    for row in rows:
        if row["type"] == "follow_up":
            assert json.loads(row["history_json"])


def test_unanswerable_cases_refuse_without_sources(rows):
    for row in rows:
        if row["type"] == "unanswerable":
            assert row["expected_answer"] == REFUSAL
            assert row["expected_document_ids"] == ""
            assert row["expected_source_urls"] == ""


def test_validator_rejects_broken_history(rows, register):
    broken = copy.deepcopy(rows)
    broken[0]["history_json"] = "[{'role': 'user'}"
    errors, _ = validate(broken, register)
    assert any("history_json" in error for error in errors)


def test_validator_rejects_unknown_document_id(rows, register):
    broken = copy.deepcopy(rows)
    for row in broken:
        if row["type"] == "normal":
            row["expected_document_ids"] = "ZZZ-999"
            break
    errors, _ = validate(broken, register)
    assert any("ZZZ-999" in error for error in errors)

def test_validator_rejects_mismatched_source_url(rows, register):
    broken = copy.deepcopy(rows)
    for row in broken:
        if row["type"] == "normal" and "|" not in row["expected_document_ids"]:
            row["expected_source_urls"] = "https://example.org/not-the-registered-page"
            break
    errors, _ = validate(broken, register)
    assert any("but the case cites" in error for error in errors)
# Evaluation dataset — Checkpoint 1

Owner: Aroshi (`feature/evaluation`). Reviewers: Hansith (dataset), Chamupa (expected sources).

## What is here

| Path | What it is |
| --- | --- |
| `contributions/` | One CSV per author. These are the sources of truth. |
| `test_cases.csv` | The consolidated 30-case dataset. Generated — do not edit by hand. |
| `merge_cases.py` | Merges every file in `contributions/` into `test_cases.csv`. |
| `validate_cases.py` | Checks the consolidated dataset against the contract. |
| `results/` | Manual review output (Checkpoint 1 step 5). |

## Schema

Header, exactly as in the Checkpoint 1 contract:

```
qid,type,question,history_json,expected_answer,expected_document_ids,expected_source_urls,expected_action,author,notes
```

- Types and id ranges: `normal` N01–N10, `multi_hop` M01–M05, `unanswerable` U01–U05,
  `tool` T01–T05, `follow_up` F01–F05.
- `history_json` is a JSON array; `[]` for a standalone question. Follow-up cases must
  carry prior dialogue.
- Lists in `expected_document_ids` and `expected_source_urls` are separated by `|`.
- Unanswerable cases carry the exact refusal wording and no expected sources.
- Only tool cases set `expected_action`.

An earlier `test_cases.csv` used a different header (`test_id`, `test_type`, no
`history_json`, no `expected_source_urls`). It was migrated to the contract header on
16 Dec 2026, because follow-up cases cannot be stored without `history_json`.

## Contributions

| File | Cases | Author |
| --- | --- | --- |
| `aroshi_core.csv` | 15 (N06–N10, U01–U05, F01–F05) | Aroshi |
| `chamupa_normal_email.csv` | 5 (N01–N05) | Chamupa |
| `chamupa_multi_hop.csv` | 5 (M01–M05) | Chamupa |
| `thakshini_tool.csv` | 5 (T01–T05) | Hansith |

`thakshini_tool.csv` keeps its original file name, but Hansith wrote the cases after
taking the ticket-management work over from Thakshini. Taken from
`origin/feature/ticket-management` on 16 Dec 2026.

## How to run

From the repository root:

```
python -m evaluation.merge_cases
python -m evaluation.validate_cases
python -m pytest tests/test_evaluation_data.py
```

`merge_cases` stops on a duplicate id or a header that is not the contract header.
`validate_cases` exits with status 1 if it finds an error, and also cross-checks every
`expected_document_ids` value against `data/registers/*.csv`: a document that is in no
register, or whose `review_status` is not `approved`, is an error, because such a
document never reaches the corpus and the case could never pass.

## Limitations as of 16 Dec 2026

- The 5 tool cases are marked `planned/not run`: the agent and ticket tools are not
  integrated yet, so no tool case has been executed.
- No retrieval or answer metrics have been measured. Recall@5, MRR, LLM-judged
  correctness and faithfulness, tool success and latency are Checkpoint 2 work.
- Expected document ids are document-level labels, not chunk-level ground truth.
  Recall@5 and MRR will need a mapping from documents to chunk ids.
- The manual review of real answers is not recorded yet; see `results/`.
- The manual review of real answers is not recorded yet; see `results/`.

## Corpus check (16 Dec 2026)

All 20 distinct `expected_document_ids` used by the 30 cases produce chunks in the
generated corpus. Checked by running `python -m src.ingestion.run` locally and
comparing the document ids in `data/processed/chunks.jsonl` against the dataset:
48 documents ingested, 632 chunks written, nothing the cases expect was missing.

81 documents in the registers were skipped because their files are not on this
machine. None of them is cited by a test case.

This check is not part of `validate_cases.py`, because `data/processed/` is a
generated artifact that is not committed, and a partial local corpus would make the
validator fail for the wrong reason on someone else's machine.
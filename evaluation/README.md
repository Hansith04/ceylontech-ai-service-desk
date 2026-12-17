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

## Corpus check (17 Dec 2026)

All 20 distinct `expected_document_ids` used by the 30 cases produce chunks in the
full corpus. Checked by running `python -m src.ingestion.run` against the complete
document collection and comparing the document ids in `data/processed/chunks.jsonl`
against the dataset: 129 of 129 approved documents ingested, 2,718 chunks written,
nothing the cases expect was missing.

This check is not part of `validate_cases.py`, because `data/processed/` is a
generated artifact that is not committed, and a partial local corpus would make the
validator fail for the wrong reason on someone else's machine.

## Manual QA (17 Dec 2026)

Ten cases were put through the running application at commit `cbc3967b`:
N01, N03, N06, N08, N10, M01, U01, U03, F02, F05 — five normal, one multi-hop,
two unanswerable and two follow-up. No tool cases, because the agent is not
integrated; T01–T05 remain `planned/not run`.

**Result: 7 of 10 passed both correctness and faithfulness. Three failed.**

How it was run: I could not run the stack locally, because Windows Application
Control blocks the grpc DLL that chromadb loads. Chamupa entered each question into
his local Streamlit instance at my direction and relayed the complete answers,
citations and response times. I judged correctness and faithfulness, and verified
the disputed claims against `data/processed/chunks.jsonl` myself.

Response times for the eight cases that returned an answer ranged from 1744 ms to
3077 ms. These are single observations from one machine, not a latency measurement;
median and p95 are Checkpoint 2 work.

### The three failures

**N08 — the answer contradicts its own cited source.** Asked how to replace text
throughout a document, the system gave four correct steps and then told the user to
tick "Current selection only" before Replace All. Chunk `WRT-005_CH0004` says the
opposite: "Unlike searching text, replacing text cannot be restricted to the current
selection only." The option does not exist for replacement.

**F02 — follow-up questions return HTTP 503.** Turn 1 answered correctly. Turn 2,
"How often does it save?", returned `HTTP 503: Answer contains no citations`. Two
defects: the backend contract reserves 503 for an unavailable index or provider, and
neither was unavailable; and an answer with no evidence should return the refusal
with empty sources, as U01 and U03 do, rather than an error. The underlying cause is
that the follow-up carries no searchable content on its own, so R4's requirement that
follow-ups be rewritten from the chat history is not being met.

**F05 — cross-document contamination.** Asked where a LibreOffice crash report goes,
the system answered with Firefox's crash report folders and cited BROWSER-003,
Mozilla Crash Reporter. The citation is real, so the answer reads as grounded, but
the document is about a different product and the claim is wrong for LibreOffice.
WRT-016 does not name a receiving server, which was verified against the source page
on 16 December when the case was written. The system filled that gap from an
unrelated document. This is the most serious of the three, because nothing about it
looks broken.

### Two smaller observations

- **M01 retrieved one of its two expected documents.** EMAIL_001 came back twice and
  EMAIL_004 did not come back at all, so document-level recall for that case is 0.5.
  Every claim in the answer is still supported by EMAIL_001, so the case passes on
  correctness and faithfulness. This matches the DNS and VPN relevance limitations
  Chamupa reported separately.
- **N03 carried a spurious citation.** EMAIL_002, "Cannot receive messages", was
  cited alongside the correct EMAIL_010 but supports no claim in the answer.

All three failures were reported to their owners on 17 December, before the demo.

### Retest on `f4d939d` (17 Dec 2026, after PR #36)

Two of the three failures are fixed. The third is not.

| Case | `cbc3967b` | `f4d939d` |
| --- | --- | --- |
| N08 | FAIL — contradicted WRT-005 | PASS — the contradicting step is gone |
| F02 | FAIL — HTTP 503 on the follow-up | PASS — answers, citing WRT-015 and WRT-014 |
| F05 | FAIL — Firefox paths cited to BROWSER-003 | FAIL — contamination fixed, but turn 1 now returns the 503 |

**The 503 was not fixed.** PR #36 fixed the follow-up rewriting, which stopped F02
reaching the error. The error path itself is unchanged, and on the retest it hit
F05 turn 1 — a plain standalone question that answered correctly on `cbc3967b` in
1940 ms.

The error text matters: `Answer contains no citations` means chunks were retrieved,
the model wrote an answer, and the answer carried no `[n]` markers. That is a
generation and error-handling defect, not a retrieval one. Per the answer contract a
response with no usable evidence should return the refusal with empty sources, which
is what U01 and U03 do.

Chamupa confirmed it is intermittent: the same question at the same commit passed on
a second fresh-session attempt. That rules out retrieval and the index, which would
fail consistently for the same query, and it means any question can hit it rather
than only follow-ups.

Two smaller observations from the retest:

- F02 turn 1 took **44,541 ms**, against 2,061 ms for the same question on the
  previous commit. Possibly a provider rate-limit retry. One observation, not a
  measurement.
- F02 turn 2 repeats the whole turn 1 procedure before answering the question
  actually asked, which suggests the rewritten query carries the earlier turn rather
  than replacing it.
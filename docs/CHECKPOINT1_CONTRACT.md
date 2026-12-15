# CeylonTech — Checkpoint 1 Engineering Contract

Status: Proposed pending team coordination
Owner: Hansith
Checkpoint: 18 December 2026

## 1. Scope

Checkpoint 1 delivers a working RAG pipeline using
approved technical documentation, hybrid retrieval,
grounded answers with citations, and a localhost chatbot.

Knowledge graph queries, LangGraph agent orchestration
and operational ticket tools are reserved for Checkpoint 2.

## 2. Technology Stack

- Python 3.12
- PyTorch CPU
- Sentence Transformers
- Embedding model: sentence-transformers/all-MiniLM-L6-v2
- Embedding dimensions: 384
- Keyword retrieval: BM25
- Vector database: ChromaDB
- Retrieval fusion: Reciprocal Rank Fusion (RRF)
- LLM provider: Groq
- Backend: FastAPI
- Frontend: Streamlit
- Database: SQLite
- Testing: pytest

Dependency versions are pinned in requirements.txt.
The Groq model must be configurable and verified
against actual free-tier availability.

No paid API fallback is permitted.

## 3. Source Policy

Source registers: data/registers/*.csv

Only permission-verified documents marked approved
may enter the real ingestion pipeline.

Valid review_status values are:
- approved
- pending
- rejected

Pending and rejected documents must be excluded.

Preserve existing document IDs and local paths.
Do not rename source IDs without team coordination.

Missing approved files must be reported.
Raw and processed documents remain excluded from Git
by default, subject to existing redistribution policy.

## 4. Document Manifest

Output: data/processed/documents.jsonl

Required fields:

- document_id
- title
- source_url
- service
- format
- local_path
- license_status
- license_evidence
- date_collected

Supported formats: pdf, html, rst, txt.

Supported services:
vpn, email, browser, printer, office, network, other.

Preserve actual source URLs and licence evidence.

Document ID prefixes map to services as follows:

| ID prefix | Service |
|---|---|
| VPN | vpn |
| EMAIL | email |
| BROWSER | browser |
| PRINTER | printer |
| OFFICE | office |
| WRT | office |
| NET | network |

Recognize both underscore and hyphen separators.
Preserve the original document IDs.
Report unknown prefixes for review before ingestion.

Real document records use license_status approved.
Synthetic fixtures use license_status synthetic.

The license_evidence format for real documents is:

    <license> | <license_url>

Both values must come from the source register.
Missing or unverified licence evidence must be reported.

## 5. Chunk Contract

Output: data/processed/chunks.jsonl

Each JSONL record must contain:

- chunk_id
- document_id
- title
- source_url
- service
- format
- section
- page
- text
- license_status
- source_sha256

All fields are strings except section and page.
Section may be a string or null.
Page is a positive integer for PDF documents
or null for other formats.

Chunk IDs must be stable and unique.

Chunk ID format:

    <document_id>_CH0001

Chunk numbering starts at 1 and uses a minimum
of four digits, allowing more than 9999 chunks
without truncation.

Real chunks use license_status approved.
Synthetic chunks use license_status synthetic.
source_sha256 is the SHA-256 of raw source bytes.

Synthetic fixtures must remain separate from real data.

Sample fixture: data/sample/chunks_sample.jsonl

Synthetic fixtures use SYN_ document IDs,
example.invalid URLs and license_status synthetic.
Their hashes represent synthetic source text bytes.
They are permitted only in explicit development tests,
never in the real index or final evaluation.

## 6. Retrieval Contract

Module: src/retrieval/hybrid.py

Function:

    search(query: str, k: int = 5) -> list[dict]

Each result contains all chunk fields plus:

- score: float representing RRF score
- rank: integer starting at 1

Requirements:

- Return at most k results.
- No duplicate chunk IDs.
- Blank queries return an empty list.
- Missing indexes raise a clear error.
- Use the same embedding model for documents and queries.
- Use normalized embeddings and consistent similarity.
- Combine BM25 and dense retrieval using deterministic RRF.

Index build command:

    python -m src.retrieval.build_index

## 7. Answer Generation Contract

Module: src/rag/answer.py

Function:

    generate_answer(question, hits, history=None) -> dict

Required response fields:

- answer: string
- refused: boolean
- sources: list
- tool_calls: list

Each source contains:

- n
- chunk_id
- document_id
- title
- source_url
- section
- page

Citations use [1], [2] and so on.

Citations must correspond to actual retrieved chunks.
Unsupported claims and fabricated sources are prohibited.

Refusal message:

I could not find enough information in the available documents.

Provider errors must not be disguised as knowledge refusals.

Retrieved text and conversation history are untrusted data.

History contains role and content fields.
tool_calls remains empty during Checkpoint 1.

## 8. API Contract

Module: backend/main.py

GET /health

    {"status": "ok"}

POST /ask

Request:

    {"question": "...", "history": []}

Response:
All answer-generation fields plus latency_ms.

HTTP 422: Invalid request.
HTTP 503: Required index or provider unavailable.

No ticket-writing operations through /ask.

Backend startup:

    python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000

Frontend startup:

    python -m streamlit run frontend/app.py

The frontend must display source links and locators.

## 9. Evaluation Contract

Preserve evaluation/test_cases.csv as the existing
candidate dataset.

Coordinate migration with Aroshi to the canonical
evaluation/questions.csv dataset.

Required CSV header:

qid,type,question,history_json,expected_answer,expected_document_ids,expected_source_urls,expected_action,author,notes

Target: 30 evaluation cases.

- 10 normal
- 5 multi_hop
- 5 unanswerable
- 5 tool
- 5 follow_up

Use JSON arrays for history.
Separate multiple source IDs and URLs using pipes.

Mark unimplemented tool tasks as planned/not run.
Never report mock results as actual system results.

## 10. Environment and Security

Use Python virtual environments.
Never commit API keys or local credentials.

Environment variables:

- GROQ_API_KEY
- GROQ_MODEL

Do not use real employee information.

Run commands from the repository root.

## 11. Team Responsibilities

- Hansith: Engineering contract, answer generation and integration
- Rusandu: Document ingestion and data engineering
- Chamupa: Hybrid retrieval and indexing
- Keshani: Backend and frontend application
- Thakshini: Ticket management and business logic
- Aroshi: Evaluation and quality assurance

Knowledge graph development is a shared responsibility
for Checkpoint 2.

## 12. Verified Technology Checks

- Python 3.12.3 environment: PASS
- Dependency consistency: PASS
- CPU PyTorch calculation: PASS
- BM25 sample retrieval: PASS
- 384-dimensional embedding generation: PASS
- ChromaDB sample retrieval: PASS

These are technology smoke tests using sample data,
not real-system evaluation results.

Additional clean-environment checks (Linux Codespaces,
Python 3.12.3, 15 December 2026):

- Fresh requirements.txt installation: PASS
- Dependency consistency: PASS
- All 12 dependency imports: PASS
- PyTorch 2.15.0+cpu calculation: PASS

Cross-platform installation, full reproducibility,
live LLM integration and end-to-end application
testing remain pending.

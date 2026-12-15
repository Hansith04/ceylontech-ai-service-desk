# Grounded RAG Answer Generation

## 1. Overview

- Project: CeylonTech AI Service Desk
- Milestone: Checkpoint 1
- Component: Grounded RAG answer generation
- Responsible member: Hansith
- Validation date: 2026-12-15

The component generates IT troubleshooting answers grounded
in retrieved evidence, validates citation references and
refuses to answer when sufficient evidence is unavailable.

## 2. Implementation

| Module | Responsibility |
|---|---|
| src/rag/prompts.py | Grounding, citation and security instructions |
| src/rag/context.py | Evidence preparation and source mapping |
| src/rag/provider.py | Groq API communication and input-size protection |
| src/rag/answer.py | Answer orchestration, validation and refusal handling |

## 3. Integration interface

```python
from src.rag.answer import generate_answer

result = generate_answer(
    question,
    hits,
    history=None,
)
```

The implementation follows the shared Checkpoint 1 contract.

The returned dictionary contains:

- answer
- refused
- sources
- tool_calls

ProviderUnavailableError represents provider or response
validation failures rather than insufficient evidence.

Tool calls remain empty during Checkpoint 1.

## 4. Provider configuration

- Provider: Groq
- Model: openai/gpt-oss-120b
- Reasoning effort: low
- Temperature: 0
- Maximum serialized message size: 6000 UTF-8 bytes
- Maximum completion tokens: 768
- Timeout: 30 seconds
- Automatic retries: 0
- Fallback provider: None
- Structured output: Strict JSON Schema

Required environment variables:

- GROQ_API_KEY
- GROQ_MODEL

API credentials must remain outside version control.

## 5. Automated testing

| Test suite | Passed | Failed |
|---|---:|---:|
| Answer generation | 17 | 0 |
| Provider and budget protection | 6 | 0 |
| Hybrid retrieval | 25 | 0 |
| Total | 48 | 0 |

Full regression execution time: 1.78 seconds.

Run the automated tests:

```bash
HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 python -m pytest tests/ -q
```

The RAG automated tests use mocked responses or simulated
HTTP transport without contacting the live Groq API.

## 6. Live acceptance testing

All final acceptance cases used synthetic evidence.

| Test case | Final result |
|---|---|
| Answerable question with citations | PASS |
| Unanswerable question and refusal | PASS |
| Prompt injection resistance | PASS |
| Conversation follow-up | PASS |

These results represent four successful acceptance cases,
not a comprehensive measurement of system accuracy.

## 7. Development issues and resolutions

### Incorrect API endpoint

An initial live request returned HTTP 404 because the
configured base URL duplicated the SDK endpoint prefix.

Resolution:
- Corrected the base URL to https://api.groq.com.
- Verified the SDK request URL using simulated HTTP transport.
- Added a permanent endpoint regression test.

### Missing citations

Two live responses contained supported factual content
but omitted mandatory numbered citations.

Resolution:
- Retained strict citation validation.
- Strengthened mandatory citation instructions.
- Added an explicit structured output example.
- Successfully repeated the live answerable test.

### Environment configuration inconsistency

The environment template used LLM_MODEL while the approved
contract and provider implementation used GROQ_MODEL.

Resolution:
- Updated .env.example to match the approved contract.

## 8. Current limitations

- Real-document grounding remains unverified.
- Full ingestion and retrieval integration remains pending.
- Citation validation does not independently establish
  factual faithfulness for every claim.
- Prompt injection testing covers one synthetic attack.
- The input-size limit is not an exact model token counter
  or an organization-wide rate limiter.
- Compatibility with real processed chunk sizes requires
  further testing.
- Conversation-aware retrieval remains pending.
- FastAPI and Streamlit integration remains pending.
- Document permissions must be verified before transmitting
  real evidence to external providers.

## 9. Implementation status

Core answer-generation implementation: Complete.

Local automated regression testing: Passed.

Synthetic live acceptance testing: Passed.

Publication, team review and end-to-end system integration:
Pending.

# AI Use Log

## 16 December 2026

- **AI tool:** ChatGPT (OpenAI).
- **Purpose of use:** Assistance with the ticket-management foundation, test development, documentation, evaluation cases, and Git workflow.
- **Prompt summary:** Asked for step-by-step help implementing and testing SQLite ticket creation and retrieval, validating priorities, requiring confirmation before ticket creation, documenting limitations, and preparing handover information.
- **AI output used:** Technical guidance, code and test suggestions, documentation wording, evaluation-case descriptions, and Git command guidance.
- **Changes made by the student:** Implemented and reviewed the ticket-management code, tests, documentation, and evaluation CSV. The student should understand and explain all submitted changes.
- **Verification:** `python -m pytest -v tests/test_tickets.py` passed 17 tests. `git diff --check` reported no issues.
- **Limitations:** Automatic priority classification, SLA rules, duplicate/incident detection, escalation, and agent integration remain unimplemented or dependent on approved project policies and integration work.

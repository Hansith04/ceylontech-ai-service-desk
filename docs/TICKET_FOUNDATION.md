# Ticket Management Foundation

## Project

CeylonTech AI Service Desk Assistant — Group C

This component provides a local SQLite ticket-management
foundation using synthetic support tickets.

It is intended for Checkpoint 2 integration and is not
required for the Checkpoint 1 RAG demonstration.

## Implemented Files

- `src/tickets/db.py` — SQLite database initialization.
- `src/tickets/priority.py` — Explicit priority validation.
- `src/tickets/service.py` — Ticket creation and retrieval.
- `tests/test_tickets.py` — Automated tests.
- `evaluation/contributions/thakshini_tool.csv` —
  Five planned tool evaluation cases.

## Database Schema

The SQLite `tickets` table contains:

| Column | Purpose |
| --- | --- |
| ticket_id | Generated primary key |
| service | Supported IT service |
| summary | Short issue title |
| description | Detailed issue description |
| priority | Explicit P1-P4 priority |
| status | Initial ticket status |
| created_at | Creation timestamp (UTC) |
| data_type | Synthetic data label |

Supported services: vpn, email, browser, printer,
office, network and other.

New tickets default to status `open`.
All stored tickets are labelled `synthetic`.

## Available Functions

### init_db(db_path)

Creates the ticket table if it does not exist.
Accepts a configurable SQLite database path.
Repeated initialization does not delete existing tickets.

### validate_priority(priority)

Accepts only P1, P2, P3 or P4.
Invalid inputs raise ValueError.

This function validates an explicitly provided priority.
It does not classify an incident automatically.

### create_ticket(..., confirmed=False)

Validates the ticket details and inserts a synthetic ticket
using parameterized SQL.

The function requires `confirmed=True`.
Denied or missing confirmation raises PermissionError
before database initialization or modification.

Successful creation returns the generated ticket ID.

### get_ticket(db_path, ticket_id)

Retrieves an existing ticket as a dictionary.
Returns None when the ticket does not exist.
Invalid IDs raise ValueError.

Retrieval does not modify the ticket.

## Safety and Privacy

- Only synthetic ticket data is permitted.
- No real employee names, credentials or secrets are used.
- SQLite changes are committed through transactions.
- SQL values are passed using parameterized queries.
- Database files are excluded by the project's gitignore.
- Ticket creation requires explicit confirmation.

The confirmation flag is a service-layer safeguard.
A future trusted agent workflow must verify actual user
approval before calling the function with confirmed=True.

The database does not automatically detect personal data
inside ticket descriptions. Callers must supply synthetic
information only.

## Testing

Commands run from the repository root:

    python -m pytest -v tests/test_tickets.py
    python -m pytest -q

Verified results on 16 December 2026:

- Ticket tests: 15 passed.
- Full repository tests: 63 passed.

The ticket tests use temporary SQLite databases.

Tested behaviours include creation, retrieval, invalid
input rejection, missing or denied confirmation,
persistence and unique ticket IDs.

## Current Limitations

- No approved fictional priority-classification policy.
- No automatic impact or urgency classification.
- No approved SLA rules or deadline calculation.
- Only initial status `open` is assigned.
- No status-transition workflow.
- No duplicate or incident detection implementation.
- No ticket escalation implementation.
- No ticket ownership or access-control implementation.
- No integration with LangGraph or the chatbot UI.
- No live ticket operations through the Checkpoint 1 API.

The five tool evaluation cases are planned/not run.
They must not be reported as executed tool-success results.

## Future Integration

Checkpoint 2 may expose validated ticket functions
through trusted agent tools.

Actual user confirmation must be enforced by the
application workflow before any write operation.

The existing Checkpoint 1 RAG API must remain independent
of this ticket module.

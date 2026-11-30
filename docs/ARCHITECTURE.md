# Proposed System Architecture

Status: Draft - subject to validation.

## Application Flow

User
  -> Streamlit Web Interface
  -> FastAPI Backend
  -> LangGraph Agent

The agent can select:

- Hybrid document search
- Knowledge graph queries
- Active incident checking
- Priority classification
- Ticket creation
- Ticket escalation

## Data Pipeline

Public PDF and HTML documents
  -> Ingestion
  -> Cleaning
  -> Chunking
  -> Metadata
  -> BM25 and vector indexes

## Retrieval

BM25 + Dense Retrieval
  -> Reciprocal Rank Fusion
  -> Cross-Encoder Reranking
  -> Grounded Answer Generation

## Knowledge Graph

RDFLib, Turtle and SPARQL will represent exact
service dependencies, policies and support facts.

## Ticket Management

SQLite will store synthetic tickets, simulated
incidents and action records.

Priority and SLA calculations will use deterministic
business rules rather than LLM guesses.

## Agent Safeguards

- Explicit confirmation before state-changing actions.
- Tool input validation.
- Execution step limits.
- Agent run traces.
- Refusal when supporting evidence is unavailable.

## Evaluation

A reproducible evaluation pipeline will compare
a simple baseline with the final system.

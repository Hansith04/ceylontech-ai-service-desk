# CeylonTech AI Service Desk Assistant

An intelligent IT service desk assistant powered by
Retrieval-Augmented Generation (RAG), Knowledge
Graphs and Agentic AI.

## Academic Information

- Institute: National Institute of Business Management
  (NIBM)
- Programme: Higher National Diploma in Data Science
- Module: HNDDSFTM0605 - Generative AI for Information Access
- Case Study: Case 3 - CeylonTech Services
- Academic Year: 2026/2027

## Project Overview

CeylonTech Services is a fictional IT services company
with approximately 800 employees. Its service desk
receives approximately 300 support tickets daily.

This project aims to reduce repetitive service desk
work, provide grounded troubleshooting assistance,
apply consistent ticket priorities and improve
incident management.

## Project Objectives

- Provide accurate troubleshooting answers with citations.
- Implement hybrid document retrieval and reranking.
- Represent exact service facts using a knowledge graph.
- Apply predefined ticket priority and SLA rules.
- Identify active incidents and duplicate tickets.
- Implement agentic workflows with human confirmation.
- Maintain traceable records of system actions.
- Evaluate system performance quantitatively.

## Project Scope

The initial system supports:

- Email troubleshooting - Mozilla Thunderbird
- Browser troubleshooting - Mozilla Firefox
- Printer troubleshooting - CUPS
- VPN troubleshooting - OpenVPN
- Office software - LibreOffice
- Network and connectivity troubleshooting - Ubuntu

Company-specific policies are fictional.
Historical tickets and simulated incidents are synthetic.

## Team and Responsibilities

| Member | Primary Responsibility |
|---|---|
| Hansith | Project Lead, Agentic AI and System Integration |
| Rusandu | Data Engineering |
| Chamupa | Hybrid Retrieval and RAG |
| Hareelash | Knowledge Graph Engineering |
| Keshani | Application Development |
| Thakshini | Ticket Management and Business Logic |
| Aroshi | Evaluation and Quality Assurance |

All members contribute to data collection, development,
testing, documentation and system understanding.

## Proposed Technology Stack

| Component | Technology |
|---|---|
| Programming Language | Python |
| Language Model | Groq / GPT-OSS (candidate) |
| Embeddings | Sentence Transformers |
| Vector Database | ChromaDB |
| Keyword Retrieval | BM25 |
| Retrieval Fusion | Reciprocal Rank Fusion |
| Reranking | Cross-Encoder |
| Knowledge Graph | RDFLib |
| Graph Queries | SPARQL |
| Agent Framework | LangGraph |
| Database | SQLite |
| Backend | FastAPI |
| Frontend | Streamlit |
| Testing | pytest |
| Version Control | Git and GitHub |

Technology choices remain subject to validation.

## Project Milestones

| Date | Milestone |
|---|---|
| 2026-12-01 | Repository Submission |
| 2026-12-08 | Project Charter |
| 2026-12-11 | Charter Meeting |
| 2026-12-18 | Checkpoint 1 |
| 2027-01-08 | Checkpoint 2 |
| 2027-02-02 | Final Submission |
| 2027-02-05 | Final Presentation |

## Repository Structure

- docs/ - Project documentation
- data/ - Source registers, policies and datasets
- src/ingestion/ - Data engineering pipeline
- src/retrieval/ - Hybrid retrieval
- src/rag/ - Grounded answer generation
- src/knowledge_graph/ - Ontology and graph queries
- src/agent/ - Agentic workflows
- src/tickets/ - Ticket management and business logic
- backend/ - FastAPI backend
- frontend/ - Streamlit application
- evaluation/ - Evaluation datasets and scripts
- tests/ - Automated tests
- scripts/ - Utility scripts

## Data and Privacy

Only public or explicitly permitted documents will be
used. Source licences and attribution must be recorded.

No real employee information, passwords or other
personal information will be included.

API keys must never be committed to this repository.

## Contribution Guidelines

See [CONTRIBUTING.md](CONTRIBUTING.md).

## Project Status - Checkpoint 1

The core RAG pipeline and chatbot have been implemented.

- 129 approved documents ingested.
- 2,718 document chunks generated.
- BM25 and semantic hybrid retrieval.
- Grounded answers with citations.
- Refusal handling.
- FastAPI backend and Streamlit frontend.

## How to Run

Requirements: Python 3.12 and a valid Groq API key.

1. Create and activate a Python virtual environment.
2. Install dependencies:

       python -m pip install -r requirements.txt

3. Configure GROQ_API_KEY and GROQ_MODEL in a local .env file.
4. Ensure approved source documents are available.
5. If the processed data and index are missing, run:

       python -m src.ingestion.run
       python -m src.retrieval.build_index

6. Start the backend:

       python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000

7. In a separate terminal, activate the environment and run:

       python -m streamlit run frontend/app.py

8. Open http://localhost:8501.

Keep both terminals running. Never commit API credentials.

## Disclaimer

CeylonTech Services is a fictional organisation.
This repository is an academic prototype and is not
intended for production use.

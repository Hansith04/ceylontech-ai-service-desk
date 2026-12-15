"""Shared data contracts for Checkpoint 1."""

from typing import Literal, TypedDict


Service = Literal[
    "vpn",
    "email",
    "browser",
    "printer",
    "office",
    "network",
    "other",
]

DocumentFormat = Literal["pdf", "html", "rst", "txt"]

LicenseStatus = Literal["approved", "synthetic"]

ReviewStatus = Literal["approved", "pending", "rejected"]


class DocumentRecord(TypedDict):
    document_id: str
    title: str
    source_url: str
    service: Service
    format: DocumentFormat
    local_path: str
    license_status: LicenseStatus
    license_evidence: str
    date_collected: str


class ChunkRecord(TypedDict):
    chunk_id: str
    document_id: str
    title: str
    source_url: str
    service: Service
    format: DocumentFormat
    section: str | None
    page: int | None
    text: str
    license_status: LicenseStatus
    source_sha256: str


class RetrievalHit(ChunkRecord):
    score: float
    rank: int


class HistoryMessage(TypedDict):
    role: Literal["user", "assistant"]
    content: str


class SourceReference(TypedDict):
    n: int
    chunk_id: str
    document_id: str
    title: str
    source_url: str
    section: str | None
    page: int | None


class AnswerResult(TypedDict):
    answer: str
    refused: bool
    sources: list[SourceReference]
    tool_calls: list[dict]


class AskResponse(AnswerResult):
    latency_ms: float

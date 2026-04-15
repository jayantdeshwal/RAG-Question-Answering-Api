from typing import Literal

from pydantic import BaseModel, Field


class AskRequest(BaseModel):
    question: str = Field(..., min_length=3, max_length=1000)


class UploadResponse(BaseModel):
    job_id: str
    status: str
    files: list[str]
    message: str


class JobSummary(BaseModel):
    document_count: int
    chunk_count: int


class JobResponse(BaseModel):
    job_id: str
    status: Literal["queued", "running", "completed", "failed"]
    files: list[str]
    created_by: str
    error: str | None = None
    summary: JobSummary | None = None


class RetrievedChunk(BaseModel):
    source: str
    score: float
    preview: str


class AnswerResponse(BaseModel):
    answer: str
    sources: list[str]
    latency_ms: float
    retrieved_chunks: list[RetrievedChunk]


class HealthResponse(BaseModel):
    status: str

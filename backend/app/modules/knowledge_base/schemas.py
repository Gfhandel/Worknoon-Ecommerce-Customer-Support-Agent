from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class SearchChunkDTO(BaseModel):
    chunk_id: str
    document_id: str
    title: str
    content: str
    version: str
    score: float
    citation: str


class DocumentUploadRequest(BaseModel):
    document_id: Optional[str] = Field(default=None, description="Optional unique document ID (auto-generated from title if omitted)")
    title: str = Field(..., min_length=1, description="Title of the document")
    content: str = Field(..., min_length=10, description="Full text content of document")


class DocumentUploadResponse(BaseModel):
    document_id: str
    version: str
    chunks_created: int
    reused_embeddings: int
    new_embeddings: int
    active_version: str
    message: str


class KnowledgeDocDTO(BaseModel):
    id: str
    slug: str
    title: str
    version: str
    preview: str
    created_at: datetime
    updated_at: datetime

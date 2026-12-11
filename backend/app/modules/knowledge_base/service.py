from typing import List
from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.modules.knowledge_base import ingestion, retriever
from app.modules.knowledge_base.models import KBDocument
from app.modules.knowledge_base.repository import KnowledgeBaseRepository
from app.modules.knowledge_base.schemas import (
    DocumentUploadResponse,
    KnowledgeDocDTO,
    SearchChunkDTO,
)


class KnowledgeBaseService:
    """Domain service for knowledge base documents, ingestion, and search."""

    def __init__(self, repo: KnowledgeBaseRepository) -> None:
        self.repo = repo

    @staticmethod
    def to_dto(doc: KBDocument, active_version: str) -> KnowledgeDocDTO:
        active_chunks = [c for c in (doc.chunks or []) if c.version == active_version]
        preview_text = active_chunks[0].content if active_chunks else ""
        return KnowledgeDocDTO(
            id=doc.id,
            slug=doc.slug,
            title=doc.title,
            version=active_version,
            preview=preview_text[:140] + "..." if len(preview_text) > 140 else preview_text,
            created_at=doc.created_at,
            updated_at=doc.updated_at,
        )

    async def list_documents(self) -> List[KnowledgeDocDTO]:
        active_version = await self.repo.get_active_version()
        docs = await self.repo.list_documents(version=active_version)
        return [self.to_dto(d, active_version) for d in docs]

    async def upload_document(
        self,
        document_id: str,
        title: str,
        content: str,
    ) -> DocumentUploadResponse:
        return await ingestion.ingest_document_atomic(
            document_id=document_id,
            title=title,
            content=content,
        )

    async def search(self, query: str, top_k: int = 5) -> List[SearchChunkDTO]:
        return await retriever.hybrid_search(query=query, top_k=top_k)


def get_kb_service(session: AsyncSession = Depends(get_db)) -> KnowledgeBaseService:
    """FastAPI dependency wiring AsyncSession -> KnowledgeBaseRepository -> KnowledgeBaseService."""
    return KnowledgeBaseService(KnowledgeBaseRepository(session))

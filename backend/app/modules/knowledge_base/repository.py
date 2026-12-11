from typing import List, Optional
from sqlalchemy import delete, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.modules.knowledge_base.models import KBActiveVersion, KBChunk, KBDocument


class KnowledgeBaseRepository:
    """Data-access repository for KBActiveVersion, KBDocument, and KBChunk ORM records."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_active_version_record(self) -> Optional[KBActiveVersion]:
        stmt = select(KBActiveVersion).where(KBActiveVersion.id == 1)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_active_version(self) -> str:
        ver_rec = await self.get_active_version_record()
        return ver_rec.active_version if ver_rec else "v1"

    async def list_documents(self, version: str) -> List[KBDocument]:
        stmt = (
            select(KBDocument)
            .join(KBChunk, KBChunk.document_id == KBDocument.id)
            .where(KBChunk.version == version)
            .options(selectinload(KBDocument.chunks))
            .distinct()
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def list_all_chunks(self) -> List[KBChunk]:
        stmt = select(KBChunk)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def list_active_chunks(self, version: str) -> List[KBChunk]:
        stmt = select(KBChunk).where(KBChunk.version == version)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def vector_search_chunks(
        self,
        version: str,
        query_vector: List[float],
        limit: int = 20,
    ) -> List[KBChunk]:
        stmt = (
            select(KBChunk)
            .where(KBChunk.version == version, KBChunk.embedding.is_not(None))
            .order_by(KBChunk.embedding.cosine_distance(query_vector))
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def upsert_document(self, document_id: str, title: str) -> KBDocument:
        stmt = select(KBDocument).where(
            or_(KBDocument.id == document_id, KBDocument.slug == document_id)
        )
        result = await self.session.execute(stmt)
        doc = result.scalar_one_or_none()
        if not doc:
            doc = KBDocument(slug=document_id, title=title)
            self.session.add(doc)
            await self.session.flush()
        elif doc.title != title:
            doc.title = title

        return doc

    async def clear_vector_store(self, keep_document_id: str) -> int:
        """Delete every chunk embedding and every document except the one being ingested.

        Runs in the caller's transaction so a failed embed rolls the store back.
        """
        chunk_result = await self.session.execute(delete(KBChunk))
        await self.session.execute(
            delete(KBDocument).where(KBDocument.id != keep_document_id)
        )
        return int(chunk_result.rowcount or 0)

    async def save_version_with_chunks(
        self,
        new_version: str,
        chunks: List[KBChunk],
        active_ver_rec: Optional[KBActiveVersion] = None,
    ) -> None:
        for rec in chunks:
            self.session.add(rec)

        if active_ver_rec:
            active_ver_rec.active_version = new_version
        else:
            self.session.add(KBActiveVersion(id=1, active_version=new_version))

        await self.session.commit()

import hashlib
import re
from typing import List
from fastembed import TextEmbedding

from app.core.config import settings
from app.core.database import get_session
from app.modules.knowledge_base.models import KBChunk
from app.modules.knowledge_base.repository import KnowledgeBaseRepository
from app.modules.knowledge_base.schemas import DocumentUploadResponse

_embedding_model: TextEmbedding | None = None


def get_embedding_model() -> TextEmbedding:
    global _embedding_model
    if _embedding_model is None:
        _embedding_model = TextEmbedding(model_name=settings.EMBEDDING_MODEL_NAME)
    return _embedding_model


def chunk_text(text: str, max_chunk_chars: int = 500) -> List[str]:
    """Split text into semantically cohesive paragraph-based chunks."""
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    chunks = []
    
    current_chunk = ""
    for para in paragraphs:
        if len(current_chunk) + len(para) + 2 <= max_chunk_chars:
            current_chunk = f"{current_chunk}\n\n{para}".strip()
        else:
            if current_chunk:
                chunks.append(current_chunk)
            if len(para) > max_chunk_chars:
                sentences = re.split(r"(?<=[.!?])\s+", para)
                sub_chunk = ""
                for s in sentences:
                    if len(sub_chunk) + len(s) + 1 <= max_chunk_chars:
                        sub_chunk = f"{sub_chunk} {s}".strip()
                    else:
                        if sub_chunk:
                            chunks.append(sub_chunk)
                        sub_chunk = s
                if sub_chunk:
                    chunks.append(sub_chunk)
                current_chunk = ""
            else:
                current_chunk = para
                
    if current_chunk:
        chunks.append(current_chunk)
        
    return chunks if chunks else [text.strip()]


async def ingest_document_atomic(
    document_id: str,
    title: str,
    content: str,
) -> DocumentUploadResponse:
    """Replace the vector store with embeddings from this document only.

    Existing chunks and every other document are deleted in the same transaction,
    then the new text is embedded from scratch. A failure before commit leaves
    the previous store in place.
    """
    from datetime import datetime, timezone

    async with get_session() as session:
        repo = KnowledgeBaseRepository(session)
        active_ver_rec = await repo.get_active_version_record()
        current_version = active_ver_rec.active_version if active_ver_rec else "v1"

        version_num = int(current_version.replace("v", "")) if current_version.startswith("v") else 1
        new_version = f"v{version_num + 1}"

        doc = await repo.upsert_document(document_id=document_id, title=title)
        cleared_count = await repo.clear_vector_store(keep_document_id=doc.id)

        chunks = chunk_text(content)
        now = datetime.now(timezone.utc)
        new_records: List[KBChunk] = []
        for chunk_text_content in chunks:
            c_hash = hashlib.sha256(chunk_text_content.encode("utf-8")).hexdigest()
            new_records.append(
                KBChunk(
                    document_id=doc.id,
                    title=title,
                    content=chunk_text_content,
                    version=new_version,
                    chunk_hash=c_hash,
                    embedding=None,
                    created_at=now,
                )
            )

        model = get_embedding_model()
        generated_embeddings = list(model.embed([record.content for record in new_records]))
        for record, emb in zip(new_records, generated_embeddings):
            record.embedding = [float(x) for x in emb]

        await repo.save_version_with_chunks(
            new_version=new_version,
            chunks=new_records,
            active_ver_rec=active_ver_rec,
        )

        return DocumentUploadResponse(
            document_id=document_id,
            version=new_version,
            chunks_created=len(new_records),
            reused_embeddings=0,
            new_embeddings=len(new_records),
            active_version=new_version,
            message=(
                f"Document '{title}' is now the only knowledge base document in version {new_version}. "
                f"Removed {cleared_count} previous embedding(s)."
            ),
        )

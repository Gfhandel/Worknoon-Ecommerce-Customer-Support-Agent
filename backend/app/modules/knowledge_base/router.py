from pathlib import Path
from typing import List, Optional
from fastapi import APIRouter, Depends, File, Form, UploadFile

from app.core.deps import SupportDeps, get_support_deps
from app.core.exceptions import RBACPermissionDenied
from app.modules.knowledge_base.schemas import (
    DocumentUploadRequest,
    DocumentUploadResponse,
    KnowledgeDocDTO,
    SearchChunkDTO,
)
from app.modules.knowledge_base.service import KnowledgeBaseService, get_kb_service
from app.modules.knowledge_base.utils import extract_text_from_upload, slugify_document_id

router = APIRouter(prefix="/documents", tags=["Knowledge Base"], dependencies=[Depends(get_support_deps)])


@router.post("/upload", response_model=DocumentUploadResponse)
async def upload_document(
    payload: DocumentUploadRequest,
    deps: SupportDeps = Depends(get_support_deps),
    service: KnowledgeBaseService = Depends(get_kb_service),
):
    if not deps.is_manager:
        raise RBACPermissionDenied("Manager role required to upload knowledge base documents.")
    resolved_doc_id = (payload.document_id or "").strip() or slugify_document_id(payload.title)
    return await service.upload_document(
        document_id=resolved_doc_id,
        title=payload.title,
        content=payload.content,
    )


@router.post("/upload-file", response_model=DocumentUploadResponse)
async def upload_document_file(
    file: UploadFile = File(...),
    title: Optional[str] = Form(default=None),
    document_id: Optional[str] = Form(default=None),
    deps: SupportDeps = Depends(get_support_deps),
    service: KnowledgeBaseService = Depends(get_kb_service),
):
    if not deps.is_manager:
        raise RBACPermissionDenied("Manager role required to upload knowledge base documents.")
    
    filename = file.filename or "document.txt"
    raw_bytes = await file.read()
    content = extract_text_from_upload(filename, raw_bytes)
    stem = Path(filename).stem
    resolved_title = (title or "").strip() or stem
    resolved_doc_id = (document_id or "").strip() or slugify_document_id(stem)

    return await service.upload_document(
        document_id=resolved_doc_id,
        title=resolved_title,
        content=content,
    )


@router.get("", response_model=List[KnowledgeDocDTO])
async def list_documents(
    deps: SupportDeps = Depends(get_support_deps),
    service: KnowledgeBaseService = Depends(get_kb_service),
):
    return await service.list_documents()


@router.get("/search", response_model=List[SearchChunkDTO])
async def search_documents(
    query: str,
    deps: SupportDeps = Depends(get_support_deps),
    service: KnowledgeBaseService = Depends(get_kb_service),
):
    return await service.search(query=query, top_k=5)

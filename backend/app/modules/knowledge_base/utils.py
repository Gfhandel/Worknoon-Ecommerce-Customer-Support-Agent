import io
import re
from pathlib import Path
from fastapi import HTTPException, status
from pypdf import PdfReader

from app.modules.knowledge_base.enums import AllowedKBExtension

MAX_KB_FILE_BYTES = 5 * 1024 * 1024  # 5 MB


def slugify_document_id(label: str) -> str:
    """Build a deterministic doc_<slug> identifier from a document title or filename."""
    slug = re.sub(r"[^a-z0-9]+", "_", label.lower()).strip("_") or "uploaded_doc"
    return f"doc_{slug}"


def extract_text_from_upload(filename: str, raw_bytes: bytes) -> str:
    """Validate and extract UTF-8 text from .txt, .md, or .pdf KB uploads."""
    ext = Path(filename).suffix.lower()
    allowed = {e.value for e in AllowedKBExtension}
    if ext not in allowed:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type '{ext}'. Allowed: {', '.join(sorted(allowed))}.",
        )
    if len(raw_bytes) > MAX_KB_FILE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File exceeds the 5 MB maximum upload size.",
        )

    if ext == AllowedKBExtension.PDF.value:
        try:
            reader = PdfReader(io.BytesIO(raw_bytes))
            text = "\n\n".join((page.extract_text() or "").strip() for page in reader.pages).strip()
        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Could not parse PDF file: {exc}",
            ) from exc
    else:
        try:
            text = raw_bytes.decode("utf-8").strip()
        except UnicodeDecodeError as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Text/Markdown files must be UTF-8 encoded.",
            ) from exc

    if len(text) < 10:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Extracted document text is too short (minimum 10 characters).",
        )
    return text

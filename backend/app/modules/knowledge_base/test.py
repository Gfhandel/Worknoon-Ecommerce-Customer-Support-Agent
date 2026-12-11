from app.conftest import make_auth_headers
from app.modules.auth.enums import UserRole
from app.modules.knowledge_base.schemas import DocumentUploadResponse


async def test_kb_upload_rbac_validation_and_file_upload(client, monkeypatch):
    customer_headers = make_auth_headers("usr_alice", "alice@techcorp.io", UserRole.CUSTOMER)
    manager_headers = make_auth_headers("usr_carol", "carol.lead@techcorp.io", UserRole.MANAGER)

    # Customer cannot upload text or files
    assert (
        await client.post(
            "/api/documents/upload",
            json={"title": "Test", "content": "At least ten characters of policy content."},
            headers=customer_headers,
        )
    ).status_code == 403

    assert (
        await client.post(
            "/api/documents/upload-file",
            files={"file": ("policy.md", b"# Return Policy\nValid for 30 days.", "text/markdown")},
            headers=customer_headers,
        )
    ).status_code == 403

    # Stub atomic ingestion so unit test stays offline/fast
    async def _fake_ingest(document_id: str, title: str, content: str) -> DocumentUploadResponse:
        return DocumentUploadResponse(
            document_id=document_id,
            version="v2",
            chunks_created=1,
            reused_embeddings=0,
            new_embeddings=1,
            active_version="v2",
            message=f"Ingested {title}",
        )

    from app.modules.knowledge_base import ingestion

    monkeypatch.setattr(ingestion, "ingest_document_atomic", _fake_ingest)

    # Reject unsupported file extension
    bad_ext = await client.post(
        "/api/documents/upload-file",
        files={"file": ("script.exe", b"binarypayload12345", "application/octet-stream")},
        headers=manager_headers,
    )
    assert bad_ext.status_code == 400

    # Manager can upload .md file and auto-slugify document_id
    ok_file = await client.post(
        "/api/documents/upload-file",
        files={"file": ("Holiday Policy.md", b"# Holiday Policy\nReturns accepted within 30 days.", "text/markdown")},
        headers=manager_headers,
    )
    assert ok_file.status_code == 200
    assert ok_file.json()["document_id"] == "doc_holiday_policy"

    # Manager can paste text without passing document_id
    ok_text = await client.post(
        "/api/documents/upload",
        json={"title": "Warranty Rules", "content": "Standard hardware warranty covers 12 months."},
        headers=manager_headers,
    )
    assert ok_text.status_code == 200
    assert ok_text.json()["document_id"] == "doc_warranty_rules"

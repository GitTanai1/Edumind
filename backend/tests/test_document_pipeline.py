import fitz
import pytest
from fastapi import HTTPException

from app import services


def test_chunking_preserves_pages_and_creates_bounded_chunks():
    pdf = fitz.open()
    first = pdf.new_page(); first.insert_text((72, 72), "alpha " * 120)
    second = pdf.new_page(); second.insert_text((72, 72), "beta " * 120)
    chunks = services.chunks_from_pdf(pdf.tobytes(), words=60, overlap=10)
    assert chunks
    assert {chunk["page_number"] for chunk in chunks} == {1, 2}
    assert all(1 <= len(chunk["content"].split()) <= 60 for chunk in chunks)


@pytest.mark.asyncio
async def test_local_pdf_store_is_user_scoped_and_deletes(tmp_path, monkeypatch):
    monkeypatch.setattr(services.settings, "document_storage_mode", "local")
    monkeypatch.setattr(services.settings, "local_document_dir", str(tmp_path))
    key = "user-a/document-a.pdf"
    await services.store_pdf(key, b"%PDF-local-content")
    saved = services.local_document_path(key)
    assert saved.read_bytes() == b"%PDF-local-content"
    assert saved.parent.name == "user-a"
    await services.delete_pdf(key)
    assert not saved.exists()


def test_local_pdf_store_rejects_path_traversal():
    with pytest.raises(HTTPException):
        services.local_document_path("../outside.pdf")

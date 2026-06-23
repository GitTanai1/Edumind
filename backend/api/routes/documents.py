from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from db.database import get_db
from db import models
from db.schemas import DocumentResponse
from core.auth import verify_token
from core.pdf_parser import extract_text_from_pdf
from core.embeddings import store_chunks, delete_collection
import shutil
import os
import traceback

router = APIRouter(prefix="/documents", tags=["Documents"])
security = HTTPBearer()

def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security), db: Session = Depends(get_db)):
    payload = verify_token(credentials.credentials)
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid token")
    user = db.query(models.User).filter(models.User.id == payload["user_id"]).first()
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    return user

@router.post("/upload", response_model=DocumentResponse)
def upload_document(file: UploadFile = File(...), subject: str = Form(None), db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    if not file.filename.endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files allowed")
    os.makedirs("uploads", exist_ok=True)
    file_path = f"uploads/{current_user.id}_{file.filename}"
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    chunks = extract_text_from_pdf(file_path)
    doc = models.Document(user_id=current_user.id, filename=file.filename, subject=subject, total_chunks=len(chunks))
    db.add(doc)
    db.commit()
    db.refresh(doc)
    store_chunks(doc.id, chunks)
    return doc

@router.get("/", response_model=list[DocumentResponse])
def get_documents(db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    return db.query(models.Document).filter(models.Document.user_id == current_user.id).all()

@router.delete("/{document_id}")
def delete_document(document_id: int, db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    try:
        doc = db.query(models.Document).filter(models.Document.id == document_id, models.Document.user_id == current_user.id).first()
        if not doc:
            raise HTTPException(status_code=404, detail="Document not found")
        db.query(models.Flashcard).filter(models.Flashcard.document_id == document_id).delete()
        db.query(models.QAHistory).filter(models.QAHistory.document_id == document_id).delete()
        delete_collection(document_id)
        db.delete(doc)
        db.commit()
        return {"message": "Document deleted successfully"}
    except HTTPException:
        raise
    except Exception as e:
        print(f"DELETE ERROR: {e}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))

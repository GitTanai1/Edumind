from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from db.database import get_db
from db import models
from db.schemas import QARequest, QAResponse
from api.routes.documents import get_current_user
from agent.agent import answer_question

router = APIRouter(prefix="/qa", tags=["Q&A"])

def verify_doc_access(document_id: int, user_id: int, db: Session):
    doc = db.query(models.Document).filter(
        models.Document.id == document_id,
        models.Document.user_id == user_id
    ).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    return doc

@router.post("/ask", response_model=QAResponse)
def ask_question(
    payload: QARequest,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    verify_doc_access(payload.document_id, current_user.id, db)
    
    result = answer_question(payload.document_id, payload.question)
    
    qa_record = models.QAHistory(
        user_id=current_user.id,
        document_id=payload.document_id,
        question=payload.question,
        answer=result["answer"]
    )
    db.add(qa_record)
    db.commit()
    
    return QAResponse(
        question=payload.question,
        answer=result["answer"],
        sources=result["sources"]
    )

@router.get("/history/{document_id}")
def get_history(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    verify_doc_access(document_id, current_user.id, db)
    
    history = db.query(models.QAHistory).filter(
        models.QAHistory.document_id == document_id,
        models.QAHistory.user_id == current_user.id
    ).all()
    
    return history

@router.post("/summary/{document_id}")
def get_summary(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    verify_doc_access(document_id, current_user.id, db)
    
    result = answer_question(
        document_id,
        "Give me a comprehensive summary of this document. Cover all the main topics and key points."
    )
    
    return {"summary": result["answer"]}

@router.post("/quiz/{document_id}")
def generate_quiz(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    verify_doc_access(document_id, current_user.id, db)
    
    result = answer_question(
        document_id,
        "Generate 5 multiple choice quiz questions based on this document. For each question provide 4 options (A, B, C, D) and indicate the correct answer."
    )
    
    return {"quiz": result["answer"]}

@router.post("/flashcards/{document_id}")
def generate_flashcards(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    verify_doc_access(document_id, current_user.id, db)
    
    result = answer_question(
        document_id,
        "Generate 5 flashcards from this document. Each flashcard should have a clear question and a concise answer. Format as Q: [question] A: [answer]"
    )
    
    flashcards = []
    lines = result["answer"].split("\n")
    current_q = ""
    current_a = ""
    
    for line in lines:
        if line.startswith("Q:"):
            current_q = line[2:].strip()
        elif line.startswith("A:"):
            current_a = line[2:].strip()
            if current_q and current_a:
                db_flashcard = models.Flashcard(
                    user_id=current_user.id,
                    document_id=document_id,
                    question=current_q,
                    answer=current_a,
                    is_known=False
                )
                db.add(db_flashcard)
                flashcards.append({
                    "question": current_q,
                    "answer": current_a
                })
                current_q = ""
                current_a = ""
    
    db.commit()
    
    return {"flashcards": flashcards}
from pydantic import BaseModel, EmailStr
from typing import Optional
from datetime import datetime

class UserRegister(BaseModel):
    email: EmailStr
    password: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class TokenResponse(BaseModel):
    access_token: str
    token_type: str
    user_id: int
    email: str

class DocumentResponse(BaseModel):
    id: int
    filename: str
    subject: Optional[str]
    total_chunks: int
    created_at: datetime

    class Config:
        from_attributes = True

class QARequest(BaseModel):
    document_id: int
    question: str

class QAResponse(BaseModel):
    question: str
    answer: str
    sources: Optional[list] = []

class FlashcardResponse(BaseModel):
    id: int
    question: str
    answer: str
    is_known: bool

    class Config:
        from_attributes = True
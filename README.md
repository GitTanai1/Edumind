# EduMind — AI Study Assistant

A RAG-based AI study assistant that answers questions from your own uploaded PDFs. Built with FastAPI, React, ChromaDB, and Google Gemini.

## What Makes This Different From a Chatbot

A chatbot answers from general AI knowledge. EduMind answers from **your specific document**. Upload your textbook, lecture notes, or handwritten notes — EduMind reads them and answers questions grounded in your actual content.

## Features

- Upload any PDF (text-based or scanned/handwritten via OCR)
- Ask questions — AI answers from your document, not from memory
- Generate summaries, quizzes, and flashcards automatically
- Conversation memory — follow-up questions work naturally
- Multi-user support with JWT authentication
- Full Q&A history stored in MySQL

## Tech Stack

| Layer | Technology |
|---|---|
| Frontend | React 18, Vite, TailwindCSS, Axios |
| Backend | FastAPI, Python 3.11+ |
| Database | MySQL 8 (SQLAlchemy ORM) |
| Vector Store | ChromaDB (local, persistent) |
| Embeddings | sentence-transformers (all-MiniLM-L6-v2) |
| AI Generation | Google Gemini 2.5 Flash Lite |
| OCR | Tesseract + PyMuPDF |
| Auth | JWT + bcrypt |

## Getting Started

### Prerequisites
- Python 3.11+
- Node.js 18+
- MySQL 8
- Tesseract OCR
- Gemini API key (free at aistudio.google.com)

### Backend Setup

```bash
cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

Create `backend/.env`:

DATABASE_URL=mysql+pymysql://root:YOUR_PASSWORD@localhost:3306/edumind

SECRET_KEY=your_secret_key_here

ALGORITHM=HS256

ACCESS_TOKEN_EXPIRE_MINUTES=60

GEMINI_API_KEY=your_gemini_api_key

Then run:
```bash
uvicorn main:app --reload
```

### Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| POST | /auth/register | Register new user |
| POST | /auth/login | Login, get JWT token |
| POST | /documents/upload | Upload PDF |
| GET | /documents/ | List user's documents |
| DELETE | /documents/{id} | Delete document |
| POST | /qa/ask | Ask a question |
| POST | /qa/summary/{id} | Generate summary |
| POST | /qa/quiz/{id} | Generate quiz |
| POST | /qa/flashcards/{id} | Generate flashcards |
| GET | /qa/history/{id} | Get Q&A history |

Full interactive docs at `localhost:8000/docs`

## How RAG Works

1. **Upload:** PDF text extracted → split into chunks → converted to vectors → stored in ChromaDB
2. **Ask:** Question converted to vector → ChromaDB finds 5 most similar chunks → chunks + question sent to Gemini → answer grounded in your document returned

## Project Structure

edumind/

├── backend/

│   ├── agent/          # RAG pipeline + prompts

│   ├── api/routes/     # FastAPI endpoints

│   ├── core/           # Auth, embeddings, PDF parser

│   ├── db/             # Models, schemas, database

│   └── main.py

└── frontend/

└── src/

├── context/    # Auth state

├── pages/      # Login, Dashboard, Upload, Chat

└── api.js      # Axios + JWT interceptor

## Author

Atrayee — B.Tech CSE, KIIT-DU (2027)  
[LinkedIn]-www.linkedin.com/in/atrayee-banik-88889a280